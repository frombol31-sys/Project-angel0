// Heat, witnesses, pursuit, arrest and escape.
import { dist, dist2, heading, dampAngle, clamp } from './util.js';
import { los, makeVehicle, speedOf } from './physics.js';
import { chaseAI, driveAI, roadRoute, nearestNode, lanePath, startAI } from './traffic.js';
import { STAR_HEAT } from './data.js';
import { go, walkPath } from './people.js';

const CRIME = { assault: 14, shots: 12, hitrun: 22, murder: 40, theft: 16, carjack: 24, copAssault: 60, copKill: 95, explosion: 40, bank: 150 };
export class Police {
  constructor(w) { this.w = w; this.heat = 0; this.stars = 0; this.lost = 0; this.seen = false; this.last = { x: 0, z: 0 }; this.pending = []; this.spawnT = 0; this.arrest = 0; this.grace = 0; }
  crime(type, at, { loud = false, sure = false } = {}) {
    const w = this.w, P = w.player; const amt = CRIME[type]; if (P.dead || w.noCrime || !amt) return; w.stats.crimes++;
    const copSaw = w.chars.some(c => c.kind === 'cop' && !c.dead && dist2(c, P) < 55 * 55 && los(w.city, c, P)); if (copSaw || sure || this.stars > 0) { this.add(amt * (this.stars && !copSaw && !sure ? .5 : 1)); return; }
    const wit = w.chars.find(c => c.kind === 'civ' && !c.dead && c.hp > 0 && c !== at && dist2(c, P) < (loud ? 45 : 24) ** 2 && (loud || los(w.city, c, P))); if (wit) { this.pending.push({ t: w.rng.range(2.2, 5), amt, wit }); w.ev.emit('witness', wit); }
  }
  add(h) { const w = this.w, o = this.stars; this.heat = Math.min(620, this.heat + h); this.stars = STAR_HEAT.reduce((a, t, i) => this.heat >= t && i ? i : a, 0); w.player.wanted = this.stars; if (this.stars > o) { this.last = { x: w.player.x, z: w.player.z }; this.lost = 0; w.ev.emit('wanted', this.stars); w.stats.maxStars = Math.max(w.stats.maxStars, this.stars); } }
  set(n) { this.heat = STAR_HEAT[n]; this.add(0); this.stars = n; this.w.player.wanted = n; if (n) this.w.ev.emit('wanted', n); else this.clear(); }
  clear() { const had = this.stars; this.heat = 0; this.stars = 0; this.lost = 0; this.pending.length = 0; this.arrest = 0; this.w.player.wanted = 0; for (const v of this.w.vehicles) if (v.siren) { v.siren = false; v.keep = false; if (v.driver && !v.driver.dead) { const l = this.lane(v); startAI(v, this.w.city, l.id, l.from, this.w.rng); v.patrol = true; } } for (const c of this.w.chars) if (c.kind === 'cop') { c.alert = false; if (c.unit) c.leave = 6; } if (had) this.w.ev.emit('evaded'); }
  lane(p) { let b = null, bd = 1e9, from = 0; for (const l of this.w.city.lanes) { const t = clamp((p.x - l.x0) * l.dx + (p.z - l.z0) * l.dz, 0, l.len), d = Math.hypot(l.x0 + l.dx * t - p.x, l.z0 + l.dz * t - p.z); if (d < bd) { bd = d; b = l; from = t; } } return { id: b.id, from, d: bd }; }
  escapeTime() { return 9 + this.stars * 5; }
  update(dt) {
    const w = this.w, P = w.player;
    for (let i = this.pending.length - 1; i >= 0; i--) { const p = this.pending[i]; if (p.wit.dead || p.wit.gone) { this.pending.splice(i, 1); continue; } if ((p.t -= dt) <= 0) { this.pending.splice(i, 1); this.add(p.amt); } }
    if (!this.stars) { this.heat = Math.max(0, this.heat - dt * 1.2); return; }
    let seen = false; for (const c of w.chars) if (c.kind === 'cop' && !c.dead) { const R = P.veh ? 85 : P.crouch ? 28 : 60, q = c.veh || c; c.sees = dist2(q, P) < R * R && los(w.city, q, P, 1.4); if (c.sees) seen = true; } if (w.ex.heli?.sees) seen = true;
    this.seen = seen; if (seen) { this.lost = 0; this.last = { x: P.x, z: P.z }; } else { this.lost += dt; if (this.lost > this.escapeTime()) { this.clear(); return; } }
    // reinforcements
    this.spawnT -= dt; const units = w.vehicles.filter(v => v.unit && !v.dead && v.crew > 0 && !(v.hold > w.time)), want = [0, 1, 2, 3, 5, 6][this.stars]; for (const v of w.vehicles) if (v.unit) v.crew = w.chars.filter(c => c.unit === v && !c.dead).length;
    if (units.length < want && this.spawnT <= 0) { this.spawnT = 2.5; this.spawnUnit(); }
    for (const v of w.vehicles) if (v.patrol && !v.unit && v.driver && dist2(v, P) < 110 * 110) { v.unit = true; v.patrol = false; v.driver.unit = v; v.siren = true; v.keep = true; v.crew = 1; }
    for (const v of w.vehicles) if (v.unit && dist2(v, P) > 230 * 230) { for (const c of w.chars) if (c.unit === v) w.removeChar(c); w.removeVehicle(v); }
    // arrest
    const near = w.chars.some(c => c.kind === 'cop' && !c.dead && !c.veh && dist2(c, P) < 3.1); const slow = P.veh ? Math.abs(speedOf(P.veh)) < 1.5 : (P.move || 0) < 2.5; if (near && slow && this.stars <= 2 && !P.dead) { this.arrest += dt; if (this.arrest > 1.9) w.bust(); } else this.arrest = Math.max(0, this.arrest - dt * 1.5);
  }
  spawnUnit() {
    const w = this.w, P = w.player, r = w.rng; for (let k = 0; k < 40; k++) { const l = r.pick(w.city.lanes), f = r.range(0, l.len), x = l.x0 + l.dx * f, z = l.z0 + l.dz * f, d = Math.hypot(x - P.x, z - P.z); if (d < 65 || d > 150 || (d < 110 && w.visible({ x, z })) || w.vehicles.some(o => Math.hypot(o.x - x, o.z - z) < 9)) continue;
      const v = makeVehicle(this.stars >= 4 && r.chance(.4) ? 'suv' : 'police', x, z, heading(l.dx, l.dz), 0x0b0d12); v.unit = true; v.siren = true; v.keep = true; v.lights = true; w.vehicles.push(v); const swat = this.stars >= 4; for (let i = 0; i < 2; i++) { const c = w.spawnChar('cop', x, z, 0, { model: swat ? 'swat' : r.pick(['cop1', 'cop2']), weapon: swat ? (i ? 'rifle' : 'smg') : this.stars >= 3 && i ? 'shotgun' : 'pistol', hp: swat ? 170 : 100 }); c.unit = v; w.seat(c, v, i); } v.crew = 2; return v; }
  }
  drive(v, dt) {
    const w = this.w, P = w.player, T = P.veh || P, d = dist(v, T), direct = d < 55 && los(w.city, v, T, 1); const crew = w.chars.filter(c => c.unit === v && !c.dead);
    const stopped = !P.veh || Math.abs(speedOf(P.veh)) < 2; if (this.seen && stopped && d < (this.stars >= 3 ? 26 : 15) && direct) { v.ctl.throttle = 0; v.ctl.brake = Math.abs(v.speed) > .5 ? 1 : 0; v.ctl.hand = true; v.ctl.steer = 0; if (Math.abs(v.speed) < 2.5) for (const c of crew) if (c.veh === v) w.unseat(c); return; }
    if (direct && this.seen) { v.ai = { st: v.ai?.st, rev: v.ai?.rev }; chaseAI(w, v, T, dt, this.stars >= 3 && P.veh); return; }
    // routed approach to last known position
    v.rt = (v.rt || 0) - dt; if (!v.ai?.path || v.rt <= 0) { v.rt = 4; const L = this.lane(v), n = nearestNode(w.city, this.last), rt = roadRoute(w.city, w.city.lanes[L.id].to, n); if (L.d > 9) { v.ai = { st: v.ai?.st, rev: v.ai?.rev }; chaseAI(w, v, this.last, dt); return; } if (!v.ai?.path || v.ai.lane !== L.id) v.ai = { lane: L.id, path: lanePath(w.city, w.city.lanes[L.id], L.from), i: 0, temper: 1, stuck: 0, honk: 9, panic: 0 }; v.ai.route = rt; }
    driveAI(w, v, dt); if (v.ai.stuck > 3) { v.ai = { rev: 1.2 }; v.rt = 1.2; }
  }
  /** on-foot officer */
  think(c, dt) {
    const w = this.w, P = w.player; if (c.stun > 0) { c.stun -= dt; c.move = 0; c.anim = 'idle'; return; }
    if (!this.stars) { c.aiming = false; const v = c.unit; if (v && !v.dead && !v.gone && !v.driver) { const d = dist(c, v); if (d < 3.2) { w.seat(c, v); v.siren = false; v.keep = false; const l = this.lane(v); startAI(v, w.city, l.id, l.from, w.rng); v.patrol = true; v.unit = false; return; } go(c, heading(v.x - c.x, v.z - c.z), 2.2, dt); } else { c.anim = 'idle'; c.move = 0; } if (c.leave !== undefined && (c.leave -= dt) < 0 && dist2(c, P) > 900 && !w.visible(c)) w.removeChar(c); return; }
    const d = dist(c, P), a = heading(P.x - c.x, P.z - c.z), sees = c.sees; c.strafe = (c.strafe || 0) - dt;
    const hold = c.unit?.hold > w.time; if (hold && d > 38) { c.move = 0; c.anim = 'move'; c.aiming = true; c.yaw = dampAngle(c.yaw, a, 6, dt); return; }
    if (!hold && P.veh && Math.abs(speedOf(P.veh)) > 5 && c.unit && !c.unit.dead && !c.unit.gone && d > 14) { const v = c.unit, e = dist(c, v); if (e < 3.4) { w.seat(c, v, v.driver ? 1 : 0); return; } go(c, heading(v.x - c.x, v.z - c.z), 5.4, dt); c.aiming = false; return; }
    const lethal = this.stars >= 2; if (sees && lethal && d < 38) { c.aiming = true; c.yaw = dampAngle(c.yaw, a, 9, dt); if (d > 12) { c.move = 2.4; c.moveYaw = a; } else { if (c.strafe <= 0) { c.strafe = w.rng.range(1, 2.6); c.sd = w.rng.pick([-1, 0, 1]); } c.move = c.sd ? 1.6 : 0; c.moveYaw = a + c.sd * 1.57; } c.anim = 'move'; w.npcShoot(c, P, d); return; }
    c.aiming = false; const T = sees ? P : this.last; if (d < 1.5 && sees) { c.move = 0; c.anim = 'fight'; c.yaw = dampAngle(c.yaw, a, 10, dt); if (this.stars <= 2 && (P.move || 0) > 2.5) w.melee(c); return; }
    if (sees) { c.route = null; go(c, a, 5.6, dt); } else { if (!c.route || c.rt <= 0) { c.route = walkPath(w, c, T); c.ri = 0; c.rt = 5; } c.rt -= dt; const q = c.route[c.ri]; if (!q) { go(c, c.yaw + .5 * dt, 1.2, dt); return; } if (Math.hypot(q.x - c.x, q.z - c.z) < 1.5) c.ri++; go(c, heading(q.x - c.x, q.z - c.z), 4.6, dt); }
  }
}
