/* ==========================================================================
   刺桐潮生 · TIDES OF ZAYTON
   Editorial interactions + immersive WebGL tour
   ========================================================================== */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';
import { Water } from 'three/addons/objects/Water.js';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeInOutCubic = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const ASSETS = window.__ZAYTON_ASSETS__ || {};
const URLPARAMS = new URLSearchParams(location.search);

/* --------------------------------------------------------------------------
   Tour data
   -------------------------------------------------------------------------- */
const STOPS = [
  {
    id: 'harbour', title: '潮起刺桐', en: 'HARBOUR AT DUSK', lens: 31,
    cam: [50, 17, 88], target: [0, 14, 8],
    text: '暮色自西岸漫来，晋江入海口的潮水把最后一缕金光推向后渚码头。三桅泉舶的帆影、桅灯与刺桐城的天际线，在同一片海雾里重叠。',
  },
  {
    id: 'shibosi', title: '市舶司前', en: 'THE MARITIME TRADE OFFICE', lens: 36,
    cam: [-52, 5.0, 1], target: [-25, 8.2, -18],
    text: '北宋元祐二年（1087），宋廷在泉州设福建市舶司；1277 年元朝又首先于此设司。发公凭、查验、抽解、博买——一纸公凭，关系着一船番货能否入港交易。',
  },
  {
    id: 'market', title: '后渚市集', en: 'MARKET ON THE QUAY', lens: 34,
    cam: [38, 4.9, 7], target: [-16, 6.6, 2],
    text: '石板路从码头一直铺到市舶司门前。刺桐绸、德化青白瓷、安溪茶与南洋香料在摊棚下易手，挑夫、蕃商、船工与官差擦肩而过。',
  },
  {
    id: 'junk', title: '海舟桅樯', en: 'UNDER THE JUNK’S MASTS', lens: 26,
    cam: [37, 5.2, 66], target: [-2, 15.5, 38],
    text: '44 米长的“顺风”号降下艉帆、升起主帆，船眼注视着航道。真实的后渚宋船并未留下帆、桅、舵，眼前的硬帆、高艉与平衡舵，是对宋元海舟的一次艺术推演。',
  },
  {
    id: 'aerial', title: '刺桐远眺', en: 'ZAYTON FROM ABOVE', lens: 35,
    cam: [78, 42, 118], target: [-2, 13, -8],
    text: '双塔立于城西，德济门与城垣环抱街市，东西两座航标石塔扼守海湾。现实中的泉州港比这里辽阔得多——为了在同一个镜头里看见港、城与山，场景压缩了部分地标的距离。',
  },
  {
    id: 'sunset', title: '双舟暮色', en: 'TWO JUNKS AT DUSK', lens: 40,
    cam: [98, 8, 57], target: [-5, 9.5, 18],
    text: '落日沉向湾口，东栈桥旁的货舶与主港的大船在水面上交换灯影。潮水涨起，刺桐港的一天在橹声与潮声里慢慢合上。',
  },
];

const HOTSPOTS = [
  {
    id: 'shibosi', x: -38.2, y: 12.5, z: -12.5, num: '市', label: '市舶司',
    tag: '史实 · 1087 / 1277', title: '泉州市舶司',
    text: '北宋元祐二年（1087），宋廷应陈偁之请，在泉州设置福建市舶司；元朝于 1277 年首先在泉州设司。市舶司掌管蕃货、海舶、征榷与贸易：发放公凭、查验货物、抽解征税、博买舶货，并接待海外使节。',
    note: '场景中“泉州市舶司”的匾额、门制与陈设均为艺术复原，用于表现其作为港口管理核心的功能。',
  },
  {
    id: 'junk', x: 1.0, y: 23.2, z: 38.0, num: '舶', label: '三桅泉舶',
    tag: '艺术复原 · 宋元海舟', title: '“顺风”号三桅泉舶',
    text: '场景主船以宋元海舟为原型：水密隔舱、多重船板、高艉楼、船眼与三桅硬帆。后渚宋船残长 24.2 米、宽 9.15 米，12 道隔舱板分出 13 舱，是研究宋元造船的珍贵实物。',
    note: '“福船”之名始见于明嘉靖；后渚宋船的帆、桅、舵未存。本船尺寸、帆装与装饰属于艺术想象，不是考古复原图。',
  },
  {
    id: 'pagodas', x: -45, y: 40, z: -132, num: '塔', label: '开元寺双塔',
    tag: '史实 · 南宋石塔', title: '开元寺东西塔',
    text: '东塔镇国塔、西塔仁寿塔立于城西开元寺两侧，均为南宋所建的石塔，是泉州古城最醒目的地标。它们既是宗教建筑，也是商船归航时最先望见的城市坐标。',
    note: '场景以石塔轮廓与层檐概括其形制，细部雕刻并未逐件复刻。',
  },
  {
    id: 'gate', x: 12, y: 21, z: -91, num: '门', label: '刺桐城门',
    tag: '史实 · 1230', title: '德济门与刺桐城垣',
    text: '1230 年建的德济门是泉州城南门，港区货物与人员经此进入城区。城门、城垣、街市与市舶司共同构成港口城市的空间秩序。',
    note: '城门楼采用闽南重檐与燕尾脊意象作艺术再现，具体形制、尺度未有逐项考据。',
  },
  {
    id: 'crane', x: -11.6, y: 8.2, z: 20.0, num: '埠', label: '后渚码头',
    tag: '艺术复原 · 港口作业', title: '栈桥、绞车与挑夫',
    text: '栈桥边的木制踏轮绞车、吊篮与跳板，再现了码头装卸的日常：货物从船舱吊上岸，再由挑夫经跳板运往货栈与市集。',
    note: '绞车形制参考了传统踏轮起重装置，但具体出现在宋元泉州码头的证据有限，属于合理想象。',
  },
  {
    id: 'market', x: 17.8, y: 4.6, z: -5.3, num: '市', label: '蕃货市集',
    tag: '史实背景 · 艺术场景', title: '香料、瓷器与蕃商',
    text: '香料药物是泉州进口大宗，乳香、沉香、胡椒等经海路输入；丝绸、瓷器、漆器、铜铁器与茶叶则从泉州销往海外。城南蕃坊聚居着阿拉伯、波斯、印度等地的商人，清净寺与伊斯兰教石刻留存至今。',
    note: '摊位上的货物组合、包装与人物服饰为艺术创作；宋元泉州外销茶以史料记载为据，画面中的“安溪茶”并非清代才出现的铁观音。',
  },
  {
    id: 'beacon', x: -166, y: 44, z: -4, num: '标', label: '万寿塔',
    tag: '史实 · 航标石塔', title: '万寿塔（姑嫂塔）',
    text: '万寿塔位于石狮宝盖山，南宋绍兴年间（1131—1162）建成，与六胜塔同为泉州湾重要航标。商船自外海驶入，望见石塔便知港湾在望。',
    note: '真实位置距后渚港较远；为了在同一画面中呈现“塔—港—城”的关系，本场景将其压缩至港湾西岬。',
  },
];

