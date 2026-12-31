#!/usr/bin/env node
/**
 * Zero-dependency sync & status CLI for leoandjellyfish-agent-skills.
 * Syncs bundled skills to ~/.agents/skills (linking ~/.gemini/config/skills on demand)
 * and optionally restores curated external GitHub skills via `npx skills add`.
 */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PACKAGE_ROOT = path.resolve(__dirname, "..");
const BUNDLED_SKILLS_DIR = path.join(PACKAGE_ROOT, "skills");
const EXTERNAL_MANIFEST_PATH = path.join(PACKAGE_ROOT, "external-skills.json");
const PACKAGE_JSON_PATH = path.join(PACKAGE_ROOT, "package.json");

const SKIP_DIRS = new Set([".git", "__pycache__", "node_modules"]);
const SKIP_EXTS = new Set([".pyc", ".pyo"]);

function readJson(filePath, fallback = null) {
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch {
    return fallback;
  }
}

function getPackageVersion() {
  const pkg = readJson(PACKAGE_JSON_PATH, {});
  return pkg?.version || "0.0.0";
}

function normalizeForCompare(p) {
  const resolved = path.resolve(p);
  return process.platform === "win32" ? resolved.toLowerCase() : resolved;
}

function tryRealpath(p) {
  try {
    return fs.realpathSync(p);
  } catch {
    return null;
  }
}

function sameResolvedPath(a, b) {
  const ra = tryRealpath(a);
  const rb = tryRealpath(b);
  if (!ra || !rb) return false;
  return normalizeForCompare(ra) === normalizeForCompare(rb);
}

function isPathExisting(p) {
  try {
    fs.lstatSync(p);
    return true;
  } catch {
    return false;
  }
}

function isDirectoryOrValidLink(p) {
  try {
    return fs.statSync(p).isDirectory();
  } catch {
    return false;
  }
}

function parseArgs(argv) {
  const opts = {
    command: "sync",
    postinstall: false,
    all: false,
    includeOptional: false,
    noExternal: false,
    dryRun: false,
    home: process.env.LEO_SKILLS_HOME || os.homedir(),
    help: false,
    version: false,
  };

  let commandSet = false;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") {
      opts.help = true;
    } else if (arg === "--version" || arg === "-v") {
      opts.version = true;
    } else if (arg === "--postinstall") {
      opts.postinstall = true;
    } else if (arg === "--all") {
      opts.all = true;
    } else if (arg === "--include-optional") {
      opts.includeOptional = true;
    } else if (arg === "--no-external") {
      opts.noExternal = true;
    } else if (arg === "--dry-run") {
      opts.dryRun = true;
    } else if (arg === "--home") {
      const next = argv[++i];
      if (!next) {
        throw new Error("--home requires a directory path");
      }
      opts.home = path.resolve(next);
    } else if (arg.startsWith("--home=")) {
      opts.home = path.resolve(arg.slice("--home=".length));
    } else if (!arg.startsWith("-") && !commandSet) {
      opts.command = arg;
      commandSet = true;
    } else {
      throw new Error(`Unknown option or argument: ${arg}`);
    }
  }

  return opts;
}

function printHelp() {
  const version = getPackageVersion();
  console.log(`leo-skills v${version} — Sync and inspect LeoAndJellyfish AI Agent Skills

Usage:
  leo-skills [command] [options]

Commands:
  sync                  Sync bundled skills (default). With --all, also installs external repos.
  status, list          Show install and lock-file tracking status for bundled and external skills.

Options:
  --all                 Install/update all non-optional external skills via \`npx skills add\`
  --include-optional    Include optional external skills (e.g. ted-pre-master)
  --no-external         Skip external skills (bundled skills only)
  --postinstall         Run in safe postinstall mode (no-op unless global install)
  --dry-run             Print planned actions without writing files or invoking npx
  --home <dir>          Override target home directory (or set LEO_SKILLS_HOME)
  -v, --version         Print package version
  -h, --help            Show this help message

Environment:
  LEO_SKILLS_SKIP_POSTINSTALL=1   Skip postinstall hook completely
  LEO_SKILLS_NO_EXTERNAL=1        Skip missing external skill restore during postinstall
  LEO_SKILLS_FORCE_POSTINSTALL=1  Force postinstall sync even when not global
  LEO_SKILLS_HOME=<dir>           Override target home directory`);
}

