import { clamp, wrap, damp } from './util.js';
import { groundY, clampToWorld } from './city.js';
import { VEHICLES } from './data.js';

let VID = 1;
export function makeVehicle(type, x, z, yaw, paint) {
  const s = VEHICLES[type];
  return { id: VID++, type, spec: s, x, z, y: groundY(x, z), yaw, vx: 0, vz: 0, w: 0, steer: 0, hp: s.hp, paint: s.paint ?? paint ?? 0x888888, driver: null, passengers: [], ctl: { throttle: 0, brake: 0, steer: 0, hand: false }, roll: 0, pitch: 0, spin: 0, brakeLight: false, skid: 0, siren: false, horn: 0, vy: 0, fl: groundY(x, z), nos: 1, mods: null, dead: false, burn: 0, lights: false, ai: null, owned: false, stolen: false, hitCool: 0, age: 0, power: 1 };
}
/** bolt-on upgrades change a private copy of the spec, never the shared table */
export function applyMods(v, mods) {
  const s = VEHICLES[v.type], m = v.mods = { engine: 0, tyres: 0, armour: 0, nitro: 0, ...mods }, k = v.hp / v.spec.hp;
  v.spec = { ...s, accel: s.accel * (1 + m.engine * .13), vmax: s.vmax * (1 + m.engine * .05), grip: s.grip * (1 + m.tyres * .11), brake: s.brake * (1 + m.tyres * .1), hp: Math.round(s.hp * (1 + m.armour * .45)) }; v.hp = v.spec.hp * k; return v;
}
function floorAt(ramps, x, z) { let y = groundY(x, z), on = null; for (const r of ramps) { const dx = x - r.x, dz = z - r.z; if (dx * dx + dz * dz > 40) continue; const s = Math.sin(r.yaw), c = Math.cos(r.yaw), f = dx * s + dz * c, l = dx * c - dz * s; if (Math.abs(f) <= r.len / 2 && Math.abs(l) <= r.w / 2) { y += r.h * (f / r.len + .5); on = r; } } return { y, on }; }
export { floorAt };
export const fwd = (v) => [Math.sin(v.yaw), Math.cos(v.yaw)];
export const speedOf = (v) => v.vx * Math.sin(v.yaw) + v.vz * Math.cos(v.yaw);