const LOADER_TIPS = [
  '后渚宋船残长 24.2 米，12 道隔舱板分出 13 个水密隔舱。',
  '北宋元祐二年（1087），泉州设福建市舶司。',
  '《马可·波罗行纪》与伊本·白图泰《游记》都记下了“刺桐”的繁盛。',
  '开元寺东西塔是南宋留下的石塔，也是古城最醒目的天际线。',
  '2021 年，“泉州：宋元中国的世界海洋商贸中心”列入《世界遗产名录》。',
  '本场景的所有模型、贴图与影像，都由程序在本机生成。',
];

/* --------------------------------------------------------------------------
   Small state
   -------------------------------------------------------------------------- */
const state = {
  tourOpen: false,
  inited: false,
  stopIndex: 0,
  tweening: false,
  tween: null,
  auto: false,
  autoDelay: 15000,
  lastStopAt: 0,
  markersOn: true,
  soundOn: false,
  hotspotOpen: null,
  scrolled: false,
  reducedMotion: window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  lowPower: URLPARAMS.get('low') === '1' || URLPARAMS.get('quality') === 'low' ||
    /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) ||
    (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4),
};

/* --------------------------------------------------------------------------
   Editorial page interactions
   -------------------------------------------------------------------------- */
function updateScrolled() {
  document.body.classList.toggle('scrolled', window.scrollY > 36 && !state.tourOpen);
}
window.addEventListener('scroll', updateScrolled, { passive: true });
updateScrolled();

const revealEls = $$('.reveal');
if ('IntersectionObserver' in window && !state.reducedMotion) {
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting) {
        e.target.classList.add('in');
        io.unobserve(e.target);
      }
    }
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  revealEls.forEach(el => io.observe(el));
} else {
  revealEls.forEach(el => el.classList.add('in'));
}

const lightbox = $('#lightbox');
const lbImg = $('#lbImg');
const lbCap = $('#lbCap');
function openLightbox(key, caption) {
  const still = document.querySelector(`.still[data-lightbox="${key}"] img`);
  if (!still) return;
  lbImg.src = still.currentSrc || still.src;
  lbImg.alt = still.alt || '';
  lbCap.textContent = caption || '';
  lightbox.hidden = false;
  document.body.classList.add('tour-open');
}
function closeLightbox() {
  lightbox.hidden = true;
  if (!state.tourOpen) document.body.classList.remove('tour-open');
  lbImg.removeAttribute('src');
}
$$('.still').forEach(btn => {
  btn.addEventListener('click', () => openLightbox(btn.dataset.lightbox, btn.dataset.caption));
});
$('#lbClose').addEventListener('click', closeLightbox);
lightbox.addEventListener('click', (e) => { if (e.target === lightbox) closeLightbox(); });

$$('[data-enter-tour]').forEach(btn => {
  btn.addEventListener('click', () => {
    const idx = parseInt(btn.dataset.enterTour || '0', 10) || 0;
    openTour(idx);
  });
});

/* --------------------------------------------------------------------------
   Soundscape — an entirely synthesized harbour ambience
   -------------------------------------------------------------------------- */
class Soundscape {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.on = false;
    this.nodes = [];
    this.timers = [];
    this.noiseBuffer = null;
  }
  _makeNoise(seconds, tint = 0.0) {
    const ctx = this.ctx;
    const len = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      let b0 = 0, b1 = 0;
      for (let i = 0; i < len; i++) {
        const white = Math.random() * 2 - 1;
        b0 = white * 0.32 + b0 * 0.68;
        b1 = b0 * 0.55 + b1 * 0.45;
        d[i] = b1 * (1 - tint) + white * 0.10;
      }
    }
    return buf;
  }
  _build() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    try {
      this.ctx = new AC();
    } catch (e) {
      return false;
    }
    const ctx = this.ctx;
    this.master = ctx.createGain();
    this.master.gain.value = 0.0001;
    this.master.connect(ctx.destination);
    this.noiseBuffer = this._makeNoise(4.2, 0.15);
    const makeLayer = (type, freq, q, gain, pan = 0) => {
      const src = ctx.createBufferSource();
      src.buffer = this.noiseBuffer;
      src.loop = true;
      const filt = ctx.createBiquadFilter();
      filt.type = type; filt.frequency.value = freq; filt.Q.value = q;
      const g = ctx.createGain();
      g.gain.value = 0.0001;
      let node = g;
      if (ctx.createStereoPanner) {
        const p = ctx.createStereoPanner();
        p.pan.value = pan;
        src.connect(filt); filt.connect(g); g.connect(p); node = p;
      } else {
        src.connect(filt); filt.connect(g);
      }
      node.connect(this.master);
      src.start(0);
      this.nodes.push(src, filt, g);
      return { src, filt, gain: g };
    };
    // deep rolling surf — two low-passed noise beds with slow swells
    this.oceanA = makeLayer('lowpass', 330, 0.2, 0.46, 0.0);
    this.oceanB = makeLayer('lowpass', 680, 0.5, 0.22, -0.25);
    this.wind = makeLayer('bandpass', 270, 0.9, 0.13, 0.3);
    this.wash = makeLayer('bandpass', 1250, 0.7, 0.055, 0.15);
    const lfo = (freq, amount, target, offset = 0.0001, phase = 0) => {
      const osc = ctx.createOscillator();
      osc.frequency.value = freq;
      osc.type = 'sine';
      const g = ctx.createGain();
      g.gain.value = amount;
      osc.connect(g); g.connect(target);
      osc.start(ctx.currentTime + phase);
      this.nodes.push(osc, g);
      return osc;
    };
    lfo(0.075, 0.21, this.oceanA.gain);
    lfo(0.061, 0.11, this.oceanB.gain, 0.0001, 1.3);
    lfo(0.047, 0.045, this.wind.gain, 0.0001, 0.7);
    lfo(0.11, 0.028, this.wash.gain, 0.0001, 2.1);
    lfo(0.19, 0.24, this.oceanA.gain, 0.0001, 0.4);
    return true;
  }
  _fade(target, seconds = 2.2) {
    if (!this.master) return;
    const now = this.ctx.currentTime;
    try {
      this.master.gain.cancelScheduledValues(now);
      this.master.gain.setValueAtTime(Math.max(0.0001, this.master.gain.value), now);
      this.master.gain.exponentialRampToValueAtTime(target, now + seconds);
    } catch (e) {
      this.master.gain.value = target;
    }
  }
  _schedule() {
    this._clearTimers();
    const gullLoop = () => {
      if (!this.on) return;
      this._gull();
      this.timers.push(setTimeout(gullLoop, 8000 + Math.random() * 11000));
    };
    const bellLoop = () => {
      if (!this.on) return;
      this._bell();
      this.timers.push(setTimeout(bellLoop, 22000 + Math.random() * 18000));
    };
    const creakLoop = () => {
      if (!this.on) return;
      this._creak();
      this.timers.push(setTimeout(creakLoop, 7000 + Math.random() * 9000));
    };
    this.timers.push(setTimeout(gullLoop, 3600));
    this.timers.push(setTimeout(bellLoop, 9000));
    this.timers.push(setTimeout(creakLoop, 5200));
  }
  _clearTimers() {
    this.timers.forEach(t => clearTimeout(t));
    this.timers = [];
  }
  _gull() {
    const ctx = this.ctx;
    const base = 1080 + Math.random() * 480;
    const calls = 2 + Math.floor(Math.random() * 3);
    const pan = (Math.random() * 2 - 1) * 0.7;
    for (let i = 0; i < calls; i++) {
      const t0 = ctx.currentTime + i * (0.16 + Math.random() * 0.17);
      const osc = ctx.createOscillator();
      osc.type = 'sawtooth';
      const f1 = base * (1.25 + Math.random() * 0.25);
      osc.frequency.setValueAtTime(f1, t0);
      osc.frequency.exponentialRampToValueAtTime(f1 * 0.58, t0 + 0.24);
      const f = ctx.createBiquadFilter();
      f.type = 'bandpass'; f.frequency.value = 1500; f.Q.value = 2.6;
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(0.032, t0 + 0.025);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.32);
      let out = g;
      if (ctx.createStereoPanner) {
        const p = ctx.createStereoPanner(); p.pan.value = pan; g.connect(p); out = p;
      }
      osc.connect(f); f.connect(g); out.connect(this.master);
      osc.start(t0); osc.stop(t0 + 0.4);
    }
  }
  _bell() {
    const ctx = this.ctx;
    const t0 = ctx.currentTime;
    const f0 = 174 + Math.random() * 26;
    const partials = [[1, 0.05], [2.01, 0.026], [2.98, 0.015], [4.22, 0.009], [5.4, 0.004]];
    const pan = (Math.random() * 2 - 1) * 0.45;
    partials.forEach(([mul, amp], k) => {
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = f0 * mul;
      const g = ctx.createGain();
      const dur = 2.8 + k * 0.35;
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(amp, t0 + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      let out = g;
      if (ctx.createStereoPanner) {
        const p = ctx.createStereoPanner(); p.pan.value = pan; g.connect(p); out = p;
      }
      osc.connect(g); out.connect(this.master);
      osc.start(t0); osc.stop(t0 + dur + 0.1);
    });
  }
  _creak() {
    const ctx = this.ctx;
    const t0 = ctx.currentTime;
    const src = ctx.createBufferSource();
    src.buffer = this.noiseBuffer;
    const f = ctx.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.setValueAtTime(190 + Math.random() * 90, t0);
    f.frequency.linearRampToValueAtTime(420 + Math.random() * 120, t0 + 0.55);
    f.Q.value = 9;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(0.035, t0 + 0.12);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.8);
    src.connect(f); f.connect(g); g.connect(this.master);
    src.start(t0, Math.random() * 2, 0.95);
  }
  async enable() {
    if (!this.ctx && !this._build()) return false;
    try { if (this.ctx.state === 'suspended') await this.ctx.resume(); } catch (e) {}
    if (this.on) return true;
    this.on = true;
    this._fade(0.26, 2.4);
    this._schedule();
    return true;
  }
  disable(fade = true) {
    this.on = false;
    this._clearTimers();
    if (fade) {
      this._fade(0.0001, 0.8);
      setTimeout(() => {
        if (!this.on && this.ctx && this.ctx.state === 'running') this.ctx.suspend().catch(() => {});
      }, 900);
    } else if (this.ctx) {
      this.ctx.suspend().catch(() => {});
    }
  }
  async toggle() {
    if (this.on) { this.disable(); return false; }
    return await this.enable();
  }
}
const sound = new Soundscape();

