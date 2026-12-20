import * as THREE from 'three';

export function rng(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// --- value noise (tileable over period) ---
function hash(x, y, p) {
  x = ((x % p) + p) % p; y = ((y % p) + p) % p;
  let h = (x * 374761393 + y * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
function smooth(t) { return t * t * (3 - 2 * t); }
export function vnoise(x, y, period = 256) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = smooth(x - xi), yf = smooth(y - yi);
  const a = hash(xi, yi, period), b = hash(xi + 1, yi, period);
  const c = hash(xi, yi + 1, period), d = hash(xi + 1, yi + 1, period);
  return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
}
export function fbm(x, y, oct = 5, period = 256) {
  let s = 0, amp = 0.5, f = 1, norm = 0;
  for (let i = 0; i < oct; i++) {
    s += amp * vnoise(x * f, y * f, period * f);
    norm += amp; amp *= 0.5; f *= 2;
  }
  return s / norm;
}

export function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}

export function tex(c, { repeat = [1, 1], srgb = true, aniso = 16 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat[0], repeat[1]);
  t.anisotropy = aniso;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

// Карта нормалей из карты высот (Float32Array 0..1)
export function normalFromHeight(hgt, w, h, strength = 2) {
  const c = canvas(w, h);
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(w, h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const l = hgt[y * w + ((x - 1 + w) % w)], r = hgt[y * w + ((x + 1) % w)];
      const u = hgt[((y - 1 + h) % h) * w + x], d = hgt[((y + 1) % h) * w + x];
      let nx = (l - r) * strength, ny = (d - u) * strength, nz = 1;
      const len = Math.hypot(nx, ny, nz);
      nx /= len; ny /= len; nz /= len;
      const i = (y * w + x) * 4;
      img.data[i] = (nx * 0.5 + 0.5) * 255;
      img.data[i + 1] = (ny * 0.5 + 0.5) * 255;
      img.data[i + 2] = (nz * 0.5 + 0.5) * 255;
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return c;
}

// Универсальный генератор: fn(x,y) -> {r,g,b,h,rough}
export function genMaps(w, h, fn, { normalStrength = 2, repeat = [1, 1] } = {}) {
  const cc = canvas(w, h), rc = canvas(w, h);
  const cx = cc.getContext('2d'), rx = rc.getContext('2d');
  const ci = cx.createImageData(w, h), ri = rx.createImageData(w, h);
  const hgt = new Float32Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const o = fn(x, y);
      const i = (y * w + x) * 4;
      ci.data[i] = o.r; ci.data[i + 1] = o.g; ci.data[i + 2] = o.b; ci.data[i + 3] = 255;
      const rv = Math.max(0, Math.min(255, o.rough * 255));
      ri.data[i] = rv; ri.data[i + 1] = rv; ri.data[i + 2] = rv; ri.data[i + 3] = 255;
      hgt[y * w + x] = o.h;
    }
  }
  cx.putImageData(ci, 0, 0); rx.putImageData(ri, 0, 0);
  const nc = normalFromHeight(hgt, w, h, normalStrength);
  return {
    map: tex(cc, { repeat }),
    roughnessMap: tex(rc, { repeat, srgb: false }),
    normalMap: tex(nc, { repeat, srgb: false }),
    colorCanvas: cc,
  };
}

// Простой ленточный меш: профиль [[z,y]...] вытянутый вдоль X на длину len
export function ribbon(profile, len, uScale = 1, vScale = 1, segs = 1) {
  const pos = [], uv = [], idx = [];
  const vs = [0];
  for (let i = 1; i < profile.length; i++) {
    vs.push(vs[i - 1] + Math.hypot(profile[i][0] - profile[i - 1][0], profile[i][1] - profile[i - 1][1]));
  }
  const n = profile.length;
  for (let s = 0; s <= segs; s++) {
    const x = -len / 2 + (len * s) / segs;
    for (let j = 0; j < n; j++) {
      pos.push(x, profile[j][1], profile[j][0]);
      uv.push((x + len / 2) * uScale, vs[j] * vScale);
    }
  }
  for (let s = 0; s < segs; s++) {
    for (let j = 0; j < n - 1; j++) {
      const a = s * n + j, b = a + 1, c = a + n, d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// Масштабирует UV бокса под размеры (для фасадов)
export function boxUVScaled(w, h, d, mw, mh) {
  const g = new THREE.BoxGeometry(w, h, d);
  const uv = g.attributes.uv;
  // порядок граней: +x, -x, +y, -y, +z, -z (по 4 вершины)
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) {
    for (let k = 0; k < 4; k++) {
      const i = f * 4 + k;
      uv.setXY(i, uv.getX(i) * dims[f][0] / mw, uv.getY(i) * dims[f][1] / mh);
    }
  }
  return g;
}