function getBundledSkillNames() {
  if (!isDirectoryOrValidLink(BUNDLED_SKILLS_DIR)) return [];
  return fs
    .readdirSync(BUNDLED_SKILLS_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)
    .filter((name) => fs.existsSync(path.join(BUNDLED_SKILLS_DIR, name, "SKILL.md")))
    .sort();
}

function loadExternalManifest() {
  const raw = readJson(EXTERNAL_MANIFEST_PATH, null);
  if (!raw || typeof raw !== "object") {
    return { agents: ["antigravity", "codex", "gemini-cli", "claude-code"], standalone: [], thirdParty: [] };
  }
  return {
    agents: Array.isArray(raw.agents) ? raw.agents : ["antigravity", "codex", "gemini-cli", "claude-code"],
    standalone: Array.isArray(raw.standalone) ? raw.standalone : [],
    thirdParty: Array.isArray(raw.thirdParty) ? raw.thirdParty : [],
  };
}

function shouldCopyEntry(srcPath) {
  const base = path.basename(srcPath);
  if (SKIP_DIRS.has(base)) return false;
  const ext = path.extname(base).toLowerCase();
  if (SKIP_EXTS.has(ext)) return false;
  return true;
}

function sleepSync(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

function renameWithRetry(fromPath, toPath, retries = 6, delayMs = 80) {
  let lastErr;
  for (let i = 0; i <= retries; i++) {
    try {
      fs.renameSync(fromPath, toPath);
      return true;
    } catch (err) {
      lastErr = err;
      if (err && (err.code === "EPERM" || err.code === "EBUSY" || err.code === "EACCES") && i < retries) {
        sleepSync(delayMs * (i + 1));
        continue;
      }
      throw err;
    }
  }
  throw lastErr;
}

function removeQuietly(targetPath) {
  try {
    if (isPathExisting(targetPath)) {
      fs.rmSync(targetPath, { recursive: true, force: true, maxRetries: 5, retryDelay: 80 });
    }
  } catch {
    // Best-effort cleanup of temp/backup folders on Windows file locks.
  }
}

function copyDirAtomic(srcDir, destParent, skillName, dryRun) {
  const destDir = path.join(destParent, skillName);

  if (sameResolvedPath(srcDir, destDir)) {
    console.log(`[skip] ${skillName}: source and destination resolve to the same directory`);
    return;
  }

  if (dryRun) {
    console.log(`[dry-run] copy ${skillName} -> ${destDir}`);
    return;
  }

  fs.mkdirSync(destParent, { recursive: true });
  const stamp = `${process.pid}-${Date.now()}`;
  const tempDir = path.join(destParent, `.tmp-${skillName}-${stamp}`);
  const oldDir = path.join(destParent, `.old-${skillName}-${stamp}`);
  let movedOld = false;
  let installed = false;

  try {
    fs.cpSync(srcDir, tempDir, {
      recursive: true,
      dereference: false,
      filter: (src) => shouldCopyEntry(src),
    });

    if (isPathExisting(destDir)) {
      try {
        renameWithRetry(destDir, oldDir);
        movedOld = true;
      } catch (err) {
        if (err && (err.code === "EPERM" || err.code === "EBUSY" || err.code === "EACCES")) {
          fs.rmSync(destDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 80 });
          fs.cpSync(tempDir, destDir, { recursive: true, force: true });
          installed = true;
        } else {
          throw err;
        }
      }
    }

    if (!installed) {
      try {
        renameWithRetry(tempDir, destDir);
        installed = true;
      } catch (err) {
        if (err && (err.code === "EPERM" || err.code === "EBUSY" || err.code === "EACCES")) {
          fs.cpSync(tempDir, destDir, { recursive: true, force: true });
          installed = true;
        } else {
          throw err;
        }
      }
    }

    if (movedOld) {
      removeQuietly(oldDir);
    }
    removeQuietly(tempDir);
    console.log(`[synced] ${skillName} -> ${destDir}`);
  } catch (err) {
    if (!installed && movedOld && !isPathExisting(destDir) && isPathExisting(oldDir)) {
      try {
        renameWithRetry(oldDir, destDir);
      } catch {
        // Leave oldDir intact so user data can be recovered.
      }
    }
    removeQuietly(tempDir);
    throw err;
  }
}