/* --------------------------------------------------------------------------
   Three.js tour
   -------------------------------------------------------------------------- */
const THREE_STATE = {
  renderer: null, scene: null, camera: null, controls: null, composer: null, bloom: null,
  water: null, sky: null, skyUniforms: null, clock: null, delta: 0, lastFrame: 0,
  markers: [], smoke: [], raf: null, sunDir: new THREE.Vector3(-0.877, 0.113, -0.466).normalize(),
  initialized: false, resizeObserver: null, enterAt: 0, frameHandle: null,
};

function lensToFov(lens, aspect) {
  // 36 mm full-frame sensor; match the 16:9 vertical field of a Blender still,
  // and open up moderately on narrower screens without drowning the scene in sky.
  const v16x9 = 2 * Math.atan((36 * 9 / 16) / 2 / lens);
  if (aspect >= 1.55) return THREE.MathUtils.radToDeg(v16x9);
  if (aspect < 1.0) return THREE.MathUtils.radToDeg(v16x9) * 1.32;
  return THREE.MathUtils.radToDeg(v16x9) * 1.2;
}

function loadTexture(url) {
  return new Promise((resolve, reject) => {
    new THREE.TextureLoader().load(url, resolve, undefined, () => reject(new Error('texture load failed')));
  });
}

function mb(bytes) {
  return (bytes / 1048576).toFixed(1);
}

function reportLoaderDownload(states) {
  if (!loaderNote) return;
  const estimate = 19.5 * 1024 * 1024;
  let leader = null;
  for (const st of states) {
    if (!st.started || st.failed) continue;
    const total = st.total || estimate;
    const ratio = Math.min(1, st.received / total);
    if (!leader || ratio > leader.ratio) leader = { st, total, ratio };
  }
  if (!leader) return;
  loaderNote.hidden = false;
  const pct = Math.min(100, Math.floor(leader.ratio * 100));
  loaderNote.textContent = leader.st.total
    ? `模型加载 ${pct}% · ${mb(leader.st.received)} / ${mb(leader.total)} MB · ${leader.st.label}`
    : `模型加载 · 已接收 ${mb(leader.st.received)} MB · ${leader.st.label}`;
  setLoaderProgress(Math.max(loaderProgress, 12 + leader.ratio * 72));
}

async function fetchGlbSourceStream(source, signal, onProgress) {
  const res = await fetch(source.url, { signal });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const headerTotal = Number(res.headers.get('content-length')) || 0;
  const total = Number(source.size) || headerTotal;
  if (!res.body || typeof res.body.getReader !== 'function') {
    const buf = await res.arrayBuffer();
    onProgress(buf.byteLength, total || buf.byteLength);
    return buf;
  }
  const reader = res.body.getReader();
  const chunks = [];
  let received = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    received += value.length;
    onProgress(received, total);
  }
  const out = new Uint8Array(received);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.length;
  }
  return out.buffer;
}

function loadGlbRace(sources) {
  return new Promise((resolve, reject) => {
    const states = sources.map((source, index) => ({
      index, source, label: source.label || `线路 ${index + 1}`,
      started: false, failed: false, received: 0,
      total: Number(source.size) || 0, controller: null, stallTimer: null,
    }));
    const fallbackTimers = [];
    let overallTimer = null;
    let settled = false;

    const cleanup = () => {
      fallbackTimers.forEach(clearTimeout);
      clearTimeout(overallTimer);
      states.forEach(st => {
        clearTimeout(st.stallTimer);
        if (st.controller) {
          try { st.controller.abort(); } catch (e) { /* already settled */ }
        }
      });
    };
    const finish = (buffer) => {
      if (settled) return;
      settled = true;
      cleanup();
      setLoaderProgress(Math.max(loaderProgress, 86));
      setLoaderNote('模型加载完成，正在布置港口…');
      resolve(buffer);
    };
    const fail = (err) => {
      if (settled) return;
      settled = true;
      cleanup();
      reject(err);
    };
    const armStall = (st) => {
      clearTimeout(st.stallTimer);
      st.stallTimer = setTimeout(() => {
        if (settled || st.failed) return;
        try { st.controller.abort(); } catch (e) { /* ignore */ }
      }, 12000);
    };
    const startSource = (st) => {
      if (settled || st.started) return;
      st.started = true;
      st.controller = new AbortController();
      armStall(st);
      fetchGlbSourceStream(st.source, st.controller.signal, (received, total) => {
        if (settled || st.failed) return;
        st.received = received;
        if (total) st.total = total;
        armStall(st);
        reportLoaderDownload(states);
      }).then(buffer => finish(buffer)).catch(err => {
        if (settled) return;
        clearTimeout(st.stallTimer);
        st.failed = true;
        console.warn('[zayton] model source failed:', st.source.url, err && err.message);
        const pending = states.find(s => !s.started);
        if (pending) {
          startSource(pending);
          return;
        }
        if (states.every(s => s.failed)) {
          fail(new Error('模型文件下载失败。请检查网络后重试，或使用离线单文件版。'
            + (err && err.message ? `（${err.message}）` : '')));
        }
      });
    };

    setLoaderNote('正在连接模型，自动选择最快线路…');
    startSource(states[0]);
    for (let i = 1; i < states.length; i++) {
      fallbackTimers.push(setTimeout(() => {
        if (!settled && !states[i].started) startSource(states[i]);
      }, 2200 * i));
    }
    overallTimer = setTimeout(() => {
      fail(new Error('模型下载超时。请检查网络后重试，或使用离线单文件版。'));
    }, 60000);
  });
}

