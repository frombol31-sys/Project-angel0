// Civilian (and routed police) driving: path following with signals, gaps, yielding and overtaking of deadlocks.
import { clamp, wrap, dist2, heading } from './util.js';
import { signal, shortest } from './city.js';
import { makeVehicle, stepVehicle } from './physics.js';
import { VEHICLES, PAINTS } from './data.js';

export function lanePath(city, lane, from = 0) {
  const pts = [], n = Math.max(2, Math.ceil((lane.len - from) / 4)); for (let k = 0; k <= n; k++) { const t = (from + (lane.len - from) * k / n) / lane.len; pts.push({ x: lane.x0 + (lane.x1 - lane.x0) * t, z: lane.z0 + (lane.z1 - lane.z0) * t, v: 1 }); }
  pts[pts.length - 1].stop = lane; return pts;
}
export function connector(a, b) {
  const pts = [], dot = a.dx * b.dx + a.dz * b.dz; if (dot > .5) { const L = Math.hypot(b.x0 - a.x1, b.z0 - a.z1), n = Math.ceil(L / 4); for (let k = 1; k < n; k++) pts.push({ x: a.x1 + (b.x0 - a.x1) * k / n, z: a.z1 + (b.z0 - a.z1) * k / n, v: 1 }); return pts; }
  const cx = a.dx ? b.x0 : a.x1, cz = a.dx ? a.z1 : b.z0; for (let k = 1; k < 7; k++) { const t = k / 7, q = 1 - t; pts.push({ x: q * q * a.x1 + 2 * q * t * cx + t * t * b.x0, z: q * q * a.z1 + 2 * q * t * cz + t * t * b.z0, v: .5 }); } return pts;
}
export function startAI(v, city, laneId, from, rng, opt = {}) { const ln = city.lanes[laneId]; v.ai = { lane: laneId, path: lanePath(city, ln, from), i: 0, next: null, temper: rng.range(.82, 1.14), stuck: 0, honk: 0, panic: 0, ...opt }; }
/** route over the road graph: returns list of lane ids from node a to node b */
export function roadRoute(city, a, b) { const p = shortest(city.nodes.length, a, b, (u, f) => { for (const l of city.nodes[u].out) { const q = city.lanes[l]; if (q.idx === 0) f(q.to, q.len + 15); } }); return p; }
export function nearestNode(city, p) { let b = 0, d = 1e9; for (const n of city.nodes) { const q = dist2(n, p); if (q < d) { d = q; b = n.id; } } return b; }

