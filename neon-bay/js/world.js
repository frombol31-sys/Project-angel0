// Город Неон-Бэй: генерация, коллизии, лучи, карта.
import { THREE, scene, sr, srnd, spick, clamp, lerp, waterMat, nightHooks } from './core.js';
import { RoundedBoxGeometry } from '../vendor/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from '../vendor/jsm/utils/BufferGeometryUtils.js';

export const N = 10, B = 64, HR = 8, SIZE = N * B;
export const LAND = { x0: -34, x1: SIZE + 96, z0: -34, z1: SIZE + 34 };
export const BEACH_X0 = SIZE + HR;

export function districtOf(x, z) {
  if (x > SIZE + HR - 1) return 'Коралловый пляж';
  if (x < -HR || z < -HR || z > SIZE + HR) return 'Побережье';
  const i = Math.floor(x / B), j = Math.floor(z / B);
  if (i >= 7) return 'Бульвар Фламинго';
  if (i <= 3 && j <= 3) return 'Даунтаун';
  if (i <= 3) return 'Порт Мангров';
  if (j <= 4) return 'Старый квартал';
  return 'Пальмовые холмы';
}

export const ramps = [];
export function groundH(x, z) {
  let g = 0;
  const i = Math.floor(x / B), j = Math.floor(z / B);
  if (i >= 0 && j >= 0 && i < N && j < N) {
    const lx = x - i * B, lz = z - j * B;
    if (lx > HR && lx < B - HR && lz > HR && lz < B - HR) g = 0.2;
  }
  for (const r of ramps) {
    const dx = x - r.x, dz = z - r.z;
    if (dx * dx + dz * dz > r.R2) continue;
    const lx = dx * r.c - dz * r.s, lz = dx * r.s + dz * r.c;
    if (Math.abs(lx) < r.W / 2 && Math.abs(lz) < r.L / 2) g = Math.max(g, r.base + (r.H * (lz + r.L / 2)) / r.L);
  }
  return g;
}

// ---------- коллайдеры (сетка) ----------
const CS = 32;
const cells = new Map();
let qstamp = 0;
const ck = (cx, cz) => (cx + 50) * 1000 + (cz + 50);
function addCol(c) {
  c.s = 0;
  for (let cx = Math.floor(c.minX / CS); cx <= Math.floor(c.maxX / CS); cx++)
    for (let cz = Math.floor(c.minZ / CS); cz <= Math.floor(c.maxZ / CS); cz++) {
      const k = ck(cx, cz); let a = cells.get(k); if (!a) cells.set(k, (a = [])); a.push(c);
    }
}
export function addBoxCol(minX, maxX, minZ, maxZ, h) { addCol({ box: true, minX, maxX, minZ, maxZ, h }); }
export function addCircCol(x, z, r, h = 6) { addCol({ box: false, x, z, r, h, minX: x - r, maxX: x + r, minZ: z - r, maxZ: z + r }); }
const qbuf = [];
function query(minX, maxX, minZ, maxZ) {
  qstamp++; qbuf.length = 0;
  for (let cx = Math.floor(minX / CS); cx <= Math.floor(maxX / CS); cx++)
    for (let cz = Math.floor(minZ / CS); cz <= Math.floor(maxZ / CS); cz++) {
      const a = cells.get(ck(cx, cz)); if (!a) continue;
      for (const c of a) if (c.s !== qstamp) { c.s = qstamp; qbuf.push(c); }
    }
  return qbuf;
}

// Выталкивает круг o{x,z} радиуса r из препятствий. Возвращает true при касании.
export function resolveCircle(o, r) {
  let hit = false;
  for (const c of query(o.x - r, o.x + r, o.z - r, o.z + r)) {
    if (c.box) {
      const cx = clamp(o.x, c.minX, c.maxX), cz = clamp(o.z, c.minZ, c.maxZ);
      const dx = o.x - cx, dz = o.z - cz, d2 = dx * dx + dz * dz;
      if (d2 >= r * r) continue;
      hit = true;
      if (d2 > 1e-8) { const d = Math.sqrt(d2); o.x = cx + (dx / d) * r; o.z = cz + (dz / d) * r; }
      else {
        const l = o.x - c.minX, rr = c.maxX - o.x, t = o.z - c.minZ, b = c.maxZ - o.z, m = Math.min(l, rr, t, b);
        if (m === l) o.x = c.minX - r; else if (m === rr) o.x = c.maxX + r; else if (m === t) o.z = c.minZ - r; else o.z = c.maxZ + r;
      }
    } else {
      const dx = o.x - c.x, dz = o.z - c.z, d = Math.hypot(dx, dz), R = c.r + r;
      if (d < R && d > 1e-6) { hit = true; o.x = c.x + (dx / d) * R; o.z = c.z + (dz / d) * R; }
    }
  }
  if (o.x < LAND.x0 + r) { o.x = LAND.x0 + r; hit = true; }
  if (o.x > LAND.x1 - r) { o.x = LAND.x1 - r; hit = true; }
  if (o.z < LAND.z0 + r) { o.z = LAND.z0 + r; hit = true; }
  if (o.z > LAND.z1 - r) { o.z = LAND.z1 - r; hit = true; }
  return hit;
}

