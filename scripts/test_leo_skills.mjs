import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CLI_PATH = path.join(__dirname, "leo-skills.mjs");
const REPO_ROOT = path.resolve(__dirname, "..");

function makeTempHome() {
  return fs.mkdtempSync(path.join(os.tmpdir(), "leo-skills-test-"));
}

function runCli(args, envOverrides = {}) {
  const env = { ...process.env };
  delete env.LEO_SKILLS_HOME;
  delete env.LEO_SKILLS_SKIP_POSTINSTALL;
  delete env.LEO_SKILLS_NO_EXTERNAL;
  delete env.LEO_SKILLS_FORCE_POSTINSTALL;
  delete env.npm_config_global;
  delete env.CI;
  delete env.GITHUB_ACTIONS;
  Object.assign(env, envOverrides);
  return spawnSync(process.execPath, [CLI_PATH, ...args], {
    cwd: REPO_ROOT,
    env,
    encoding: "utf8",
  });
}

function getExpectedBundledSkills() {
  const skillsDir = path.join(REPO_ROOT, "skills");
  return fs
    .readdirSync(skillsDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && fs.existsSync(path.join(skillsDir, d.name, "SKILL.md")))
    .map((d) => d.name)
    .sort();
}

test("status and sync --dry-run make zero disk changes in empty temp home", () => {
  const tmpHome = makeTempHome();
  try {
    const statusRes = runCli(["status", "--home", tmpHome]);
    assert.equal(statusRes.status, 0, statusRes.stderr);
    assert.match(statusRes.stdout, /Bundled \(10\):/);
    assert.match(statusRes.stdout, /Standalone \(2\):/);
    assert.match(statusRes.stdout, /Third-Party \(8\):/);
    assert.deepEqual(fs.readdirSync(tmpHome), []);

    const dryRes = runCli(["sync", "--dry-run", "--all", "--home", tmpHome]);
    assert.equal(dryRes.status, 0, dryRes.stderr);
    assert.match(dryRes.stdout, /\[dry-run\] copy /);
    assert.match(dryRes.stdout, /\[dry-run\] run: npx -y skills add /);
    assert.deepEqual(fs.readdirSync(tmpHome), []);
  } finally {
    fs.rmSync(tmpHome, { recursive: true, force: true });
  }
});

test("sync --no-external copies all 10 bundled skills, creates Gemini junction, and is idempotent", () => {
  const tmpHome = makeTempHome();
  try {
    const geminiConfigDir = path.join(tmpHome, ".gemini", "config");
    fs.mkdirSync(geminiConfigDir, { recursive: true });

    const first = runCli(["sync", "--no-external", "--home", tmpHome]);
    assert.equal(first.status, 0, first.stderr);

    const agentsSkillsDir = path.join(tmpHome, ".agents", "skills");
    const geminiSkillsDir = path.join(geminiConfigDir, "skills");
    const expectedSkills = getExpectedBundledSkills();
    assert.equal(expectedSkills.length, 10);

    for (const skill of expectedSkills) {
      assert.equal(
        fs.existsSync(path.join(agentsSkillsDir, skill, "SKILL.md")),
        true,
        `missing SKILL.md for ${skill}`
      );
    }

    assert.equal(fs.lstatSync(geminiSkillsDir).isSymbolicLink(), true);
    assert.equal(
      fs.realpathSync(geminiSkillsDir).toLowerCase(),
      fs.realpathSync(agentsSkillsDir).toLowerCase()
    );

    const sampleSkillPath = path.join(agentsSkillsDir, "juya-daily-briefing", "SKILL.md");
    const beforeContent = fs.readFileSync(sampleSkillPath, "utf8");

    const second = runCli(["sync", "--no-external", "--home", tmpHome]);
    assert.equal(second.status, 0, second.stderr);
    assert.match(second.stdout, /already links to/);
    assert.equal(fs.readFileSync(sampleSkillPath, "utf8"), beforeContent);
    assert.equal(fs.lstatSync(geminiSkillsDir).isSymbolicLink(), true);
  } finally {
    fs.rmSync(tmpHome, { recursive: true, force: true });
  }
});

test("sync --postinstall is a safe no-op when not global install", () => {
  const tmpHome = makeTempHome();
  try {
    const res = runCli(["sync", "--postinstall", "--home", tmpHome]);
    assert.equal(res.status, 0, res.stderr);
    assert.match(res.stdout, /non-global install/);
    assert.deepEqual(fs.readdirSync(tmpHome), []);
  } finally {
    fs.rmSync(tmpHome, { recursive: true, force: true });
  }
});