export function driveAI(w, v, dt) {
  const a = v.ai, city = w.city, P = a.path; if (!P) return;
  while (a.i < P.length - 2 && (P[a.i + 1].x - P[a.i].x) * (v.x - P[a.i + 1].x) + (P[a.i + 1].z - P[a.i].z) * (v.z - P[a.i + 1].z) > 0) a.i++;
  // extend the path
  if (P.length - a.i < 14) {
    const ln = city.lanes[a.lane]; let opts = ln.next;
    if (a.route) { const want = a.route[a.route.indexOf(ln.to) + 1]; const f = city.nodes[ln.to].out.filter(o => city.lanes[o].to === want); if (f.length) opts = f; else if (a.route[a.route.length - 1] === ln.to) a.arrived = true; }
    const nx = w.rng.pick(opts), nl = city.lanes[nx]; const c = connector(ln, nl), left = ln.dx * nl.dz - ln.dz * nl.dx < -.5; P[P.length - 1].left = left; P.push(...c, ...lanePath(city, nl)); a.lane = nx; if (a.i > 30) { P.splice(0, a.i - 4); a.i = 4; }
  }
  const sp = v.speed || 0, look = clamp(3.2 + sp * .42, 3.5, 12); let acc = 0, k = a.i, tx, tz, px = v.x, pz = v.z;
  for (k = a.i + 1; k < P.length; k++) { acc = Math.hypot(P[k].x - v.x, P[k].z - v.z); if (acc > look) break; } k = Math.min(k, P.length - 1); tx = P[k].x; tz = P[k].z;
  const err = wrap(heading(tx - v.x, tz - v.z) - v.yaw);
  const siren = v.siren, lim = siren ? 27 : (city.segs[city.lanes[a.lane].seg].lanes > 1 ? 13.5 : 10.5) * a.temper * (a.panic > 0 ? 1.7 : 1) * (1 - w.wet * .15);
  let target = lim * (1 - Math.min(.65, Math.abs(err) * .9));
  // curves + stop lines ahead
  let d = 0, cx = v.x, cz = v.z; const brakeD = sp * sp / (2 * 4.5) + 5;
  for (let q = a.i + 1; q < P.length && d < Math.max(brakeD, 16); q++) {
    d += Math.hypot(P[q].x - cx, P[q].z - cz); cx = P[q].x; cz = P[q].z; if (P[q].v < 1) target = Math.min(target, (siren ? 11 : 6.2) + d * .5);
    if (P[q].stop && !siren && a.panic <= 0) { const L = P[q].stop, n = city.nodes[L.to], s = signal(n, L.axis, w.time); let halt = s === 2 || (s === 1 && d > sp * sp / 14); if (!halt && P[q].left && d < 9) halt = oncoming(w, v, L, n); if (halt) target = Math.min(target, Math.max(0, (d - 2.4) * .8)); if (halt && d < 6) a.waiting = .5; }
  }
  a.waiting = Math.max(0, (a.waiting || 0) - dt);
  // gap keeping
  const s = Math.sin(v.yaw), c = Math.cos(v.yaw); let gap = 99, who = null; const steerLat = clamp(err, -.5, .5);
  for (const o of w.vehicles) { if (o === v) continue; const dx = o.x - v.x, dz = o.z - v.z; if (dx * dx + dz * dz > 900) continue; const lf = dx * s + dz * c, ll = dx * c - dz * s - steerLat * lf * .8; if (lf < 1 || lf > 28) continue;
    const al = Math.abs(Math.cos(o.yaw - v.yaw)), ext = o.spec.hl * al + o.spec.hw * (1 - al), wid = o.spec.hw * al + o.spec.hl * (1 - al) * .8; if (Math.abs(ll) > v.spec.hw + wid + .15) continue; const g = lf - v.spec.hl - ext; if (g < gap) { gap = g; who = o; } }
  for (const o of w.chars) { if (o.veh || o.dead && !siren) { if (!o.dead) continue; } const dx = o.x - v.x, dz = o.z - v.z; if (dx * dx + dz * dz > 400) continue; const lf = dx * s + dz * c, ll = dx * c - dz * s - steerLat * lf * .8; if (lf < 1 || lf > 16 || Math.abs(ll) > v.spec.hw + .55) continue; const g = lf - v.spec.hl - .6; if (g < gap) { gap = g; who = o; } }
  if (gap < 28 && a.panic <= 0) { const lead = who.spec ? Math.max(0, who.vx * s + who.vz * c) : 0; target = Math.min(target, Math.max(0, lead + (gap - 1.8 - sp * .35) * .9)); if (gap < 1.2) target = 0; }
  if (sp < .5 && !a.waiting) { a.stuck += dt; if (a.stuck > 5 && a.honk <= 0 && gap < 5) { v.horn = .5; a.honk = w.rng.range(4, 10); } if (a.stuck > 7 && who?.spec && who.ai && v.id < who.id) target = 2.5; } else a.stuck = Math.max(0, a.stuck - dt * 2);
  a.honk -= dt; a.panic -= dt;
  const e = target - sp; v.ctl.throttle = e > 0 ? clamp(e * .5, 0, siren ? 1 : .75) : 0; v.ctl.brake = e < -.4 && sp > .15 ? clamp(-e * .28, 0, 1) : 0; if (target < .2 && sp < .6) { v.ctl.brake = sp > .02 ? .4 : 0; v.vx *= .8; v.vz *= .8; } v.ctl.hand = false;
  v.ctl.steer = clamp(-err * 2.4, -1, 1); v.signal = P[a.i].v < 1 || P[Math.min(P.length - 1, a.i + 2)].v < 1 ? 1 : 0;
}
function oncoming(w, v, L, n) { for (const o of w.vehicles) { if (o === v) continue; const dot = Math.sin(o.yaw) * L.dx + Math.cos(o.yaw) * L.dz; if (dot > -.8 || (o.speed || 0) < 2.5) continue; const ax = (o.x - n.x) * L.dx + (o.z - n.z) * L.dz, lat = Math.abs((o.x - n.x) * L.dz - (o.z - n.z) * L.dx); if (lat < 9 && ax > -3 && ax < 26) return true; } return false; }