export function insideSolid(x, y, z) {
  if (y < 0.05) return true;
  for (const c of query(x, x, z, z)) {
    if (y > c.h) continue;
    if (c.box) { if (x > c.minX && x < c.maxX && z > c.minZ && z < c.maxZ) return true; }
    else if (Math.hypot(x - c.x, z - c.z) < c.r) return true;
  }
  return false;
}

export function rayAABB(ox, oy, oz, dx, dy, dz, x0, y0, z0, x1, y1, z1) {
  let tmin = 0, tmax = Infinity, t1, t2;
  if (Math.abs(dx) < 1e-9) { if (ox < x0 || ox > x1) return -1; }
  else { t1 = (x0 - ox) / dx; t2 = (x1 - ox) / dx; if (t1 > t2) [t1, t2] = [t2, t1]; tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) return -1; }
  if (Math.abs(dy) < 1e-9) { if (oy < y0 || oy > y1) return -1; }
  else { t1 = (y0 - oy) / dy; t2 = (y1 - oy) / dy; if (t1 > t2) [t1, t2] = [t2, t1]; tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) return -1; }
  if (Math.abs(dz) < 1e-9) { if (oz < z0 || oz > z1) return -1; }
  else { t1 = (z0 - oz) / dz; t2 = (z1 - oz) / dz; if (t1 > t2) [t1, t2] = [t2, t1]; tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) return -1; }
  return tmin;
}

// Расстояние до ближайшей стены/земли вдоль луча (или maxT).
export function rayWorld(ox, oy, oz, dx, dy, dz, maxT) {
  let best = maxT;
  if (dy < -1e-5) { const t = -oy / dy; if (t < best) best = t; }
  const ex = ox + dx * best, ez = oz + dz * best;
  for (const c of query(Math.min(ox, ex), Math.max(ox, ex), Math.min(oz, ez), Math.max(oz, ez))) {
    const t = c.box
      ? rayAABB(ox, oy, oz, dx, dy, dz, c.minX, 0, c.minZ, c.maxX, c.h, c.maxZ)
      : rayAABB(ox, oy, oz, dx, dy, dz, c.x - c.r * 0.7, 0, c.z - c.r * 0.7, c.x + c.r * 0.7, c.h, c.z + c.r * 0.7);
    if (t >= 0 && t < best) best = t;
  }
  return best;
}

// ---------- текстуры ----------
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
const winMap = canvasTex(512, 512, (g) => {
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, 512, 512);
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const X = x * 64, Y = y * 64;
    g.fillStyle = '#e4e2ea'; g.fillRect(X, Y + 58, 64, 6);
    const gr = g.createLinearGradient(0, Y + 12, 0, Y + 52);
    gr.addColorStop(0, '#6d7fa6'); gr.addColorStop(1, '#232c45');
    g.fillStyle = gr; g.fillRect(X + 12, Y + 12, 40, 40);
    g.fillStyle = '#d9d9e2'; g.fillRect(X + 31, Y + 12, 2, 40);
  }
});
const pbrMap = (win, wall) => canvasTex(512, 512, (g) => {
  g.fillStyle = wall; g.fillRect(0, 0, 512, 512);
  g.fillStyle = win;
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) g.fillRect(x * 64 + 12, y * 64 + 12, 40, 40);
});
const winRough = pbrMap('#141414', '#d6d6d6'), winMetal = pbrMap('#e0e0e0', '#000000');
for (const t of [winRough, winMetal]) t.colorSpace = THREE.NoColorSpace;
const winEmi = [0, 1].map(() => canvasTex(512, 512, (g) => {
  g.fillStyle = '#000'; g.fillRect(0, 0, 512, 512);
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    if (srnd() > 0.3) continue;
    g.fillStyle = spick(['#ffcf7a', '#ffd99a', '#ffb070', '#9fe8ff', '#ff9fd6']);
    g.fillRect(x * 64 + 12, y * 64 + 12, 40, 40);
  }
}));
function boxGeo(w, h, d) {
  const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv;
  for (let f = 0; f < 6; f++) {
    const fw = f < 2 ? d : w;
    for (let k = 0; k < 4; k++) {
      const i = f * 4 + k;
      if (f === 2 || f === 3) uv.setXY(i, 0.01, 0.01);
      else uv.setXY(i, (uv.getX(i) * fw) / 32, (uv.getY(i) * h) / 32);
    }
  }
  return g;
}

