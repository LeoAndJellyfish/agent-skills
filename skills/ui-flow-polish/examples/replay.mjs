#!/usr/bin/env node
// Runs only the offline examples distributed here.
import { mkdir, writeFile, readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { launch, checkFlow } from '../scripts/check-flow.mjs';

const out = process.argv[2];
if (!out) throw new Error('用法 node replay.mjs <新输出目录>');
const directory = resolve(out);
const here = fileURLToPath(new URL('.', import.meta.url));
const browser = await launch();
const results = { chromium: browser.version(), trials: {} };
const count = (rows, predicate) => rows.filter(predicate).length;
const records = [
  ['08','滨河晨跑','5:48 5:39 5:40 5:32 5:31'],
  ['10','灯塔折返','5:10 4:56 5:03'],
  ['12','老港至海边植物园长距离训练','6:15 6:09 6:11 6:05 6:04 6:00 5:56 5:52']
];
async function checkRecords(file) {
  const page = await browser.newPage({ viewport: { width:390, height:844 }, locale:'zh-CN' });
  page.setDefaultTimeout(4000);
  const checks = { pageErrors:0, externalRequests:0, splitMatches:0, tabOrder:[] };
  page.on('pageerror', () => checks.pageErrors++);
  await page.route(/^https?:/, route => { checks.externalRequests++; return route.abort(); });
  const text = async () => (await page.locator('body').innerText()).replace(/\s/g,'');
  const clock = n => Math.floor(n/60)+':'+String(n%60).padStart(2,'0');
  try {
    await page.goto(pathToFileURL(file).href);
    const initial = await text();
    checks.weekly = ['16.0公里','上周12.0公里','4.0公里'].every(x => initial.includes(x));
    for (let i = 0; i < 12 && checks.tabOrder.length < 3; i++) {
      await page.keyboard.press('Tab');
      const key = await page.evaluate(() => document.activeElement.dataset.run);
      if (key) checks.tabOrder.push(key);
    }
    const back = page.locator('[data-back]');
    for (const [id,name,series] of records) {
      const expected = series.split(' ');
      const sum = expected.reduce((total, value) => {
        const [m,s] = value.split(':').map(Number);
        return total + m*60+s;
      },0);
      await page.locator('[data-run="'+id+'"]').click();
      await back.waitFor({ state:'visible' });
      await page.waitForTimeout(650);
      const splits = await page.locator('tbody:visible tr').evaluateAll(rows =>
        rows.map(row => row.cells[1].textContent.trim()));
      const content = await text();
      checks[id] = splits.join(' ') === series && [name,clock(sum),clock(Math.round(sum/expected.length))]
        .every(v => content.includes(v));
      checks.splitMatches += count(expected, (v,i) => splits[i] === v);
      await back.click();
      await back.waitFor({ state:'hidden' });
      await page.waitForTimeout(600);
    }
    // Interrupt before the expected end, then open a different record.
    await page.locator('[data-run="12"]').click();
    await back.waitFor({ state:'visible' });
    await page.waitForTimeout(70);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(750);
    const returned = !await back.isVisible();
    if (returned) {
      await page.locator('[data-run="10"]').click();
      await page.waitForTimeout(650);
    }
    checks.interrupt = returned && await back.isVisible() && (await text()).includes('灯塔折返')
      && await page.locator('tbody:visible tr').count() === 3;
    return checks;
  } finally { await page.close(); }
}
try {
  await mkdir(directory);
  for (const arm of ['A', 'B', 'C']) {
    const file = join(here, arm + '.html');
    const sha256 = createHash('sha256').update(await readFile(file)).digest('hex');
    const rows = [];
    for (const id of ['08', '10', '12']) {
      console.log(arm, id);
      const result = await checkFlow(browser, file, '[data-run="' + id + '"]', '[data-back]', join(directory, arm + id));
      rows.push(...result.rows.map(row => ({ ...row, run: id })));
    }
    const complete = r => r.step === 'complete' && r.pageErrors === 0;
    const keys = rows.filter(r => r.key.endsWith('-keyboard'));
    const reduce = rows.filter(r => r.key.startsWith('reduce-'));
    const fallback = rows.filter(r => r.key.startsWith('fallback-'));
    const summary = {
      attempted: rows.length, completed: count(rows, complete),
      noPageOverflow: count(rows, r => complete(r) && r.frames.every(f => f.overflow === 0)),
      keyFocusRestored: count(keys, r => complete(r) && r.focusRestored),
      keyTried: keys.length,
      reducedCompleted: count(reduce, complete), reducedTried: reduce.length,
      fallbackCompleted: count(fallback, r => complete(r) && !r.viewTransitions), fallbackTried: fallback.length,
      withScroll: count(rows, r => r.frames[0]?.scrollY > 0),
      scrollRestored: count(rows, r => complete(r) && r.frames[0]?.scrollY > 0 && Math.abs(r.scrollDelta) <= 1)
    };
    const checks = await checkRecords(file);
    results.trials[arm] = { sha256, summary, checks };
    if (!checks.weekly || !checks.interrupt || checks.pageErrors || checks.externalRequests ||
        records.some(([id]) => !checks[id])) process.exitCode = 1;
    console.table([summary]);
    if (rows.some(r => !complete(r) || r.frames.some(f => f.overflow))) process.exitCode = 1;
  }
  await writeFile(join(directory, 'summary.json'), JSON.stringify(results, null, 2) + '\n');
} finally {
  await browser.close();
}
