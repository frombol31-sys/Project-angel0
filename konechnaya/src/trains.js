import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { STATION_SPACING, TRACK_Z, TRACK_DIR, WIRE_Y, BODY_BOTTOM, clamp } from './config.js';
import { canvas, rng } from './util.js';

const KMH = 1 / 3.6;

// Полупрофили кузова [z, y] от низа по центру к центру крыши
const PROF = {
  pass: [[0, 1.05], [1.42, 1.05], [1.56, 1.2], [1.62, 1.55], [1.63, 2.6], [1.6, 3.35], [1.5, 3.85], [1.3, 4.13], [0.9, 4.3], [0, 4.36]],
  loco: [[0, 1.05], [1.5, 1.05], [1.58, 1.25], [1.6, 1.6], [1.6, 3.9], [1.5, 4.18], [1.0, 4.33], [0, 4.36]],
  box: [[0, 1.15], [1.5, 1.15], [1.55, 1.3], [1.55, 3.8], [1.45, 4.0], [0.8, 4.1], [0, 4.12]],
  hopper: [[0, 1.15], [1.5, 1.15], [1.55, 1.3], [1.55, 3.55], [1.5, 3.6], [0, 3.62]],
};

const NOSE = {
  sharp: (t) => [1 - 0.62 * t ** 1.8, 1 - 0.8 * t ** 1.35],
  medium: (t) => [1 - 0.42 * t ** 2, 1 - 0.55 * t ** 1.6],
  round: (t) => [1 - 0.38 * t ** 2.2, 1 - 0.45 * t ** 1.9],
  flat: (t) => [1 - 0.1 * t ** 2, 1 - 0.1 * t ** 2],
};

export const TYPES = {
  elektrichka: {
    name: TR('Электричка'), cars: 8, len: 21.5, gap: 1.2, vmax: 110 * KMH, accel: 0.7, decel: 0.9, dwell: [14, 20],
    stopEvery: 1, mult: 1.0, grip: 1.0, nose: 'flat', noseLen: 1.4, panto: [1, 3, 5], weight: 30, prof: 'pass',
    liv: { base: '#3d7a53', roof: '#77807a', bands: [[1.05, 1.4, '#284f37'], [1.55, 1.66, '#eadcae']], win: [2.25, 3.1, 1.25, 0.75], doors: 'ends', cab: '#c9352a', cabStripe: '#f0c419' },
  },
  lastochka: {
    name: TR('Ласточка'), cars: 5, len: 25.5, gap: 1.0, vmax: 140 * KMH, accel: 0.75, decel: 0.95, dwell: [12, 16],
    stopEvery: 2, mult: 1.7, grip: 1.15, nose: 'round', noseLen: 3.4, panto: [1, 3], weight: 22, prof: 'pass',
    liv: { base: '#e7e9eb', roof: '#a4a9ae', bands: [[1.05, 1.35, '#4d5560'], [1.35, 1.72, '#d3202a']], win: [2.25, 3.1, 1.7, 0.35], doors: 'ends', cab: '#d3202a', winTint: '#20262d' },
  },
  dnipro: {
    name: TR('Днепр Экспресс'), cars: 9, len: 24.5, gap: 1.0, vmax: 170 * KMH, accel: 0.8, decel: 0.9, dwell: [10, 14],
    stopEvery: 3, mult: 2.2, grip: 1.3, nose: 'medium', noseLen: 4.4, panto: [2, 6], weight: 18, prof: 'pass',
    liv: { base: '#f3f3f1', roof: '#b9bcbf', bands: [[1.05, 1.85, '#1f57b5'], [1.9, 2.02, '#f3c623']], win: [2.3, 3.05, 1.45, 0.5], doors: 'one', cab: '#1f57b5' },
  },
  sapsan: {
    name: TR('Сапсан'), cars: 10, len: 25.5, gap: 1.0, vmax: 250 * KMH, accel: 0.95, decel: 0.9, dwell: [35, 45],
    stopEvery: 4, mult: 3.0, grip: 1.6, nose: 'sharp', noseLen: 7.5, panto: [2, 7], weight: 14, prof: 'pass',
    liv: { base: '#f4f5f6', roof: '#c4c8cc', bands: [[1.05, 1.25, '#59616b'], [1.25, 1.62, '#d01e2a'], [3.22, 3.28, '#d01e2a']], win: [2.35, 3.0, 1.05, 0.85], doors: 'one', cab: '#f4f5f6' },
  },
  ivolga: {
    name: TR('Иволга'), cars: 7, len: 24, gap: 1.0, vmax: 160 * KMH, accel: 0.85, decel: 1.0, dwell: [12, 16],
    stopEvery: 1, mult: 1.3, grip: 1.05, nose: 'medium', noseLen: 3.0, panto: [1, 4], weight: 20, prof: 'pass', col: '#9aa5b1',
    liv: { base: '#dfe3e6', roof: '#9aa1a7', bands: [[1.05, 1.35, '#3a4047'], [1.35, 1.6, '#e2312d'], [3.15, 3.22, '#e2312d']], win: [2.25, 3.1, 1.6, 0.4], doors: 'ends', cab: '#e2312d', winTint: '#1d2329' },
  },
  aero: {
    name: TR('Аэроэкспресс'), cars: 6, len: 25, gap: 1.0, vmax: 160 * KMH, accel: 0.9, decel: 1.0, dwell: [9, 12],
    stopEvery: 4, mult: 2.0, grip: 1.2, nose: 'round', noseLen: 3.6, panto: [1, 4], weight: 10, prof: 'pass', col: '#ff5a4a',
    liv: { base: '#d3202a', roof: '#8e9398', bands: [[1.05, 1.3, '#2b2f35'], [1.62, 1.72, '#f4f4f4']], win: [2.3, 3.05, 1.4, 0.55], doors: 'one', cab: '#d3202a', winTint: '#1b2026' },
  },
  strizh: {
    name: TR('Стриж'), cars: 12, len: 14, gap: 0.6, vmax: 200 * KMH, accel: 0.8, decel: 0.9, dwell: [9, 12],
    stopEvery: 3, mult: 2.5, grip: 1.45, nose: 'sharp', noseLen: 5.5, panto: [0], weight: 9, prof: 'pass', col: '#c78bff',
    liv: { base: '#bfc4c9', roof: '#8d9298', bands: [[1.05, 1.5, '#4b2a6b'], [1.5, 1.62, '#d3202a']], win: [2.3, 2.95, 1.0, 0.5], doors: 'one', cab: '#4b2a6b' },
  },
  passenger: {
    name: TR('Пассажирский'), cars: 11, len: 24.5, gap: 1.2, vmax: 120 * KMH, accel: 0.4, decel: 0.7, dwell: [18, 26],
    stopEvery: 2, mult: 1.6, grip: 0.95, nose: 'flat', noseLen: 1.0, panto: [], weight: 14, prof: 'pass', loco: true, col: '#d9a441',
    liv: { base: '#8f2a2a', roof: '#6c7176', bands: [[1.05, 1.45, '#3d4247'], [1.55, 1.63, '#e9e4d8']], win: [2.25, 2.95, 1.1, 0.9], doors: 'ends', cab: '#b72b2b', cabStripe: '#e9e4d8' },
  },
  // состав 23:58: без номера, без огней в окнах. По расписанию не ходит, появляется только по сюжету
  protocol: {
    name: TR('Без номера'), cars: 6, len: 25, gap: 1.0, vmax: 120 * KMH, accel: 0.7, decel: 0.9, dwell: [22, 28],
    stopEvery: 1, mult: 1, grip: 1.1, nose: 'round', noseLen: 3.4, panto: [1, 4], weight: 0, prof: 'pass', col: '#e8ecf0',
    liv: { base: '#15171a', roof: '#2a2e33', bands: [[1.05, 1.2, '#0c0d0f'], [1.62, 1.68, '#e8ecf0']], win: [2.25, 3.1, 1.7, 0.35], doors: 'ends', cab: '#15171a', winTint: '#050607' },
  },
  freight: {
    name: TR('Грузовой'), cars: 18, len: 14.5, gap: 1.1, vmax: 80 * KMH, accel: 0.35, decel: 0.6, dwell: [16, 24],
    stopEvery: 2, mult: 1.3, grip: 0.85, nose: 'flat', noseLen: 1.0, panto: [0, 1], weight: 16, prof: 'freight',
    liv: { base: '#355e3b', roof: '#5d6360', bands: [[1.05, 1.3, '#222'], [1.62, 1.74, '#f0c419'], [1.78, 1.9, '#c32a20']], win: [2.7, 3.4, 1.0, 2.5], doors: 'none', cab: '#355e3b', cabStripe: '#f0c419' },
  },
};

