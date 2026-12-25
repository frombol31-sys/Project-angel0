// The city's extras: police helicopter, roadblocks, grenades, stunt ramps, hidden bundles, street muggings, achievements.
import { RNG, damp, dampAngle, dist, dist2, heading } from './util.js';
import { groundY, clampToWorld } from './city.js';
import { makeVehicle, speedOf } from './physics.js';
import { WEAPONS } from './data.js';

/** a ramp climbs along its yaw: height 0 at the back edge, h at the lip */
export const RAMPS = [
  { id: 'square', name: 'Founders Square', x: -72, z: -35, yaw: -Math.PI / 2 }, { id: 'gardens', name: 'Marlin Gardens', x: 48, z: -65, yaw: 0 },
  { id: 'quay', name: 'North Quay', x: 338, z: 15, yaw: 0 }, { id: 'cannery', name: 'Cannery Yard', x: 308, z: 174, yaw: 0 },
  { id: 'crane', name: 'Crane Road', x: 350, z: 96, yaw: Math.PI }, { id: 'docks', name: 'Dock Gate', x: 320, z: 189, yaw: Math.PI },
].map(r => ({ len: 8, w: 4.2, h: 1.9, ...r }));

const stashCache = new Map();
/** the spot deepest inside each block's alleys that can really be walked to */
function stashSpots(city) {
  if (stashCache.has(city.seed)) return stashCache.get(city.seed); const out = [], S = 1.5, r = new RNG(city.seed ^ 0x51a5);
  const free = (x, z) => { for (const c of city.hash.query(x - 1, z - 1, x + 1, z + 1)) { if (c.t === 0 ? x > c.x0 - .7 && x < c.x1 + .7 && z > c.z0 - .7 && z < c.z1 + .7 : Math.hypot(x - c.x, z - c.z) < c.r + .7) return false; } return true; };
  for (const b of city.blocks) {
    const W = Math.floor((b.x1 - b.x0) / S), H = Math.floor((b.z1 - b.z0) / S), D = new Int16Array(W * H).fill(-1), q = [], at = (i) => [b.x0 + (i % W + .5) * S, b.z0 + (Math.floor(i / W) + .5) * S];
    for (let i = 0; i < W * H; i++) { const x = i % W, z = Math.floor(i / W); if ((x === 0 || z === 0 || x === W - 1 || z === H - 1) && free(...at(i))) { D[i] = 0; q.push(i); } }
    let best = -1; for (let k = 0; k < q.length; k++) { const i = q[k], x = i % W, z = Math.floor(i / W); if (best < 0 || D[i] > D[best]) best = i; for (const [n, ok] of [[i - 1, x > 0], [i + 1, x < W - 1], [i - W, z > 0], [i + W, z < H - 1]]) if (ok && D[n] < 0 && free(...at(n))) { D[n] = D[i] + 1; q.push(n); } }
    if (best >= 0 && D[best] >= 5) { const [x, z] = at(best); out.push({ x, z, k: r.next() }); }
  }
  const l = out.sort((a, b) => a.k - b.k).slice(0, 21).concat([{ x: -12.5, z: 416 }, { x: -426, z: 326 }, { x: 396, z: 326 }]).map((p, id) => ({ id, x: p.x, z: p.z })); stashCache.set(city.seed, l); return l;
}