async function getGlbBuffer() {
  if (window.__ZAYTON_GLB_B64__) {
    setLoaderNote('模型已内嵌，正在展开…');
    setLoaderProgress(Math.max(loaderProgress, 18));
    const b64 = window.__ZAYTON_GLB_B64__;
    const bin = atob(b64);
    const len = bin.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i += 8192) {
      const end = Math.min(i + 8192, len);
      for (let j = i; j < end; j++) bytes[j] = bin.charCodeAt(j);
    }
    setLoaderProgress(Math.max(loaderProgress, 86));
    setLoaderNote('模型已展开，正在布置港口…');
    return bytes.buffer;
  }
  const configured = Array.isArray(window.__ZAYTON_GLB_SOURCES__)
    ? window.__ZAYTON_GLB_SOURCES__.filter(s => s && s.url)
    : [];
  const sources = configured.length
    ? configured
    : [{ url: window.__ZAYTON_GLB_URL__ || 'zayton_harbor_opt.glb', label: '模型文件' }];
  return await loadGlbRace(sources);
}

function configureMaterial(mat) {
  if (!mat) return;
  const n = mat.name || '';
  if (n.startsWith('leaf_')) {
    mat.alphaTest = 0.38;
    mat.transparent = false;
    mat.depthWrite = true;
    mat.side = THREE.DoubleSide;
    mat.alphaToCoverage = false;
    if ('roughness' in mat) mat.roughness = Math.max(mat.roughness || 0.6, 0.65);
  }
  if (n === 'window_glow' || n === 'window_dim') {
    if (!mat.emissive || mat.emissive.getHex() === 0) {
      mat.emissive = new THREE.Color(0xffb25c);
    }
    mat.emissiveIntensity = n === 'window_glow' ? 2.2 : 1.15;
  }
  if (n.startsWith('lantern_')) {
    mat.emissiveIntensity = Math.max(mat.emissiveIntensity || 1, 4.6);
  }
  if (n === 'lantern_core') {
    mat.emissiveIntensity = 8.0;
  }
  if (n.startsWith('sail_') || n.startsWith('banner_') || n.startsWith('flag_') || n === 'smoke_volume') {
    mat.side = THREE.DoubleSide;
  }
  if ('envMapIntensity' in mat) mat.envMapIntensity = 0.72;
  mat.needsUpdate = true;
}

function makeGullGeometry() {
  const g = new THREE.BufferGeometry();
  const v = new Float32Array([
    0, 0, 0.18,  -0.62, 0.06, 0.00,  -0.12, 0.00, -0.24,
    0, 0, 0.18,   0.12, 0.00, -0.24,   0.62, 0.06, 0.00,
    -0.62, 0.06, 0.00, -0.3, 0.02, -0.2, -0.12, 0.00, -0.24,
    0.62, 0.06, 0.00, 0.3, 0.02, -0.2, 0.12, 0.00, -0.24,
  ]);
  g.setAttribute('position', new THREE.BufferAttribute(v, 3));
  g.computeVertexNormals();
  return g;
}

function addProceduralBirds(scene, lowPower) {
  const mat = new THREE.MeshBasicMaterial({ color: 0x1c1f20, side: THREE.DoubleSide, transparent: true, opacity: 0.8, fog: true });
  const geo = makeGullGeometry();
  const birds = [];
  const n = lowPower ? 5 : 9;
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(geo, mat);
    const s = 0.8 + Math.random() * 0.7;
    m.scale.setScalar(s);
    const b = {
      mesh: m, cx: -20 + Math.random() * 80, cz: 20 + Math.random() * 45, cy: 26 + Math.random() * 10,
      r: 16 + Math.random() * 26, speed: 0.08 + Math.random() * 0.07, phase: Math.random() * Math.PI * 2,
      bob: Math.random() * Math.PI * 2, scale: s,
    };
    scene.add(m);
    birds.push(b);
  }
  return birds;
}

function createSmokeTexture() {
  const c = document.createElement('canvas');
  c.width = 128; c.height = 128;
  const ctx = c.getContext('2d');
  const grd = ctx.createRadialGradient(64, 64, 4, 64, 64, 62);
  grd.addColorStop(0, 'rgba(238,228,214,0.55)');
  grd.addColorStop(0.45, 'rgba(220,208,194,0.24)');
  grd.addColorStop(1, 'rgba(200,190,178,0)');
  ctx.fillStyle = grd;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function addSmokeSprites(scene, lowPower) {
  const tex = createSmokeTexture();
  const positions = [
    [-44.5, 5.7, 5.4], [82.0, 5.7, 3.4], [6.0, 5.7, 24.5], [50.5, 6.0, 10.4], [98.5, 5.7, 5.4],
  ];
  const puffs = [];
  positions.forEach(([x, y, z], i) => {
    const count = lowPower ? 3 : 5;
    for (let k = 0; k < count; k++) {
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0.0, depthWrite: false, fog: true });
      const sp = new THREE.Sprite(mat);
      const size = 1.5 + Math.random() * 1.5;
      sp.scale.set(size, size * 1.2, 1);
      sp.position.set(x + (Math.random() - 0.5) * 0.8, y + k * 0.9, z + (Math.random() - 0.5) * 0.6);
      scene.add(sp);
      puffs.push({ sprite: sp, baseX: x, baseY: y, baseZ: z, offset: k / count, drift: (Math.random() - 0.5) * 0.5, speed: 0.055 + Math.random() * 0.03 });
    }
  });
  return puffs;
}

