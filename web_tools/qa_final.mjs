import { chromium } from 'playwright-core';
import fs from 'fs';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const url = process.argv[2];
const outDir = process.argv[3] || 'work/final_qa';
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [], external = [];
page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 400)));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
page.on('request', r => { const u = r.url(); if (!u.startsWith('file:') && !u.startsWith('data:') && !u.startsWith('blob:')) external.push(u); });
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 180000 });
await page.waitForTimeout(1000);
const landing = await page.evaluate(() => {
  const imgs = [...document.querySelectorAll('#landing img, main img')];
  return { images: imgs.length, broken: imgs.filter(i => !i.complete || i.naturalWidth === 0).length, title: document.title };
});
// lightbox
await page.locator('.still[data-lightbox="hero"]').click();
await page.waitForTimeout(300);
const lbOpen = await page.evaluate(() => !document.querySelector('#lightbox').hidden && document.querySelector('#lbImg').naturalWidth > 0);
await page.locator('#lbClose').click();
await page.waitForTimeout(200);
// enter tour from the bottom CTA
await page.locator('.stills-cta [data-enter-tour]').click();
await page.waitForFunction(() => window.__ZAYTON__ && window.__ZAYTON__.state.inited && document.querySelector('#tourLoading').classList.contains('done'), null, { timeout: 90000 });
await page.waitForTimeout(1500);
await page.screenshot({ path: outDir + '/file_hero.jpg', type: 'jpeg', quality: 84 });
const tour = await page.evaluate(() => ({
  stops: document.querySelectorAll('.stop-btn').length,
  markers: document.querySelectorAll('.marker').length,
  glbEmbedded: !!window.__ZAYTON_GLB_B64__,
  timings: window.__ZAYTON_TIMING,
  sound: document.querySelector('#btnSound').textContent,
}));
// marker + card
const marker = page.locator('.marker:not(.offscreen)').first();
await marker.click();
await page.waitForTimeout(350);
const hotspot = await page.evaluate(() => !document.querySelector('#hotspotCard').hidden);
await page.locator('#hotspotClose').click();
// keyboard navigation
await page.keyboard.press('ArrowRight');
await page.waitForTimeout(3200);
const afterArrow = await page.evaluate(() => window.__ZAYTON__.state.stopIndex);
// auto tour toggle
await page.locator('#btnAuto').click();
const autoOn = await page.evaluate(() => window.__ZAYTON__.state.auto);
await page.locator('#btnAuto').click();
// markers toggle
await page.locator('#btnMarkers').click();
const markersHidden = await page.evaluate(() => document.querySelector('#markers').classList.contains('hidden'));
await page.locator('#btnMarkers').click();
// leave tour
await page.locator('#btnLeave').click();
await page.waitForTimeout(400);
const left = await page.evaluate(() => !document.querySelector('#tour').classList.contains('active') && !document.body.classList.contains('tour-open'));
// fps after reentering
await page.locator('.nav-enter').click();
await page.waitForTimeout(1200);
const fps = await page.evaluate(() => new Promise(res => {
  let n = 0; const t0 = performance.now();
  function tick() { n++; if (performance.now() - t0 < 2500) requestAnimationFrame(tick); else res(+(n / ((performance.now() - t0) / 1000)).toFixed(1)); }
  requestAnimationFrame(tick);
}));
console.log(JSON.stringify({ landing, lbOpen, tour, hotspot, afterArrow, autoOn, markersHidden, left, fps, errors: errors.slice(0, 8), external }, null, 1));
await browser.close();