/** Pursuit driving: straight at a point when close, routed otherwise. */
export function chaseAI(w, v, tgt, dt, ram) {
  const dx = tgt.x - v.x, dz = tgt.z - v.z, d = Math.hypot(dx, dz), a = v.ai ??= {}; const lead = clamp(d / 22, 0, 1.1), tx = tgt.x + (tgt.vx || 0) * lead, tz = tgt.z + (tgt.vz || 0) * lead;
  let want = heading(tx - v.x, tz - v.z); const sp = v.speed || 0;
  // whisker avoidance
  const probe = (off, len) => { const y = v.yaw + off, r = w.ray(v.x + Math.sin(y) * v.spec.hl, .6, v.z + Math.cos(y) * v.spec.hl, Math.sin(y), 0, Math.cos(y), len); return r.hit && !r.hit.soft ? r.t : len; };
  const L = 6 + Math.abs(sp) * .7, l = probe(.35, L), r = probe(-.35, L), f = probe(0, L); let err = wrap(want - v.yaw); if (f < L * .9 || l < L * .6 || r < L * .6) err = clamp(err, -.5, .5) + (l - r) / L * 1.5;
  a.rev = Math.max(0, (a.rev || 0) - dt); if (Math.abs(sp) < 1 && d > 7) a.st = (a.st || 0) + dt; else a.st = 0; if (a.st > 1.4) { a.rev = 1.3; a.st = 0; }
  if (a.rev > 0) { v.ctl.throttle = 0; v.ctl.brake = 1; v.ctl.steer = clamp(err * 2, -1, 1); v.ctl.hand = false; return; }
  const tsp = Math.hypot(tgt.vx || 0, tgt.vz || 0); let target = ram ? 40 : tsp + clamp((d - 7) * .8, -4, 20); target = Math.min(target, 9 + 30 * Math.max(0, 1 - Math.abs(err)), 6 + f * 1.3); if (!ram && d < 7 && tsp < 2) target = 0;
  const e = target - sp; v.ctl.throttle = e > 0 ? 1 : 0; v.ctl.brake = e < -2 && sp > 0 ? clamp(-e * .2, 0, 1) : 0; if (target <= 0 && Math.abs(sp) < 1.5) { v.ctl.brake = 0; v.vx *= .85; v.vz *= .85; } v.ctl.steer = clamp(-err * 2.2, -1, 1); v.ctl.hand = Math.abs(err) > 1.1 && sp > 9;
}

const pool = Object.entries(VEHICLES).flatMap(([k, s]) => s.freq ? [[k, s.freq]] : []);
export function randomType(rng, rich) { const p = pool.map(([k, f]) => [k, /sport|apex|muscle/.test(k) ? f * (rich ? 3 : .8) : f]); let t = rng.next() * p.reduce((a, q) => a + q[1], 0); for (const [k, f] of p) if ((t -= f) <= 0) return k; return 'sedan'; }

export function manageTraffic(w, dt) {
  const P = w.focus; w._tt = (w._tt || 0) - dt; if (w._tt > 0) return; w._tt = .3;
  const hour = w.clock.hour, dens = (hour < 5 ? .35 : hour < 7 ? .7 : hour < 21 ? 1 : .7) * w.opts.traffic; let moving = 0;
  for (let i = w.vehicles.length - 1; i >= 0; i--) { const v = w.vehicles[i]; if (v.keep || v === w.player.veh) continue; const d = Math.sqrt(dist2(v, P));
    const far = d > (v.parked ? 135 : 175), stuck = v.ai?.stuck > 14 && !w.visible(v) && d > 40, wreck = v.dead && (v.age > 45 || d > 90) && !w.visible(v);
    if ((far || stuck || wreck) && !v.siren && !(v.touched && d < 260 && !v.dead)) { if (v.spot) v.spot.live = false; w.removeVehicle(v); continue; } if (v.ai && !v.siren) moving++; }
  if (w.opts.noSpawn) return;
  for (const s of w.city.parking) { if (!s.taken || s.live) continue; const d = dist2(s, P); if (d < 100 * 100 && (d > 60 * 60 || w.boot)) { const v = makeVehicle(s.type ??= randomType(w.rng), s.x, s.z, s.yaw, s.paint ??= w.rng.pick(PAINTS)); v.parked = true; v.spot = s; s.live = true; w.vehicles.push(v); } }
  let tries = 6; while (moving < 24 * dens && tries-- > 0) { const id = w.rng.int(0, w.city.lanes.length - 1), ln = w.city.lanes[id], from = w.rng.range(0, ln.len * .7), t = from / ln.len, x = ln.x0 + (ln.x1 - ln.x0) * t, z = ln.z0 + (ln.z1 - ln.z0) * t, d = Math.hypot(x - P.x, z - P.z); if (d > 150 || d < (w.boot ? 18 : 62) || (!w.boot && d < 105 && w.visible({ x, z }))) continue; if (w.vehicles.some(o => Math.hypot(o.x - x, o.z - z) < 11)) continue;
    const patrol = w.rng.chance(.045), v = makeVehicle(patrol ? 'police' : randomType(w.rng, w.zoneAt(x, z) === 'downtown'), x, z, heading(ln.dx, ln.dz), w.rng.pick(PAINTS)); startAI(v, w.city, id, from, w.rng); v.vx = ln.dx * 8; v.vz = ln.dz * 8; w.vehicles.push(v); moving++;
    const dr = w.spawnChar(patrol ? 'cop' : 'civ', x, z, 0, patrol ? { model: 'cop1', weapon: 'pistol' } : {}); w.seat(dr, v); if (patrol) v.patrol = true; }
}
export { stepVehicle };