async function initThree(stopIndex) {
  const host = $('#canvasHost');
  host.replaceChildren();
  const lowPower = state.lowPower;
  const T0 = performance.now();
  const marks = {};
  window.__ZAYTON_TIMING = marks;
  const mark = (k) => { marks[k] = Math.round(performance.now() - T0); };
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', alpha: false, stencil: false });
  } catch (err) {
    throw new Error('WebGL 初始化失败：' + (err && err.message ? err.message : err));
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, lowPower ? 1.0 : 1.35));
  renderer.setSize(host.clientWidth || window.innerWidth, host.clientHeight || window.innerHeight, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.98;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  host.appendChild(renderer.domElement);
  THREE_STATE.renderer = renderer;
  mark('renderer');

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x121d20);
  scene.fog = new THREE.FogExp2(0xd09372, 0.00105);
  THREE_STATE.scene = scene;

  const aspect = (host.clientWidth || window.innerWidth) / (host.clientHeight || window.innerHeight);
  const camera = new THREE.PerspectiveCamera(lensToFov(STOPS[stopIndex].lens, aspect), aspect, 0.22, 2600);
  camera.position.fromArray(STOPS[stopIndex].cam);
  THREE_STATE.camera = camera;

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.fromArray(STOPS[stopIndex].target);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.rotateSpeed = 0.42;
  controls.zoomSpeed = 0.72;
  controls.panSpeed = 0.66;
  controls.minDistance = 2.5;
  controls.maxDistance = 330;
  controls.minPolarAngle = 0.06;
  controls.maxPolarAngle = Math.PI * 0.489;
  controls.screenSpacePanning = false;
  controls.update();
  THREE_STATE.controls = controls;
  controls.addEventListener('start', () => {
    setAuto(false);
    hideTourHint();
  });

  // ---------------- assets (sky, water normal) ----------------
  const skyUrl = ASSETS.sky || 'assets/sky.jpg';
  const waterUrl = ASSETS.water || 'assets/water_normal.jpg';
  const [skyTex, waterNormals] = await Promise.all([loadTexture(skyUrl), loadTexture(waterUrl)]);
  mark('skyAndWaterTextures');
  skyTex.colorSpace = THREE.SRGBColorSpace;
  skyTex.wrapS = THREE.RepeatWrapping;
  skyTex.wrapT = THREE.ClampToEdgeWrapping;
  skyTex.minFilter = THREE.LinearFilter;
  skyTex.magFilter = THREE.LinearFilter;
  skyTex.generateMipmaps = false;
  skyTex.mapping = THREE.EquirectangularReflectionMapping;
  waterNormals.wrapS = waterNormals.wrapT = THREE.RepeatWrapping;
  waterNormals.colorSpace = THREE.NoColorSpace;

  // gentle image-based sky reflections for PBR materials
  try {
    const pmrem = new THREE.PMREMGenerator(renderer);
    const envRT = pmrem.fromEquirectangular(skyTex);
    scene.environment = envRT.texture;
    scene.environmentIntensity = 0.5;
    pmrem.dispose();
  } catch (e) { /* not fatal */ }
  mark('pmrem');

  // ---------------- sky dome ----------------
  const skyGeo = new THREE.SphereGeometry(1900, 48, 24);
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false,
    uniforms: { tSky: { value: skyTex }, uIntensity: { value: 1.02 } },
    vertexShader: `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: `
      uniform sampler2D tSky;
      uniform float uIntensity;
      varying vec3 vDir;
      void main() {
        vec3 d = normalize(vDir);
        vec3 b = vec3(d.x, -d.z, d.y);
        float u = 0.5 - atan(b.y, b.x) / 6.28318530718;
        float v = 0.5 + asin(clamp(b.z, -1.0, 1.0)) / 3.14159265359;
        vec3 c = texture2D(tSky, vec2(u, v)).rgb;
        gl_FragColor = vec4(c * uIntensity, 1.0);
      }`,
  });
  const sky = new THREE.Mesh(skyGeo, skyMat);
  sky.frustumCulled = false;
  sky.renderOrder = -100;
  scene.add(sky);
  THREE_STATE.sky = sky;
  THREE_STATE.skyUniforms = skyMat.uniforms;

  // ---------------- lights ----------------
  const hemi = new THREE.HemisphereLight(0xffd7b6, 0x1d2b31, 1.0);
  scene.add(hemi);
  const ambient = new THREE.AmbientLight(0xffb98b, 0.16);
  scene.add(ambient);
  const sun = new THREE.DirectionalLight(0xffb16c, 3.25);
  sun.position.copy(THREE_STATE.sunDir).multiplyScalar(260).add(new THREE.Vector3(0, 9, -10));
  sun.target.position.set(0, 7, -6);
  scene.add(sun.target);
  sun.castShadow = true;
  sun.shadow.mapSize.set(lowPower ? 1024 : 2048, lowPower ? 1024 : 2048);
  sun.shadow.camera.left = -95;
  sun.shadow.camera.right = 95;
  sun.shadow.camera.top = 95;
  sun.shadow.camera.bottom = -90;
  sun.shadow.camera.near = 60;
  sun.shadow.camera.far = 520;
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.5;
  scene.add(sun);
  THREE_STATE.sun = sun;
  const rim = new THREE.DirectionalLight(0x88a9cc, 0.28);
  rim.position.set(90, 60, 140);
  rim.target.position.set(0, 8, 0);
  scene.add(rim); scene.add(rim.target);

  // a few warm practical fill pools (the lanterns are emissive; these give local warmth)
  const warmPts = [
    [-15.5, 10.2, 40.0, 340, 26], [5.0, 7.6, 44.5, 180, 24], [16.0, 7.0, 8.0, 160, 24],
    [-30.0, 9.0, -4.0, 150, 26], [-8.0, 10.0, 18.0, 180, 24],
  ];
  warmPts.forEach(([x, y, z, intensity, distance]) => {
    const p = new THREE.PointLight(0xff9f5a, intensity, distance, 1.8);
    p.position.set(x, y, z);
    scene.add(p);
  });

  // ---------------- water ----------------
  try {
    const water = new Water(new THREE.PlaneGeometry(2300, 2300, 40, 40), {
      textureWidth: lowPower ? 256 : 512,
      textureHeight: lowPower ? 256 : 512,
      waterNormals,
      sunDirection: THREE_STATE.sunDir.clone(),
      sunColor: 0xffd1a0,
      waterColor: 0x10353b,
      distortionScale: 2.2,
      fog: true,
      alpha: 1.0,
    });
    water.rotation.x = -Math.PI / 2;
    water.position.set(0, 0.0, 100);
    water.material.uniforms['size'].value = 2.2;
    water.receiveShadow = true;
    scene.add(water);
  THREE_STATE.water = water;
    mark('water');
  } catch (e) {
    const fallback = new THREE.Mesh(
      new THREE.PlaneGeometry(2300, 2300),
      new THREE.MeshPhysicalMaterial({ color: 0x17383c, roughness: 0.16, metalness: 0.0, clearcoat: 0.8, clearcoatRoughness: 0.08 })
    );
    fallback.rotation.x = -Math.PI / 2;
    fallback.position.set(0, 0, 100);
    scene.add(fallback);
    THREE_STATE.water = null;
  }

  // ---------------- the city and ships ----------------
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const buffer = await getGlbBuffer();
  mark('glbBuffer');
  const gltf = await new Promise((resolve, reject) => loader.parse(buffer, '', resolve, reject));
  mark('glbParsed');
  gltf.scene.traverse(obj => {
    if (!obj.isMesh) return;
    const nm = obj.name || '';
    obj.castShadow = !/Hills|Birds|Plants/.test(nm);
    obj.receiveShadow = true;
    obj.frustumCulled = true;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach(configureMaterial);
  });
  scene.add(gltf.scene);
  THREE_STATE.model = gltf.scene;
  mark('modelTraversed');

  THREE_STATE.smoke = addSmokeSprites(scene, lowPower);
  THREE_STATE.birds = addProceduralBirds(scene, lowPower);

  // ---------------- post processing ----------------
  let composer = null;
  try {
    const w = host.clientWidth || window.innerWidth;
    const h = host.clientHeight || window.innerHeight;
    const rt = new THREE.WebGLRenderTarget(w, h, {
      type: THREE.HalfFloatType, samples: 0,
    });
    composer = new EffectComposer(renderer, rt);
    composer.setPixelRatio(renderer.getPixelRatio());
    composer.setSize(w, h);
    composer.addPass(new RenderPass(scene, camera));
    const bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.3, 0.55, 0.86);
    composer.addPass(bloom);
    composer.addPass(new OutputPass());
    const fxaa = new ShaderPass(FXAAShader);
    fxaa.material.uniforms['resolution'].value.set(1 / (w * renderer.getPixelRatio()), 1 / (h * renderer.getPixelRatio()));
    composer.addPass(fxaa);
    THREE_STATE.fxaa = fxaa;
    composer.setSize(w, h);
    THREE_STATE.bloom = bloom;
  } catch (e) {
    composer = null;
  }
  THREE_STATE.composer = composer;
  mark('postSetup');

  // ---------------- resize / loop ----------------
  const resize = () => {
    const w = host.clientWidth || window.innerWidth;
    const h = host.clientHeight || window.innerHeight;
    const asp = w / h;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, lowPower ? 1.0 : 1.35));
    renderer.setSize(w, h, false);
    camera.aspect = asp;
    camera.updateProjectionMatrix();
    if (composer) {
      composer.setPixelRatio(renderer.getPixelRatio());
      composer.setSize(w, h);
      if (THREE_STATE.bloom) THREE_STATE.bloom.setSize(w * renderer.getPixelRatio(), h * renderer.getPixelRatio());
      if (THREE_STATE.fxaa) {
        const pr = renderer.getPixelRatio();
        THREE_STATE.fxaa.material.uniforms['resolution'].value.set(1 / (w * pr), 1 / (h * pr));
      }
    }
    if (!state.tweening) {
      const stop = STOPS[state.stopIndex];
      camera.fov = lensToFov(stop.lens, asp);
      camera.updateProjectionMatrix();
    }
  };
  window.addEventListener('resize', resize);
  if ('ResizeObserver' in window) {
    new ResizeObserver(resize).observe(host);
  }

  THREE_STATE.lastFrame = performance.now();
  THREE_STATE.initialized = true;
  THREE_STATE.frameHandle = requestAnimationFrame(renderLoop);
  applyStopImmediate(stopIndex);
  mark('done');
  try {
    const gl = renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    marks.gl = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown';
    console.info('[zayton] timing', JSON.stringify(marks));
  } catch (e) { /* ignore */ }
  return true;
}

function applyStopImmediate(index) {
  const s = STOPS[index];
  const cam = THREE_STATE.camera, controls = THREE_STATE.controls;
  cam.position.fromArray(s.cam);
  controls.target.fromArray(s.target);
  cam.fov = lensToFov(s.lens, cam.aspect);
  cam.updateProjectionMatrix();
  controls.update();
  state.tweening = false;
  state.tween = null;
  state.stopIndex = index;
  state.lastStopAt = performance.now();
  updateStopUI(index, false);
  updateHotspotActive();
}

function goToStop(index, opts = {}) {
  const s = STOPS[index];
  if (!s || !THREE_STATE.camera) return;
  closeHotspot();
  if (!opts.silent) setAuto(false);
  state.stopIndex = index;
  state.lastStopAt = performance.now();
  updateStopUI(index, true);
  updateHotspotActive();
  const cam = THREE_STATE.camera, controls = THREE_STATE.controls;
  const reduced = state.reducedMotion || state.lowPower;
  const duration = reduced ? 900 : 2600;
  const p0 = cam.position.clone();
  const p1 = new THREE.Vector3().fromArray(s.cam);
  const t0 = controls.target.clone();
  const t1 = new THREE.Vector3().fromArray(s.target);
  const fov0 = cam.fov;
  const fov1 = lensToFov(s.lens, cam.aspect);
  const dist = p0.distanceTo(p1);
  const arc = reduced ? 0 : Math.min(24, Math.max(2, dist * 0.15));
  controls.enabled = false;
  state.tweening = true;
  state.tween = { p0, p1, t0, t1, fov0, fov1, arc, start: performance.now(), duration, index };
  hideTourHint();
}

function updateTween(now) {
  const tw = state.tween;
  if (!tw) return;
  const f = clamp((now - tw.start) / tw.duration, 0, 1);
  const e = easeInOutCubic(f);
  const cam = THREE_STATE.camera, controls = THREE_STATE.controls;
  cam.position.lerpVectors(tw.p0, tw.p1, e);
  cam.position.y += Math.sin(Math.PI * e) * tw.arc;
  controls.target.lerpVectors(tw.t0, tw.t1, e);
  cam.fov = lerp(tw.fov0, tw.fov1, e);
  cam.updateProjectionMatrix();
  cam.lookAt(controls.target);
  if (f >= 1) {
    state.tweening = false;
    state.tween = null;
    controls.enabled = true;
    controls.update();
    state.lastStopAt = performance.now();
  }
}

function renderLoop(now) {
  THREE_STATE.frameHandle = requestAnimationFrame(renderLoop);
  if (!state.tourOpen) return;
  const delta = Math.min(0.06, Math.max(0.001, (now - THREE_STATE.lastFrame) / 1000));
  THREE_STATE.lastFrame = now;
  if (state.tweening) {
    updateTween(now);
  } else {
    THREE_STATE.controls.update();
  }
  const water = THREE_STATE.water;
  if (water) {
    const t = water.material.uniforms['time'];
    if (t) t.value += delta * 0.55;
  }
  if (THREE_STATE.sky) THREE_STATE.sky.position.copy(THREE_STATE.camera.position);
  // animated gulls
  const birds = THREE_STATE.birds || [];
  for (const b of birds) {
    b.phase += delta * b.speed;
    const x = b.cx + Math.cos(b.phase) * b.r;
    const z = b.cz + Math.sin(b.phase) * b.r * 0.72;
    const y = b.cy + Math.sin(now * 0.0011 + b.bob) * 1.4;
    b.mesh.position.set(x, y, z);
    b.mesh.rotation.y = -b.phase + Math.PI / 2;
    b.mesh.rotation.z = Math.sin(now * 0.0024 + b.bob) * 0.16;
  }
  // food-stall smoke
  for (const p of THREE_STATE.smoke) {
    p.offset += delta * p.speed;
    if (p.offset > 1) p.offset -= 1;
    p.sprite.position.y = p.baseY + p.offset * 5.4;
    p.sprite.position.x = p.baseX + p.drift * p.offset * 3.4;
    p.sprite.material.opacity = Math.sin(Math.PI * p.offset) * 0.38;
  }
  updateMarkers();
  // auto tour
  if (state.auto && !state.tweening && now - state.lastStopAt > state.autoDelay) {
    const next = (state.stopIndex + 1) % STOPS.length;
    goToStop(next, { silent: true });
  }
  try {
    if (THREE_STATE.composer) THREE_STATE.composer.render(delta);
    else THREE_STATE.renderer.render(THREE_STATE.scene, THREE_STATE.camera);
  } catch (e) {
    // if post-processing fails for any reason, fall back to direct rendering
    console.warn('composer failed, fallback to direct render', e);
    THREE_STATE.composer = null;
    THREE_STATE.renderer.render(THREE_STATE.scene, THREE_STATE.camera);
  }
}

/* --------------------------------------------------------------------------
   Tour UI
   -------------------------------------------------------------------------- */
const tourEl = $('#tour');
const tourStops = $('#tourStops');
const markersEl = $('#markers');
const hotspotCard = $('#hotspotCard');
const loadingEl = $('#tourLoading');
const loaderBar = $('#loaderBar');
const loaderPct = $('#loaderPct');
const loaderTip = $('#loaderTip');
const loaderNote = $('#loaderNote');
const loaderHelp = $('#loaderHelp');
const loaderEnter = $('#loaderEnter');
let loaderProgress = 0;
let loaderTimer = null;
let loaderSlowTimer = null;

function buildStopNav() {
  STOPS.forEach((s, i) => {
    const btn = document.createElement('button');
    btn.className = 'stop-btn' + (i === 0 ? ' active' : '');
    btn.type = 'button';
    btn.dataset.index = String(i);
    btn.innerHTML = `<i>${String(i + 1).padStart(2, '0')}</i><b>${s.title}</b><em>${s.en}</em>`;
    btn.addEventListener('click', () => {
      if (!state.inited) return;
      goToStop(i);
    });
    tourStops.appendChild(btn);
  });
}

function updateStopUI(index, animate) {
  $$('.stop-btn', tourStops).forEach((b, i) => b.classList.toggle('active', i === index));
  const s = STOPS[index];
  const copy = $('.stop-copy');
  copy.classList.remove('switching');
  $('#stopIndex').textContent = `${String(index + 1).padStart(2, '0')} / ${String(STOPS.length).padStart(2, '0')} · ${s.en}`;
  $('#stopTitle').textContent = s.title;
  $('#stopText').textContent = s.text;
  if (animate) {
    void copy.offsetWidth;
    copy.classList.add('switching');
  }
}

function buildMarkers() {
  HOTSPOTS.forEach((h, i) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'marker';
    btn.dataset.id = h.id;
    btn.innerHTML = `<span class="dot">${h.num}</span><span class="lbl">${h.label}</span>`;
    btn.setAttribute('aria-label', h.title);
    btn.addEventListener('click', () => openHotspot(h));
    markersEl.appendChild(btn);
    THREE_STATE.markers.push({ el: btn, data: h, pos: new THREE.Vector3(h.x, h.y, h.z), visible: true });
  });
}

const _v = new THREE.Vector3();
function updateMarkers() {
  if (!THREE_STATE.initialized || !markersEl) return;
  const cam = THREE_STATE.camera;
  const fwd = new THREE.Vector3();
  cam.getWorldDirection(fwd);
  const w = window.innerWidth, h = window.innerHeight;
  const placed = [];
  for (const m of THREE_STATE.markers) {
    _v.copy(m.pos);
    const toPoint = _v.clone().sub(cam.position);
    const dist = toPoint.length();
    const facing = toPoint.dot(fwd) > 0.25;
    _v.project(cam);
    let on = facing && _v.z < 1 && _v.x > -1.06 && _v.x < 1.06 && _v.y > -1.06 && _v.y < 1.06 && dist < 950;
    if (!on) {
      if (m.visible) { m.el.classList.add('offscreen'); m.visible = false; }
      continue;
    }
    if (!m.visible) { m.el.classList.remove('offscreen'); m.visible = true; }
    const x = (_v.x * 0.5 + 0.5) * w;
    const y = (-_v.y * 0.5 + 0.5) * h;
    m.el.style.transform = `translate(-50%, -50%) translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    let compact = false;
    const dxLimit = w < 700 ? Math.max(132, w * 0.34) : 126;
    const dyLimit = w < 700 ? 46 : 30;
    for (const p of placed) {
      if (Math.abs(x - p.x) < dxLimit && Math.abs(y - p.y) < dyLimit) { compact = true; break; }
    }
    if (m.el.classList.contains('active')) compact = false;
    else if (w < 700) compact = true;
    m.el.classList.toggle('compact', compact);
    if (!compact) placed.push({ x, y });
  }
}