// ---------- материалы ----------
const mats = new Map();
function wallMat(hex, v) {
  const k = hex + v; let m = mats.get(k);
  if (!m) {
    mats.set(k, (m = new THREE.MeshStandardMaterial({ color: hex, map: winMap, emissive: '#ffffff', emissiveMap: winEmi[v], emissiveIntensity: 0.85, roughness: 1, metalness: 1, roughnessMap: winRough, metalnessMap: winMetal })));
    nightHooks.push((n) => { m.emissiveIntensity = lerp(0.06, 0.75, n); });
  }
  return m;
}
function flat(hex, rough = 0.85) {
  const k = 'f' + hex; let m = mats.get(k);
  if (!m) mats.set(k, (m = new THREE.MeshStandardMaterial({ color: hex, roughness: rough })));
  return m;
}
function glow(hex, mul = 2.6) {
  const k = 'g' + hex + mul; let m = mats.get(k);
  if (!m) {
    const base = new THREE.Color(hex);
    mats.set(k, (m = new THREE.MeshBasicMaterial({ color: base.clone().multiplyScalar(mul), fog: true })));
    nightHooks.push((n) => m.color.copy(base).multiplyScalar(mul * lerp(0.55, 1, n)));
  }
  return m;
}
const signMats = new Map();
function signMat(word, col) {
  const k = word + col; let m = signMats.get(k);
  if (!m) {
    const t = canvasTex(512, 128, (g) => {
      g.font = 'bold 84px "Russo One", Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.shadowColor = col; g.shadowBlur = 22; g.fillStyle = col; g.fillText(word, 256, 68);
      g.shadowBlur = 0; g.globalAlpha = 0.8; g.fillStyle = '#ffffff'; g.fillText(word, 256, 68);
    });
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    signMats.set(k, (m = new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, color: new THREE.Color(2.4, 2.4, 2.4), side: THREE.DoubleSide })));
    const mm = m; nightHooks.push((n) => mm.color.setScalar(lerp(1.3, 2.4, n)));
  }
  return m;
}

// ---------- асфальт, тротуар, песок ----------
function noiseCanvas(size, draw) {
  return canvasTex(size, size, (g) => {
    const img = g.createImageData(size, size);
    for (let i = 0; i < size * size; i++) { const v = draw(i % size, Math.floor(i / size)); img.data[i * 4] = v[0]; img.data[i * 4 + 1] = v[1]; img.data[i * 4 + 2] = v[2]; img.data[i * 4 + 3] = 255; }
    g.putImageData(img, 0, 0);
  });
}
const vn = (() => { const P = new Float32Array(64 * 64).map(() => Math.random()); return (x, y) => {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, sx = xf * xf * (3 - 2 * xf), sy = yf * yf * (3 - 2 * yf);
  const p = (a, b) => P[(((a % 64) + 64) % 64) * 64 + (((b % 64) + 64) % 64)];
  return lerp(lerp(p(xi, yi), p(xi + 1, yi), sx), lerp(p(xi, yi + 1), p(xi + 1, yi + 1), sx), sy);
}; })();
const fbm2 = (x, y) => vn(x, y) * 0.5 + vn(x * 2.1, y * 2.1) * 0.25 + vn(x * 4.3, y * 4.3) * 0.125 + vn(x * 8.7, y * 8.7) * 0.0625;
const asphaltTex = noiseCanvas(512, (x, y) => {
  const n = fbm2(x / 32, y / 32), grain = Math.random() * 22, v = 48 + n * 26 + grain;
  return [v * 1.02, v * 0.97, v * 1.08];
});
asphaltTex.repeat.set(70, 70);
const puddleTex = noiseCanvas(256, (x, y) => {
  const n = fbm2(x / 20 + 3, y / 20 + 7), v = n > 0.58 ? 20 : 150 + Math.random() * 60;
  return [v, v, v];
});
puddleTex.colorSpace = THREE.NoColorSpace; puddleTex.repeat.set(14, 14);
export const asphaltMat = new THREE.MeshStandardMaterial({ map: asphaltTex, roughness: 0.95, color: '#ffffff' });
nightHooks.push((n, wet) => {
  const w = wet > 0.04;
  if (w !== !!asphaltMat.roughnessMap) { asphaltMat.roughnessMap = w ? puddleTex : null; asphaltMat.needsUpdate = true; }
  asphaltMat.roughness = w ? lerp(1.6, 0.55, wet) : 0.95;
  asphaltMat.color.setScalar(lerp(1, 0.55, wet));
});
const sidewalkTex = canvasTex(256, 256, (g) => {
  g.fillStyle = '#c4b8c0'; g.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) {
    const v = 180 + Math.floor(Math.random() * 30);
    g.fillStyle = `rgb(${v},${v - 10},${v - 4})`; g.fillRect(x * 64 + 2, y * 64 + 2, 60, 60);
  }
});
sidewalkTex.repeat.set(12, 12);
const sidewalkMat = new THREE.MeshStandardMaterial({ map: sidewalkTex, roughness: 0.85 });
nightHooks.push((n, wet) => { sidewalkMat.roughness = lerp(0.85, 0.35, wet); sidewalkMat.color.setScalar(lerp(1, 0.7, wet)); });
const sandTex = noiseCanvas(256, (x, y) => {
  const n = fbm2(x / 18, y / 18) * 30 + Math.random() * 18;
  return [222 + n * 0.5, 196 + n * 0.5, 146 + n * 0.4];
});
sandTex.repeat.set(40, 40);