export const ACHIEVEMENTS = [
  { id: 'start', name: 'Six years gone', text: 'Finish your first mission', ok: (w) => w.missions.done.size >= 1 },
  { id: 'story', name: 'Twice a day', text: 'Finish the story', ok: (w) => w.missions.done.size >= 10 },
  { id: 'rich', name: 'Debt is gone', text: 'Earn $100,000 in total', ok: (w) => w.stats.earned >= 1e5 },
  { id: 'evade', name: 'Ghost of the harbour', text: 'Escape a wanted level of four or more', ok: (w) => w.ex.n.evade >= 1 },
  { id: 'heli', name: 'No fly zone', text: 'Shoot down a police helicopter', ok: (w) => w.ex.n.heli >= 1 },
  { id: 'stash10', name: 'Beachcomber', text: 'Find ten of Joey\'s bundles', ok: (w) => w.ex.found.size >= 10 },
  { id: 'stash', name: 'Everything he left', text: 'Find every one of Joey\'s bundles', ok: (w) => w.ex.found.size >= w.ex.stash.length },
  { id: 'air', name: 'Hang time', text: 'Fly 30 metres off a ramp', ok: (w) => w.ex.n.best >= 30 },
  { id: 'ramps', name: 'Stunt show', text: 'Land a jump off every ramp', ok: (w) => w.ex.jumps.size >= RAMPS.length },
  { id: 'garage', name: 'Collector', text: 'Own four cars', ok: (w) => w.eco.garage.length >= 4 },
  { id: 'props', name: 'Landlord', text: 'Own all three businesses', ok: (w) => Object.keys(w.eco.props).length >= 3 },
  { id: 'tuned', name: 'Under the bonnet', text: 'Fit nitrous to a car', ok: (w) => w.eco.garage.some(c => c.mods?.nitro) },
  { id: 'thief', name: 'Good neighbour', text: 'Stop three muggers', ok: (w) => w.ex.n.thief >= 3 },
  { id: 'taxi', name: 'Keep the change', text: 'Finish a taxi shift', ok: (w) => w.ex.n.taxi >= 1 },
  { id: 'race', name: 'Checkered', text: 'Win all three street races', ok: (w) => w.ex.n.races.length >= 3 },
  { id: 'miles', name: 'Night shift', text: 'Drive 30 kilometres', ok: (w) => w.stats.driven >= 3e4 },
];

