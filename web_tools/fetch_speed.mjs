import { chromium } from 'playwright-core';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await chromium.launch({ executablePath: edge, headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.goto('https://quzikun-yixian.github.io/TidesOfZayton/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(500);
const urls = [
  ['pages', 'https://quzikun-yixian.github.io/TidesOfZayton/model/zayton_harbor.glb'],
  ['jsdelivr', 'https://cdn.jsdelivr.net/gh/Quzikun-yixian/TidesOfZayton@main/model/zayton_harbor.glb'],
  ['raw', 'https://raw.githubusercontent.com/Quzikun-yixian/TidesOfZayton/main/model/zayton_harbor.glb'],
];
for (const [name, url] of urls) {
  const res = await page.evaluate(async ([name, url]) => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 20000);
    const t0 = performance.now();
    let received = 0, total = 0, events = [];
    try {
      const r = await fetch(url, { signal: ctrl.signal });
      total = Number(r.headers.get('content-length')) || 0;
      if (!r.ok) return { name, error: 'HTTP ' + r.status, ms: performance.now() - t0 };
      const reader = r.body.getReader();
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        received += value.length;
        if (events.length < 8) events.push([Math.round(performance.now() - t0), received]);
      }
      return { name, ok: true, received, total, ms: Math.round(performance.now() - t0), events };
    } catch (e) {
      return { name, error: String(e), received, total, ms: Math.round(performance.now() - t0), events };
    } finally { clearTimeout(timer); }
  }, [name, url]);
  console.log(JSON.stringify(res));
}
await browser.close();