// ---------- фонари ----------
const lampSpots = [];
function lampsFor(bk) {
  const mx = (bk.x0 + bk.x1) / 2, mz = (bk.z0 + bk.z1) / 2;
  lampSpots.push([mx, bk.z0 + 0.6, 0, -1], [mx, bk.z1 - 0.6, 0, 1], [bk.x0 + 0.6, mz, -1, 0], [bk.x1 - 0.6, mz, 1, 0]);
}
const glowTex = canvasTex(128, 128, (g) => {
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
});
glowTex.wrapS = glowTex.wrapT = THREE.ClampToEdgeWrapping;
export { glowTex };
function genLamps() {
  const n = lampSpots.length;
  const pole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.09, 0.14, 6.6, 6).translate(0, 3.3, 0), new THREE.MeshStandardMaterial({ color: '#3a3a44', roughness: 0.4, metalness: 0.8 }), n);
  const arm = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 0.1, 2.2).translate(0, 6.5, 1.0), pole.material, n);
  const bulbMat = new THREE.MeshBasicMaterial({ color: '#ffd9a0' });
  const bulb = new THREE.InstancedMesh(new THREE.BoxGeometry(0.5, 0.16, 0.8).translate(0, 6.4, 2.0), bulbMat, n);
  const poolMat = new THREE.MeshBasicMaterial({ map: glowTex, color: '#ffbf70', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 });
  const pool = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), poolMat, n);
  const M = new THREE.Matrix4(), Qq = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1), Yax = new THREE.Vector3(0, 1, 0);
  lampSpots.forEach(([x, z, dx, dz], i) => {
    Qq.setFromAxisAngle(Yax, Math.atan2(dx, dz));
    M.compose(P.set(x, 0.2, z), Qq, S.set(1, 1, 1));
    pole.setMatrixAt(i, M); arm.setMatrixAt(i, M); bulb.setMatrixAt(i, M);
    M.compose(P.set(x + dx * 2.4, 0.035, z + dz * 2.4), Qq, S.set(11, 1, 11)); pool.setMatrixAt(i, M);
    addCircCol(x, z, 0.18, 6.6);
  });
  pole.castShadow = true;
  scene.add(pole, arm, bulb, pool);
  nightHooks.push((nt) => { bulbMat.color.set('#ffd9a0').multiplyScalar(lerp(0.4, 2.6, nt)); poolMat.opacity = nt * 0.32; pool.visible = nt > 0.02; });
}

// ---------- трамплины ----------
function addRamp(x, z, h, base) {
  const W = 6, L = 13, H = 2.8;
  const r = { x, z, h, c: Math.cos(h), s: Math.sin(h), W, L, H, base, R2: (L * L + W * W) / 4 + 1 };
  ramps.push(r);
  const g = new THREE.BoxGeometry(W, H, L, 1, 1, 8);
  const p = g.attributes.position;
  for (let k = 0; k < p.count; k++) { const y = p.getY(k), zz = p.getZ(k); if (y > 0) p.setY(k, -H / 2 + 0.02 + (H * (zz + L / 2)) / L); }
  g.computeVertexNormals();
  g.translate(0, H / 2 + base, 0); g.rotateY(h); g.translate(x, 0, z);
  batch(rampMat, g);
  const stripe = new THREE.BoxGeometry(W + 0.05, 0.12, 0.6);
  for (let k = 1; k < 6; k++) {
    const zz = -L / 2 + (L * k) / 6, y = base + (H * k) / 6 + 0.04;
    const sg = stripe.clone(); sg.rotateX(-Math.atan2(H, L)); sg.translate(0, y, zz); sg.rotateY(h); sg.translate(x, 0, z);
    batch(glow('#ffcc33', 1.6), sg, false);
  }
}
const rampMat = new THREE.MeshStandardMaterial({ color: '#4a4f5c', roughness: 0.5, metalness: 0.6 });

// ---------- статическая геометрия батчами ----------
const batches = new Map();
function batch(mat, geo, shadow = true) {
  const k = mat.uuid + shadow; let b = batches.get(k);
  if (!b) batches.set(k, (b = { mat, shadow, geos: [] }));
  b.geos.push(geo);
}
const at = (geo, x, y, z, ry = 0) => { if (ry) geo.rotateY(ry); geo.translate(x, y, z); return geo; };

const PAL = {
  'Даунтаун': ['#cfd8e6', '#9fb4cf', '#e8e2d6', '#a7c7d9', '#d6c6e3', '#b9c1c9'],
  'Бульвар Фламинго': ['#ffc2d9', '#a8f0e0', '#fff1b8', '#c9b8ff', '#ffd2ad', '#ffffff', '#9fe3ff'],
  'Порт Мангров': ['#b9a58e', '#8fa3a8', '#c98f6d', '#a3a07a', '#9a8f9e'],
  'Старый квартал': ['#f2b5a0', '#f6d79c', '#b6d8c0', '#e7a9c4', '#d7c4a3', '#f4c9e0'],
  'Пальмовые холмы': ['#ffe0c7', '#d4f0e6', '#f7c6d9', '#e8e4ff', '#fff3d6'],
};
const NEON = ['#ff3fa4', '#29e7ff', '#ffe14d', '#a46bff', '#45ff9f', '#ff7a3d'];
const WORDS = ['ОТЕЛЬ', 'КЛУБ', 'КАФЕ', 'ДИСКО', 'МОТЕЛЬ', 'БАР', 'НЕОН', 'ПАЛЬМА', 'ЗАКАТ', 'МОРЕ', 'ТАКО', 'РОЛЛЕРЫ'];