function ensureGeminiSkillsTarget(homeDir, canonicalSkillsDir, bundledNames, dryRun) {
  const geminiConfigDir = path.join(homeDir, ".gemini", "config");
  if (!isDirectoryOrValidLink(geminiConfigDir)) {
    return;
  }

  const geminiSkillsDir = path.join(geminiConfigDir, "skills");
  if (!isPathExisting(geminiSkillsDir)) {
    if (dryRun) {
      console.log(`[dry-run] link ${geminiSkillsDir} -> ${canonicalSkillsDir}`);
      return;
    }
    fs.mkdirSync(canonicalSkillsDir, { recursive: true });
    const linkType = process.platform === "win32" ? "junction" : "dir";
    fs.symlinkSync(canonicalSkillsDir, geminiSkillsDir, linkType);
    console.log(`[linked] ${geminiSkillsDir} -> ${canonicalSkillsDir} (${linkType})`);
    return;
  }

  if (sameResolvedPath(geminiSkillsDir, canonicalSkillsDir)) {
    console.log(`[ok] ${geminiSkillsDir} already links to ${canonicalSkillsDir}`);
    return;
  }

  if (isDirectoryOrValidLink(geminiSkillsDir)) {
    console.log(`[info] ${geminiSkillsDir} is a separate directory; syncing bundled skills there too`);
    for (const name of bundledNames) {
      copyDirAtomic(path.join(BUNDLED_SKILLS_DIR, name), geminiSkillsDir, name, dryRun);
    }
  } else {
    console.warn(`[warn] ${geminiSkillsDir} exists and is not a directory; skipping link/sync`);
  }
}

function runSkillsAdd(repo, skillNames, agents, dryRun) {
  const args = ["-y", "skills", "add", repo, "-g"];
  for (const s of skillNames) {
    args.push("-s", s);
  }
  for (const a of agents) {
    args.push("-a", a);
  }
  args.push("-y");

  const display = `npx ${args.join(" ")}`;
  if (dryRun) {
    console.log(`[dry-run] run: ${display}`);
    return { ok: true, status: 0 };
  }

  console.log(`[external] running: ${display}`);
  let res;
  if (process.platform === "win32") {
    const comspec = process.env.ComSpec || "cmd.exe";
    res = spawnSync(comspec, ["/d", "/s", "/c", "npx.cmd", ...args], {
      stdio: "inherit",
    });
  } else {
    res = spawnSync("npx", args, {
      stdio: "inherit",
    });
  }

  if (res.error) {
    console.warn(`[warn] failed to execute ${display}: ${res.error.message}`);
    return { ok: false, status: 1, error: res.error.message };
  }
  if (res.status !== 0) {
    console.warn(`[warn] command exited with code ${res.status}: ${display}`);
    return { ok: false, status: res.status };
  }
  return { ok: true, status: 0 };
}

function getExternalEntries(manifest, includeOptional) {
  const combined = [...manifest.standalone, ...manifest.thirdParty];
  return combined.filter((entry) => entry && entry.repo && Array.isArray(entry.skills) && (!entry.optional || includeOptional));
}

function runSync(opts) {
  if (opts.postinstall) {
    if (process.env.LEO_SKILLS_SKIP_POSTINSTALL === "1") {
      console.log("[skip] LEO_SKILLS_SKIP_POSTINSTALL=1");
      return 0;
    }
    if (process.env.CI === "true" || process.env.GITHUB_ACTIONS === "true") {
      console.log("[skip] CI environment detected during postinstall");
      return 0;
    }
    const normalizedRoot = PACKAGE_ROOT.replace(/\\/g, "/").toLowerCase();
    if (normalizedRoot.includes("/_cacache/tmp/git-clone")) {
      console.log("[skip] temporary npm git-clone preparation step");
      return 0;
    }
    if (process.env.npm_config_global !== "true" && process.env.LEO_SKILLS_FORCE_POSTINSTALL !== "1") {
      console.log("[skip] non-global install; run `leo-skills sync` manually if desired");
      return 0;
    }
  }

  const canonicalSkillsDir = path.join(opts.home, ".agents", "skills");
  const bundledNames = getBundledSkillNames();
  if (bundledNames.length === 0) {
    console.warn("[warn] no bundled skills found in package");
  }

  for (const name of bundledNames) {
    copyDirAtomic(path.join(BUNDLED_SKILLS_DIR, name), canonicalSkillsDir, name, opts.dryRun);
  }

  ensureGeminiSkillsTarget(opts.home, canonicalSkillsDir, bundledNames, opts.dryRun);

  if (opts.noExternal || process.env.LEO_SKILLS_NO_EXTERNAL === "1") {
    console.log("[skip] external skills sync disabled");
    return 0;
  }

  const manifest = loadExternalManifest();
  const entries = getExternalEntries(manifest, opts.includeOptional);

  if (opts.all) {
    let failures = 0;
    for (const entry of entries) {
      const r = runSkillsAdd(entry.repo, entry.skills, manifest.agents, opts.dryRun);
      if (!r.ok) failures++;
    }
    if (failures > 0) {
      console.warn(`[warn] ${failures} external repo(s) failed to sync`);
      return 1;
    }
    return 0;
  }

  if (opts.postinstall) {
    const missingByRepo = [];
    for (const entry of entries) {
      const missingSkills = entry.skills.filter(
        (skillName) => !fs.existsSync(path.join(canonicalSkillsDir, skillName, "SKILL.md"))
      );
      if (missingSkills.length > 0) {
        missingByRepo.push({ repo: entry.repo, skills: missingSkills });
      }
    }

    if (missingByRepo.length === 0) {
      console.log("[ok] all non-optional external skills already present; skipping network fetch");
      return 0;
    }

    for (const item of missingByRepo) {
      try {
        runSkillsAdd(item.repo, item.skills, manifest.agents, opts.dryRun);
      } catch (err) {
        console.warn(`[warn] could not restore ${item.repo}: ${err.message}`);
      }
    }
  }

  return 0;
}

