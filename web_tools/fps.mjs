import { chromium } from 'playwright-core';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const url = process.argv[2] || 'http://127.0.0.1:8765/dev.html';
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const logs = [];
page.on('pageerror', e => logs.push(String(e).slice(0, 300)));
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(500);
await page.locator('.hero-actions [data-enter-tour]').click();
await page.waitForFunction(() => window.__ZAYTON__ && window.__ZAYTON__.state.inited && document.querySelector('#tourLoading').classList.contains('done'), null, { timeout: 60000 });
await page.waitForTimeout(1500);
const fr = await page.evaluate(() => new Promise(res => {
  let n = 0; const t0 = performance.now();
  function tick() { n++; if (performance.now() - t0 < 3000) requestAnimationFrame(tick); else res({ frames: n, ms: performance.now() - t0 }); }
  requestAnimationFrame(tick);
}));
console.log('fps', (fr.frames / (fr.ms / 1000)).toFixed(1), JSON.stringify(fr));
const gl = await page.evaluate(() => {
  const r = window.__ZAYTON__.THREE_STATE.renderer, gl = r.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  return { renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'n/a', pr: r.getPixelRatio(), size: [r.domElement.width, r.domElement.height] };
});
console.log(JSON.stringify(gl), 'errors', JSON.stringify(logs));
await browser.close();