export const blocks = [];
export const blockAt = (i, j) => blocks[i * N + j];
const palms = [];
export const HOSP = { i: 4, j: 6 };
export let HOSP_SPAWN = { x: 0, z: 0 };

function building(x0, x1, z0, z1, h, col, dist, bk) {
  const w = x1 - x0, d = z1 - z0, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
  batch(wallMat(col, srnd() < 0.5 ? 0 : 1), at(boxGeo(w, h, d), cx, h / 2, cz));
  batch(flat('#6b6470'), at(new THREE.BoxGeometry(w - 0.4, 0.12, d - 0.4), cx, h + 0.06, cz));
  addBoxCol(x0, x1, z0, z1, h);
  // карниз в стиле ар-деко
  if (dist === 'Бульвар Фламинго' || (dist === 'Пальмовые холмы' && srnd() < 0.5) || (dist === 'Старый квартал' && srnd() < 0.4)) {
    batch(flat(spick(['#ffffff', '#ff9cc6', '#7fe0d0', '#ffe79a'])), at(new THREE.BoxGeometry(w + 0.6, 0.7, d + 0.6), cx, h + 0.35, cz));
  }
  // небоскрёб: надстройка и антенна
  if (dist === 'Даунтаун' && h > 45 && srnd() < 0.7) {
    const w2 = w * sr(0.45, 0.7), d2 = d * sr(0.45, 0.7), h2 = h * sr(0.15, 0.35);
    batch(wallMat(col, 1), at(boxGeo(w2, h2, d2), cx, h + h2 / 2, cz));
    batch(flat('#555'), at(new THREE.CylinderGeometry(0.15, 0.25, 12, 5), cx, h + h2 + 6, cz));
    batch(glow('#ff2030', 4), at(new THREE.SphereGeometry(0.45, 8, 6), cx, h + h2 + 12.2, cz), false);
  }
  // неон: полоса вокруг здания и вывеска на фасаде к дороге
  const neonP = dist === 'Бульвар Фламинго' ? 0.85 : dist === 'Старый квартал' ? 0.35 : dist === 'Даунтаун' ? 0.2 : 0.15;
  if (srnd() < neonP) {
    const nc = spick(NEON), y = Math.min(h - 1.2, sr(3.6, 4.6));
    batch(glow(nc), at(new THREE.BoxGeometry(w + 0.35, 0.22, d + 0.35), cx, y, cz), false);
    if (h > 9) batch(glow(spick(NEON)), at(new THREE.BoxGeometry(w + 0.35, 0.18, d + 0.35), cx, h - 0.6, cz), false);
    const sides = [
      { dd: x0 - bk.x0, nx: -1, nz: 0 }, { dd: bk.x1 - x1, nx: 1, nz: 0 },
      { dd: z0 - bk.z0, nx: 0, nz: -1 }, { dd: bk.z1 - z1, nx: 0, nz: 1 },
    ].sort((a, b) => a.dd - b.dd);
    const s = sides[0], sw = Math.min(10, (s.nx ? d : w) - 1);
    if (sw > 5 && h > 8) {
      const sy = Math.min(h - 2, sr(6, 11));
      const g = new THREE.PlaneGeometry(sw, sw / 4);
      g.rotateY(Math.atan2(s.nx, s.nz));
      g.translate(cx + s.nx * (w / 2 + 0.25), sy, cz + s.nz * (d / 2 + 0.25));
      batch(signMat(spick(WORDS), spick(NEON)), g, false);
    }
  }
}