function updateHotspotActive() {
  // highlight markers relevant to current stop, if any
  const mapping = { harbour: null, shibosi: 'shibosi', market: 'market', junk: 'junk', aerial: 'pagodas', sunset: 'beacon' };
  const id = mapping[STOPS[state.stopIndex].id];
  for (const m of THREE_STATE.markers) {
    m.el.classList.toggle('active', m.data.id === id);
  }
}

function openHotspot(h) {
  state.hotspotOpen = h.id;
  $('#hotspotTag').textContent = h.tag;
  $('#hotspotTitle').textContent = h.title;
  $('#hotspotText').textContent = h.text;
  $('#hotspotNote').textContent = h.note;
  hotspotCard.hidden = false;
  // restart entrance animation
  hotspotCard.style.animation = 'none';
  void hotspotCard.offsetWidth;
  hotspotCard.style.animation = '';
}
function closeHotspot() {
  hotspotCard.hidden = true;
  state.hotspotOpen = null;
}
$('#hotspotClose').addEventListener('click', closeHotspot);

function setAuto(on) {
  state.auto = on;
  state.lastStopAt = performance.now();
  const b = $('#btnAuto');
  b.classList.toggle('active', on);
  b.setAttribute('aria-pressed', on ? 'true' : 'false');
  b.textContent = on ? '巡游中 · 暂停' : '自动巡游';
}
$('#btnAuto').addEventListener('click', () => setAuto(!state.auto));
$('#btnReset').addEventListener('click', () => {
  setAuto(false);
  goToStop(state.stopIndex, { silent: true });
});

