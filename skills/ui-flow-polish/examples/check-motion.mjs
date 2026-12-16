#!/usr/bin/env node
// Inspect the shipped C example at fixed local animation times, plus the three switches.
import assert from 'node:assert/strict';
import { launch } from '../scripts/check-flow.mjs';

const browser = await launch();
const here = name => new URL(name, import.meta.url).href;
try {
  let measurements = 0;
  for (const [width,height] of [[320,740],[390,844],[1280,900]]) {
    const page = await browser.newPage({ viewport:{width,height} });
    for (const id of ['08','10','12']) {
      await page.goto(here('C.html'));
      await page.locator('[data-run="'+id+'"]').scrollIntoViewIfNeeded();
      const gaps = await page.evaluate(async key => {
        await document.fonts.ready;
        document.querySelector('[data-run="'+key+'"]').click();
        const effects = document.getAnimations();
        for (const effect of effects) effect.pause();
        return [210,220,240,260,290,320].map(t => {
          for (const effect of effects) effect.currentTime = t;
          const art = document.querySelector('.flight').getBoundingClientRect();
          const date = document.querySelector('#activityTime').getBoundingClientRect();
          return Math.max(date.top-art.bottom, date.left-art.right, art.left-date.right, art.top-date.bottom);
        });
      }, id);
      assert.ok(gaps.every(gap => gap >= 0), width+'px / '+id+' 日期与插图重叠');
      measurements += gaps.length;
    }
    await page.close();
  }
  console.log('插图与日期边界分离', measurements);
  for (const state of ['normal','reduced','shared-off','stagger-off','rolling-off','no-api']) {
    const page = await browser.newPage({ viewport:{width:1120,height:730},
      reducedMotion:state === 'reduced' ? 'reduce' : 'no-preference' });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.addInitScript(mode => {
      if (mode === 'no-api') delete Document.prototype.startViewTransition;
      window.observed = { starts:[], groups:[], numbers:[] };
      document.addEventListener('animationstart', e => window.observed.starts.push(e.pseudoElement), true);
      const animate = Element.prototype.animate;
      Element.prototype.animate = function(...args) {
        window.observed.groups.push(this.id);
        return animate.apply(this, args);
      };
    },state);
    await page.goto(here('motion.html'));
    if (state.endsWith('-off')) await page.locator('#'+state.split('-')[0]).uncheck();
    await page.click('#open');
    await page.waitForTimeout(750);
    const seen = await page.evaluate(() => window.observed);
    assert.equal(seen.starts.includes('::view-transition-group(cover)'), !['shared-off','reduced','no-api'].includes(state));
    assert.equal(seen.groups.includes('chart') && seen.groups.includes('finding'), !['stagger-off','reduced'].includes(state));
    await page.evaluate(() => {
      const minutes = document.getElementById('minutes');
      new MutationObserver(() => window.observed.numbers.push(+minutes.textContent))
        .observe(minutes,{childList:true});
    });
    await page.click('[data-week="0"]');
    await page.waitForTimeout(550);
    assert.equal(await page.textContent('#minutes'), '238');
    assert.equal(await page.evaluate(() => window.observed.numbers.some(v => v>238 && v<286)),
      !['rolling-off','reduced'].includes(state));
    await page.click('[data-week="1"]');
    await page.waitForTimeout(45);
    await page.click('#back');
    await page.waitForTimeout(650);
    assert.equal(await page.textContent('#minutes'), '286');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'open');
    await page.click('#open');
    await page.keyboard.press('Escape');
    await page.waitForTimeout(730);
    assert.ok(await page.isVisible('#open'));
    assert.deepEqual(errors, []);
    await page.close();
    console.log(state, '通过');
  }
} finally {
  await browser.close();
}
