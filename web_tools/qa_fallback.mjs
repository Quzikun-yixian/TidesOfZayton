import { chromium } from 'playwright-core';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const url = process.argv[2] || 'http://127.0.0.1:8768/index.html';
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on('pageerror', e => errors.push(String(e).slice(0, 300)));
await page.route(/cdn\.jsdelivr\.net/, route => route.abort());
await page.route(/raw\.githubusercontent\.com/, route => route.abort());
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(500);
await page.locator('.hero-actions [data-enter-tour]').click();
await page.waitForTimeout(900);
const mid = await page.evaluate(() => ({
  note: document.querySelector('#loaderNote')?.textContent,
  pct: document.querySelector('#loaderPct')?.textContent,
  helpHidden: document.querySelector('#loaderHelp')?.hidden,
}));
await page.screenshot({ path: 'work/qa_fallback_loading.jpg', type: 'jpeg', quality: 82 });
await page.waitForFunction(() => window.__ZAYTON__?.state.inited && document.querySelector('#tourLoading').classList.contains('done'), null, { timeout: 60000 });
await page.waitForTimeout(600);
const done = await page.evaluate(() => ({
  timing: window.__ZAYTON_TIMING,
  note: document.querySelector('#loaderNote')?.textContent,
  errorsOnPage: document.querySelectorAll('.webgl-error').length,
}));
console.log(JSON.stringify({ mid, done, errors }));
await browser.close();