function setMarkers(on) {
  state.markersOn = on;
  markersEl.classList.toggle('hidden', !on);
  const b = $('#btnMarkers');
  b.classList.toggle('active', on);
  b.setAttribute('aria-pressed', on ? 'true' : 'false');
}
$('#btnMarkers').addEventListener('click', () => setMarkers(!state.markersOn));

function refreshSoundButton() {
  const b = $('#btnSound');
  b.classList.toggle('active', sound.on);
  b.setAttribute('aria-pressed', sound.on ? 'true' : 'false');
  b.textContent = sound.on ? '声景 · 开' : '声景';
}
$('#btnSound').addEventListener('click', async () => {
  if (sound.on) sound.disable();
  else await sound.enable();
  refreshSoundButton();
});

$('#btnFull').addEventListener('click', async () => {
  try {
    if (!document.fullscreenElement) {
      await tourEl.requestFullscreen();
      $('#btnFull').textContent = '退出全屏';
    } else {
      await document.exitFullscreen();
      $('#btnFull').textContent = '全屏';
    }
  } catch (e) { /* ignore */ }
});
document.addEventListener('fullscreenchange', () => {
  const b = $('#btnFull');
  if (b) b.textContent = document.fullscreenElement ? '退出全屏' : '全屏';
});

function hideTourHint() {
  const hint = $('#tourHint');
  if (hint && !hint.classList.contains('hide')) hint.classList.add('hide');
}