function genCity() {
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const x0 = i * B + HR, x1 = (i + 1) * B - HR, z0 = j * B + HR, z1 = (j + 1) * B - HR;
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    const dist = districtOf(cx, cz), hosp = i === HOSP.i && j === HOSP.j;
    const park = !hosp && srnd() < 0.13;
    const bk = { i, j, x0, x1, z0, z1, cx, cz, dist, park };
    blocks.push(bk);
    batch(sidewalkMat, at(new THREE.BoxGeometry(x1 - x0, 0.2, z1 - z0), cx, 0.1, cz));
    lampsFor(bk);
    batch(flat('#d8ccd2', 0.9), at(new THREE.BoxGeometry(x1 - x0 + 0.3, 0.12, 0.3), cx, 0.06, z0), false);
    batch(flat('#d8ccd2', 0.9), at(new THREE.BoxGeometry(x1 - x0 + 0.3, 0.12, 0.3), cx, 0.06, z1), false);
    batch(flat('#d8ccd2', 0.9), at(new THREE.BoxGeometry(0.3, 0.12, z1 - z0), x0, 0.06, cz), false);
    batch(flat('#d8ccd2', 0.9), at(new THREE.BoxGeometry(0.3, 0.12, z1 - z0), x1, 0.06, cz), false);

    if (park) {
      batch(flat('#59a957', 1), at(new THREE.BoxGeometry(x1 - x0 - 5, 0.06, z1 - z0 - 5), cx, 0.23, cz));
      const fountain = srnd() < 0.5; bk.fountain = fountain;
      if (!fountain && ramps.length < 9) addRamp(cx, cz, spick([0, Math.PI / 2, Math.PI, -Math.PI / 2]), 0.2);
      if (fountain) {
        batch(flat('#e9e0d6'), at(new THREE.CylinderGeometry(4.2, 4.5, 0.9, 20), cx, 0.45, cz));
        batch(glow('#3fd6ff', 1.3), at(new THREE.CylinderGeometry(3.7, 3.7, 0.1, 20), cx, 0.86, cz), false);
        batch(flat('#e9e0d6'), at(new THREE.CylinderGeometry(0.5, 0.7, 2.4, 10), cx, 1.2, cz));
        addCircCol(cx, cz, 4.4, 1.0);
      }
      for (let k = 0; k < 10; k++) {
        const x = sr(x0 + 5, x1 - 5), z = sr(z0 + 5, z1 - 5);
        if (fountain && Math.abs(x - cx) < 7 && Math.abs(z - cz) < 7) continue;
        palms.push({ x, z });
      }
      continue;
    }
    if (hosp) {
      const X0 = x0 + 4, X1 = x1 - 4, Z0 = z0 + 4, Z1 = z1 - 6;
      batch(wallMat('#f6f6f8', 0), at(boxGeo(X1 - X0, 16, Z1 - Z0), cx, 8, (Z0 + Z1) / 2));
      batch(flat('#6b6470'), at(new THREE.BoxGeometry(X1 - X0 - 0.4, 0.12, Z1 - Z0 - 0.4), cx, 16.06, (Z0 + Z1) / 2));
      addBoxCol(X0, X1, Z0, Z1, 16);
      batch(glow('#ff2a3a', 3), at(new THREE.BoxGeometry(5, 1.5, 0.3), cx, 12.5, Z1 + 0.2), false);
      batch(glow('#ff2a3a', 3), at(new THREE.BoxGeometry(1.5, 5, 0.3), cx, 12.5, Z1 + 0.2), false);
      const g = new THREE.PlaneGeometry(14, 3.5); g.translate(cx, 6.5, Z1 + 0.3);
      batch(signMat('БОЛЬНИЦА', '#ff4a5a'), g, false);
      HOSP_SPAWN = { x: cx, z: z1 - 1.5 };
      continue;
    }
    // участки
    const m = 3, gap = 1.5, X0 = x0 + m, X1 = x1 - m, Z0 = z0 + m, Z1 = z1 - m;
    const r = srnd(), lots = [];
    if (r < (dist === 'Даунтаун' ? 0.4 : 0.2)) lots.push([X0, X1, Z0, Z1]);
    else if (r < 0.6) {
      if (srnd() < 0.5) { const xm = sr(X0 + 15, X1 - 15); lots.push([X0, xm - gap, Z0, Z1], [xm + gap, X1, Z0, Z1]); }
      else { const zm = sr(Z0 + 15, Z1 - 15); lots.push([X0, X1, Z0, zm - gap], [X0, X1, zm + gap, Z1]); }
    } else {
      const xm = sr(X0 + 15, X1 - 15), zm = sr(Z0 + 15, Z1 - 15);
      lots.push([X0, xm - gap, Z0, zm - gap], [xm + gap, X1, Z0, zm - gap], [X0, xm - gap, zm + gap, Z1], [xm + gap, X1, zm + gap, Z1]);
    }
    for (const [a, b, c, d] of lots) {
      const h = dist === 'Даунтаун' ? sr(26, 100) : dist === 'Бульвар Фламинго' ? sr(9, 24) : dist === 'Порт Мангров' ? sr(6, 15) : dist === 'Старый квартал' ? sr(8, 26) : sr(6, 17);
      const ins = dist === 'Пальмовые холмы' ? sr(0, 2.5) : 0;
      building(a + ins, b - ins, c + ins, d - ins, h, spick(PAL[dist]), dist, bk);
    }
    if (dist === 'Бульвар Фламинго' || dist === 'Пальмовые холмы') {
      for (let t = x0 + 6; t < x1 - 4; t += 13) { palms.push({ x: t, z: z0 + 1 }); palms.push({ x: t, z: z1 - 1 }); }
      for (let t = z0 + 12; t < z1 - 8; t += 13) { palms.push({ x: x0 + 1, z: t }); palms.push({ x: x1 - 1, z: t }); }
    }
  }
}