/** Arcade bicycle model: longitudinal engine/brake + friction-limited lateral slip and yaw. */
export function stepVehicle(v, dt, wet = 0, ramps = NONE) {
  if (v.air) return fly(v, dt, ramps);
  const s = v.spec, c = v.ctl, sn = Math.sin(v.yaw), cs = Math.cos(v.yaw);
  let vf = v.vx * sn + v.vz * cs, vl = v.vx * cs - v.vz * sn; // lateral: +right
  const offroad = v.z > 292 ? .55 : 1, grip = s.grip * (1 - wet * .22) * (v.flat ? .62 : 1) * offroad * (.85 + .15 * v.power);
  const alive = !v.dead && v.hp > 0, thr = alive ? c.throttle : 0;
  v.steer = damp(v.steer, clamp(c.steer, -1, 1), 9, dt);
  const smax = .62 / (1 + (vf / 15) ** 2 * .9);
  let a = 0;
  const top = s.vmax * v.power * (v.flat ? .5 : 1) * (v.boost ? 1.22 : 1); if (thr > 0) a += thr * s.accel * v.power * (v.boost ? 2 : 1) * Math.max(0, 1 - (Math.max(0, vf) / top) ** 2) * (vf < 0 ? 2 : 1) * (.55 + .45 * offroad);
  if (c.brake > 0) a -= vf > .6 ? c.brake * s.brake * (1 - wet * .2) : (alive ? c.brake * s.accel * .55 * Math.max(0, 1 + vf / 11) : 0);
  if (c.hand) a -= Math.sign(vf) * Math.min(Math.abs(vf) / dt, 6);
  a -= vf * .012 + vf * Math.abs(vf) * .0009 + (Math.abs(vf) > .1 ? Math.sign(vf) * (thr || c.brake ? .15 : .9) : 0);
  if (!alive) a -= clamp(vf, -1, 1) * 3;
  const vf0 = vf; vf += a * dt; if (!thr && !c.brake && Math.abs(vf) < .12) vf = 0;
  const latGrip = grip * (c.hand ? .42 : 1), slip = Math.abs(vl);
  // yaw: steer angle -> desired yaw rate, capped by available friction
  const want = -vf * Math.tan(v.steer * smax) / s.wb, cap = latGrip * 1.15 / Math.max(3, Math.abs(vf)) * (c.hand ? 2.6 : 1);
  v.w = damp(v.w, clamp(want, -cap, cap), c.hand ? 3.2 : 9, dt);
  const dl = Math.min(slip, latGrip * dt * (1 + slip * .06)); vl -= Math.sign(vl) * dl;
  v.skid = clamp((slip - dl - 1.4) * .35 + (c.hand && Math.abs(vf) > 5 ? .5 : 0) + (c.brake > .9 && vf > 9 ? .25 : 0), 0, 1);
  v.yaw = wrap(v.yaw + v.w * dt);
  // velocity stays in world space, so turning naturally generates slip
  const sn2 = sn, cs2 = cs; v.vx = sn2 * vf + cs2 * vl; v.vz = cs2 * vf - sn2 * vl;
  v.x += v.vx * dt; v.z += v.vz * dt; clampToWorldVel(v, s.hl * .8);
  let F = floorAt(ramps, v.x, v.z); if (F.on && F.y - v.fl > .7) { v.x -= v.vx * dt * 1.5; v.z -= v.vz * dt * 1.5; v.vx *= -.3; v.vz *= -.3; F = floorAt(ramps, v.x, v.z); }
  if (F.y < v.fl - .3 && v.ramp) { v.air = { x: v.x, z: v.z, t: 0, ramp: v.ramp }; v.vy = Math.min(9, v.climb || 0); v.y = v.fl; v.ramp = null; v.speed = vf; return; }
  if (F.on) { v.climb = Math.max(0, (F.y - v.fl) / dt); v.y = damp(v.y, F.y, 45, dt); } else v.y = damp(v.y, F.y, 14, dt); v.ramp = F.on; v.fl = F.y;
  v.brakeLight = alive && (c.brake > .05 && vf > -.5 || c.hand); v.spin += vf * dt / .35;
  v.pitch = damp(v.pitch, F.on ? -Math.atan2(v.climb, Math.max(4, Math.hypot(v.vx, v.vz))) : clamp(-(vf - vf0) / dt * .0042, -.05, .05), F.on ? 16 : 7, dt); v.roll = damp(v.roll, clamp(-v.w * vf * .0052, -.075, .075), 6, dt);
  v.speed = vf; v.hitCool = Math.max(0, v.hitCool - dt); v.horn = Math.max(0, v.horn - dt);
}
const NONE = [];
function fly(v, dt, ramps) {
  v.air.t += dt; v.vy -= 13.5 * dt; v.x += v.vx * dt; v.z += v.vz * dt; v.y += v.vy * dt; v.yaw = wrap(v.yaw + v.w * dt); v.w *= 1 - dt; clampToWorldVel(v, v.spec.hl * .8); v.skid = 0; v.speed = speedOf(v); v.spin += v.speed * dt / .35; v.hitCool = Math.max(0, v.hitCool - dt);
  v.pitch = damp(v.pitch, clamp(-Math.atan2(v.vy, Math.max(6, Math.hypot(v.vx, v.vz))), -.3, .3), 3, dt); v.roll = damp(v.roll, 0, 2, dt); const F = floorAt(ramps, v.x, v.z); if (v.y <= F.y) { v.landed = { ...v.air, vy: v.vy }; v.y = v.fl = F.y; v.vy = 0; v.air = null; v.ramp = F.on; }
}
function clampToWorldVel(v, r) { const x = v.x, z = v.z; clampToWorld(v, r); if (v.x !== x) v.vx *= -.2; if (v.z !== z) v.vz *= -.2; }