// ---------- геометрия кузова ----------
function ringOf(half) {
  const n = half.length, ring = [];
  for (const p of half) ring.push([-p[0], p[1]]);
  for (let i = n - 2; i >= 0; i--) ring.push([half[i][0], half[i][1]]);
  const vs = [0];
  for (let i = 1; i < ring.length; i++) vs.push(vs[i - 1] + Math.hypot(ring[i][0] - ring[i - 1][0], ring[i][1] - ring[i - 1][1]));
  const tot = vs[vs.length - 1];
  return { ring, vs: vs.map((v) => v / tot) };
}

function sweepBody(half, len, front, back, noseFn, noseLen) {
  const { ring, vs } = ringOf(half);
  const yb = half[0][1];
  const xs = [];
  const nN = 16;
  const a = -len / 2, b = len / 2;
  if (back) for (let i = 0; i < nN; i++) xs.push(a + (noseLen * i) / nN);
  const m0 = back ? a + noseLen : a, m1 = front ? b - noseLen : b;
  const nm = Math.max(1, Math.ceil((m1 - m0) / 2));
  for (let i = 0; i <= nm; i++) xs.push(m0 + ((m1 - m0) * i) / nm);
  if (front) for (let i = 1; i <= nN; i++) xs.push(m1 + (noseLen * i) / nN);
  const pos = [], uv = [], idx = [];
  const R = ring.length;
  for (const x of xs) {
    const tf = front ? clamp((x - (b - noseLen)) / noseLen, 0, 1) : 0;
    const tb = back ? clamp(((a + noseLen) - x) / noseLen, 0, 1) : 0;
    const [sz, sy] = noseFn(Math.max(tf, tb));
    for (let j = 0; j < R; j++) {
      pos.push(x, yb + (ring[j][1] - yb) * sy, ring[j][0] * sz);
      uv.push((x - a) / len, vs[j]);
    }
  }
  for (let s = 0; s < xs.length - 1; s++) {
    for (let j = 0; j < R - 1; j++) {
      const p = s * R + j, p1 = p + 1, q = p + R, q1 = q + 1;
      idx.push(p, p1, q, p1, q1, q);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();

  const cap = (isFront, tipScale) => {
    const [sz, sy] = tipScale;
    const pts = ring.slice(0, -1).map(([z, y]) => new THREE.Vector2(-z * sz, yb + (y - yb) * sy));
    const sg = new THREE.ShapeGeometry(new THREE.Shape(pts));
    sg.rotateY(isFront ? Math.PI / 2 : -Math.PI / 2);
    sg.translate(isFront ? b : a, 0, 0);
    return sg;
  };
  return {
    body: g,
    frontCap: cap(true, front ? noseFn(1) : [1, 1]),
    backCap: cap(false, back ? noseFn(1) : [1, 1]),
  };
}

// ---------- ливрея ----------
function vOfYFactory(half) {
  const { vs } = ringOf(half);
  return (y) => {
    for (let i = 1; i < half.length; i++) {
      const y0 = half[i - 1][1], y1 = half[i][1];
      if (y1 > y0 && y >= y0 && y <= y1) return vs[i - 1] + ((y - y0) / (y1 - y0)) * (vs[i] - vs[i - 1]);
    }
    return y <= half[0][1] ? vs[1] : 0.5;
  };
}

function paintLivery(type, kind, len, half, noseLen) {
  const W = 1024, H = 512;
  const cc = canvas(W, H), ec = canvas(W, H), rc = canvas(W, H);
  const cx = cc.getContext('2d'), ex = ec.getContext('2d'), rx = rc.getContext('2d');
  const vOf = vOfYFactory(half);
  const L = type.liv;
  const R = rng(len * 100 + kind.length);
  const ux = (m) => ((m + len / 2) / len) * W;
  const fill = (ctx, col) => { ctx.fillStyle = col; };
  const rectV = (x0, x1, v0, v1, col, em, ro) => {
    const y0 = (1 - v1) * H, y1 = (1 - v0) * H;
    if (col) { fill(cx, col); cx.fillRect(x0, y0, x1 - x0, y1 - y0); }
    if (em) { fill(ex, em); ex.fillRect(x0, y0, x1 - x0, y1 - y0); }
    if (ro != null) { fill(rx, `rgb(${ro},${ro},${ro})`); rx.fillRect(x0, y0, x1 - x0, y1 - y0); }
  };
  // Прямоугольник на обоих бортах по высоте y
  const rectY = (m0, m1, y0, y1, col, em, ro) => {
    const x0 = ux(m0), x1 = ux(m1);
    const v0 = vOf(y0), v1 = vOf(y1);
    rectV(x0, x1, v0, v1, col, em, ro);
    rectV(x0, x1, 1 - v1, 1 - v0, col, em, ro);
  };
  const headFront = kind === 'head';
  const noseStart = headFront ? len / 2 - noseLen : len / 2;

  fill(cx, L.base); cx.fillRect(0, 0, W, H);
  fill(ex, '#000'); ex.fillRect(0, 0, W, H);
  fill(rx, 'rgb(80,80,80)'); rx.fillRect(0, 0, W, H);
  // крыша и днище
  const vr = vOf(3.95);
  rectV(0, W, vr, 1 - vr, L.roof, null, 150);
  rectV(0, W, 0, vOf(1.15), '#2a2c2e', null, 200);
  rectV(0, W, 1 - vOf(1.15), 1, '#2a2c2e', null, 200);
  for (const [y0, y1, col] of L.bands) rectY(-len / 2, noseStart, y0, y1, col, null, 90);

  // окна
  const [wy0, wy1, ww, ws] = L.win;
  const margin = type.liv.doors === 'ends' ? 2.6 : 1.6;
  const winTint = L.winTint || '#18212a';
  const doorAt = [];
  if (L.doors === 'ends') doorAt.push(-len / 2 + 1.2, len / 2 - 2.6);
  if (L.doors === 'one') doorAt.push(-len / 2 + 1.0);
  const isLoco = kind === 'loco' || kind === 'locoB';
  if (isLoco) {
    // жалюзи машинного отделения
    for (let m = -len / 2 + 3.2; m < len / 2 - 3.2; m += 0.18) rectY(m, m + 0.07, 2.1, 3.3, 'rgba(0,0,0,0.35)', null, 150);
    rectY(len / 2 - 2.6, len / 2 - 1.6, 2.6, 3.4, winTint, '#3b2d18', 15);
  } else if (kind !== 'box' && kind !== 'hopper') {
    for (let m = -len / 2 + margin; m + ww < noseStart - 0.6; m += ww + ws) {
      if (doorAt.some((d) => m + ww > d - 0.2 && m < d + 1.5)) continue;
      rectY(m - 0.05, m + ww + 0.05, wy0 - 0.06, wy1 + 0.06, '#2d3135', null, 120);
      const lit = R() < 0.85;
      rectY(m, m + ww, wy0, wy1, winTint, lit ? '#3a2e1c' : '#050505', 10);
      rectY(m + ww * 0.1, m + ww * 0.9, wy0 + 0.05, wy0 + 0.25, null, lit ? '#584428' : '#050505', null);
    }
    for (const d of doorAt) {
      rectY(d, d + 1.35, 1.3, 3.35, 'rgba(0,0,0,0.25)', null, 100);
      rectY(d + 0.05, d + 1.3, 1.35, 3.3, null, null, 90);
      rectY(d + 0.25, d + 0.6, 2.3, 3.1, winTint, '#3b2d18', 12);
      rectY(d + 0.75, d + 1.1, 2.3, 3.1, winTint, '#3b2d18', 12);
      rectY(d + 0.665, d + 0.685, 1.35, 3.3, '#111', null, 200);
    }
  }
  if (kind === 'box') {
    for (let m = -len / 2 + 0.3; m < len / 2; m += 0.62) rectY(m, m + 0.09, 1.3, 3.8, 'rgba(0,0,0,0.28)', null, 170);
    rectY(-1.5, 1.5, 1.35, 3.6, 'rgba(0,0,0,0.18)', null, 160);
    rectY(-1.45, 1.45, 1.4, 3.55, null, null, 190);
  }

  // кабина
  if (headFront || isLoco) {
    const ns = isLoco ? len / 2 - noseLen : noseStart;
    if (L.cab) rectY(ns - (isLoco ? 0 : 0.3), len / 2, 1.05, 2.35, L.cab, null, 70);
    if (L.cabStripe) rectY(ns, len / 2, 1.9, 2.05, L.cabStripe, null, 70);
    // лобовое стекло: от борта через крышу
    const ws0 = len / 2 - noseLen * (type.nose === 'flat' ? 1.0 : 0.78);
    const ws1 = len / 2 - (type.nose === 'flat' ? 0 : noseLen * 0.06);
    const vw = vOf(type.nose === 'flat' ? 2.6 : 2.45);
    if (type.nose === 'flat') {
      rectV(ux(len / 2 - 1.1), ux(len / 2 - 0.15), vw, vOf(3.4), winTint, '#1a140b', 8);
      rectV(ux(len / 2 - 1.1), ux(len / 2 - 0.15), 1 - vOf(3.4), 1 - vw, winTint, '#1a140b', 8);
    } else {
      cx.fillStyle = '#0e1318'; rx.fillStyle = 'rgb(8,8,8)';
      for (const ctx of [cx, rx]) {
        ctx.beginPath();
        ctx.moveTo(ux(ws0), (1 - vw) * H);
        ctx.lineTo(ux(ws1), (1 - vw - 0.06) * H);
        ctx.lineTo(ux(ws1), vw * H + 0.06 * H);
        ctx.lineTo(ux(ws0), vw * H);
        ctx.closePath(); ctx.fill();
      }
    }
  }
  // --- детали кузова ---
  const passenger = kind !== 'box' && kind !== 'hopper' && kind !== 'tank';
  // швы обшивки: вертикальные стыки листов и водосток под крышей
  for (let m = -len / 2 + 1.1; m < noseStart - 0.4; m += 2.35 + R() * 0.3) {
    if (doorAt.some((d) => m > d - 0.1 && m < d + 1.45)) continue;
    rectY(m, m + 0.025, 1.2, 3.85, 'rgba(0,0,0,0.22)', null, 140);
    rectY(m + 0.025, m + 0.04, 1.2, 3.85, 'rgba(255,255,255,0.06)', null, null);
  }
  rectY(-len / 2, noseStart, 3.8, 3.86, 'rgba(0,0,0,0.35)', null, 160);
  rectY(-len / 2, noseStart, 3.86, 3.9, 'rgba(255,255,255,0.08)', null, null);
  rectY(-len / 2, len / 2, 1.18, 1.22, 'rgba(0,0,0,0.4)', null, 170);
  // заклёпки вдоль нижнего пояса
  for (let m = -len / 2 + 0.3; m < noseStart - 0.2; m += 0.32) rectY(m, m + 0.05, 1.28, 1.32, 'rgba(0,0,0,0.28)', null, 170);
  if (passenger) {
    for (const d of doorAt) {
      // уплотнители и ручки дверей, жёлтая кромка ступени, наклейка «не прислоняться»
      rectY(d - 0.03, d, 1.3, 3.35, '#0b0b0b', null, 220);
      rectY(d + 1.35, d + 1.38, 1.3, 3.35, '#0b0b0b', null, 220);
      rectY(d + 0.5, d + 0.58, 2.0, 2.18, '#b9bcbf', null, 40);
      rectY(d + 0.77, d + 0.85, 2.0, 2.18, '#b9bcbf', null, 40);
      rectY(d - 0.05, d + 1.4, 1.22, 1.3, '#e8b800', null, 120);
      rectY(d + 0.9, d + 1.15, 1.75, 1.95, '#f2f2f2', null, 60);
      rectY(d + 0.93, d + 1.12, 1.78, 1.92, '#d22b2b', null, 60);
      rectY(d - 0.45, d - 0.15, 2.55, 2.75, '#1c5fb8', null, 60); // табличка «вход»
    }
    // ржавые потёки из-под окон
    for (let i = 0; i < 26; i++) {
      const m = -len / 2 + R() * (noseStart + len / 2), y1 = L.win[0] - 0.05, y0 = y1 - 0.4 - R() * 0.9;
      rectY(m, m + 0.02 + R() * 0.04, y0, y1, `rgba(${110 + R() * 40 | 0},${60 + R() * 20 | 0},30,${0.12 + R() * 0.18})`, null, 190);
    }
  }
  // ящики оборудования под кузовом (тень на юбке)
  for (let m = -len / 2 + 2.5; m < len / 2 - 3; m += 3.2 + R() * 2) rectY(m, m + 1.2 + R() * 1.5, 1.05, 1.17, '#151617', null, 210);
  // копоть на крыше
  for (let i = 0; i < 60; i++) {
    const x = R() * W, y = vr * H + R() * (1 - 2 * vr) * H;
    cx.fillStyle = `rgba(25,22,20,${0.04 + R() * 0.08})`; cx.fillRect(x, y, 8 + R() * 40, 2 + R() * 6);
    rx.fillStyle = 'rgba(220,220,220,0.3)'; rx.fillRect(x, y, 8 + R() * 40, 2 + R() * 6);
  }

  // грязь и потёки
  const gr = cx.createLinearGradient(0, 0, 0, H);
  const vb = vOf(1.9);
  gr.addColorStop(0, 'rgba(70,58,44,0.55)'); gr.addColorStop(1 - vb, 'rgba(70,58,44,0)');
  gr.addColorStop(vb, 'rgba(70,58,44,0)'); gr.addColorStop(1, 'rgba(70,58,44,0.55)');
  cx.fillStyle = gr; cx.fillRect(0, 0, W, H);
  for (let i = 0; i < 140; i++) {
    cx.fillStyle = `rgba(60,52,42,${0.03 + R() * 0.07})`;
    const x = R() * W, top = R() < 0.5;
    const v0 = vOf(2 + R() * 1.6);
    if (top) cx.fillRect(x, (1 - v0) * H, 1 + R() * 3, 30 + R() * 80);
    else cx.fillRect(x, v0 * H - 30 - R() * 80, 1 + R() * 3, 30 + R() * 80);
  }
  const mk = (c, srgb) => { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t; };
  return { map: mk(cc, true), emissiveMap: mk(ec, true), roughnessMap: mk(rc, false) };
}

// ---------- кэш ресурсов ----------
const cache = {};
function getCarAsset(typeKey, kind) {
  const key = typeKey + ':' + kind;
  if (cache[key]) return cache[key];
  const type = TYPES[typeKey];
  let half = PROF[type.prof] || PROF.pass;
  let len = type.len, front = false, noseLen = type.noseLen, noseFn = NOSE[type.nose];
  if (kind === 'head') front = true;
  if (kind === 'loco' || kind === 'locoB') { half = PROF.loco; len = 16; front = true; noseFn = NOSE.flat; noseLen = 1.0; }
  if (kind === 'box') half = PROF.box;
  if (kind === 'hopper') half = PROF.hopper;
  const geo = sweepBody(half, len, front, false, noseFn, noseLen);
  const liv = paintLivery(type, kind === 'locoB' ? 'loco' : kind, len, half, noseLen);
  const mat = new THREE.MeshPhysicalMaterial({
    map: liv.map, roughnessMap: liv.roughnessMap, roughness: 1, metalness: 0.15,
    emissive: 0xffffff, emissiveMap: liv.emissiveMap, emissiveIntensity: 0.55, envMapIntensity: 1.2,
    clearcoat: kind === 'box' || kind === 'hopper' ? 0 : 0.7, clearcoatRoughness: 0.3,
  });
  mat.userData.baseRough = 1;
  const capMat = new THREE.MeshStandardMaterial({ color: front ? type.liv.cab || type.liv.base : 0x55595d, roughness: 0.6, metalness: 0.2 });
  const caps = mergeGeometries([geo.frontCap, geo.backCap]);
  const roofY = half[half.length - 1][1];
  cache[key] = { body: geo.body, caps, mat, capMat, len, roofY, noseFn, noseLen, front };
  return cache[key];
}

// дождь: корпус блестит, лак становится зеркальнее (меняются только числа — без перекомпиляции шейдеров)
export function setTrainWet(w) {
  for (const k in cache) { const a = cache[k]; a.mat.roughness = 1 - 0.6 * w; a.mat.clearcoatRoughness = 0.3 - 0.24 * w; }
}

let shared = null;
export const CONE_AMT = { value: 0.12 };
function getShared() {
  if (shared) return shared;
  const mDark = new THREE.MeshStandardMaterial({ color: 0x1f2124, roughness: 0.7, metalness: 0.5 });
  const mWheel = new THREE.MeshStandardMaterial({ color: 0x4a4744, roughness: 0.4, metalness: 0.9 });
  const mPanto = new THREE.MeshStandardMaterial({ color: 0x2f3236, roughness: 0.5, metalness: 0.7 });
  const mCopper = new THREE.MeshStandardMaterial({ color: 0xb87333, roughness: 0.3, metalness: 1 });
  const mHead = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4dd, emissiveIntensity: 8 });
  const mTail = new THREE.MeshStandardMaterial({ color: 0x400000, emissive: 0xff1a0a, emissiveIntensity: 6 });
  const mTank = new THREE.MeshPhysicalMaterial({ color: 0x1b1c1d, roughness: 0.45, metalness: 0.3, clearcoat: 0.4 });
  const mAC = new THREE.MeshStandardMaterial({ color: 0x8b9095, roughness: 0.5, metalness: 0.6 });
  // ореол фар
  const gc = canvas(128, 128), g = gc.getContext('2d');
  const rg = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  rg.addColorStop(0, 'rgba(255,250,235,1)'); rg.addColorStop(0.2, 'rgba(255,240,210,0.5)'); rg.addColorStop(1, 'rgba(255,230,200,0)');
  g.fillStyle = rg; g.fillRect(0, 0, 128, 128);
  const glowTex = new THREE.CanvasTexture(gc);
  const glowW = new THREE.SpriteMaterial({ map: glowTex, color: 0xfff2dc, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });
  const glowR = new THREE.SpriteMaterial({ map: glowTex, color: 0xff2a10, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });

  const frame = mergeGeometries([
    new THREE.BoxGeometry(2.9, 0.32, 2.1).translate(0, 0.82, 0),
    new THREE.CylinderGeometry(0.16, 0.16, 0.5, 8).translate(0.7, 0.75, 1.08),
    new THREE.CylinderGeometry(0.16, 0.16, 0.5, 8).translate(-0.7, 0.75, 1.08),
    new THREE.CylinderGeometry(0.16, 0.16, 0.5, 8).translate(0.7, 0.75, -1.08),
    new THREE.CylinderGeometry(0.16, 0.16, 0.5, 8).translate(-0.7, 0.75, -1.08),
  ]);
  const wheel = new THREE.CylinderGeometry(0.46, 0.46, 0.13, 18).rotateX(Math.PI / 2);
  const skirt = new THREE.BoxGeometry(1, 0.55, 2.9);
  const coupler = mergeGeometries([
    new THREE.BoxGeometry(1.4, 0.22, 0.3).translate(0, 1.0, 0),
    new THREE.CylinderGeometry(0.04, 0.04, 1.3, 6).rotateZ(Math.PI / 2).translate(0, 0.8, 0.45),
    new THREE.CylinderGeometry(0.04, 0.04, 1.3, 6).rotateZ(Math.PI / 2).translate(0, 0.8, -0.45),
    new THREE.CylinderGeometry(0.03, 0.03, 1.1, 6).rotateX(Math.PI / 2).translate(0, 1.35, 0),
  ]);
  const tailbar = mergeGeometries([
    new THREE.CylinderGeometry(0.03, 0.03, 1.1, 6).rotateX(Math.PI / 2).translate(0, 1.35, 0),
    new THREE.CylinderGeometry(0.03, 0.03, 0.5, 6).translate(0, 1.1, 0.55),
    new THREE.CylinderGeometry(0.03, 0.03, 0.5, 6).translate(0, 1.1, -0.55),
    new THREE.BoxGeometry(0.4, 0.06, 0.9).translate(-0.15, 1.02, 0),
  ]);
  const ac = new THREE.BoxGeometry(3.2, 0.32, 1.6);
  const handrail = mergeGeometries([
    new THREE.CylinderGeometry(0.025, 0.025, 2.33, 6).translate(0, 2.585, 0),
    new THREE.BoxGeometry(0.05, 0.05, 0.08).translate(0, 1.44, -0.04),
    new THREE.BoxGeometry(0.05, 0.05, 0.08).translate(0, 3.72, -0.04),
    new THREE.BoxGeometry(0.5, 0.05, 0.25).translate(0, 1.0, 0),
  ]);

  const pantoCache = {};
  const panto = (roofY) => {
    if (pantoCache[roofY]) return pantoCache[roofY];
    const parts = [];
    const bar = (a, b, r) => {
      const d = new THREE.Vector3().subVectors(b, a), L = d.length();
      const c = new THREE.CylinderGeometry(r, r, L, 6);
      c.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()));
      c.translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
      parts.push(c);
    };
    parts.push(new THREE.BoxGeometry(1.6, 0.12, 1.1).translate(0, roofY + 0.25, 0));
    for (const [x, z] of [[-0.7, 0.45], [0.7, 0.45], [-0.7, -0.45], [0.7, -0.45]]) parts.push(new THREE.CylinderGeometry(0.06, 0.08, 0.2, 8).translate(x, roofY + 0.1, z));
    const top = WIRE_Y - 0.06, mid = (roofY + top) / 2 + 0.15;
    for (const z of [-0.35, 0.35]) {
      bar(new THREE.Vector3(-0.7, roofY + 0.3, z), new THREE.Vector3(0.55, mid, z * 0.6), 0.035);
      bar(new THREE.Vector3(0.55, mid, z * 0.6), new THREE.Vector3(-0.1, top, 0), 0.03);
    }
    bar(new THREE.Vector3(-0.7, roofY + 0.3, 0), new THREE.Vector3(0.45, mid - 0.2, 0), 0.025);
    const g = mergeGeometries(parts);
    const head = new THREE.BoxGeometry(0.22, 0.05, 1.9).translate(-0.1, top, 0);
    pantoCache[roofY] = { g, head };
    return pantoCache[roofY];
  };
  const cone = new THREE.ConeGeometry(5.5, 55, 28, 1, true).rotateZ(Math.PI / 2).translate(27.5, 0, 0).rotateZ(-0.035);
  const mCone = new THREE.ShaderMaterial({
    uniforms: { uAmt: CONE_AMT }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ vUv=uv; vec4 mv = modelViewMatrix*vec4(position,1.); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform float uAmt; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ float f = pow(abs(dot(vN,vV)), 1.5); float a = pow(vUv.y, 2.2) * f * uAmt; gl_FragColor = vec4(vec3(1.0,0.96,0.88)*a, a); }`,
  });
  shared = { cone, mCone, mDark, mWheel, mPanto, mCopper, mHead, mTail, mTank, mAC, glowW, glowR, frame, wheel, skirt, coupler, tailbar, ac, panto, handrail };
  return shared;
}

// ---------- поезд ----------
const own = (g) => { g.userData.own = true; return g; };
let NEXT_ID = 1;
export class Train {
  constructor(typeKey, track, x, scene, seed = Math.random() * 1e9) {
    this.id = NEXT_ID++;
    this.seed = seed;
    this.typeKey = typeKey;
    this.type = TYPES[typeKey];
    this.track = track;
    this.dir = TRACK_DIR[track];
    this.z = TRACK_Z[track];
    this.x = x;
    this.v = 0;
    this.state = 'run';
    this.dwell = 0;
    this.scene = scene;
    this.flags = {};
    const R = rng(seed);
    this.group = new THREE.Group();
    this.group.position.set(x, 0, this.z);
    this.group.rotation.y = this.dir > 0 ? 0 : Math.PI;
    const S = getShared();

    // состав
    const t = this.type;
    const kinds = [];
    if (t.loco) {
      kinds.push('loco');
      for (let i = 1; i < t.cars; i++) kinds.push('mid');
    } else if (typeKey === 'freight') {
      kinds.push('loco', 'locoB');
      for (let i = 0; i < t.cars - 2; i++) kinds.push(['box', 'tank', 'hopper', 'box'][Math.floor(R() * 4)]);
    } else {
      for (let i = 0; i < t.cars; i++) kinds.push(i === 0 ? 'head' : i === t.cars - 1 ? 'tail' : 'mid');
    }
    this.cars = [];
    let off = 0;
    const frames = [], wheels = [], skirts = [], couplers = [], tailbars = [], acs = [], rails = [];
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3();
    const pushM = (arr, x, y, z, sx = 1, sy = 1, sz = 1, ry = 0) => {
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry);
      arr.push(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), q, sv.set(sx, sy, sz).clone()));
    };
    kinds.forEach((kind, i) => {
      let assetKind = kind === 'tail' ? 'head' : kind;
      if (kind === 'locoB') assetKind = 'loco';
      let len, roofY, halfW = 1.6;
      let mesh;
      if (kind === 'tank') {
        len = t.len; roofY = 3.95; halfW = 1.45;
        mesh = new THREE.Group();
        const tank = new THREE.Mesh(own(new THREE.CylinderGeometry(1.45, 1.45, len - 2.2, 24).rotateZ(Math.PI / 2)), S.mTank);
        tank.position.y = 2.5; mesh.add(tank);
        for (const sx of [-1, 1]) {
          const capS = new THREE.Mesh(own(new THREE.SphereGeometry(1.45, 20, 12, 0, Math.PI * 2, 0, Math.PI / 2).rotateZ(-sx * Math.PI / 2)), S.mTank);
          capS.scale.set(0.45, 1, 1); capS.position.set(sx * (len / 2 - 1.1), 2.5, 0);
          mesh.add(capS);
        }
        const dome = new THREE.Mesh(own(new THREE.CylinderGeometry(0.45, 0.5, 0.35, 16)), S.mTank);
        dome.position.set(0, 3.95, 0); mesh.add(dome);
        const fr = new THREE.Mesh(own(new THREE.BoxGeometry(len - 0.6, 0.35, 2.6)), S.mDark);
        fr.position.y = 1.05; mesh.add(fr);
        mesh.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      } else {
        const A = getCarAsset(typeKey, assetKind);
        len = A.len; roofY = A.roofY;
        mesh = new THREE.Group();
        const body = new THREE.Mesh(A.body, A.mat);
        body.castShadow = true; body.receiveShadow = true;
        const caps = new THREE.Mesh(A.caps, A.capMat);
        mesh.add(body, caps);
        if (kind === 'tail' || kind === 'locoB') mesh.rotation.y = Math.PI;
        if (A.front) {
          // фары
          const isFront = kind === 'head' || kind === 'loco';
          const [sz, sy] = A.noseFn(0.93);
          const lx = len / 2 - A.noseLen * 0.07;
          for (const s of [-1, 1]) {
            const l = new THREE.Mesh(own(new THREE.SphereGeometry(0.11, 10, 8)), isFront ? S.mHead : S.mTail);
            l.position.set(lx, 1.05 + 0.6 * sy, s * 0.95 * sz);
            mesh.add(l);
            const gl = new THREE.Sprite(isFront ? S.glowW : S.glowR);
            gl.scale.setScalar(isFront ? 2.4 : 1.2);
            gl.position.copy(l.position).x += 0.15;
            mesh.add(gl);
          }
          if (isFront) {
            const top = new THREE.Mesh(own(new THREE.SphereGeometry(0.1, 10, 8)), S.mHead);
            top.position.set(lx - 0.1, 1.05 + 2.3 * A.noseFn(0.85)[1], 0);
            mesh.add(top);
            const cone = new THREE.Mesh(S.cone, S.mCone);
            cone.position.set(lx + 0.1, 1.05 + 0.6 * sy, 0);
            mesh.add(cone);
          }
        }
      }
      const center = off + len / 2;
      mesh.position.x = -center;
      this.group.add(mesh);
      // тележки
      const bo = len / 2 - (kind === 'tank' || kind === 'box' || kind === 'hopper' ? 2.0 : 3.0);
      for (const bx of [-bo, bo]) {
        pushM(frames, -center + bx, 0, 0);
        for (const ax of [-1.25, 1.25]) for (const az of [-0.76, 0.76]) pushM(wheels, -center + bx + ax, 1.04, az);
      }
      if (kind !== 'tank') pushM(skirts, -center, 0.95, 0, len - 7.5, 1, 1);
      if (i < kinds.length - 1) pushM(couplers, -(off + len + t.gap / 2), 0, 0);
      else pushM(tailbars, -(off + len + 0.3), 0, 0);
      if (kind === 'mid' || kind === 'head' || kind === 'tail') pushM(acs, -center + (kind === 'head' ? -3 : 0), roofY + 0.12, 0);
      // поручни у дверей / лестницы
      for (const ex of [-1, 1]) for (const sz of [-1, 1]) pushM(rails, -center + ex * (len / 2 - 1.0), 0, sz * (halfW + 0.06));
      const panto = [];
      const hasPanto = typeKey === 'freight' || t.loco ? (kind === 'loco' || kind === 'locoB') : t.panto.includes(i);
      if (hasPanto) {
        const P = S.panto(roofY);
        const px = kind === 'locoB' ? len * 0.25 : -len * 0.25;
        const pm = new THREE.Mesh(P.g, S.mPanto);
        const ph = new THREE.Mesh(P.head, S.mCopper);
        pm.position.x = ph.position.x = -center + px;
        pm.castShadow = true;
        this.group.add(pm, ph);
        panto.push(px);
      }
      this.cars.push({ kind, len, off: center, roofY, halfW, panto });
      off += len + t.gap;
    });
    this.length = off - t.gap;

    const instAdd = (geo, mat, list, shadow = true) => {
      if (!list.length) return;
      const im = new THREE.InstancedMesh(geo, mat, list.length);
      list.forEach((m, i) => im.setMatrixAt(i, m));
      im.castShadow = shadow; im.receiveShadow = true;
      im.computeBoundingSphere();
      this.group.add(im);
    };
    instAdd(S.frame, S.mDark, frames);
    instAdd(S.wheel, S.mWheel, wheels, false);
    instAdd(S.skirt, S.mDark, skirts, false);
    instAdd(S.coupler, S.mDark, couplers);
    instAdd(S.tailbar, S.mWheel, tailbars);
    instAdd(S.ac, S.mAC, acs);
    instAdd(S.handrail, S.mWheel, rails, false);

    scene.add(this.group);
  }

  dispose() {
    this.scene.remove(this.group);
    this.group.traverse((o) => {
      if (o.isInstancedMesh) o.dispose();
      if (o.isMesh && o.geometry && o.geometry.userData.own) o.geometry.dispose();
    });
  }

  carCenterX(i) { return this.x - this.dir * this.cars[i].off; }
  worldXFromOff(off) { return this.x - this.dir * off; }
  offFromWorldX(x) { return (this.x - x) * this.dir; }
  tailX() { return this.x - this.dir * this.length; }
  velX() { return this.v * this.dir; }

  isStop(i) { const e = this.type.stopEvery; return ((i % e) + e) % e === 0; }
  stopX(i) { return i * STATION_SPACING + this.dir * this.length / 2; }

  // ближайшая станция остановки впереди (по голове)
  findNextStop(fromX) {
    const S = STATION_SPACING;
    let i = this.dir > 0 ? Math.floor((fromX - this.length / 2) / S) + 1 : Math.ceil((fromX + this.length / 2) / S) - 1;
    for (let k = 0; k < 20; k++, i += this.dir) {
      if (this.isStop(i) && (this.stopX(i) - fromX) * this.dir > 1) return i;
    }
    return i;
  }

  // все точки зацепа: off — расстояние от головы, side — мировая сторона (-1/0/1)
  attachPoints() {
    const pts = [];
    this.cars.forEach((c, i) => {
      for (const e of [-1, 1]) {
        for (const side of [-1, 1]) pts.push({ off: c.off + e * (c.len / 2 - 1.0), side, kind: 'side', car: i });
      }
      if (i < this.cars.length - 1) pts.push({ off: c.off + c.len / 2 + this.type.gap / 2, side: 0, kind: 'coupler', car: i });
      else pts.push({ off: c.off + c.len / 2 + 0.45, side: 0, kind: 'tail', car: i });
    });
    return pts;
  }

  attachWorld(p, out) {
    const c = this.cars[p.car];
    out.x = this.worldXFromOff(p.off);
    out.z = this.z + p.side * (c.halfW + 0.34);
    out.y = p.side === 0 ? 1.12 : 1.0;
    return out;
  }

  // отрезок, за который реально может схватиться кисть: вертикальный поручень у двери
  // или поперечная ручка на торце вагона
  grabSeg(p, a, b) {
    const c = this.cars[p.car];
    const x = this.worldXFromOff(p.off);
    if (p.side !== 0) {
      const z = this.z + p.side * (c.halfW + 0.06);
      a.set(x, 1.42, z); b.set(x, Math.min(3.72, c.roofY - 0.25), z);
    } else {
      a.set(x, 1.35, this.z - 0.55); b.set(x, 1.35, this.z + 0.55);
    }
  }

  // край крыши вагона с нужной стороны — за него хватаются, чтобы залезть наверх
  roofEdge(car, side, a, b) {
    const c = this.cars[car], cx = this.carCenterX(car), z = this.z + side * (c.halfW - 0.04);
    a.set(cx - c.len / 2 + 0.6, c.roofY, z); b.set(cx + c.len / 2 - 0.6, c.roofY, z);
  }

  update(dt, trains) {
    const t = this.type;
    if (this.state === 'dwell') {
      this.v = 0;
      this.dwell -= dt;
      if (this.dwell <= 0) {
        this.state = 'run';
        this.stopIdx = this.findNextStop(this.x + this.dir * 5);
        this.flags.departed = true;
      }
    } else {
      if (this.stopIdx == null) this.stopIdx = this.findNextStop(this.x);
      const sx = this.stopX(this.stopIdx);
      const dist = (sx - this.x) * this.dir;
      let lim = dist;
      for (const o of trains) {
        if (o === this || o.track !== this.track) continue;
        // впереди по ходу (сравниваем головы) — держим дистанцию, даже если уже наехали
        if ((o.x - this.x) * this.dir <= 0) continue;
        const gap = (o.tailX() - this.x) * this.dir;
        lim = Math.min(lim, gap - 40);
      }
      const vAllowed = Math.sqrt(2 * t.decel * Math.max(0, lim));
      let target = Math.min(t.vmax, vAllowed);
      if (lim > 0.5) target = Math.max(target, 0.9);
      if (this.v < target) this.v = Math.min(target, this.v + t.accel * dt);
      else this.v = Math.max(target, this.v - t.decel * 1.8 * dt);
      if (dist < 0.6 && this.v < 1.2) {
        this.state = 'dwell';
        this.v = 0;
        this.x = sx;
        this.dwell = t.dwell[0] + Math.random() * (t.dwell[1] - t.dwell[0]);
        this.flags.arrived = true;
      }
    }
    this.x += this.v * this.dir * dt;
    this.group.position.x = this.x;
  }
}

export class TrainManager {
  static prefix = 0; // у каждого игрока свой диапазон номеров поездов, чтобы после смены хоста не было совпадений
  constructor(scene) {
    this.scene = scene;
    this.trains = [];
    this.spawnTimer = [0, 4];
  }

  pickType() {
    // ночью пригородные электрички и «Ласточки» не ходят
    const keys = Object.keys(TYPES).filter((k) => TYPES[k].weight > 0).filter((k) => !this.noCommuter || !['elektrichka', 'lastochka', 'ivolga', 'aero'].includes(k));
    let tot = 0; for (const k of keys) tot += TYPES[k].weight;
    let r = Math.random() * tot;
    for (const k of keys) { r -= TYPES[k].weight; if (r <= 0) return k; }
    return 'elektrichka';
  }

  // длина состава без постройки модели
  static lengthOf(typeKey) {
    const ty = TYPES[typeKey];
    if (ty.loco) return 16 + (ty.cars - 1) * ty.len + (ty.cars - 1) * ty.gap;
    if (typeKey === 'freight') return 32 + (ty.cars - 2) * ty.len + (ty.cars - 1) * ty.gap;
    return ty.cars * (ty.len + ty.gap) - ty.gap;
  }
  // свободен ли отрезок пути (с запасом)
  isFree(track, a, b, margin = 60, except = null) {
    const lo = Math.min(a, b) - margin, hi = Math.max(a, b) + margin;
    return this.trains.every((t) => t === except || t.track !== track || Math.max(t.x, t.tailX()) < lo || Math.min(t.x, t.tailX()) > hi);
  }
  // отрезок, который займёт состав с головой в headX
  spanFree(typeKey, track, headX, margin = 60) { return this.isFree(track, headX, headX - TRACK_DIR[track] * TrainManager.lengthOf(typeKey), margin); }

  spawnAtStation(typeKey, track, stationIdx, dwell = 25) {
    const head = stationIdx * STATION_SPACING + TRACK_DIR[track] * TrainManager.lengthOf(typeKey) / 2;
    if (!this.spanFree(typeKey, track, head, 40)) return null; // путь у платформы занят
    const tr = new Train(typeKey, track, 0, this.scene);
    tr.x = tr.stopX(stationIdx);
    tr.group.position.x = tr.x;
    tr.state = 'dwell';
    tr.dwell = dwell;
    tr.stopIdx = stationIdx;
    this.trains.push(tr);
    return tr;
  }

  // заскриптованный приезд: состав приходит на станцию и встаёт там, даже если по расписанию её проезжает
  scriptArrival(typeKey, stationIdx, px) {
    let best = null;
    const len = TrainManager.lengthOf(typeKey);
    for (const track of [0, 1]) {
      const dir = TRACK_DIR[track];
      const sx = stationIdx * STATION_SPACING + dir * len / 2;
      // ищем свободное место для появления: чем ближе, тем лучше; на подходе к платформе никого — плюс
      for (const back of [1100, 1500, 2000, 2600]) {
        const from = sx - dir * back;
        if (!this.spanFree(typeKey, track, from, 80)) continue;
        const clearRun = this.isFree(track, from, sx, 0);
        const cost = back + (clearRun ? 0 : 1500) + Math.random();
        if (!best || cost < best.cost) best = { track, from, cost };
        break;
      }
    }
    if (!best) return null; // оба пути забиты — попробуем позже
    // кто стоит у этой платформы на нашем пути — отправляется, освобождая место
    for (const t of this.trains) if (t.track === best.track && t.state === 'dwell' && Math.abs(t.x - t.stopX(stationIdx)) < 5) t.dwell = Math.min(t.dwell, 3);
    const tr = new Train(typeKey, best.track, best.from, this.scene);
    tr.v = this.isFree(best.track, best.from, best.from + TRACK_DIR[best.track] * 400, 0) ? 34 : 15; tr.stopIdx = stationIdx; tr.scripted = true;
    this.trains.push(tr);
    return tr;
  }

  // страховка: два состава на одном пути не могут пересекаться. Задний отводим назад и останавливаем.
  // --- мультиплеер: снимок у хоста и применение у гостя ---
  // сетевой номер поезда: у хоста — свой, у гостя — номер, присланный хостом
  static nid(t) { return t.netId ?? TrainManager.prefix + t.id; }
  clearAll() { for (const t of this.trains) t.dispose(); this.trains.length = 0; }
  snapshot() {
    return this.trains.map((t) => [TrainManager.nid(t), t.typeKey, t.track, Math.round(t.x * 100) / 100, Math.round(t.v * 100) / 100,
      t.state === 'dwell' ? 1 : 0, Math.round(t.dwell * 10) / 10, t.stopIdx ?? null, Math.floor(t.seed)]);
  }
  applySnapshot(list, lag = 0) {
    const seen = new Set();
    for (const [id, typeKey, track, x, v, dwell, dw, stopIdx, seed] of list) {
      if (!TYPES[typeKey] || (track !== 0 && track !== 1)) continue;
      seen.add(id);
      let t = this.trains.find((q) => TrainManager.nid(q) === id);
      const hx = x + (dwell ? 0 : v * TRACK_DIR[track] * lag); // где поезд хоста сейчас, с учётом задержки
      if (!t) {
        t = new Train(typeKey, track, hx, this.scene, seed);
        t.netId = id; this.trains.push(t);
      }
      const err = hx - t.x;
      // мелкое расхождение догоняем плавно, крупное — сразу
      if (Math.abs(err) > 25) t.x = hx; else t.x += err * 0.35;
      t.group.position.x = t.x;
      if (dwell && t.state !== 'dwell') { t.flags.arrived = true; }
      if (!dwell && t.state === 'dwell') t.flags.departed = true;
      t.v = v; t.state = dwell ? 'dwell' : 'run'; t.dwell = dw; t.stopIdx = stopIdx;
    }
    for (let i = this.trains.length - 1; i >= 0; i--) {
      const t = this.trains[i];
      if (!seen.has(TrainManager.nid(t)) && !t.ridden) { t.dispose(); this.trains.splice(i, 1); }
    }
  }

  separate() {
    const L = this.trains;
    for (let i = 0; i < L.length; i++) for (let j = 0; j < L.length; j++) {
      const a = L[i], b = L[j];
      if (i === j || a.track !== b.track || (b.x - a.x) * a.dir <= 0) continue; // b впереди a
      const gap = (b.tailX() - a.x) * a.dir;
      if (gap >= 8) continue;
      a.x -= a.dir * (8 - gap); a.group.position.x = a.x;
      a.v = Math.min(a.v, b.v);
      this.overlaps = (this.overlaps || 0) + 1;
    }
  }

  update(dt, px, carrier) {
    for (const t of this.trains) t.update(dt, this.trains);
    this.separate();
    // в мультиплеере у гостя поезда ведёт хост: появление и удаление — только по его снимкам
    if (this.remote) return;
    const xs = [px, ...(this.others || [])];
    // удаление далёких (от всех игроков в комнате)
    for (let i = this.trains.length - 1; i >= 0; i--) {
      const t = this.trains[i];
      const d = Math.min(...xs.map((x) => Math.min(Math.abs(t.x - x), Math.abs(t.tailX() - x))));
      if (t !== carrier && !t.ridden && d > 7500) { t.dispose(); this.trains.splice(i, 1); }
    }
    // поезда появляются по очереди возле каждого игрока
    this.spawnFor = ((this.spawnFor || 0) + 1) % xs.length;
    px = xs[this.spawnFor];
    // появление новых
    for (let track = 0; track < 2; track++) {
      this.spawnTimer[track] -= dt;
      const onTrack = this.trains.filter((t) => t.track === track);
      if (this.spawnTimer[track] > 0 || onTrack.length >= 3 * xs.length) continue;
      const dir = TRACK_DIR[track];
      const sx = px - dir * (2300 + Math.random() * 1200);
      const type = this.pickType();
      const clear = onTrack.every((t) => Math.abs(t.x - sx) > 1800 && Math.abs(t.tailX() - sx) > 1800) && this.spanFree(type, track, sx, 400)
        && onTrack.filter((t) => Math.abs(t.x - px) < 7500).length < 3;
      if (!clear) { this.spawnTimer[track] = 3; continue; }
      const tr = new Train(type, track, sx, this.scene);
      tr.v = tr.type.vmax * 0.7;
      tr.stopIdx = tr.findNextStop(sx);
      this.trains.push(tr);
      this.spawnTimer[track] = 14 + Math.random() * 18;
    }
  }
}
