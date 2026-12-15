import { chromium } from 'playwright-core';
import fs from 'fs';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const url = process.argv[2] || 'http://127.0.0.1:8765/dev.html';
const outDir = process.argv[3] || 'work/qa_sections';
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', e => errors.push(String(e).slice(0, 400)));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(900);
// scroll through the page in steps to trigger all reveal observers
const total = await page.evaluate(() => document.documentElement.scrollHeight);
for (let y = 0; y < total; y += 700) {
  await page.evaluate(v => window.scrollTo(0, v), y);
  await page.waitForTimeout(110);
}
await page.waitForTimeout(500);
const ids = ['harbour', 'junk', 'city', 'reconstruction', 'stills'];
for (const id of ids) {
  await page.locator('#' + id).scrollIntoViewIfNeeded();
  await page.waitForTimeout(650);
  await page.screenshot({ path: `${outDir}/${id}.jpg`, type: 'jpeg', quality: 82 });
}
await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
await page.waitForTimeout(700);
await page.screenshot({ path: `${outDir}/footer.jpg`, type: 'jpeg', quality: 82 });
const info = await page.evaluate(() => {
  const els = [...document.querySelectorAll('.reveal')];
  return {
    total: els.length,
    revealed: els.filter(e => e.classList.contains('in')).length,
    width: document.documentElement.scrollWidth,
    viewport: window.innerWidth,
    height: document.documentElement.scrollHeight,
  };
});
console.log(JSON.stringify(info));
console.log('errors:', JSON.stringify(errors.slice(0, 10)));
await browser.close();