function setLoaderProgress(pct) {
  loaderProgress = clamp(pct, 0, 100);
  loaderBar.style.width = loaderProgress.toFixed(1) + '%';
  loaderPct.textContent = Math.floor(loaderProgress) + '%';
}

function setLoaderNote(text) {
  if (!loaderNote) return;
  if (text) {
    loaderNote.hidden = false;
    loaderNote.textContent = text;
  } else {
    loaderNote.hidden = true;
    loaderNote.textContent = '';
  }
}

function showLoaderHelp() {
  if (!loaderHelp || loadingEl.classList.contains('done')) return;
  const offline = window.__ZAYTON_OFFLINE_URL__;
  loaderHelp.hidden = false;
  loaderHelp.textContent = '';
  loaderHelp.appendChild(document.createTextNode('加载时间较长。若网络较慢，'));
  if (offline) {
    const a = document.createElement('a');
    a.href = offline;
    a.textContent = '改用离线单文件版';
    loaderHelp.appendChild(a);
    loaderHelp.appendChild(document.createTextNode('，或继续等待模型下载。'));
  } else {
    loaderHelp.appendChild(document.createTextNode('请稍候，或返回后重新进入。'));
  }
}

function resetLoader() {
  clearInterval(loaderTimer);
  clearTimeout(loaderSlowTimer);
  loadingEl.classList.remove('done');
  loaderProgress = 0;
  loaderBar.style.width = '0%';
  loaderPct.textContent = '0%';
  loaderTip.textContent = '正在唤醒港湾……';
  if (loaderNote) {
    loaderNote.hidden = true;
    loaderNote.textContent = '';
  }
  if (loaderHelp) {
    loaderHelp.hidden = true;
    loaderHelp.textContent = '';
  }
  loaderEnter.hidden = true;
  loaderEnter.onclick = null;
  const old = $('.webgl-error', loadingEl);
  if (old) old.remove();
}

function startLoaderTheatre() {
  resetLoader();
  setLoaderProgress(2);
  let tipIdx = 0;
  let lastTipAt = performance.now();
  clearInterval(loaderTimer);
  loaderTimer = setInterval(() => {
    // only creep while waiting for the first bytes; real download progress drives the bar
    if (loaderProgress < 10) setLoaderProgress(loaderProgress + 0.8);
    if (performance.now() - lastTipAt > 4200) {
      lastTipAt = performance.now();
      tipIdx = (tipIdx + 1) % LOADER_TIPS.length;
      loaderTip.textContent = LOADER_TIPS[tipIdx];
    }
  }, 480);
  clearTimeout(loaderSlowTimer);
  loaderSlowTimer = setTimeout(showLoaderHelp, 10000);
}

function finishLoaderTheatreSuccess() {
  clearInterval(loaderTimer);
  clearTimeout(loaderSlowTimer);
  setLoaderProgress(100);
  setLoaderNote('');
  if (loaderHelp) loaderHelp.hidden = true;
  loaderEnter.hidden = true;
  loaderEnter.onclick = null;
  setTimeout(() => loadingEl.classList.add('done'), 320);
}

function finishLoaderTheatreError(err) {
  clearInterval(loaderTimer);
  clearTimeout(loaderSlowTimer);
  console.error(err);
  loaderTip.textContent = '港湾暂时无法开启。请检查网络后重试，或确认浏览器已启用 WebGL / 硬件加速。';
  loaderBar.style.width = '0%';
  loaderPct.textContent = '—';
  setLoaderNote('');
  const div = document.createElement('div');
  div.className = 'webgl-error';
  div.textContent = (err && err.message) ? String(err.message) : 'WebGL initialisation failed.';
  $('.loader-inner', loadingEl).appendChild(div);
  loaderEnter.hidden = false;
  loaderEnter.textContent = '返回港口志';
  loaderEnter.onclick = () => closeTour();
  if (window.__ZAYTON_OFFLINE_URL__ && loaderHelp) {
    loaderHelp.hidden = false;
    loaderHelp.textContent = '';
    loaderHelp.appendChild(document.createTextNode('可改用'));
    const a = document.createElement('a');
    a.href = window.__ZAYTON_OFFLINE_URL__;
    a.textContent = '离线单文件版';
    loaderHelp.appendChild(a);
    loaderHelp.appendChild(document.createTextNode('（下载到本地后双击打开）。'));
  }
}

async function openTour(index = 0) {
  if (!STOPS[index]) index = 0;
  document.body.classList.add('tour-open');
  // Start ambience synchronously inside the click gesture if possible.
  if (!state.soundOn) {
    state.soundOn = true;
    sound.enable().then(refreshSoundButton).catch(() => { state.soundOn = false; refreshSoundButton(); });
  }
  tourEl.classList.add('active');
  tourEl.setAttribute('aria-hidden', 'false');
  state.tourOpen = true;
  closeHotspot();
  if (!state.inited) {
    state.inited = true;
    startLoaderTheatre();
    try {
      await initThree(index);
      finishLoaderTheatreSuccess();
      // Let the fade finish, then let the loader disappear.
      state.enterAt = performance.now();
    } catch (err) {
      state.inited = false;
      finishLoaderTheatreError(err);
    }
  } else {
    applyStopImmediate(index);
    loadingEl.classList.add('done');
    THREE_STATE.lastFrame = performance.now();
  }
}

function closeTour() {
  tourEl.classList.remove('active');
  tourEl.setAttribute('aria-hidden', 'true');
  state.tourOpen = false;
  setAuto(false);
  closeHotspot();
  hideTourHint();
  document.body.classList.remove('tour-open');
  sound.disable();
  state.soundOn = false;
  refreshSoundButton();
  updateScrolled();
}
$('#btnLeave').addEventListener('click', closeTour);

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    if (!lightbox.hidden) { closeLightbox(); return; }
    if (state.tourOpen) {
      if (state.hotspotOpen) closeHotspot();
      else if (document.fullscreenElement) document.exitFullscreen();
    }
    return;
  }
  if (!state.tourOpen || !state.inited) return;
  if (e.key === 'ArrowRight') {
    e.preventDefault();
    goToStop((state.stopIndex + 1) % STOPS.length);
  } else if (e.key === 'ArrowLeft') {
    e.preventDefault();
    goToStop((state.stopIndex - 1 + STOPS.length) % STOPS.length);
  } else if (e.key === ' ' || e.code === 'Space') {
    if (e.target && /INPUT|TEXTAREA|BUTTON/.test(e.target.tagName)) return;
    e.preventDefault();
    setAuto(!state.auto);
  } else if (e.key === 'm' || e.key === 'M') {
    setMarkers(!state.markersOn);
  } else if (e.key === 's' || e.key === 'S') {
    $('#btnSound').click();
  }
});

// best-effort: wait for fonts and warm up the renderer? initial page stays light.
function bootstrap() {
  buildStopNav();
  buildMarkers();
  updateStopUI(0, false);
  refreshSoundButton();
  setAuto(false);
  setMarkers(true);
  // Restore the fullscreen label if the user reloads while fullscreen.
}
bootstrap();

// Expose a tiny debug hook for automated tests / curious readers.
window.__ZAYTON__ = {
  state, STOPS, HOTSPOTS, THREE_STATE, goToStop, openTour, closeTour, setAuto, setMarkers, openHotspot, closeHotspot,
};