const corners = (v, pad = 0) => { const s = Math.sin(v.yaw), c = Math.cos(v.yaw), L = v.spec.hl + pad, W = v.spec.hw + pad; return [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([a, b]) => [v.x + s * L * a + c * W * b, v.z + c * L * a - s * W * b]); };
function proj(p, ax, az) { let a = 1e9, b = -1e9; for (const [x, z] of p) { const d = x * ax + z * az; if (d < a) a = d; if (d > b) b = d; } return [a, b]; }
/** SAT for two convex quads. Returns minimal push of A out of B, or null. */
export function sat(A, B, axes) {
  let best = 1e9, nx = 0, nz = 0;
  for (const [ax, az] of axes) { const [a0, a1] = proj(A, ax, az), [b0, b1] = proj(B, ax, az); const o1 = a1 - b0, o2 = b1 - a0; if (o1 <= 0 || o2 <= 0) return null; if (o1 < o2) { if (o1 < best) { best = o1; nx = -ax; nz = -az; } } else if (o2 < best) { best = o2; nx = ax; nz = az; } }
  return { d: best, nx, nz };
}
const axesOf = (v) => { const s = Math.sin(v.yaw), c = Math.cos(v.yaw); return [[s, c], [c, -s]]; };
const inside = (p, x, z, v) => { const dx = x - v.x, dz = z - v.z, s = Math.sin(v.yaw), c = Math.cos(v.yaw); return Math.abs(dx * s + dz * c) <= v.spec.hl + .05 && Math.abs(dx * c - dz * s) <= v.spec.hw + .05; };
export function pointInVehicle(v, x, z, pad = 0) { const dx = x - v.x, dz = z - v.z, s = Math.sin(v.yaw), c = Math.cos(v.yaw); return Math.abs(dx * s + dz * c) < v.spec.hl + pad && Math.abs(dx * c - dz * s) < v.spec.hw + pad; }

