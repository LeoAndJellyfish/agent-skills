#!/usr/bin/env node
// Local, repeatable navigation only. This creates a fresh browser context per trial.
import { mkdir, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const profiles = [
  { name: 'narrow', width: 320, height: 740 },
  { name: 'phone', width: 390, height: 844 },
  { name: 'desktop', width: 1280, height: 900 },
  { name: 'reduce', width: 390, height: 844, reduced: true },
  { name: 'fallback', width: 390, height: 844, fallback: true }
];

function localTarget(input) {
  if (/^file:/i.test(input)) input = fileURLToPath(input);
  if (/^https?:/i.test(input)) {
    const url = new URL(input);
    if (!['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
      throw new Error('请提供本机开发地址或本地文件。');
    }
    return url.href;
  }
  if (/^(?:\\\\|\/\/)/.test(input)) throw new Error('请使用本地路径。');
  return pathToFileURL(resolve(input)).href;
}

export async function launch() {
  const require = createRequire(join(process.cwd(), 'package.json'));
  const { chromium } = require('playwright');
  return chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
}

async function settle(page) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    const next = () => new Promise(r => requestAnimationFrame(r));
    await next();
    await next();
    const deadline = performance.now() + 1600;
    // Wait for bounded CSS / WAAPI effects, including those started by a transition.
    let quietSince = performance.now();
    while (performance.now() < deadline && performance.now() - quietSince < 160) {
      if (document.getAnimations().some(a => a.playState === 'running'
        && Number.isFinite(a.effect?.getComputedTiming().endTime))) quietSince = performance.now();
      await next();
    }
  });
}

async function trial(browser, target, enter, back, profile, mode, out) {
  const { name, width, height, reduced = false, fallback = false } = profile;
  const key = name + '-' + mode;
  const context = await browser.newContext({
    viewport: { width, height }, reducedMotion: reduced ? 'reduce' : 'no-preference',
    locale: 'zh-CN', hasTouch: width < 600
  });
  const page = await context.newPage();
  page.setDefaultTimeout(4500);
  const row = { key, frames: [], pageErrors: 0 };
  page.on('pageerror', () => row.pageErrors++);
  // Counts are diagnostic. They are neither distinct design decisions nor a quality score.
  await page.addInitScript(disable => {
    if (disable) delete Document.prototype.startViewTransition;
    window.__flowSignals = { cssStarts: 0, namedSnapshots: 0 };
    const record = () => window.__flowSignals.cssStarts++;
    document.addEventListener('animationstart', record, true);
    document.addEventListener('transitionstart', record, true);
    document.addEventListener('animationstart', event => {
      if (/^::view-transition-group\((?!root\))/.test(event.pseudoElement))
        window.__flowSignals.namedSnapshots++;
    }, true);
  }, fallback);
  const capture = async label => {
    const frame = await page.evaluate(() => ({
      overflow: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
      scrollY: Math.round(window.scrollY),
      focusTag: document.activeElement?.tagName ?? null
    }));
    row.frames.push({ label, ...frame });
    if (out) await page.screenshot({ path: join(out, key + '-' + label + '.png') });
    return frame;
  };
  const activate = async control => {
    if (mode === 'pointer') {
      if (width < 600) await control.tap();
      else await control.click();
    } else {
      await control.focus();
      if (!await control.evaluate(el => el === document.activeElement))
        throw new Error('目标未获得键盘焦点');
      await page.keyboard.press('Enter');
    }
  };
  try {
    row.step = 'load';
    await page.goto(target, { waitUntil: 'load', timeout: 10000 });
    const opener = page.locator(enter);
    const closer = page.locator(back);
    await opener.waitFor({ state: 'visible' });
    await settle(page);
    row.viewTransitions = await page.evaluate(() => typeof document.startViewTransition === 'function');
    if (fallback && row.viewTransitions) throw new Error('未能关闭转场 API');
    if (await closer.isVisible()) throw new Error('起点已显示返回控件');
    await opener.scrollIntoViewIfNeeded();
    if (mode === 'keyboard') await opener.focus();
    await settle(page);
    const before = await capture('01-origin');
    await page.evaluate(() => { window.__flowSignals = { cssStarts: 0, namedSnapshots: 0 }; });
    row.step = 'enter';
    await activate(opener);
    await closer.waitFor({ state: 'visible' });
    await settle(page);
    await capture('02-detail');
    row.signals = await page.evaluate(() => window.__flowSignals);
    row.step = 'back';
    await activate(closer);
    await closer.waitFor({ state: 'hidden' });
    await opener.waitFor({ state: 'visible' });
    await settle(page);
    const after = await capture('03-return');
    row.focusRestored = await opener.evaluate(el => el === document.activeElement);
    row.scrollDelta = after.scrollY - before.scrollY;
    row.step = 'complete';
  } catch (error) {
    row.error = error.name === 'TimeoutError' ? '等待操作或目标状态超时' : error.message.split('\n')[0];
  } finally {
    await context.close();
  }
  return row;
}

export async function checkFlow(browser, input, enter, back, out) {
  const target = localTarget(input);
  if (out) await mkdir(out); // Refuse to overwrite existing screenshots.
  const rows = [];
  for (const profile of profiles) {
    const results = await Promise.all(['pointer', 'keyboard'].map(mode =>
      trial(browser, target, enter, back, profile, mode, out)));
    rows.push(...results);
  }
  const report = { chromium: browser.version(), rows };
  if (out) await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  return report;
}

async function main() {
  const [input, enter, back, out] = process.argv.slice(2);
  if (!out) throw new Error('用法 node check-flow.mjs <本地页面> <入口选择器> <返回选择器> <新目录>');
  localTarget(input);
  const browser = await launch();
  try {
    const { rows } = await checkFlow(browser, input, enter, back, out);
    console.table(rows.map(row => ({
      trial: row.key, step: row.step, focus: row.focusRestored, scroll: row.scrollDelta,
      overflow: Math.max(0, ...row.frames.map(f => f.overflow)), pageErrors: row.pageErrors,
      error: row.error ?? ''
    })));
    if (rows.some(r => r.error || r.pageErrors || r.frames.some(f => f.overflow))) process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(e => { console.error(e.message); process.exitCode = 1; });
}
