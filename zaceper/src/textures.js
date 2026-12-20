import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { genMaps, fbm, vnoise, rng, canvas, tex } from './util.js';

const C = (v) => Math.max(0, Math.min(255, v));

export function makeTextures() {
  const T = {};

  // Трава / земля: пожухлая трава, грязь, лужи (в roughness)
  T.ground = genMaps(512, 512, (x, y) => {
    const n = fbm(x / 64, y / 64, 5, 8);
    const d = fbm(x / 22 + 10, y / 22, 4, 23);
    const g = vnoise(x / 2.2, y / 2.2, 233) * 0.5 + vnoise(x / 1.1, y / 1.1, 466) * 0.5;
    const dirt = Math.max(0, Math.min(1, (n - 0.52) * 5));
    const puddle = Math.max(0, Math.min(1, (fbm(x / 90 + 3, y / 90, 3, 6) - 0.62) * 8));
    let r = 78 + g * 40 + d * 30, gg = 86 + g * 42 + d * 22, b = 52 + g * 18;
    r = r * (1 - dirt) + (82 + g * 25) * dirt; gg = gg * (1 - dirt) + (70 + g * 20) * dirt; b = b * (1 - dirt) + (55 + g * 15) * dirt;
    r *= 1 - puddle * 0.35; gg *= 1 - puddle * 0.35; b *= 1 - puddle * 0.25;
    return { r: C(r), g: C(gg), b: C(b), h: g * 0.6 + d * 0.4 - puddle * 0.5, rough: 0.95 - puddle * 0.75 };
  }, { normalStrength: 3, repeat: [1, 1] });

  // Щебень балласта
  {
    const w = 256, h = 256, R = rng(7);
    const hgt = new Float32Array(w * h);
    const col = new Float32Array(w * h * 3);
    for (let i = 0; i < 900; i++) {
      const cx = R() * w, cy = R() * h, rad = 3 + R() * 6;
      const shade = 0.55 + R() * 0.45, tint = R();
      for (let y = -rad; y <= rad; y++) for (let x = -rad; x <= rad; x++) {
        const dd = (x * x + y * y) / (rad * rad);
        if (dd > 1) continue;
        const px = ((Math.floor(cx + x) % w) + w) % w, py = ((Math.floor(cy + y) % h) + h) % h;
        const hh = Math.sqrt(1 - dd);
        const k = py * w + px;
        if (hh > hgt[k]) {
          hgt[k] = hh;
          const base = 95 + 70 * shade;
          col[k * 3] = base + tint * 25; col[k * 3 + 1] = base - 4; col[k * 3 + 2] = base - 12 + (1 - tint) * 10;
        }
      }
    }
    T.ballast = genMaps(w, h, (x, y) => {
      const k = y * w + x, hh = hgt[k];
      const rust = vnoise(x / 9, y / 9, 28) * 30;
      const s = 0.35 + hh * 0.65;
      return { r: C(col[k * 3] * s + rust), g: C(col[k * 3 + 1] * s + rust * 0.5), b: C(col[k * 3 + 2] * s), h: hh, rough: 0.9 - hh * 0.2 };
    }, { normalStrength: 6 });
  }

  // Бетон платформы с плиткой
  T.concrete = genMaps(256, 256, (x, y) => {
    const n = fbm(x / 20, y / 20, 5, 13), s = vnoise(x / 1.5, y / 1.5, 171);
    const seam = (x % 128 < 2 || y % 128 < 2) ? 1 : 0;
    const stain = Math.max(0, fbm(x / 50 + 5, y / 50, 3, 5) - 0.55) * 2.5;
    const v = 128 + n * 50 + s * 18 - seam * 55 - stain * 60;
    return { r: C(v), g: C(v - 2), b: C(v - 4), h: n * 0.5 + s * 0.3 - seam, rough: 0.85 - stain * 0.4 };
  }, { normalStrength: 2.5 });

  // Шпала (бетон)
  T.sleeper = genMaps(128, 64, (x, y) => {
    const n = fbm(x / 10, y / 10, 4, 13);
    const v = 105 + n * 55;
    return { r: C(v + 8), g: C(v), b: C(v - 6), h: n, rough: 0.9 };
  });

  // Бетонный забор ПО-2 с граффити
  T.fence = makeFenceTex();

  // Панельный дом
  T.facade = makeFacadeTex();

  // Береста
  T.birch = genMaps(64, 256, (x, y) => {
    const n = vnoise(x / 6, y / 3, 11);
    const dash = vnoise(x / 14, y / 1.6, 5) > 0.78 ? 1 : 0;
    const v = 220 - n * 30 - dash * 180;
    return { r: C(v), g: C(v), b: C(v - 6), h: 1 - dash, rough: 0.8 };
  });

  // Ржавый металл
  T.rust = genMaps(256, 256, (x, y) => {
    const n = fbm(x / 18, y / 18, 5, 15), m = fbm(x / 5 + 7, y / 5, 3, 52);
    const rr = Math.max(0, Math.min(1, (n - 0.4) * 3));
    return {
      r: C(70 + rr * 90 + m * 20), g: C(60 + rr * 40 + m * 10), b: C(55 + rr * 10),
      h: n + m * 0.3, rough: 0.6 + rr * 0.35,
    };
  }, { normalStrength: 3 });

  // Асфальт
  T.asphalt = genMaps(256, 256, (x, y) => {
    const n = vnoise(x / 1.3, y / 1.3, 197), f = fbm(x / 40, y / 40, 3, 6);
    const v = 52 + n * 30 + f * 20;
    return { r: C(v), g: C(v), b: C(v + 3), h: n, rough: 0.8 - f * 0.4 };
  });

  return T;
}