function impulse(v, cx, cz, nx, nz, e, other) {
  const I = (q) => q.spec.mass * (q.spec.hl ** 2 + q.spec.hw ** 2) * 4 / 12 * 1.1, rx = cx - v.x, rz = cz - v.z;
  let rvx = v.vx + v.w * rz, rvz = v.vz - v.w * rx, ox = 0, oz = 0, im = 1 / v.spec.mass, cr = rz * nx - rx * nz; im += cr * cr / I(v);
  if (other) { ox = cx - other.x; oz = cz - other.z; rvx -= other.vx + other.w * oz; rvz -= other.vz - other.w * ox; const c2 = oz * nx - ox * nz; im += 1 / other.spec.mass + c2 * c2 / I(other); }
  const vn = rvx * nx + rvz * nz; if (vn >= 0) return 0;
  const j = -(1 + e) * vn / im, tvx = rvx - vn * nx, tvz = rvz - vn * nz, tl = Math.hypot(tvx, tvz) || 1, jt = Math.min(j * .22, tl * v.spec.mass * .25), fx = j * nx - jt * tvx / tl, fz = j * nz - jt * tvz / tl;
  v.vx += fx / v.spec.mass; v.vz += fz / v.spec.mass; v.w += clamp((rz * fx - rx * fz) / I(v), -3, 3);
  if (other) { other.vx -= fx / other.spec.mass; other.vz -= fz / other.spec.mass; other.w -= clamp((oz * fx - ox * fz) / I(other), -3, 3); }
  return -vn;
}
/** Resolve a vehicle against static geometry. cb(impactSpeed, x, z, collider) */
export function vehicleVsStatic(v, city, cb) {
  const R = v.spec.hl + 1.2, list = city.hash.query(v.x - R, v.z - R, v.x + R, v.z + R, v._q ??= []);
  for (const c of list) {
    if (c.off || v.air && v.y > c.h) continue;
    if (c.t === 0) {
      const P = corners(v), B = [[c.x0, c.z0], [c.x1, c.z0], [c.x1, c.z1], [c.x0, c.z1]], m = sat(P, B, [[1, 0], [0, 1], ...axesOf(v)]); if (!m) continue;
      let px = 0, pz = 0, n = 0; for (const [x, z] of P) if (x > c.x0 - .02 && x < c.x1 + .02 && z > c.z0 - .02 && z < c.z1 + .02) { px += x; pz += z; n++; }
      for (const [x, z] of B) if (inside(P, x, z, v)) { px += x; pz += z; n++; }
      if (!n) { px = clamp(v.x, c.x0, c.x1); pz = clamp(v.z, c.z0, c.z1); n = 1; }
      v.x += m.nx * m.d; v.z += m.nz * m.d; const hit = impulse(v, px / n, pz / n, m.nx, m.nz, .18); if (hit > .5) cb?.(hit, px / n, pz / n, c);
    } else {
      const s = Math.sin(v.yaw), co = Math.cos(v.yaw), dx = c.x - v.x, dz = c.z - v.z, lf = dx * s + dz * co, ll = dx * co - dz * s, qf = clamp(lf, -v.spec.hl, v.spec.hl), ql = clamp(ll, -v.spec.hw, v.spec.hw), ef = lf - qf, el = ll - ql, d2 = ef * ef + el * el; if (d2 > c.r * c.r) continue;
      if (c.soft) { const sp = Math.hypot(v.vx, v.vz); if (sp > 3) { c.off = true; v.vx *= .93; v.vz *= .93; cb?.(sp * .3, c.x, c.z, c); continue; } }
      const d = Math.sqrt(d2) || .001; let nf = -ef / d, nl = -el / d, pen = c.r - d; if (d2 < 1e-5) { nf = -Math.sign(lf); nl = 0; pen = v.spec.hl - Math.abs(lf) + c.r; }
      const nx = nf * s + nl * co, nz = nf * co - nl * s; v.x += nx * pen; v.z += nz * pen; const hit = impulse(v, c.x, c.z, nx, nz, .15); if (hit > .5) cb?.(hit, c.x, c.z, c);
    }
  }
}
export function vehicleVsVehicle(a, b, cb) {
  const dx = a.x - b.x, dz = a.z - b.z, R = a.spec.hl + b.spec.hl + .6; if (dx * dx + dz * dz > R * R || Math.abs(a.y - b.y) > 1.35) return;
  const A = corners(a), B = corners(b), m = sat(A, B, [...axesOf(a), ...axesOf(b)]); if (!m) return;
  let px = 0, pz = 0, n = 0; for (const [x, z] of A) if (inside(B, x, z, b)) { px += x; pz += z; n++; } for (const [x, z] of B) if (inside(A, x, z, a)) { px += x; pz += z; n++; }
  if (!n) { px = (a.x + b.x) / 2; pz = (a.z + b.z) / 2; n = 1; }
  const t = b.spec.mass / (a.spec.mass + b.spec.mass); a.x += m.nx * m.d * t; a.z += m.nz * m.d * t; b.x -= m.nx * m.d * (1 - t); b.z -= m.nz * m.d * (1 - t);
  const hit = impulse(a, px / n, pz / n, m.nx, m.nz, .2, b); if (hit > .5) cb?.(hit, px / n, pz / n, a, b);
}
/** Push a character circle out of statics. */
export function charVsStatic(p, city, r = .32) {
  const l = city.hash.query(p.x - 1, p.z - 1, p.x + 1, p.z + 1, p._q ??= []), base = groundY(p.x, p.z);
  for (const c of l) {
    if (c.off || p.y - base > c.h - .15) continue;
    if (c.t === 0) { const qx = clamp(p.x, c.x0, c.x1), qz = clamp(p.z, c.z0, c.z1), dx = p.x - qx, dz = p.z - qz, d2 = dx * dx + dz * dz; if (d2 > r * r) continue;
      if (d2 > 1e-8) { const d = Math.sqrt(d2); p.x = qx + dx / d * r; p.z = qz + dz / d * r; } else { const e = [[p.x - c.x0, -1, 0], [c.x1 - p.x, 1, 0], [p.z - c.z0, 0, -1], [c.z1 - p.z, 0, 1]].sort((a, b) => a[0] - b[0])[0]; p.x += e[1] * (e[0] + r); p.z += e[2] * (e[0] + r); } }
    else { const dx = p.x - c.x, dz = p.z - c.z, R = c.r + r, d2 = dx * dx + dz * dz; if (d2 < R * R) { const d = Math.sqrt(d2) || .01; p.x = c.x + dx / d * R; p.z = c.z + dz / d * R; } }
  }
}
export function charVsVehicle(p, v, r = .3) {
  const dx = p.x - v.x, dz = p.z - v.z; if (dx * dx + dz * dz > 16) return null;
  const s = Math.sin(v.yaw), c = Math.cos(v.yaw), lf = dx * s + dz * c, ll = dx * c - dz * s, L = v.spec.hl + r, W = v.spec.hw + r; if (Math.abs(lf) > L || Math.abs(ll) > W || p.y - v.y > v.spec.h || v.y - p.y > 1.7) return null;
  const pf = L - Math.abs(lf), pl = W - Math.abs(ll); let nf = 0, nl = 0; if (pf < pl) nf = Math.sign(lf) * pf; else nl = Math.sign(ll) * pl;
  p.x += nf * s + nl * c; p.z += nf * c - nl * s; const l = Math.hypot(nf, nl) || 1, nx = (nf * s + nl * c) / l, nz = (nf * c - nl * s) / l;
  return { rel: (v.vx - (p.vx || 0)) * nx + (v.vz - (p.vz || 0)) * nz, nx, nz };
}
// ---------- ray casts (2.5D). Returns nearest t.
export function rayStatic(city, ox, oy, oz, dx, dy, dz, max) {
  let best = max, hit = null; const step = 14, n = Math.ceil(max / step), seen = rayStatic.q ??= [];
  for (let i = 0; i < n; i++) {
    const t0 = i * step; if (t0 > best) break; const t1 = Math.min(max, t0 + step), xa = ox + dx * t0, xb = ox + dx * t1, za = oz + dz * t0, zb = oz + dz * t1;
    for (const c of city.hash.query(Math.min(xa, xb), Math.min(za, zb), Math.max(xa, xb), Math.max(za, zb), seen)) {
      if (c.off) continue; let t;
      if (c.t === 0) { const t2 = slab(ox, oy, oz, dx, dy, dz, c.x0, 0, c.z0, c.x1, c.h, c.z1); if (t2 === null) continue; t = t2; }
      else { const fx = ox - c.x, fz = oz - c.z, a = dx * dx + dz * dz, b = fx * dx + fz * dz, q = b * b - a * (fx * fx + fz * fz - c.r * c.r); if (q < 0 || a < 1e-9) continue; t = (-b - Math.sqrt(q)) / a; const y = oy + dy * t; if (t < 0 || y > c.h) continue; }
      if (t >= 0 && t < best) { best = t; hit = c; }
    }
  }
  if (dy < 0) { const t = -(oy - .02 - Math.min(0, groundY(ox, oz))) / dy; if (t > 0 && t < best) { best = t; hit = { ground: true }; } }
  return { t: best, hit };
}
function slab(ox, oy, oz, dx, dy, dz, x0, y0, z0, x1, y1, z1) {
  let a = 0, b = 1e9; for (const [o, d, l, h] of [[ox, dx, x0, x1], [oy, dy, y0, y1], [oz, dz, z0, z1]]) { if (Math.abs(d) < 1e-9) { if (o < l || o > h) return null; } else { let p = (l - o) / d, q = (h - o) / d; if (p > q) [p, q] = [q, p]; if (p > a) a = p; if (q < b) b = q; if (a > b) return null; } } return a;
}
export function rayVehicle(v, ox, oy, oz, dx, dy, dz) {
  const s = Math.sin(v.yaw), c = Math.cos(v.yaw), rx = ox - v.x, rz = oz - v.z; return slab(rx * c - rz * s, oy - v.y, rx * s + rz * c, dx * c - dz * s, dy, dx * s + dz * c, -v.spec.hw, .15, -v.spec.hl, v.spec.hw, v.spec.h, v.spec.hl);
}
export function rayChar(p, ox, oy, oz, dx, dy, dz, r = .3) {
  const fx = ox - p.x, fz = oz - p.z, a = dx * dx + dz * dz; if (a < 1e-9) return null; const b = fx * dx + fz * dz, q = b * b - a * (fx * fx + fz * fz - r * r); if (q < 0) return null; const t = (-b - Math.sqrt(q)) / a, y = oy + dy * t - p.y; if (t < 0 || y < 0 || y > (p.crouch ? 1.2 : 1.85)) return null; return { t, head: y > (p.crouch ? .95 : 1.55) };
}
export function los(city, a, b, h = 1.5) { const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz); if (d < .5) return true; const r = rayStatic(city, a.x, (a.y || 0) + h, a.z, dx / d, 0, dz / d, d); return !r.hit || r.t > d - .5; }