function formatSkillStatus(name, canonicalSkillsDir, lockSkills) {
  const installed = fs.existsSync(path.join(canonicalSkillsDir, name, "SKILL.md"));
  const lockEntry = lockSkills && typeof lockSkills === "object" ? lockSkills[name] : null;
  const installTag = installed ? "[installed]" : "[missing]";
  const trackTag = lockEntry?.source ? `[tracked:${lockEntry.source}]` : "[untracked]";
  return `  ${installTag.padEnd(12)} ${trackTag.padEnd(48)} ${name}`;
}

function runStatus(opts) {
  const canonicalSkillsDir = path.join(opts.home, ".agents", "skills");
  const lockPath = path.join(opts.home, ".agents", ".skill-lock.json");
  const lockData = readJson(lockPath, {});
  const lockSkills = lockData?.skills || {};
  const manifest = loadExternalManifest();
  const bundledNames = getBundledSkillNames();

  console.log(`leo-skills v${getPackageVersion()}`);
  console.log(`Home:       ${opts.home}`);
  console.log(`Skills dir: ${canonicalSkillsDir}`);
  const geminiSkillsDir = path.join(opts.home, ".gemini", "config", "skills");
  if (isPathExisting(geminiSkillsDir)) {
    const linked = sameResolvedPath(geminiSkillsDir, canonicalSkillsDir);
    console.log(`Gemini dir: ${geminiSkillsDir} (${linked ? "linked to .agents/skills" : "separate directory"})`);
  }

  console.log(`\nBundled (${bundledNames.length}):`);
  for (const name of bundledNames) {
    console.log(formatSkillStatus(name, canonicalSkillsDir, lockSkills));
  }

  const standaloneSkills = manifest.standalone.flatMap((e) =>
    (e.skills || []).map((s) => ({ name: s, optional: Boolean(e.optional) }))
  );
  console.log(`\nStandalone (${standaloneSkills.length}):`);
  for (const item of standaloneSkills) {
    const suffix = item.optional ? " (optional)" : "";
    console.log(`${formatSkillStatus(item.name, canonicalSkillsDir, lockSkills)}${suffix}`);
  }

  const thirdPartySkills = manifest.thirdParty.flatMap((e) =>
    (e.skills || []).map((s) => ({ name: s, optional: Boolean(e.optional) }))
  );
  console.log(`\nThird-Party (${thirdPartySkills.length}):`);
  for (const item of thirdPartySkills) {
    const suffix = item.optional ? " (optional)" : "";
    console.log(`${formatSkillStatus(item.name, canonicalSkillsDir, lockSkills)}${suffix}`);
  }

  return 0;
}

function main() {
  try {
    const opts = parseArgs(process.argv.slice(2));
    if (opts.help) {
      printHelp();
      return 0;
    }
    if (opts.version) {
      console.log(getPackageVersion());
      return 0;
    }
    if (opts.command === "sync") {
      return runSync(opts);
    }
    if (opts.command === "status" || opts.command === "list") {
      return runStatus(opts);
    }
    throw new Error(`Unknown command: ${opts.command}`);
  } catch (err) {
    console.error(`ERROR: ${err.message}`);
    return 1;
  }
}

process.exitCode = main();
