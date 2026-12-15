import { chromium } from 'playwright-core';
import fs from 'fs';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const url = process.argv[2] || 'http://127.0.0.1:8765/dev.html?low=1';
const outDir = process.argv[3] || 'work/qa_mobile';
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--autoplay-policy=no-user-gesture-required'] });
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await context.newPage();
const errors = [];
page.on('pageerror', e => errors.push(String(e).slice(0, 300)));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(1000);
await page.screenshot({ path: outDir + '/m_landing.jpg', type: 'jpeg', quality: 85 });
const overflow = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
for (let y = 0; y < await page.evaluate(() => document.documentElement.scrollHeight); y += 600) {
  await page.evaluate(v => window.scrollTo(0, v), y);
  await page.waitForTimeout(80);
}
for (const id of ['harbour', 'junk', 'reconstruction', 'stills']) {
  await page.locator('#' + id).scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${outDir}/m_${id}.jpg`, type: 'jpeg', quality: 82 });
}
await page.evaluate(() => window.scrollTo(0, 0));
await page.locator('.hero-actions [data-enter-tour]').click();
await page.waitForFunction(() => window.__ZAYTON__ && window.__ZAYTON__.state.inited && document.querySelector('#tourLoading').classList.contains('done'), null, { timeout: 60000 });
await page.waitForTimeout(1500);
await page.screenshot({ path: outDir + '/m_tour_hero.jpg', type: 'jpeg', quality: 85 });
const stops = page.locator('.stop-btn');
await stops.nth(1).click();
await page.waitForTimeout(3000);
await page.screenshot({ path: outDir + '/m_tour_shibosi.jpg', type: 'jpeg', quality: 85 });
const m = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, vh: window.innerHeight, state: window.__ZAYTON__.state.stopIndex }));
console.log(JSON.stringify({ overflow, m, errors: errors.slice(0, 8) }));
await browser.close();