export class Extras {
  constructor(w) {
    this.w = w; this.ramps = RAMPS; this.stash = stashSpots(w.city); this.shots = []; this.spikes = []; this.heli = null; this.blockT = 8; this.mugT = 70; this.heliT = 0; this.tick = 0; this.load(null);
    const E = w.ev; E.on('wanted', n => { this.peak = Math.max(this.peak || 0, n); }); E.on('evaded', () => { if ((this.peak || 0) >= 4 && !w.missions.starting) this.n.evade++; this.peak = 0; }); for (const k of ['wasted', 'busted']) E.on(k, () => { this.peak = 0; });
    E.on('death', c => { if (c === this.thief) { w.pickups.push({ type: 'bag', x: c.x, z: c.z, t: 90, cb: () => { this.n.thief++; w.eco.earn(w.rng.int(12, 30) * 10, 'Stolen bag returned'); } }); this.thief = null; w.ev.emit('toast', 'He dropped the bag. Pick it up'); } });
  }
  // ---- saving
  save() { return { found: [...this.found], jumps: [...this.jumps], ach: [...this.ach], n: { ...this.n, races: this.n.races.slice() } }; }
  load(s) {
    s = s && typeof s === 'object' ? s : {}; const arr = (a) => Array.isArray(a) ? a : [], num = (v) => Number.isFinite(v) ? v : 0, n = s.n || {}; this.found = new Set(arr(s.found).filter(i => this.stash.some(q => q.id === i))); this.jumps = new Set(arr(s.jumps).filter(i => RAMPS.some(r => r.id === i))); this.ach = new Set(arr(s.ach).filter(i => ACHIEVEMENTS.some(a => a.id === i)));
    this.n = { heli: num(n.heli), thief: num(n.thief), taxi: num(n.taxi), evade: num(n.evade), best: num(n.best), races: arr(n.races) }; this.heli = null; this.thief = null; this.shots.length = this.spikes.length = 0; this.peak = 0; this.placeStash();
  }
  placeStash() { const w = this.w; w.pickups = w.pickups.filter(p => p.type !== 'stash'); for (const s of this.stash) if (!this.found.has(s.id)) w.pickups.push({ type: 'stash', x: s.x, z: s.z, cb: () => { this.found.add(s.id); const k = this.found.size, all = k === this.stash.length; w.eco.earn(all ? 15000 : 250, `Joey's bundle ${k} of ${this.stash.length}`); if (all) w.ev.emit('toast', 'That was the last of them. Joey kept the best for the end'); } }); }
  // ---- tick
  update(dt) {
    const w = this.w; this.grenades(dt); this.helicopter(dt); this.roadblock(dt); this.spikeTick(); this.mugging(dt);
    if ((this.tick -= dt) <= 0) { this.tick = 1; for (const a of ACHIEVEMENTS) if (!this.ach.has(a.id) && a.ok(w)) { this.ach.add(a.id); w.ev.emit('achievement', a); w.eco.earn(250, a.name); } }
  }
  // ---- grenades
  throwNade(from, R, by) { this.shots.push({ x: from.x, y: from.y + .2, z: from.z, vx: R.dx * 17, vy: R.dy * 17 + 4.2, vz: R.dz * 17, t: 2.3, by }); this.w.ev.emit('throw', by); }
  grenades(dt) {
    const w = this.w; for (const g of this.shots.slice()) {
      g.vy -= 14 * dt; const L = Math.hypot(g.vx, g.vy, g.vz) * dt; if (L > 1e-4) { const k = dt / L, h = w.ray(g.x, g.y, g.z, g.vx * k, g.vy * k, g.vz * k, L + .1); if (h.hit && !h.hit.ground && !h.hit.soft) { const nx = Math.abs(g.vx) > Math.abs(g.vz); if (nx) g.vx *= -.35; else g.vz *= -.35; g.vx *= .7; g.vz *= .7; } }
      g.x += g.vx * dt; g.y += g.vy * dt; g.z += g.vz * dt; const f = groundY(g.x, g.z) + .07; if (g.y < f) { g.y = f; if (g.vy < -2) w.ev.emit('clink', g); g.vy *= -.34; g.vx *= .62; g.vz *= .62; }
      if ((g.t -= dt) <= 0) { this.shots.splice(this.shots.indexOf(g), 1); w.blast(g, g.by, 8.5, 190); if (g.by === w.player) w.police.crime('explosion', null, { loud: true }); }
    }
  }
  // ---- helicopter
  roof(x, z) { let h = 0; for (const c of this.w.city.hash.query(x - 9, z - 9, x + 9, z + 9)) if (c.t === 0 && c.h > h && x > c.x0 - 9 && x < c.x1 + 9 && z > c.z0 - 9 && z < c.z1 + 9) h = c.h; return h; }
  helicopter(dt) {
    const w = this.w, P = w.player, S = w.police.stars; let h = this.heli;
    if (!h) { this.heliT -= dt; if (S >= 3 && !w.opts.noHeli && this.heliT <= 0 && !P.dead) { const a = w.rng.range(0, 6.28); h = this.heli = { x: P.x + Math.sin(a) * 190, z: P.z + Math.cos(a) * 190, y: 70, vx: 0, vz: 0, yaw: a + Math.PI, hp: 260, spin: 0, cool: 3, sees: false, tilt: 0, away: false, fall: 0 }; w.ev.emit('heli', h); } return; }
    h.spin += dt * 38;
    if (h.down) { h.fall += dt; h.vy -= 9 * dt; h.yaw += 4.5 * dt; h.x += h.vx * dt; h.z += h.vz * dt; h.y += h.vy * dt; const f = Math.max(groundY(h.x, h.z), this.under(h)); if (h.y <= f + 1) { this.heli = null; this.heliT = 45; w.blast({ x: h.x, y: f, z: h.z }, null, 10, 170); w.ev.emit('heliDown', h); } return; }
    h.away = S < 3 || P.dead; const T = w.police.seen ? P : w.police.last, a = heading(T.x - h.x, T.z - h.z), d = Math.hypot(T.x - h.x, T.z - h.z), orb = w.time * .35, tx = T.x + Math.sin(orb) * 16, tz = T.z + Math.cos(orb) * 16, dx = h.away ? Math.sin(h.yaw) * 90 : tx - h.x, dz = h.away ? Math.cos(h.yaw) * 90 : tz - h.z, D = Math.hypot(dx, dz) || 1, sp = Math.min(29, D * .7);
    h.vx = damp(h.vx, dx / D * sp, 1.1, dt); h.vz = damp(h.vz, dz / D * sp, 1.1, dt); h.x += h.vx * dt; h.z += h.vz * dt; const ty = Math.max(30, this.roof(h.x + h.vx * 1.2, h.z + h.vz * 1.2) + 9) + (h.away ? 40 : 0); h.y = damp(h.y, ty, ty > h.y ? 1.6 : .5, dt); if (!h.away) h.yaw = dampAngle(h.yaw, D > 25 ? heading(h.vx, h.vz) : a, 1.6, dt); h.tilt = damp(h.tilt, Math.hypot(h.vx, h.vz) * .009, 2, dt);
    if (h.away && dist2(h, P) > 230 * 230) { this.heli = null; this.heliT = 6; return; }
    h.look = { x: T.x, y: (T.y || 0) + .5, z: T.z }; const ex = P.x - h.x, ey = (P.y || 0) + 1.2 - h.y, ez = P.z - h.z, L = Math.hypot(ex, ey, ez); h.sees = !h.away && Math.hypot(ex, ez) < 62 && w.ray(h.x, h.y, h.z, ex / L, ey / L, ez / L, L).t > L - 1.5;
    h.cool -= dt; if (h.sees && S >= 4 && h.cool <= 0 && d < 55) { h.burst = (h.burst || 6) - 1; h.cool = h.burst > 0 ? .13 : 3.2; if (h.burst <= 0) h.burst = 6; const m = { x: h.x + ex / L * 3, y: h.y + ey / L * 3, z: h.z + ez / L * 3 }; w.bullet(h, m, ex / L, ey / L, ez / L, { ...WEAPONS.rifle, dmg: 9, range: 110 }, .035 + Math.hypot(P.vx || 0, P.vz || 0) * .0022); w.ev.emit('shot', { by: h, w: 'rifle', at: m }); }
  }
  under(h) { let y = 0; for (const c of this.w.city.hash.query(h.x - 1, h.z - 1, h.x + 1, h.z + 1)) if (c.t === 0 && h.x > c.x0 && h.x < c.x1 && h.z > c.z0 && h.z < c.z1 && c.h < h.y + 2) y = Math.max(y, c.h); return y; }
  /** ray against the airframe: distance or null */
  rayHeli(ox, oy, oz, dx, dy, dz) { const h = this.heli; if (!h || h.down) return null; const fx = h.x - ox, fy = h.y - oy, fz = h.z - oz, t = fx * dx + fy * dy + fz * dz; if (t < 0) return null; return (fx - dx * t) ** 2 + (fy - dy * t) ** 2 + (fz - dz * t) ** 2 < 2.1 ** 2 ? Math.max(0, t - 1.6) : null; }
  hitHeli(dmg, by) { const h = this.heli; if (!h || h.down) return; h.hp -= dmg; if (by === this.w.player) this.w.police.crime('copAssault', null, { sure: true }); if (h.hp <= 0) { h.down = true; h.vy = 0; h.sees = false; if (by === this.w.player) { this.n.heli++; this.w.police.crime('copKill', null, { sure: true }); } this.w.ev.emit('toast', 'The helicopter is going down'); } }
  // ---- roadblocks
  roadblock(dt) {
    const w = this.w, P = w.player, v = P.veh; if (w.police.stars < 3 || !v || w.opts.noSpawn) { this.blockT = 8; return; } if ((this.blockT -= dt) > 0 || Math.abs(speedOf(v)) < 10) return; this.blockT = 1.5;
    const s = Math.hypot(v.vx, v.vz), ux = v.vx / s, uz = v.vz / s, D = 125, p = { x: P.x + ux * D, z: P.z + uz * D }, L = w.police.lane(p), l = w.city.lanes[L.id]; if (L.d > 9 || L.from < 14 || L.from > l.len - 14 || Math.abs(l.dx * ux + l.dz * uz) < .8) return;
    if (this.placeBlock(l, L.from, Math.sign(l.dx * ux + l.dz * uz))) this.blockT = 24;
  }
  placeBlock(l, from, dir = 1) {
    const w = this.w, seg = w.city.segs[l.seg], a = w.city.nodes[seg.a], ns = seg.axis === 'x', c = { x: ns ? a.x : l.x0 + l.dx * from, z: ns ? l.z0 + l.dz * from : a.z }, wide = (seg.lanes > 1 ? 20 : 12), off = wide > 12 ? [-6.3, 0, 6.3] : [-3, 3], side = (u, f = 0) => ns ? { x: c.x + u, z: c.z + f * dir * l.dz } : { x: c.x + f * dir * l.dx, z: c.z + u }, hd = heading(l.dx * dir, l.dz * dir);
    if (w.vehicles.some(o => dist2(o, c) < 81 && (o === w.player.veh || o.unit || o.mission || o.owned))) return null; for (const o of w.vehicles.slice()) if (dist2(o, c) < 121 && !o.parked) w.removeVehicle(o);
    const out = off.map((u, i) => { const p = side(u, i % 2 ? .8 : 0), v = makeVehicle('police', p.x, p.z, hd + Math.PI / 2 + (i % 2 ? .18 : -.12), 0x0b0d12); Object.assign(v, { unit: true, siren: true, keep: true, lights: true, hold: w.time + 16, crew: 1 }); w.vehicles.push(v); const q = side(u + (i % 2 ? 1 : -1), 3.2), o = w.spawnChar('cop', q.x, q.z, hd + Math.PI, { model: w.police.stars >= 4 ? 'swat' : i % 2 ? 'cop1' : 'cop2', weapon: i % 2 ? 'shotgun' : 'pistol' }); o.unit = v; return v; });
    const k = w.rng.pick([-1, 1]), e = side(k * wide * .23, -11); this.spikes.push({ x: e.x, z: e.z, ns, half: wide * .21, t: w.time + 40 }); w.ev.emit('roadblock', c); return out;
  }
  spikeTick() { const w = this.w; if (!this.spikes.length) return; this.spikes = this.spikes.filter(s => s.t > w.time && w.police.stars > 0); for (const s of this.spikes) for (const v of w.vehicles) { if (v.flat || v.unit || v.air) continue; const u = s.ns ? v.x - s.x : v.z - s.z, f = s.ns ? v.z - s.z : v.x - s.x; if (Math.abs(u) < s.half + v.spec.hw && Math.abs(f) < 1.4 && Math.hypot(v.vx, v.vz) > 2) { v.flat = true; w.ev.emit('flat', v); if (v === w.player.veh) w.ev.emit('toast', 'Spike strip. Your tyres are gone'); } } }
  // ---- ramps
  landed(v, j) {
    const w = this.w; if (j.vy < -9) w.damageVehicle(v, (-j.vy - 9) * 2.4, null); w.ev.emit('carland', { v, vy: j.vy }); if (v !== w.player.veh || v.dead) return; const d = Math.hypot(v.x - j.x, v.z - j.z), r = j.ramp; if (!r || d < 9) return;
    const first = d >= 14 && !this.jumps.has(r.id), rec = d > this.n.best; if (first) this.jumps.add(r.id); if (rec) this.n.best = d; w.ev.emit('stunt', { d, t: j.t, name: r.name, first, rec }); w.eco.earn(Math.round(d * 4) + (first ? 500 : 0), first ? `Stunt ramp ${this.jumps.size} of ${RAMPS.length}` : 'Stunt jump');
  }
  // ---- muggings
  mugging(dt) {
    const w = this.w, P = w.player, T = this.thief;
    if (T) { T.run = (T.run || 0) + dt; if (T.gone) { this.thief = null; return; } if (T.run > 75 || dist2(T, P) > 120 * 120) { w.ev.emit('toast', 'The mugger got away'); this.thief = null; if (!w.visible(T)) w.removeChar(T); else T.leave = true; } return; }
    if (w.missions.active || w.police.stars || P.dead || w.opts.noSpawn) return; if ((this.mugT -= dt) > 0) return; this.mugT = 6; const c = w.chars.find(c => c.kind === 'civ' && !c.veh && !c.dead && !c.ghost && c.state === 'routine' && dist2(c, P) > 14 * 14 && dist2(c, P) < 45 * 45); if (c) this.mug(c);
  }
  mug(c) { const w = this.w, a = w.rng.range(0, 6.28), p = { x: c.x + Math.sin(a) * 1.4, z: c.z + Math.cos(a) * 1.4 }; clampToWorld(p); this.mugT = w.rng.range(110, 190); const T = this.thief = w.spawnChar('gang', p.x, p.z, a, { model: 'thug', tag: 'thief', thief: true, hp: 55, cash: 0 }); c.state = 'flee'; c.fear = 9; c.src = T; w.ev.emit('say', { who: c, text: 'My bag! Somebody stop him!' }); w.ev.emit('mugging', T); w.ev.emit('toast', 'A mugging nearby. Catch the man running away'); return T; }
  thiefAI(c, dt) { const w = this.w, P = w.player; if (c.stun > 0) { c.stun -= dt; c.move = 0; c.anim = 'idle'; return; } if (c.leave && !w.visible(c)) return w.removeChar(c); const d = dist(c, P) || 1; w.seek(c, { x: c.x + (c.x - P.x) / d * 30, z: c.z + (c.z - P.z) / d * 30 }, d < 30 ? 5 : 3.4, dt); }
}