function genGround() {
  const ocean = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), waterMat);
  ocean.rotation.x = -Math.PI / 2; ocean.position.y = -0.6;
  // далёкие острова на горизонте
  for (const [x, z, r, h] of [[1500, -400, 260, 120], [1700, 500, 320, 170], [1300, 1250, 220, 90], [-900, 300, 300, 140], [-500, -1000, 260, 110], [400, 1700, 350, 160], [200, -1300, 240, 100]]) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 10, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#2d5a48', roughness: 1 }));
    m.scale.set(1.4, (h * 0.6) / r, 1); m.position.set(x, -4, z); m.rotation.y = srnd() * 6; scene.add(m);
  }
  scene.add(ocean);
  const sand = new THREE.Mesh(new THREE.PlaneGeometry(LAND.x1 - LAND.x0, LAND.z1 - LAND.z0), new THREE.MeshStandardMaterial({ color: '#ffffff', map: sandTex, roughness: 1 }));
  sand.rotation.x = -Math.PI / 2; sand.position.set((LAND.x0 + LAND.x1) / 2, -0.03, (LAND.z0 + LAND.z1) / 2); sand.receiveShadow = true;
  scene.add(sand);
  // пена у берега
  const foam = new THREE.Mesh(new THREE.PlaneGeometry(LAND.x1 - LAND.x0 + 8, LAND.z1 - LAND.z0 + 8), new THREE.MeshBasicMaterial({ color: '#dff8ff', transparent: true, opacity: 0.55 }));
  foam.rotation.x = -Math.PI / 2; foam.position.set((LAND.x0 + LAND.x1) / 2, -0.5, (LAND.z0 + LAND.z1) / 2);
  scene.add(foam);
  const asphalt = new THREE.Mesh(new THREE.PlaneGeometry(SIZE + HR * 2, SIZE + HR * 2), asphaltMat);
  asphalt.rotation.x = -Math.PI / 2; asphalt.position.set(SIZE / 2, 0, SIZE / 2); asphalt.receiveShadow = true;
  scene.add(asphalt);

  // разметка
  const mk = [];
  const M = new THREE.Matrix4(), Qn = new THREE.Quaternion(), Y90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2);
  const P = new THREE.Vector3(), S = new THREE.Vector3();
  const add = (x, z, w, l, rot) => { P.set(x, 0.025, z); S.set(w, 1, l); M.compose(P, rot ? Y90 : Qn, S); mk.push(M.clone()); };
  for (let i = 0; i <= N; i++) for (let s = 0; s < SIZE; s += 6) {
    const m = s % B; if (m < HR + 4 || m > B - HR - 4) continue;
    add(i * B, s + 1.5, 0.22, 3, false); add(s + 1.5, i * B, 0.22, 3, true);
  }
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    for (const sgn of [-1, 1]) for (let k = -6; k <= 6; k += 1.4) {
      add(i * B + k, j * B + sgn * (HR + 2.2), 0.7, 3.4, false);
      add(i * B + sgn * (HR + 2.2), j * B + k, 0.7, 3.4, true);
    }
  }
  const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#ece4d2', roughness: 0.8 }), mk.length);
  mk.forEach((m, i) => im.setMatrixAt(i, m));
  im.receiveShadow = true;
  scene.add(im);
}

function genBeach() {
  for (let z = LAND.z0 + 14; z < LAND.z1 - 10; z += sr(9, 16)) {
    palms.push({ x: BEACH_X0 + sr(3, 20), z });
    if (srnd() < 0.55) {
      const x = BEACH_X0 + sr(30, 72), zz = z + sr(-4, 4), c = spick(['#ff4f8b', '#2fd3c4', '#ffd23f', '#8f5bff', '#ffffff']);
      batch(flat('#eeeeee'), at(new THREE.CylinderGeometry(0.07, 0.07, 2.6, 6), x, 1.3, zz));
      batch(flat(c, 0.7), at(new THREE.ConeGeometry(2.3, 0.9, 10), x, 2.7, zz));
      batch(flat(spick(['#ff8fb1', '#7fe0d0', '#fff1a8', '#c3b0ff'])), at(new THREE.BoxGeometry(1.1, 0.04, 2.0), x + 1.6, 0.02, zz + sr(-1, 1)), false);
      addCircCol(x, zz, 0.2, 2.6);
    }
  }
  for (const z of [90, 330, 560]) {
    const x = BEACH_X0 + 58;
    for (const [dx, dz] of [[-1.2, -1.2], [1.2, -1.2], [-1.2, 1.2], [1.2, 1.2]]) batch(flat('#f4f4f4'), at(new THREE.BoxGeometry(0.22, 3, 0.22), x + dx, 1.5, z + dz));
    batch(flat('#ff7eb6', 0.6), at(new THREE.BoxGeometry(3.4, 2.2, 3.4), x, 4.1, z));
    batch(flat('#2fd3c4', 0.6), at(new THREE.BoxGeometry(4.2, 0.3, 4.2), x, 5.35, z));
    addBoxCol(x - 1.5, x + 1.5, z - 1.5, z + 1.5, 5.4);
  }
  // пирс
  batch(flat('#9b7653'), at(new THREE.BoxGeometry(80, 0.5, 7), LAND.x1 + 38, -0.05, 300));
  for (let x = LAND.x1 + 2; x < LAND.x1 + 78; x += 8) for (const dz of [-3.2, 3.2]) batch(flat('#7a5c40'), at(new THREE.CylinderGeometry(0.25, 0.25, 2, 6), x, -0.8, 300 + dz));
}