function makeFenceTex() {
  const w = 1024, h = 256;
  const c = canvas(w, h), x = c.getContext('2d');
  // панели 4м каждая -> 256px
  for (let p = 0; p < 4; p++) {
    const ox = p * 256;
    const g = x.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#9c9a93'); g.addColorStop(1, '#7d7a72');
    x.fillStyle = g; x.fillRect(ox, 0, 256, h);
    // ромбы
    x.strokeStyle = 'rgba(40,40,40,0.25)'; x.lineWidth = 3;
    for (let i = 0; i < 8; i++) for (let j = 0; j < 4; j++) {
      const cx = ox + 16 + i * 32, cy = 20 + j * 64;
      x.beginPath(); x.moveTo(cx, cy - 22); x.lineTo(cx + 14, cy); x.lineTo(cx, cy + 22); x.lineTo(cx - 14, cy); x.closePath(); x.stroke();
    }
    x.fillStyle = 'rgba(20,20,20,0.6)'; x.fillRect(ox, 0, 4, h);
  }
  // потёки и грязь
  const R = rng(99);
  for (let i = 0; i < 160; i++) {
    x.fillStyle = `rgba(${40 + R() * 30},${38 + R() * 20},${30},${0.05 + R() * 0.12})`;
    const sx = R() * w;
    x.fillRect(sx, R() * 40, 2 + R() * 6, 60 + R() * 200);
  }
  // граффити
  const words = ['ZACEP', 'RAIL', 'KRS', TR('ВАСЯ'), 'NOFEAR', '3KV', 'DEPO', TR('ТУТ БЫЛ'), 'GRIP', 'RIDE'];
  const cols = ['#e63b2e', '#2fa4e7', '#f2c12e', '#7bd148', '#c33cd9', '#ffffff', '#ff7a1a', '#14c7a8'];
  for (let i = 0; i < 6; i++) {
    const wd = words[Math.floor(R() * words.length)];
    const cx = 60 + R() * (w - 200), cy = 120 + R() * 90;
    const size = 50 + R() * 50;
    x.save(); x.translate(cx, cy); x.rotate((R() - 0.5) * 0.25);
    x.font = `900 ${size}px Impact, Arial Black, sans-serif`;
    x.lineJoin = 'round';
    x.lineWidth = 14; x.strokeStyle = '#111'; x.strokeText(wd, 0, 0);
    x.lineWidth = 6; x.strokeStyle = cols[Math.floor(R() * cols.length)]; x.strokeText(wd, 0, 0);
    const gr = x.createLinearGradient(0, -size, 0, 0);
    gr.addColorStop(0, cols[Math.floor(R() * cols.length)]); gr.addColorStop(1, cols[Math.floor(R() * cols.length)]);
    x.fillStyle = gr; x.fillText(wd, 0, 0);
    x.restore();
  }
  // тэги
  x.font = 'italic 28px Arial'; x.fillStyle = '#111';
  for (let i = 0; i < 10; i++) x.fillText(['xz', 'tg', 'ø', 'msk', 'zp'][i % 5], R() * w, 40 + R() * 200);
  const t = tex(c, { repeat: [1, 1] });
  return t;
}

function makeFacadeTex() {
  // модуль: 1 окно 3м x 2.8м этаж -> 64x64px, текстура 8x8 модулей
  const M = 64, n = 8;
  const c = canvas(M * n, M * n), x = c.getContext('2d');
  const e = canvas(M * n, M * n), ex = e.getContext('2d');
  const R = rng(1234);
  ex.fillStyle = '#000'; ex.fillRect(0, 0, M * n, M * n);
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const ox = i * M, oy = j * M;
    const v = 150 + R() * 20;
    x.fillStyle = `rgb(${v},${v - 3},${v - 8})`; x.fillRect(ox, oy, M, M);
    x.strokeStyle = 'rgba(60,60,60,0.5)'; x.lineWidth = 1.5; x.strokeRect(ox + 0.5, oy + 0.5, M - 1, M - 1);
    // окно
    const lit = R() < 0.22;
    const glass = lit ? `rgb(${200 + R() * 40},${160 + R() * 40},${90 + R() * 40})` : `rgb(${30 + R() * 25},${38 + R() * 25},${45 + R() * 25})`;
    x.fillStyle = '#ddd'; x.fillRect(ox + 14, oy + 14, 36, 34);
    x.fillStyle = glass; x.fillRect(ox + 17, oy + 17, 30, 28);
    x.fillStyle = 'rgba(230,230,230,0.9)'; x.fillRect(ox + 31, oy + 17, 2, 28);
    if (R() < 0.25) { x.fillStyle = 'rgba(120,110,90,0.9)'; x.fillRect(ox + 8, oy + 44, 48, 18); } // балкон
    if (lit) { ex.fillStyle = glass; ex.fillRect(ox + 17, oy + 17, 30, 28); }
    // потёки
    x.fillStyle = 'rgba(50,45,40,0.12)'; x.fillRect(ox + 20 + R() * 20, oy + 48, 3, 16);
  }
  return { map: tex(c), emissiveMap: tex(e) };
}

// Табличка с текстом
export function signTexture(text, { w = 1024, h = 160, bg = '#1d4f91', fg = '#ffffff', font = '700 96px Oswald, Arial Narrow, Arial', border = '#ffffff' } = {}) {
  const c = canvas(w, h), x = c.getContext('2d');
  x.fillStyle = bg; x.fillRect(0, 0, w, h);
  if (border) { x.strokeStyle = border; x.lineWidth = 8; x.strokeRect(10, 10, w - 20, h - 20); }
  x.fillStyle = fg; x.font = font; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText(text, w / 2, h / 2 + 4);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return t;
}
