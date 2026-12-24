// Texture-array materials for ground and building facades.
import * as THREE from 'three';
import { patch, U } from './shared.js';
export const LAYERS = ['brick', 'brick2', 'stone', 'concrete', 'stucco', 'metal', 'asphalt', 'pavers', 'grass', 'sand', 'gravel', 'planks', 'plaza'];
const img = (u) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = u; });
export async function loadSurfaces(base, renderer, onOne) {
  const S = 512, n = LAYERS.length, C = new Uint8Array(S * S * 4 * n), N = new Uint8Array(S * S * 4 * n), cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d', { willReadFrequently: true });
  const pics = await Promise.all(LAYERS.flatMap(l => [img(`${base}/${l}_c.webp`), img(`${base}/${l}_n.webp`)].map(p => p.then(i => (onOne?.(), i)))));
  pics.forEach((p, i) => { g.drawImage(p, 0, 0); (i % 2 ? N : C).set(g.getImageData(0, 0, S, S).data, (i >> 1) * S * S * 4); });
  const mk = (d, srgb) => { const t = new THREE.DataArrayTexture(d, S, S, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
  return { color: mk(C, true), normal: mk(N, false) };
}
/** Merges quads with free-form per-vertex attributes. */
export class Mesher {
  constructor(attrs) { this.a = { position: 3, normal: 3, ...attrs }; this.d = Object.fromEntries(Object.keys(this.a).map(k => [k, []])); this.i = []; this.n = 0; }
  quad(p, nrm, at) { for (let k = 0; k < 4; k++) { this.d.position.push(...p[k]); this.d.normal.push(...nrm); for (const key in at) { const v = at[key]; if (Array.isArray(v[0])) this.d[key].push(...v[k]); else this.d[key].push(...v); } } const n = this.n; this.i.push(n, n + 1, n + 2, n, n + 2, n + 3); this.n += 4; }
  /** axis-aligned box without bottom; at(face) supplies attributes */
  box(x0, y0, z0, x1, y1, z1, at, bottom) { const f = [[[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0]], [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0]], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1]], [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1]], [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0]]]; if (bottom) f.push([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0]]); f.forEach((q, i) => this.quad(q.slice(0, 4), q[4], typeof at === 'function' ? at(q[4], i) : at)); }
  build() { const g = new THREE.BufferGeometry(); for (const k in this.a) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(this.d[k]), this.a[k])); g.setIndex(this.i); g.computeBoundingSphere(); return g; }
}
const ARR = `uniform sampler2DArray tCol, tNrm;`;
// ---- ground: aG = (layer, scale, kind[0 plain,1 road,2 paint white,3 paint yellow], tint)
export function groundMaterial(tex) {
  return patch(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 }), {
    uniforms: { tCol: { value: tex.color }, tNrm: { value: tex.normal }, uRain: U.uRain ??= { value: 0 } },
    vertDecl: 'attribute vec4 aG; flat varying vec4 vG;', vert: 'vG = aG;',
    fragDecl: ARR + 'uniform float uRain; flat varying vec4 vG; vec3 gN_; float gPud_;',
    color: `
vec2 guv = vWPos.xz / vG.y; vec3 gc = texture(tCol, vec3(guv, vG.x)).rgb; vec4 gn = texture(tNrm, vec3(guv, vG.x));
vec3 gc2 = texture(tCol, vec3(guv.yx * 0.37 + 0.31, vG.x)).rgb; float big = vnoise(vWPos.xz * 0.045) * 0.6 + vnoise(vWPos.xz * 0.21) * 0.4;
if (vG.x != 7.0 && vG.x < 11.0) gc = mix(gc, gc2, 0.35 + 0.3 * big);
if (vG.x == 6.0) { gc = gc * 2.1 + 0.012; gc *= 0.8 + 0.42 * big; }
if (vG.x == 8.0) gc *= vec3(2.3, 2.0, 1.5);
if (vG.z == 1.0) { float oil = smoothstep(0.62, 0.9, vnoise(vWPos.xz * 0.7)) * 0.22; gc *= 1.0 - oil; }
if (vG.z >= 2.0) { float wear = vnoise(vWPos.xz * 3.1) * 0.55 + vnoise(vWPos.xz * 11.0) * 0.45; if (wear < 0.27) discard; gc = mix(vG.z > 2.5 ? vec3(0.62, 0.36, 0.04) : vec3(0.60, 0.60, 0.57), gc, smoothstep(0.62, 0.30, wear) * 0.7); }
gc *= vG.w;
float up_ = step(0.7, vWN.y); gPud_ = 0.0;
if (vG.x != 9.0) { float pn = vnoise(vWPos.xz * 0.33 + 7.0) * 0.65 + vnoise(vWPos.xz * 1.3) * 0.35; gPud_ = smoothstep(0.64 - 0.30 * uWet, 0.74 - 0.22 * uWet, pn) * up_ * smoothstep(0.1, 0.5, uWet) * (vG.x == 8.0 ? 0.2 : 1.0); }
gc *= 1.0 - 0.42 * uWet * (vG.x == 9.0 ? 0.6 : 1.0); gN_ = vec3(gn.xy * 2.0 - 1.0, 0.0);
diffuseColor.rgb = mix(gc, gc * 0.55, gPud_);`,
    rough: 'roughnessFactor = mix(mix(gn.z, gn.z * 0.52, uWet), 0.045, gPud_);',
    normal: `{ float d_ = 1.0 - gPud_; vec2 nn = gN_.xy * d_ * 0.8; if (uRain > 0.02) { vec2 rc = vWPos.xz * 3.2, id = floor(rc), f = fract(rc) - 0.5; float t = fract(uTime * 1.6 + hash21(id)); vec2 o = (vec2(hash21(id + 3.1), hash21(id + 7.7)) - 0.5) * 0.5; float r = length(f - o); nn += normalize(f - o + 1e-4) * sin((r - t * 0.45) * 55.0) * smoothstep(0.09, 0.0, abs(r - t * 0.45)) * (1.0 - t) * 0.5 * uRain * (0.25 + gPud_); }
 vec3 wn = normalize(vWN.y > 0.7 ? vec3(nn.x, 1.0, nn.y) : vWN + vec3(0.0, nn.y * 0.5, 0.0)); normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz); }`,
  }, 'ground');
}
// ---- facades. aF = (bay coord, metres up, bay width, floors); aS = (layer, style, seed, flags); aT = tint
// styles: 0 punched windows, 1 curtain-wall glass, 2 ribbon windows, 3 warehouse, 4 blank wall/trim, 5 art-deco
export function facadeMaterial(tex) {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 1 });
  return patch(m, {
    uniforms: { tCol: { value: tex.color }, tNrm: { value: tex.normal }, uHour: U.uHour ??= { value: 12 } },
    vertDecl: 'attribute vec4 aF; attribute vec4 aS; attribute vec3 aT; varying vec4 vF; flat varying vec4 vS; varying vec3 vT;', vert: 'vF = aF; vS = aS; vT = aT;',
    fragDecl: ARR + `uniform float uHour; varying vec4 vF; flat varying vec4 vS; varying vec3 vT; float fR_, fM_; vec3 fN_, fE_;
vec3 roomCol(vec2 id){ float h = hash21(id * 1.7); return h < 0.3 ? vec3(0.62,0.55,0.46) : h < 0.55 ? vec3(0.5,0.55,0.56) : h < 0.8 ? vec3(0.66,0.62,0.55) : vec3(0.45,0.33,0.28); }`,
    color: `
vec3 gN = normalize(vWN); vec3 tU = normalize(cross(vec3(0.0, 1.0, 0.0), gN)); if (abs(gN.y) > 0.8) tU = vec3(1.0, 0.0, 0.0); vec3 tV = cross(gN, tU);
vec2 mp = abs(gN.y) > 0.8 ? vWPos.xz : vec2(dot(vWPos, tU), vWPos.y); vec3 wc = texture(tCol, vec3(mp / 2.6, vS.x)).rgb; vec4 wn = texture(tNrm, vec3(mp / 2.6, vS.x));
float grime = vnoise(mp * vec2(0.35, 0.09)) * 0.5 + vnoise(mp * vec2(1.7, 0.2)) * 0.5; vec3 wall = wc * vT * (0.78 + 0.36 * grime); wall *= 0.72 + 0.28 * smoothstep(0.0, 3.0, vWPos.y);
fR_ = wn.z; fM_ = vS.x == 5.0 ? 0.35 : 0.0; fN_ = normalize(gN + (tU * (wn.x * 2.0 - 1.0) + tV * (wn.y * 2.0 - 1.0)) * 0.85); fE_ = vec3(0.0); float st = vS.y;
if (st < 3.5 || st > 4.5) {
  float bw = vF.z, y = vF.y, shop = step(0.5, vS.w), fl = y < 4.4 ? 0.0 : 1.0 + floor((y - 4.4) / 3.4), ly = y < 4.4 ? y : mod(y - 4.4, 3.4), fh = y < 4.4 ? 4.4 : 3.4, bay = floor(vF.x), lx = fract(vF.x) * bw; vec2 id = vec2(bay + vS.z * 91.0, fl + vS.z * 37.0);
  vec4 r; // window rectangle: x0, x1, y0, y1
  float rec = 0.24, mull = 0.05, metalG = 0.0; vec3 glassT = vec3(0.045, 0.055, 0.06), frame = vec3(0.09, 0.09, 0.1);
  if (fl < 0.5) { if (shop > 0.5) { r = vec4(0.16, bw - 0.16, 0.45, 3.15); rec = 0.35; } else r = vec4(bw * 0.2, bw * 0.8, 1.1, 3.4); if (st == 1.0) r = vec4(0.05, bw - 0.05, 0.1, 4.0); if (st == 3.0) r = vec4(0.4, bw - 0.4, 0.05, 3.6); }
  else if (st == 0.0) { float m = hash21(vec2(vS.z, 3.0)) * 0.12 + 0.2; r = vec4(bw * m, bw * (1.0 - m), 0.85, 2.75); frame = hash21(vec2(vS.z, 9.0)) < 0.5 ? vec3(0.55, 0.54, 0.5) : vec3(0.08, 0.1, 0.1); }
  else if (st == 1.0) { r = vec4(0.045, bw - 0.045, 0.05, 3.3); rec = 0.06; metalG = 0.78; glassT = mix(vec3(0.16, 0.25, 0.30), vec3(0.24, 0.22, 0.18), step(0.72, vS.z)) * 1.4; frame = vec3(0.2); }
  else if (st == 2.0) { r = vec4(-0.01, bw + 0.01, 1.0, 2.75); rec = 0.18; metalG = 0.35; glassT = vec3(0.10, 0.13, 0.15); }
  else if (st == 3.0) { r = vec4(bw * 0.15, bw * 0.85, 1.6, 2.9); mull = 0.035; }
  else { r = vec4(bw * 0.12, bw * 0.88, 0.55, 2.8); rec = 0.3; frame = vec3(0.72); }
  vec3 V_ = normalize(vWPos - cameraPosition); vec3 tv = vec3(dot(V_, tU), V_.y, max(0.06, -dot(V_, gN)));
  float px = max(fwidth(vF.x) * bw, fwidth(y)), lod = smoothstep(0.35, 1.5, px);
  vec2 p = vec2(lx, ly); float area = clamp((r.y - r.x) / bw, 0.0, 1.0) * (r.w - r.z) / fh; vec2 a_ = vec2(px * 0.6); 
  float inn = smoothstep(r.x - a_.x, r.x + a_.x, p.x) * smoothstep(r.y + a_.x, r.y - a_.x, p.x) * smoothstep(r.z - a_.y, r.z + a_.y, p.y) * smoothstep(r.w + a_.y, r.w - a_.y, p.y); inn = mix(inn, area, lod);
  if (st == 0.0 && fl > 0.5) { float sill = step(abs(p.y - r.z + 0.07), 0.07) * step(r.x - 0.12, p.x) * step(p.x, r.y + 0.12) + step(abs(p.y - r.w - 0.12), 0.12) * step(r.x - 0.05, p.x) * step(p.x, r.y + 0.05); wall = mix(wall, vec3(0.42, 0.40, 0.36), min(sill, 1.0) * 0.75 * (1.0 - lod)); }
  if (st == 5.0) { float band = step(3.05, p.y) * step(0.5, fl); wall = mix(wall, wall * vec3(1.12, 1.08, 1.05) + 0.03, band); }
  if (st == 2.0 && fl > 0.5) wall *= 1.0 - 0.25 * smoothstep(0.03, 0.0, abs(p.x));
  if (inn > 0.002) {
    vec2 q = p + tv.xy / tv.z * rec; bool rev = (q.x < r.x || q.x > r.y || q.y < r.z || q.y > r.w) && lod < 0.7; vec3 gcol; float gr = 0.06, gm = 0.0; vec3 gn2 = gN, ge = vec3(0.0);
    if (rev) { gcol = st == 1.0 ? frame : wall * (q.y > r.w ? 0.35 : q.y < r.z ? 0.95 : 0.6); gr = 0.8; }
    else {
      float nx = fl < 0.5 ? max(2.0, floor(bw / 1.6)) : st == 1.0 ? 2.0 : st == 3.0 ? 5.0 : 2.0; vec2 wq = vec2((q.x - r.x) / (r.y - r.x), (q.y - r.z) / (r.w - r.z)); float fx_ = abs(fract(wq.x * nx + 0.5) - 0.5) / nx * (r.y - r.x), fy_ = st == 0.0 || st == 3.0 ? abs(q.y - mix(r.z, r.w, 0.55)) : st == 1.0 ? abs(q.y - 0.95) : 9.0;
      float fr = 1.0 - smoothstep(mull - px, mull + px, min(min(min(q.x - r.x, r.y - q.x) - 0.02, min(q.y - r.z, r.w - q.y) - 0.02), min(fx_, fy_))); fr = mix(fr, 0.16, lod);
      // interior mapping: intersect the view ray with a box room behind the glass
      float dep = fl < 0.5 && shop > 0.5 ? 5.0 : 4.2, rw = bw; vec3 o = vec3(q.x, q.y, 0.0), dir = vec3(tv.xy, tv.z); vec3 tm = vec3(dir.x > 0.0 ? (rw - o.x) / dir.x : o.x / max(1e-4, -dir.x), dir.y > 0.0 ? (fh - 0.25 - o.y) / dir.y : o.y / max(1e-4, -dir.y), dep / dir.z); float t = min(tm.x, min(tm.y, tm.z)); vec3 h = o + dir * t; vec3 rc = roomCol(id);
      if (t == tm.y) rc = dir.y > 0.0 ? vec3(0.7) : vec3(0.22, 0.17, 0.13); else if (t == tm.x) rc *= 0.72;
      if (t == tm.z) { float s1 = hash21(id + 5.0); rc = mix(rc, vec3(0.2, 0.15, 0.12) + 0.3 * vec3(hash21(id), hash21(id + 1.0), hash21(id + 2.0)), step(0.9, h.y) * step(h.y, 2.1) * step(bw * (0.15 + s1 * 0.3), h.x) * step(h.x, bw * (0.45 + s1 * 0.4))); if (fl < 0.5 && shop > 0.5) { float sh = step(0.12, fract(h.y * 1.6)); rc = mix(vec3(0.25), 0.15 + 0.6 * vec3(hash21(floor(h.xy * vec2(5.0, 1.6)) + id), hash21(floor(h.xy * vec2(5.0, 1.6)) + id + 4.0), hash21(floor(h.xy * vec2(5.0, 1.6)) + id + 8.0)), sh * step(h.y, 2.4)); } }
      if (t == tm.y && dir.y > 0.0) rc += vec3(1.6) * step(abs(fract(h.z * 0.5) - 0.5), 0.12) * step(abs(h.x / rw - 0.5), 0.3);
      rc *= 1.0 - 0.45 * h.z / dep; float occ = hash21(id + floor(uHour * 0.5) * 0.13), nightlit = uHour > 6.0 && uHour < 23.0 ? 0.42 : 0.14; if (st == 1.0 || st == 2.0) { nightlit *= 1.15; occ = mix(occ, hash21(vec2(fl, vS.z * 17.0)), 0.45); } if (fl < 0.5) nightlit = shop > 0.5 ? (uHour > 7.0 || uHour < 2.0 ? 1.0 : 0.2) : 0.35; float lit = step(occ, nightlit);
      float warm = hash21(id + 11.0); vec3 lc = mix(vec3(1.0, 0.72, 0.42), vec3(0.85, 0.93, 1.0), st == 1.0 || st == 2.0 ? 0.35 + 0.5 * warm : warm * warm * 0.7);
      float blind = fl > 0.5 ? step(hash21(id + 21.0), 0.45) * step(mix(r.w, r.z, hash21(id + 31.0) * 0.8), q.y) : 0.0; if (blind > 0.5) rc = mix(vec3(0.62, 0.58, 0.5), vec3(0.35, 0.38, 0.42), hash21(id + 41.0)) * (st == 0.0 || st == 5.0 ? 1.0 : 0.8 + 0.2 * step(0.3, fract(q.y * 9.0))); if (lod > 0.0) rc = mix(rc, vec3(0.42, 0.38, 0.33), lod);
      float see = metalG > 0.5 ? 0.35 : 0.8; ge = rc * lc * lit * (uNight * (blind > 0.5 ? 0.55 : 1.25) * (0.5 + 0.8 * hash21(id + 51.0)) + (fl < 0.5 && shop > 0.5 ? 0.16 : 0.03)) * (1.0 - fr) * see * (blind > 0.5 ? 0.45 + 0.55 * smoothstep(fh, 0.0, q.y) : 0.35 + 0.95 * smoothstep(0.0, fh, h.y)) * 0.95; ge += rc * 0.05 * (1.0 - uNight) * see * (1.0 - fr);
      gcol = mix(glassT, frame, fr); gm = metalG * (1.0 - fr); gr = mix(0.05, 0.5, fr); vec2 tl = vec2(hash21(id + 61.0), hash21(id + 71.0)) - 0.5; gn2 = normalize(gN + (tU * tl.x + tV * tl.y) * 0.022 * (1.0 - fr));
    }
    wall = mix(wall, gcol, inn); fR_ = mix(fR_, gr, inn); fM_ = mix(fM_, gm, inn); fN_ = normalize(mix(fN_, gn2, inn)); fE_ = ge * inn;
  }
}
if (gN.y > 0.8) { wall *= 1.0 - 0.35 * uWet; fR_ = mix(fR_, 0.25, uWet * 0.7); }
diffuseColor.rgb = wall;`,
    rough: 'roughnessFactor = fR_;', metal: 'metalnessFactor = fM_;', normal: 'normal = normalize((viewMatrix * vec4(fN_, 0.0)).xyz);', emissive: 'totalEmissiveRadiance += fE_;',
  }, 'facade');
}