function genPalms() {
  const trunk = new THREE.CylinderGeometry(0.17, 0.3, 7.5, 6, 5).translate(0, 3.75, 0);
  let p = trunk.attributes.position;
  for (let k = 0; k < p.count; k++) p.setX(k, p.getX(k) + (p.getY(k) / 7.5) ** 2 * 1.1);
  trunk.computeVertexNormals();
  const leaf = new THREE.PlaneGeometry(1.1, 4.4, 1, 6).rotateX(-Math.PI / 2).translate(0, 0, 2.2);
  p = leaf.attributes.position;
  for (let k = 0; k < p.count; k++) { const z = p.getZ(k); p.setY(k, -((z / 4.4) ** 2) * 1.7); p.setX(k, p.getX(k) * (1 - (z / 4.4) * 0.75)); }
  leaf.computeVertexNormals();
  const tm = new THREE.InstancedMesh(trunk, new THREE.MeshLambertMaterial({ color: '#8b6b4a' }), palms.length);
  const lm = new THREE.InstancedMesh(leaf, new THREE.MeshLambertMaterial({ color: '#ffffff', side: THREE.DoubleSide }), palms.length * 8);
  const M = new THREE.Matrix4(), Qq = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3(), C = new THREE.Color();
  palms.forEach((pl, n) => {
    const s = sr(0.85, 1.25), ry = sr(0, Math.PI * 2), gy = groundH(pl.x, pl.z);
    M.compose(P.set(pl.x, gy, pl.z), Qq.setFromEuler(E.set(0, ry, 0)), S.set(s, s, s));
    tm.setMatrixAt(n, M);
    const tx = pl.x + 1.1 * Math.cos(ry) * s, tz = pl.z - 1.1 * Math.sin(ry) * s, ty = gy + 7.5 * s;
    for (let k = 0; k < 8; k++) {
      M.compose(P.set(tx, ty, tz), Qq.setFromEuler(E.set(sr(-0.3, 0.15), ry + (k * Math.PI * 2) / 8 + sr(-0.2, 0.2), 0, 'YXZ')), S.set(s, s, s));
      lm.setMatrixAt(n * 8 + k, M);
      lm.setColorAt(n * 8 + k, C.setHSL(sr(0.27, 0.36), sr(0.45, 0.65), sr(0.28, 0.4)));
    }
    addCircCol(pl.x, pl.z, 0.35, 8);
  });
  tm.castShadow = lm.castShadow = true; tm.receiveShadow = true;
  scene.add(tm, lm);
}

function flushBatches() {
  for (const { mat, shadow, geos } of batches.values()) {
    for (let i = 0; i < geos.length; i += 400) {
      const g = mergeGeometries(geos.slice(i, i + 400).map((x) => (x.index ? x.toNonIndexed() : x)));
      const mesh = new THREE.Mesh(g, mat);
      mesh.castShadow = shadow; mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      scene.add(mesh);
    }
  }
  batches.clear();
}

// ---------- миникарта: базовое изображение ----------
export const mapCanvas = document.createElement('canvas');
function genMap() {
  const W = LAND.x1 - LAND.x0 + 120, H = LAND.z1 - LAND.z0 + 120;
  mapCanvas.width = W; mapCanvas.height = H;
  const g = mapCanvas.getContext('2d'), ox = -LAND.x0 + 60, oz = -LAND.z0 + 60;
  mapCanvas.ox = ox; mapCanvas.oz = oz;
  g.fillStyle = '#1b6f8a'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#e8cf98'; g.fillRect(LAND.x0 + ox, LAND.z0 + oz, LAND.x1 - LAND.x0, LAND.z1 - LAND.z0);
  g.fillStyle = '#4a4552'; g.fillRect(-HR + ox, -HR + oz, SIZE + HR * 2, SIZE + HR * 2);
  for (const b of blocks) {
    g.fillStyle = b.park ? '#5aa65a' : '#a79aa6';
    g.fillRect(b.x0 + ox, b.z0 + oz, b.x1 - b.x0, b.z1 - b.z0);
  }
  for (const a of cells.values()) for (const c of a) {
    if (!c.box) continue;
    g.fillStyle = c.h > 40 ? '#d9d2dc' : '#c7bccb';
    g.fillRect(c.minX + ox, c.minZ + oz, c.maxX - c.minX, c.maxZ - c.minZ);
  }
  g.fillStyle = '#9b7653'; g.fillRect(LAND.x1 + ox, 296.5 + oz, 80, 7);
  for (const r of ramps) {
    g.save(); g.translate(r.x + ox, r.z + oz); g.rotate(-r.h);
    g.fillStyle = '#ffcc33'; g.fillRect(-r.W / 2, -r.L / 2, r.W, r.L); g.fillStyle = '#222'; g.fillRect(-r.W / 2, r.L / 2 - 2, r.W, 2);
    g.restore();
  }
}

export function buildWorld() {
  genGround();
  genCity();
  genBeach();
  addRamp(BEACH_X0 + 46, 140, 0, 0);
  addRamp(BEACH_X0 + 46, 470, Math.PI, 0);
  addRamp(BEACH_X0 + 70, 300, Math.PI / 2 + 0.2, 0);
  genPalms();
  genLamps();
  flushBatches();
  genMap();
}

// точки на тротуаре вокруг квартала (углы с отступом)
export function cornerPos(bk, c, inset = 2.1) {
  return [
    { x: bk.x0 + inset, z: bk.z0 + inset }, { x: bk.x1 - inset, z: bk.z0 + inset },
    { x: bk.x1 - inset, z: bk.z1 - inset }, { x: bk.x0 + inset, z: bk.z1 - inset },
  ][c];
}
