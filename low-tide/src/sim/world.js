// The whole game state + rules. Headless: runs identically in Node tests and in the browser.
import { RNG, Emitter, clamp, damp, dampAngle, dist, dist2, heading, wrap } from './util.js';
import { buildCity, groundY, clampToWorld, districtAt, streetAt, shortest } from './city.js';
import * as PH from './physics.js';
import { VEHICLES, WEAPONS, PAINTS } from './data.js';
import { manageTraffic, driveAI } from './traffic.js';
import { makeCitizens, updateCitizens, civAI, say, go } from './people.js';
import { Police } from './police.js';
import { Economy } from './economy.js';
import { Missions } from './missions.js';
import { Extras } from './extras.js';

let CID = 1;
export class World {
  constructor({ seed = 1987, opts = {} } = {}) {
    this.rng = new RNG(seed ^ 0x5f3759df); this.city = buildCity(seed); this.ev = new Emitter(); this.time = 0; this.day = 1;
    this.opts = { peds: 34, pedRange: 72, traffic: 1, citizens: 240, noSpawn: false, dayLength: 1440, ...opts };
    this.clock = { hour: 9.5 }; this.weather = 'clear'; this.nextWeather = 240; this.rain = 0; this.wet = 0; this.cloud = .25;
    this.vehicles = []; this.chars = []; this.pickups = []; this.bodies = 0; this.boot = true; this.viewYaw = 0;
    this.stats = { crimes: 0, maxStars: 0, kills: 0, deaths: 0, busts: 0, driven: 0, walked: 0, earned: 0, spent: 0, missions: 0, jobs: 0 };
    const s = this.city.pois.safehouse; this.player = this.spawnChar('player', s.x + s.nx * 2, s.z + s.nz * 2, heading(s.nx, s.nz), { model: 'player' });
    Object.assign(this.player, { wanted: 0, weapons: { fists: { ammo: 0, clip: 0 } }, weapon: 'fists', armor: 0, hp: 100, stamina: 1, regen: 0 }); this.focus = this.player;
    this.shops = this.city.buildings.filter(b => b.shop); this.police = new Police(this); this.eco = new Economy(this); this.missions = new Missions(this); this.ex = new Extras(this);
    this.citizens = makeCitizens(this, this.opts.citizens); this.populate();
  }
  populate() { this.boot = true; for (let i = 0; i < 14; i++) { this._tt = 0; this._st = 0; manageTraffic(this, 1); for (let k = 0; k < 8; k++) updateCitizens(this, .3); } for (let i = 0; i < 40; i++) { this._st = 0; updateCitizens(this, .1); } this.boot = false; }
  // ---- helpers
  ray(ox, oy, oz, dx, dy, dz, m) { return PH.rayStatic(this.city, ox, oy, oz, dx, dy, dz, m); }
  visible(p) { const P = this.focus, d = Math.hypot(p.x - P.x, p.z - P.z); if (d > 190) return false; const a = Math.abs(wrap(heading(p.x - P.x, p.z - P.z) - this.viewYaw)); return a < 1.0 && (d < 12 || PH.los(this.city, { x: P.x, y: 1, z: P.z }, p, 1.5)); }
  zoneAt(x, z) { for (const b of this.city.blocks) if (x > b.x0 - 8 && x < b.x1 + 8 && z > b.z0 - 8 && z < b.z1 + 8) return b.zone; return 'beach'; }
  nearWalk() { const P = this.focus, R = this.opts.pedRange; return this.city.walk.nodes.concat(this._doors ??= this.city.buildings.map(b => b.door)).filter(n => { const d = dist2(n, P); return d < R * R && d > (this.boot ? 60 : 32 * 32) && (this.boot || !this.visible(n)); }); }
  spawnChar(kind, x, z, yaw, o = {}) { const c = { id: CID++, kind, x, z, y: groundY(x, z), vy: 0, yaw, vx: 0, vz: 0, hp: 100, armor: 0, dead: false, model: o.model || 'm1', state: o.state || 'idle', anim: 'idle', move: 0, veh: null, weapon: 'fists', clip: 99, aiming: false, think: this.rng.range(0, 3), brave: this.rng.next(), cash: this.rng.int(5, 90), stun: 0, cool: 0, reflex: undefined, ...o }; this.chars.push(c); if (kind === 'civ') this.bodies++; this.ev.emit('spawn', c); return c; }
  removeChar(c) { const i = this.chars.indexOf(c); if (i < 0) return; this.chars.splice(i, 1); c.gone = true; if (c.kind === 'civ') this.bodies--; if (c.veh) this.unlinkSeat(c); if (c.cz) c.cz.body = null; this.ev.emit('despawn', c); }
  removeVehicle(v) { const i = this.vehicles.indexOf(v); if (i < 0) return; this.vehicles.splice(i, 1); v.gone = true; for (const c of this.chars.slice()) if (c.veh === v && c !== this.player) this.removeChar(c); if (v.spot) v.spot.live = false; }
  addVehicle(type, x, z, yaw, o = {}) { const v = PH.makeVehicle(type, x, z, yaw, o.paint ?? this.rng.pick(PAINTS)); Object.assign(v, { keep: true }, o); this.vehicles.push(v); return v; }
  seat(c, v, i = 0) { c.veh = v; c.seat = i; c.aiming = false; c.crouch = false; if (i === 0) v.driver = c; else v.passengers.push(c); c.anim = 'drive'; c.x = v.x; c.z = v.z; }
  unlinkSeat(c) { const v = c.veh; if (!v) return; if (v.driver === c) { v.driver = null; Object.assign(v.ctl, { throttle: 0, brake: 0, steer: 0, hand: false }); } v.passengers = v.passengers.filter(p => p !== c); c.veh = null; }
  unseat(c) { const v = c.veh; if (!v) return; const side = c.seat ? -1 : 1, L = [Math.cos(v.yaw), -Math.sin(v.yaw)]; this.unlinkSeat(c); let ok = false; for (const [s, f] of [[side, .3], [-side, .3], [side, -2], [0, -(v.spec.hl + .8)], [0, v.spec.hl + .8]]) { const x = v.x + L[0] * s * (v.spec.hw + .55) + Math.sin(v.yaw) * f, z = v.z + L[1] * s * (v.spec.hw + .55) + Math.cos(v.yaw) * f, t = { x, z, y: 0 }; PH.charVsStatic(t, this.city); if (Math.hypot(t.x - x, t.z - z) < .25) { c.x = x; c.z = z; ok = true; break; } } if (!ok) { c.x = v.x + L[0] * 1.6; c.z = v.z + L[1] * 1.6; } c.y = groundY(c.x, c.z); c.yaw = v.yaw; c.vx = c.vz = 0; c.move = 0; c.anim = 'idle'; c.exitT = .35; clampToWorld(c); }
  poiAt(r = 2.6) { const P = this.player; let b = null, bd = r * r; for (const p of Object.values(this.city.pois)) { const d = dist2(p, P); if (d < bd) { bd = d; b = p; } } return b; }
  where() { const P = this.player; return { street: streetAt(this.city, P.x, P.z), district: districtAt(this.city, P.x, P.z) }; }
  // ---- main tick
  update(dt, input = {}) {
    if (this.paused) return; dt = Math.min(dt, .05); this.time += dt; this.clock.hour += dt * 24 / this.opts.dayLength; if (this.clock.hour >= 24) { this.clock.hour -= 24; this.day++; this.eco.newDay(); }
    this.updateWeather(dt); const P = this.player; this.focus = P; if (input.yaw !== undefined) this.viewYaw = input.yaw;
    if (P.dead) { this.deadT -= dt; if (this.deadT <= 0) this.respawn(); } else if (this.bustT > 0) { this.bustT -= dt; if (this.bustT <= 0) this.respawn(true); } else this.playerTick(dt, input);
    manageTraffic(this, dt); updateCitizens(this, dt); this.ex.update(dt); this.police.update(dt); this.vehiclesTick(dt); this.charsTick(dt); this.pickTick(dt); this.missions.update(dt, input); this.eco.update(dt);
  }
  updateWeather(dt) {
    this.nextWeather -= dt; if (this.nextWeather <= 0) { this.weather = this.rng.pick({ clear: ['cloudy', 'clear', 'cloudy'], cloudy: ['rain', 'clear', 'clear', 'rain'], rain: ['cloudy', 'clear'] }[this.weather]); this.nextWeather = this.rng.range(150, 330); this.ev.emit('weather', this.weather); }
    this.rain = clamp(this.rain + Math.sign((this.weather === 'rain' ? 1 : 0) - this.rain) * dt / 14, 0, 1); this.cloud = damp(this.cloud, { clear: .22, cloudy: .7, rain: 1 }[this.weather], .12, dt); this.wet = clamp(this.wet + (this.rain > .3 ? dt / 25 : -dt / 90), 0, 1);
  }
  // ---- player
  playerTick(dt, I) {
    const P = this.player; P.cool = Math.max(0, P.cool - dt); P.regen += dt; if (P.regen > 6 && P.hp < 50) P.hp = Math.min(50, P.hp + dt * 4); P.exitT = Math.max(0, (P.exitT || 0) - dt); P.enterT = Math.max(0, (P.enterT || 0) - dt);
    if (I.weapon) this.selectWeapon(I.weapon); if (I.cycle) this.cycleWeapon(I.cycle); if (P.reloading > 0 && (P.reloading -= dt) <= 0) { const W = WEAPONS[P.weapon], q = P.weapons[P.weapon]; if (q) { const n = Math.min(W.mag - q.clip, q.ammo); q.clip += n; q.ammo -= n; } P.reloading = 0; }
    if (P.veh) { const v = P.veh, c = v.ctl; if (P.enterT > 0) { c.throttle = c.brake = 0; } else { c.throttle = I.throttle || 0; c.brake = I.brake || 0; c.steer = I.steer || 0; c.hand = !!I.hand; } v.boost = !!(I.nitro && v.mods?.nitro && v.nos > (v.boost ? 0 : .12) && c.throttle > .1 && !v.air && !v.flat); v.nos = clamp(v.nos + (v.boost ? -dt / 3.2 : dt / 20), 0, 1); if (I.horn) { v.horn = .15; this.scare(P, 9, false); } this.stats.driven += Math.abs(v.speed || 0) * dt; P.crouch = false; P.aiming = false;
      if (I.fire && P.weapon !== 'fists' && P.weapon !== 'bat' && WEAPONS[P.weapon].slot <= 2 && I.ray) this.playerFire(I, dt); if (I.enter && Math.abs(v.speed) < 9) { this.unseat(P); this.ev.emit('exit', v); } else if (v.dead && v.burn <= .8) this.unseat(P); return; }
    if (I.enter && P.exitT <= 0) { this.tryEnter(); if (P.veh) return; }
    if (I.crouch) P.crouch = !P.crouch; if (I.reload) this.reload(); const W = WEAPONS[P.weapon]; P.aiming = !!I.aim && !W.melee; const m = Math.min(1, Math.hypot(I.mx || 0, I.mz || 0)); let sp = P.aiming || P.crouch ? 1.7 : I.run && P.stamina > 0 ? 6.1 : I.walk ? 1.45 : 3.2; P.stamina = clamp(P.stamina + (I.run && m > .1 ? -dt / 14 : dt / 6), 0, 1); if (P.z > 296 && P.x < -30 || P.z > 296 && P.x > -10) sp *= .85; sp *= m; if (P.attackT > 0) sp *= .3; if (P.arrestSlow) sp *= .5;
    if (m > .05) { const y = heading(I.mx, I.mz); P.moveYaw = y; if (!P.aiming) P.yaw = dampAngle(P.yaw, y, 11, dt); } if (P.aiming || P.fireFace > 0) { P.yaw = dampAngle(P.yaw, I.yaw ?? P.yaw, 18, dt); P.fireFace = Math.max(0, (P.fireFace || 0) - dt); } P.aimPitch = I.pitch || 0; P.move = damp(P.move, sp, 10, dt); const d = P.moveYaw ?? P.yaw; P.vx = Math.sin(d) * P.move; P.vz = Math.cos(d) * P.move; P.anim = 'move'; this.stats.walked += P.move * dt;
    if (I.jump && P.vy === 0) { P.vy = 4.6; P.crouch = false; this.ev.emit('jump'); }
    P.attackT = Math.max(0, (P.attackT || 0) - dt); if (W.melee) { if (I.firePressed || I.fire && W === WEAPONS.bat) this.melee(P); } else if (I.fire) { P.fireFace = .5; this.playerFire(I, dt); }
  }
  tryEnter() {
    const P = this.player; let b = null, bd = 3.4; for (const v of this.vehicles) { if (v.dead || v.locked) continue; const d = dist(v, P) - v.spec.hw * .5; if (d < bd && Math.abs(v.speed || 0) < 7) { bd = d; b = v; } } if (!b) return false;
    const D = b.driver; if (D) { const cop = D.kind === 'cop'; this.unseat(D); D.stun = 1.4; if (cop) { D.unit = b; this.police.crime('copAssault', D, { sure: true }); } else { D.state = 'hurt'; D.src = P; D.fear = 14; this.police.crime('carjack', null); this.scare(P, 12); } this.ev.emit('carjack', D); } else if (!b.owned && !b.mission && !b.stolen && b.type !== 'police') this.police.crime('theft', null); else if (b.type === 'police' && !b.stolen) this.police.crime('carjack', null, { sure: false });
    for (const p of b.passengers.slice()) { this.unseat(p); p.stun = 1; } if (b.spot) { b.spot.live = false; b.spot.taken = false; b.spot = null; } if (b.unit) { b.unit = false; } b.siren = false; b.patrol = false; b.parked = false; b.ai = null; if (!b.owned && !b.mission) b.stolen = true; b.touched = true; for (const v of this.vehicles) if (v !== b && v.touched && !v.owned && !v.mission && dist2(v, P) > 90 * 90) { v.touched = false; }
    P.enterFrom = { x: P.x, z: P.z }; this.seat(P, b); P.enterT = .55; b.lights = true; this.ev.emit('enter', b); return true;
  }
  selectWeapon(k) { const P = this.player; if (typeof k === 'number') { const own = Object.keys(P.weapons).filter(w => WEAPONS[w].slot === k); if (!own.length) return; k = own[(own.indexOf(P.weapon) + 1) % own.length]; } if (P.weapons[k] && P.weapon !== k) { P.weapon = k; P.reloading = 0; P.cool = .25; this.ev.emit('weapon', k); } }
  cycleWeapon(d) { const P = this.player, l = Object.keys(P.weapons).sort((a, b) => WEAPONS[a].slot - WEAPONS[b].slot); this.selectWeapon(l[(l.indexOf(P.weapon) + d + l.length) % l.length]); }
  giveWeapon(k, ammo) { const P = this.player, W = WEAPONS[k]; if (!P.weapons[k]) P.weapons[k] = { clip: W.mag || 0, ammo: 0 }; P.weapons[k].ammo += ammo ?? (W.mag || 0) * 3; this.ev.emit('weapon', k); }
  reload() { const P = this.player, W = WEAPONS[P.weapon], q = P.weapons[P.weapon]; if (W.melee || P.reloading > 0 || q.clip >= W.mag || q.ammo <= 0) return; P.reloading = W.reload; this.ev.emit('reload', P); }
  playerFire(I) {
    const P = this.player, W = WEAPONS[P.weapon], q = P.weapons[P.weapon]; if (P.cool > 0 || P.reloading > 0 || (!W.auto && !I.firePressed)) return; if (q.clip <= 0) { if (q.ammo > 0) this.reload(); else { this.ev.emit('dry'); P.cool = .3; } return; }
    if (W.thrown) { q.clip--; P.cool = W.rate; this.ex.throwNade({ x: P.x + Math.sin(P.yaw) * .4, y: P.y + 1.5, z: P.z + Math.cos(P.yaw) * .4 }, I.ray, P); this.reload(); return; }
    q.clip--; P.cool = W.rate; const R = I.ray, muzzle = { x: P.x + Math.sin(P.yaw) * .55 - Math.cos(P.yaw) * .18, y: P.y + (P.crouch ? .95 : 1.42), z: P.z + Math.cos(P.yaw) * .55 + Math.sin(P.yaw) * .18 }; if (P.veh) { muzzle.x = P.veh.x + R.dx * 1.6; muzzle.z = P.veh.z + R.dz * 1.6; muzzle.y = 1.2; }
    const spread = W.spread * (P.aiming ? .45 : 1.3) * (1 + P.move * .12); const aim = this.trace(R.ox, R.oy, R.oz, R.dx, R.dy, R.dz, W.range + 8, P, Math.hypot(R.ox - muzzle.x, R.oz - muzzle.z) - .3); let tx = R.ox + R.dx * aim.t, ty = R.oy + R.dy * aim.t, tz = R.oz + R.dz * aim.t;
    if (!aim.char) { const a = this.assist(muzzle, R, W.range); if (a) { tx = a.x; ty = a.y + 1.15; tz = a.z; } } const dx = tx - muzzle.x, dy = ty - muzzle.y, dz = tz - muzzle.z, L = Math.hypot(dx, dy, dz) || 1;
    for (let k = 0; k < (W.pellets || 1); k++) this.bullet(P, muzzle, dx / L, dy / L, dz / L, W, spread); this.ev.emit('shot', { by: P, w: P.weapon, at: muzzle }); this.scare(P, W.noise, true); this.police.crime('shots', null, { loud: true });
  }
  assist(m, R, range) { let b = null, bs = .07; for (const c of this.chars) { if (c === this.player || c.dead || c.veh || c.kind === 'civ') continue; const dx = c.x - R.ox, dy = c.y + 1.15 - R.oy, dz = c.z - R.oz, d = Math.hypot(dx, dy, dz); if (d > range) continue; const cs = (dx * R.dx + dy * R.dy + dz * R.dz) / d, an = Math.acos(clamp(cs, -1, 1)); if (an < bs && PH.los(this.city, { x: m.x, y: 0, z: m.z }, c, 1.3)) { bs = an; b = c; } } return b; }
  trace(ox, oy, oz, dx, dy, dz, max, who, min = 0) {
    const s = this.ray(ox, oy, oz, dx, dy, dz, max); let t = s.t, r = { t, hit: s.hit };
    for (const v of this.vehicles) { if (v === who?.veh) continue; const q = PH.rayVehicle(v, ox, oy, oz, dx, dy, dz); if (q !== null && q > min && q < r.t) r = { t: q, veh: v }; }
    for (const c of this.chars) { if (c === who || c.dead || c.veh) continue; const q = PH.rayChar(c, ox, oy, oz, dx, dy, dz); if (q && q.t > min && q.t < r.t) r = { t: q.t, char: c, head: q.head }; } if (this.ex.heli && who !== this.ex.heli) { const q = this.ex.rayHeli(ox, oy, oz, dx, dy, dz); if (q !== null && q > min && q < r.t) r = { t: q, heli: true }; } return r;
  }
  bullet(by, m, dx, dy, dz, W, spread) {
    const r = this.rng, g = () => (r.next() + r.next() - 1) * spread; dx += g(); dy += g(); dz += g(); const L = Math.hypot(dx, dy, dz); dx /= L; dy /= L; dz /= L; const h = this.trace(m.x, m.y, m.z, dx, dy, dz, W.range, by), p = { x: m.x + dx * h.t, y: m.y + dy * h.t, z: m.z + dz * h.t }, fall = clamp(1.25 - h.t / W.range, .35, 1);
    if (h.char) this.hurt(h.char, W.dmg * fall * (h.head ? 2.2 : 1), by, { dx, dz, head: h.head, force: 2.5 }); else if (h.heli) this.ex.hitHeli(W.dmg, by); else if (h.veh) { this.damageVehicle(h.veh, W.dmg * .42, by); if (h.veh.driver && h.veh.driver !== this.player && p.y > .95 && r.chance(.3)) this.hurt(h.veh.driver, W.dmg, by, { dx, dz }); if (h.veh.driver === this.player && r.chance(.25)) this.hurt(this.player, W.dmg * .5, by, { dx, dz }); }
    this.ev.emit('bullet', { from: m, to: p, kind: h.char ? 'flesh' : h.veh || h.heli ? 'metal' : h.hit ? 'wall' : 'air', dx, dy, dz });
  }
  melee(c) {
    const W = WEAPONS[c.weapon]?.melee ? WEAPONS[c.weapon] : WEAPONS.fists; if (c.cool > 0 || c.stun > 0) return; c.cool = W.rate * (c === this.player ? 1 : 2.3); c.attackT = .36; c.combo = ((c.combo || 0) + 1) % 3; this.ev.emit('swing', c); let best = null, bd = W.range;
    for (const o of this.chars) { if (o === c || o.dead || o.veh || (c !== this.player && o !== this.player)) continue; const d = dist(o, c); if (d < bd + (c === this.player ? .5 : 0) && Math.abs(wrap(heading(o.x - c.x, o.z - c.z) - c.yaw)) < 1.25) { bd = d; best = o; } }
    if (best) { if (c === this.player) c.yaw = heading(best.x - c.x, best.z - c.z); const a = c.yaw, lunge = clamp(bd - .85, 0, .45); c.x += Math.sin(a) * lunge; c.z += Math.cos(a) * lunge; const D = W.dmg * (c.combo === 2 ? 1.5 : 1) * (c === this.player ? 1 : .55); (this.delayed ??= []).push({ t: .15, f: () => { if (!best.dead && !c.dead && dist(best, c) < W.range + .8) { this.hurt(best, D, c, { dx: Math.sin(a), dz: Math.cos(a), melee: true, force: 2 }); if (c === this.player) this.police.crime(best.kind === 'cop' ? 'copAssault' : best.kind === 'gang' ? 'none' : 'assault', best); this.ev.emit('punch', best); } } }); }
    else if (c === this.player) { for (const v of this.vehicles) if (PH.pointInVehicle(v, c.x + Math.sin(c.yaw) * .8, c.z + Math.cos(c.yaw) * .8)) { this.damageVehicle(v, W.dmg * .15, c); this.ev.emit('crash', { x: c.x, z: c.z, hit: 2 }); break; } }
  }
  npcShoot(c, T, d) {
    const W = WEAPONS[c.weapon]; c.cool -= 0; if (c.cool > 0) return; c.burst = (c.burst ?? this.rng.int(2, 4)); if (c.burst <= 0) { c.burst = this.rng.int(2, W.auto ? 7 : 4); c.cool = this.rng.range(.8, 1.8); return; } c.burst--; c.cool = Math.max(W.rate, W.auto ? .1 : .38);
    if (!PH.los(this.city, c, T, 1.3)) return; const ty = T.veh ? 1 : (T.crouch ? .75 : 1.2), m = { x: c.x + Math.sin(c.yaw) * .55, y: c.y + 1.4, z: c.z + Math.cos(c.yaw) * .55 }, dx = T.x - m.x, dy = (T.y || 0) + ty - m.y, dz = T.z - m.z, L = Math.hypot(dx, dy, dz), sp = (T.move || 0) + (T.veh ? Math.abs(T.veh.speed) * .4 : 0); this.npcDmg = .5; for (let k = 0; k < (W.pellets || 1); k++) this.bullet(c, m, dx / L, dy / L, dz / L, { ...W, dmg: W.dmg * .42 }, .045 + sp * .012 + W.spread); this.ev.emit('shot', { by: c, w: c.weapon, at: m }); this.scare(c, 34, true);
  }
  scare(src, R, gun) { for (const c of this.chars) { if (c.kind !== 'civ' || c.dead || c.veh || c.state === 'flee' && c.fear > 6) continue; const d = dist2(c, src); if (d < R * R && this.rng.chance(gun ? .9 : .25)) { c.state = 'flee'; c.fear = this.rng.range(7, 16); c.src = src; c.chat = 0; c.think = 0; c.ghost = false; } } if (gun) for (const v of this.vehicles) if (v.ai && !v.siren && !v.patrol && dist2(v, src) < R * R * .6) v.ai.panic = 6; }
  hurt(c, dmg, by, o = {}) {
    if (c.dead || c.god) return; const P = this.player; if (c === P) { if (this.bustT > 0) return; dmg *= this.opts.hardness ?? 1; const a = Math.min(P.armor, dmg * .7); P.armor -= a; dmg -= a; P.regen = 0; this.ev.emit('hurt', { dmg, by }); } c.hp -= dmg; c.hitT = .25; c.hitDir = heading(o.dx || 0, o.dz || 1); this.ev.emit('hit', { c, dmg, head: o.head });
    if (c.hp <= 0) return this.kill(c, by, o); if (c !== P) { if (c.kind === 'civ') { if (!c.veh) { c.state = 'hurt'; c.stun = o.melee ? .55 : .2; c.fear = 15; c.src = by; c.ghost = false; if (by === P && c.brave > .8) c.state = 'hurt'; } } else { c.stun = Math.max(c.stun, o.melee ? .5 : .12); c.alert = true; } if (o.melee) { c.x += (o.dx || 0) * .25; c.z += (o.dz || 0) * .25; } }
  }
  kill(c, by, o = {}) {
    c.dead = true; c.hp = 0; c.aiming = false; c.deadT = 0; c.anim = 'dead'; c.imp = { x: (o.dx || 0) * (o.force || 2), y: o.up || .6, z: (o.dz || 0) * (o.force || 2) }; const P = this.player;
    if (c.veh) { const v = c.veh; if (c !== P) this.unseat(c); if (v.unit) v.crew--; if (v.ai) v.ai = null; } c.vx = c.vz = 0; c.move = 0; this.ev.emit('death', c);
    if (c === P) { this.deadT = 5; this.stats.deaths++; this.missions.fail('You were killed.'); this.ev.emit('wasted'); return; }
    if (c.cz) { c.cz.dead = 600; } if (c.cash && this.rng.chance(.8)) this.pickups.push({ type: 'cash', x: c.x, z: c.z, amount: c.cash, t: 60 }); if (c.weapon !== 'fists' && c.kind !== 'cop' && c.kind !== 'player') this.pickups.push({ type: 'weapon', weapon: c.weapon, x: c.x + .6, z: c.z, amount: WEAPONS[c.weapon].mag, t: 60 });
    if (by === P || by?.driver === P) { this.stats.kills++; if (c.kind === 'cop') this.police.crime('copKill', c, { sure: true }); else if (c.kind === 'civ') this.police.crime('murder', c); }
  }
  bust() { if (this.bustT > 0) return; this.bustT = 3.5; this.stats.busts++; const P = this.player; P.anim = 'cower'; P.move = 0; P.vx = P.vz = 0; if (P.veh) this.unseat(P); this.missions.fail('You were arrested.'); this.ev.emit('busted'); }
  respawn(bust) { const P = this.player, at = this.city.pois[bust ? 'police' : 'hospital']; if (P.veh) this.unseat(P); this.police.clear(); this.eco.fine(bust); for (const c of this.chars.slice()) if (c.kind === 'cop' || c.dead && c !== P) this.removeChar(c); for (const v of this.vehicles.slice()) if (v.unit) this.removeVehicle(v); if (bust) { for (const k of Object.keys(P.weapons)) if (k !== 'fists') delete P.weapons[k]; P.weapon = 'fists'; } Object.assign(P, { dead: false, hp: 100, x: at.x + at.nx * 1.5, z: at.z + at.nz * 1.5, y: .15, yaw: heading(at.nx, at.nz), vx: 0, vz: 0, move: 0, anim: 'idle', crouch: false, reloading: 0 }); this.bustT = 0; this.clock.hour = (this.clock.hour + 3) % 24; this.focus = P; this.populate(); this.ev.emit('respawn'); }
  // ---- vehicles
  damageVehicle(v, d, by) { if (v.dead) return; v.hp -= d; v.touched = v.touched || by === this.player; if (v.hp <= 0) { v.hp = 0; v.dead = true; v.burn = 4; v.age = 0; this.ev.emit('burning', v); } v.power = clamp(.55 + .45 * v.hp / v.spec.hp * 1.6, .55, 1); }
  /** a blast with no vehicle behind it: grenades, falling helicopters */
  blast(p, by, R, dmg) { this.ev.emit('explode', p); for (const c of this.chars.slice()) { const d = dist(c, p); if (d < R && !c.veh) this.hurt(c, dmg * (1 - d / R), by, { dx: (c.x - p.x) / (d || 1), dz: (c.z - p.z) / (d || 1), force: 7, up: 3.5 }); } for (const o of this.vehicles) { const d = dist(o, p); if (d < R) { this.damageVehicle(o, dmg * .8 * (1 - d / R), by); o.vx += (o.x - p.x) / (d || 1) * 3; o.vz += (o.z - p.z) / (d || 1) * 3; } } this.scare(p, 50, true); }
  explode(v) { v.burn = 0; v.exploded = true; this.ev.emit('explode', v); for (const c of this.chars.slice()) { const d = dist(c, v); if (c.veh === v) this.hurt(c, 300, v, { up: 3 }); else if (d < 8 && !c.veh) this.hurt(c, 160 * (1 - d / 8), v, { dx: (c.x - v.x) / (d || 1), dz: (c.z - v.z) / (d || 1), force: 7, up: 3.5 }); } for (const o of this.vehicles) { const d = dist(o, v); if (o !== v && d < 8) { this.damageVehicle(o, 90 * (1 - d / 8), null); o.vx += (o.x - v.x) / d * 3; o.vz += (o.z - v.z) / d * 3; } } this.scare(v, 50, true); if (v.touched) this.police.crime('explosion', null, { loud: true }); }
  vehiclesTick(dt) {
    const P = this.player, V = this.vehicles; const night = this.clock.hour < 6.6 || this.clock.hour > 18.6 || this.rain > .5;
    for (const v of V) {
      if (v.dead) { v.age += dt; if (v.burn > 0 && (v.burn -= dt) <= 0) this.explode(v); } const drv = v.driver;
      if (drv && drv !== P && !v.dead) { v.lights = night || v.siren; if (v.unit) this.police.drive(v, dt); else if (v.script) v.script(v, dt); else if (v.ai) driveAI(this, v, dt); } else if (!drv && !v.dead) { v.ctl.throttle = 0; v.ctl.brake = 0; v.ctl.hand = Math.abs(v.speed || 0) < 3; if (!v.touched) v.lights = false; } else if (drv === P) v.lights = night;
      const still = Math.abs(v.vx) + Math.abs(v.vz) + Math.abs(v.w) < .02; if (still && !drv && !v.air) { v.speed = 0; continue; }
      const n = Math.hypot(v.vx, v.vz) > 18 ? 2 : 1; for (let k = 0; k < n; k++) { PH.stepVehicle(v, dt / n, this.wet, this.ex.ramps); if (v.landed) { const j = v.landed; v.landed = null; this.ex.landed(v, j); } PH.vehicleVsStatic(v, this.city, (hit, x, z, c) => this.crash(v, hit, x, z, c, null)); }
      for (const o of V) if (o !== v && (o.id > v.id || Math.abs(o.vx) + Math.abs(o.vz) < .02 && !o.driver)) PH.vehicleVsVehicle(v, o, (hit, x, z) => this.crash(v, hit, x, z, null, o));
      if (v.hp < v.spec.hp * .25 && !v.dead && Math.abs(v.speed) > 2) this.damageVehicle(v, dt * .4, null);
      const sp = Math.hypot(v.vx, v.vz); if (sp > 1) for (const c of this.chars) { if (c.veh || c.dead) continue; const r = PH.charVsVehicle(c, v); if (r && r.rel > 3.4) { const by = v.driver || null; if (c === P && by === null) continue; this.hurt(c, (r.rel - 2) * 9.5, by, { dx: v.vx / sp, dz: v.vz / sp, force: r.rel * .85, up: 1.5 + r.rel * .2 }); v.vx *= .95; v.vz *= .95; this.ev.emit('thud', { x: c.x, z: c.z, hit: r.rel }); if (v.driver === P && !c.dead) this.police.crime(c.kind === 'cop' ? 'copAssault' : 'hitrun', c); } }
    }
    if (P.veh) { const v = P.veh; P.x = v.x; P.z = v.z; P.y = v.y; P.yaw = v.yaw; P.vx = v.vx; P.vz = v.vz; } for (const c of this.chars) if (c.veh && c !== P) { c.x = c.veh.x; c.z = c.veh.z; c.yaw = c.veh.yaw; }
  }
  crash(v, hit, x, z, col, o) { if (hit < 2.2) return; if (col?.ref && col.soft) { col.ref.broken = true; this.ev.emit('break', col.ref); } if (v.hitCool > 0 && hit < 6) return; v.hitCool = .25; const P = this.player, d = (hit - 2) ** 1.25 * 1.55, by = v.driver === P || o?.driver === P ? P : null; this.damageVehicle(v, d * (v.ai && !v.unit ? .6 : 1), by); if (o) { this.damageVehicle(o, d * .8, by); if (o.ai) o.ai.stuck = 0; } if (v.driver === P && hit > 9) this.hurt(P, (hit - 9) * 1.6, null); this.ev.emit('crash', { x, z, hit, v, o }); if (by && (o?.type === 'police' && o.driver?.kind === 'cop' || v.type === 'police' && v.driver?.kind === 'cop') && hit > 4) this.police.crime('hitrun', null, { sure: true }); }
  // ---- everyone else
  charsTick(dt) {
    const P = this.player; if (this.delayed) { for (const q of this.delayed.slice()) if ((q.t -= dt) <= 0) { this.delayed.splice(this.delayed.indexOf(q), 1); q.f(); } }
    for (const c of this.chars.slice()) {
      if (c.gone) continue; c.hitT = Math.max(0, (c.hitT || 0) - dt); if (c.dead) { c.deadT += dt; if (c !== P && (c.deadT > 40 || c.deadT > 14 && !this.visible(c))) this.removeChar(c); continue; } if (c.veh) continue;
      if (c !== P) { c.cool = Math.max(0, c.cool - dt); c.attackT = Math.max(0, (c.attackT || 0) - dt); if (c.kind === 'cop') this.police.think(c, dt); else if (c.kind === 'gang') this.gangAI(c, dt); else if (c.kind === 'civ') civAI(this, c, dt); else { c.move = 0; c.anim = c.pose || 'idle'; } if (c.gone) continue; const y = c.anim === 'move' ? (c.aiming ? c.moveYaw ?? c.yaw : c.yaw) : c.yaw; c.vx = Math.sin(y) * c.move; c.vz = Math.cos(y) * c.move; }
      if (c.move > .01) { c.x += c.vx * dt; c.z += c.vz * dt; } const fl = PH.floorAt(this.ex.ramps, c.x, c.z), g = fl.y - c.y < .6 ? fl.y : groundY(c.x, c.z); c.vy -= 13 * dt; c.y += c.vy * dt; if (c.y <= g) { if (c === P && c.vy < -3) this.ev.emit('land'); c.y = c.y < g - .02 ? damp(c.y, g, 18, dt) : g; if (g - c.y < .01) c.y = g; c.vy = 0; }
      if (c.move > .01 || c === P) { if (!c.ghost) PH.charVsStatic(c, this.city); for (const v of this.vehicles) PH.charVsVehicle(c, v); clampToWorld(c); }
      if (!c.ghost) for (const o of this.chars) { if (o === c || o.dead || o.veh || o.id < c.id) continue; const dx = o.x - c.x, dz = o.z - c.z, d = dx * dx + dz * dz; if (d < .3 && d > 1e-6) { const q = Math.sqrt(d), k = (.55 - q) * .5; const hvy = c === P || o === P; o.x += dx / q * k * (hvy && o === P ? .3 : 1); o.z += dz / q * k * (hvy && o === P ? .3 : 1); c.x -= dx / q * k * (c === P ? .3 : 1); c.z -= dz / q * k * (c === P ? .3 : 1); const n = c === P ? o : o === P ? c : null; if (n && n.kind === 'civ' && P.move > 2.5 && n.state === 'routine') say(this, n, 'bump'); } }
    }
  }
  gangAI(c, dt) {
    if (c.thief) return this.ex.thiefAI(c, dt);
    const P = this.player; if (c.stun > 0) { c.stun -= dt; c.move = 0; c.anim = 'idle'; return; } const d = dist(c, P), sees = d < 48 && PH.los(this.city, c, P, 1.4); if (!c.alert) { c.move = 0; c.anim = c.pose || 'idle'; if (sees && d < (c.aggro ?? 16) || this.chars.some(o => o.kind === 'gang' && o.alert && o.tag === c.tag && dist2(o, c) < 400)) c.alert = true; return; } if (P.dead) { c.move = 0; c.anim = 'idle'; c.aiming = false; return; }
    const a = heading(P.x - c.x, P.z - c.z); if (WEAPONS[c.weapon].melee) { if (d < 1.4 && !P.veh) { c.move = 0; c.yaw = dampAngle(c.yaw, a, 10, dt); c.anim = 'fight'; this.melee(c); } else if (sees) go(c, a, 4.4, dt); else this.seek(c, P, 3.6, dt); return; }
    if (sees && d < 40) { c.aiming = true; c.yaw = dampAngle(c.yaw, a, 8, dt); c.strafe = (c.strafe || 0) - dt; if (c.strafe <= 0) { c.strafe = this.rng.range(1, 2.8); c.sd = this.rng.pick([-1, 0, 0, 1]); } c.move = d > 20 ? 2.4 : c.sd ? 1.6 : 0; c.moveYaw = d > 20 ? a : a + c.sd * 1.57; c.anim = 'move'; this.npcShoot(c, P, d); } else { c.aiming = false; this.seek(c, P, 3.4, dt); }
  }
  seek(c, T, sp, dt) { c.rt = (c.rt || 0) - dt; if (c.rt <= 0) { c.rt = 1.2; const a = heading(T.x - c.x, T.z - c.z); let b = a, bs = -1e9; for (let k = -4; k <= 4; k++) { const y = a + k * .5, r = this.ray(c.x, .8, c.z, Math.sin(y), 0, Math.cos(y), 10), s = Math.min(r.t, 9) - Math.abs(k) * 1.1 + (c.seekSide === Math.sign(k) ? .8 : 0); if (s > bs) { bs = s; b = y; c.kk = k; } } if (c.kk) c.seekSide = Math.sign(c.kk); c.sy = b; } go(c, c.sy, sp, dt); }
  pickTick(dt) { const P = this.player; for (let i = this.pickups.length - 1; i >= 0; i--) { const p = this.pickups[i]; if (p.t !== undefined && (p.t -= dt) <= 0) { this.pickups.splice(i, 1); continue; } if (P.dead || P.veh && p.type !== 'check' || dist2(p, P) > 1.7) continue; this.pickups.splice(i, 1); if (p.type === 'cash') this.eco.earn(p.amount, 'Picked up'); else if (p.type === 'weapon') { this.giveWeapon(p.weapon, p.amount); this.ev.emit('toast', `Picked up ${WEAPONS[p.weapon].name}`); } else if (p.type === 'med') P.hp = 100; p.cb?.(p); this.ev.emit('pickup', p); } }
  talkTo() { const P = this.player; let b = null, bd = 2.4 ** 2; for (const c of this.chars) if (c.kind === 'civ' && !c.dead && !c.veh && c.state === 'routine') { const d = dist2(c, P); if (d < bd) { bd = d; b = c; } } if (!b) return null; b.chat = 4; b.chatTo = P; b.chatRole = 'talk'; say(this, b); return b; }
  /** driving directions along the road graph for the GPS line */
  gps(t) { const P = this.player, c = this.city, N = c.nodes; const L = this.police.lane(P), l = c.lanes[L.id], opts = [l.to, l.from]; const nearT = N.slice().sort((a, b) => dist2(a, t) - dist2(b, t)).slice(0, 2); let best = null, bd = 1e9; for (const s of opts) for (const e of nearT) { const p = shortest(N.length, s, e.id, (u, f) => { for (const o of N[u].out) { const q = c.lanes[o]; if (q.idx === 0) f(q.to, q.len); } }); if (!p) continue; let d = dist(P, N[s]) + dist(N[e.id], t); for (let i = 1; i < p.length; i++) d += dist(N[p[i - 1]], N[p[i]]); if (d < bd) { bd = d; best = p; } } return [{ x: P.x, z: P.z }, ...(best || []).map(i => ({ x: N[i].x, z: N[i].z })), { x: t.x, z: t.z }]; }
}
