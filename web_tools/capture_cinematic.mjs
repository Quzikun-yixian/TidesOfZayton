// Deterministic offline capture of the Three.js harbour for the 30 s scenic film.
// Usage:
//   node capture_cinematic.mjs test [url]          -> sample frames for each shot
//   node capture_cinematic.mjs capture [url]       -> 6 x 160 frames for the film
import { chromium } from 'playwright-core';
import fs from 'fs';
import path from 'path';

const mode = process.argv[2] || 'test';
const url = process.argv[3] || 'http://127.0.0.1:8767/index.html';
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = path.resolve('work/video_frames');
fs.mkdirSync(OUT, { recursive: true });
const W = parseInt(process.env.CAP_W || '1920', 10);
const H = parseInt(process.env.CAP_H || '1080', 10);

const browser = await chromium.launch({
  executablePath: edge, headless: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--autoplay-policy=no-user-gesture-required',
    '--hide-scrollbars', '--force-device-scale-factor=1'],
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const logs = [];
page.on('pageerror', e => logs.push('PAGEERROR ' + String(e).slice(0, 300)));
page.on('console', m => { if (m.type() === 'error') logs.push(m.text().slice(0, 200)); });
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForTimeout(600);
await page.evaluate(() => { window.__ZAYTON__.openTour(0); });
await page.waitForFunction(() => window.__ZAYTON__ && window.__ZAYTON__.state.inited &&
  document.querySelector('#tourLoading').classList.contains('done'), null, { timeout: 90000 });
await page.waitForTimeout(500);
await page.addStyleTag({ content: `
  #topnav, .tour-top, .tour-stops, .tour-bottom, .tour-hint, .markers, .tour-loading,
  .hotspot-card, .tour-vignette, .tour-grain, #lightbox, .topnav { display:none !important; }
  html, body { background:#000 !important; overflow:hidden !important; }
  .tour { background:#000 !important; opacity:1 !important; visibility:visible !important; pointer-events:none !important; }
  #canvasHost { position:fixed !important; inset:0 !important; width:${W}px !important; height:${H}px !important; }
  canvas { display:block !important; width:${W}px !important; height:${H}px !important; }
` });

const setup = await page.evaluate(([W, H]) => {
  const Z = window.__ZAYTON__;
  const S = Z.THREE_STATE;
  Z.state.tourOpen = false;             // pause the app's rAF renderer; we drive frames ourselves
  const V3 = S.camera.position.constructor;
  S.renderer.setPixelRatio(1);
  S.renderer.setSize(W, H, false);
  if (S.composer) { S.composer.setPixelRatio(1); S.composer.setSize(W, H); }
  if (S.fxaa) S.fxaa.material.uniforms['resolution'].value.set(1 / W, 1 / H);
  S.camera.aspect = W / H;
  S.camera.updateProjectionMatrix();

  const fovFor = (lens) => 2 * Math.atan((36 * 9 / 16) / 2 / lens) * 180 / Math.PI;
  // gentle dolly/orbit drift per the six hero compositions
  const CFG = [
    { push: 0.050, orbit: 0.9, rise: 0.5 },
    { push: 0.040, orbit: 0.7, rise: 0.25 },
    { push: 0.045, orbit: 0.8, rise: 0.35 },
    { push: 0.055, orbit: -0.7, rise: 0.4 },
    { push: 0.045, orbit: 0.8, rise: -1.2 },
    { push: 0.050, orbit: -0.8, rise: 0.4 },
  ];
  const birdsBase = (S.birds || []).map(b => ({
    mesh: b.mesh, cx: b.cx, cz: b.cz, cy: b.cy, r: b.r, speed: b.speed,
    phase0: b.phase, bob: b.bob,
  }));
  const smokeBase = (S.smoke || []).map(p => ({
    sprite: p.sprite, baseX: p.baseX, baseY: p.baseY, baseZ: p.baseZ,
    drift: p.drift, speed: p.speed, offset0: p.offset,
  }));

  function setCamera(i, u) {
    const s = Z.STOPS[i];
    const cfg = CFG[i];
    const cam0 = new V3().fromArray(s.cam);
    const tgt0 = new V3().fromArray(s.target);
    const dir = tgt0.clone().sub(cam0);
    const pos = cam0.clone().addScaledVector(dir, cfg.push * u);
    const off = pos.clone().sub(tgt0);
    const ang = cfg.orbit * u * Math.PI / 180;
    const c = Math.cos(ang), sn = Math.sin(ang);
    pos.x = tgt0.x + off.x * c - off.z * sn;
    pos.z = tgt0.z + off.x * sn + off.z * c;
    pos.y = tgt0.y + off.y + cfg.rise * u;
    S.camera.position.copy(pos);
    S.camera.fov = fovFor(s.lens);
    S.camera.lookAt(tgt0);
    S.camera.updateProjectionMatrix();
    S.controls.target.copy(tgt0);
  }
  function animate(T) {
    if (S.water) {
      const uni = S.water.material.uniforms['time'];
      if (uni) uni.value = T * 0.55;
    }
    for (const b of birdsBase) {
      const phase = b.phase0 + T * b.speed;
      b.mesh.position.set(
        b.cx + Math.cos(phase) * b.r,
        b.cy + Math.sin(T * 1.1 + b.bob) * 1.4,
        b.cz + Math.sin(phase) * b.r * 0.72
      );
      b.mesh.rotation.y = -phase + Math.PI / 2;
      b.mesh.rotation.z = Math.sin(T * 2.4 + b.bob) * 0.16;
    }
    for (const p of smokeBase) {
      const off = ((p.offset0 + T * p.speed) % 1 + 1) % 1;
      p.sprite.position.set(p.baseX + p.drift * off * 3.4, p.baseY + off * 5.4, p.baseZ);
      p.sprite.material.opacity = Math.sin(Math.PI * off) * 0.24;
    }
    if (S.sky) S.sky.position.copy(S.camera.position);
  }
  window.__CAP__ = {
    shots: CFG.length,
    setCamera, animate,
    render(i, u, T) {
      setCamera(i, u);
      animate(T);
      S.composer.render(1 / 30);
      return S.renderer.domElement.toDataURL('image/jpeg', 0.94);
    },
    info() {
      return { w: S.renderer.domElement.width, h: S.renderer.domElement.height,
        fov: S.camera.fov, dpr: S.renderer.getPixelRatio(),
        gl: (() => { const gl = S.renderer.getContext(); const d = gl.getExtension('WEBGL_debug_renderer_info'); return d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : '?'; })() };
    },
  };
  return window.__CAP__.info();
}, [W, H]);
console.log('setup', JSON.stringify(setup));

async function getFrame(i, u, T) {
  const data = await page.evaluate(([i, u, T]) => window.__CAP__.render(i, u, T), [i, u, T]);
  return Buffer.from(data.split(',')[1], 'base64');
}

if (mode === 'test') {
  for (let i = 0; i < 6; i++) {
    const t0 = Date.now();
    const buf = await getFrame(i, 0.55, i * 5.333 + 2.9);
    fs.writeFileSync(path.join(OUT, `test_shot${i}.jpg`), buf);
    console.log('shot', i, 'bytes', buf.length, 'ms', Date.now() - t0);
  }
} else {
  const SHOT_FRAMES = 160;
  const START_STEP = 148; // 12-frame crossfade
  const t0 = Date.now();
  for (let i = 0; i < 6; i++) {
    const dir = path.join(OUT, `shot${i}`);
    fs.mkdirSync(dir, { recursive: true });
    for (let f = 0; f < SHOT_FRAMES; f++) {
      const T = (START_STEP * i + f) / 30;
      const buf = await getFrame(i, f / (SHOT_FRAMES - 1), T);
      fs.writeFileSync(path.join(dir, `f${String(f).padStart(4, '0')}.jpg`), buf);
      if (f % 20 === 0) console.log(`shot${i} frame${f} elapsed ${((Date.now() - t0) / 1000).toFixed(1)}s`);
    }
  }
  console.log('capture done in', ((Date.now() - t0) / 1000).toFixed(1), 's');
}
console.log('console errors:', JSON.stringify(logs.slice(0, 10)));
await browser.close();
