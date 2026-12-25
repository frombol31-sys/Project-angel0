import { VEHICLES, WEAPONS, FOOD, OUTFITS, PAINTS, TUNE } from './data.js';
import { applyMods } from './physics.js';
import { clamp, dist } from './util.js';
export class Economy {
  constructor(w) { this.w = w; this.cash = 350; this.garage = []; this.props = {}; this.till = {}; this.outfits = ['player']; this.out = null; this.log = []; }
  earn(n, why) { n = Math.round(n); if (n <= 0) return; this.cash += n; this.w.stats.earned += n; this.note(n, why); }
  spend(n, why) { n = Math.round(n); if (this.cash < n) { this.w.ev.emit('toast', 'Not enough cash.'); return false; } this.cash -= n; this.w.stats.spent += n; this.note(-n, why); return true; }
  note(n, why) { this.log.unshift({ n, why, day: this.w.day }); this.log.length = Math.min(this.log.length, 30); this.w.ev.emit('cash', { n, why, total: this.cash }); }
  fine(bust) { const f = Math.min(this.cash, Math.round(clamp(this.cash * .1, 60, 1500))); if (f > 0) { this.cash -= f; this.w.stats.spent += f; this.note(-f, bust ? 'Bail and fines' : 'Hospital bill'); } }
  buyWeapon(k) { const W = WEAPONS[k], P = this.w.player; if (!W?.price || P.weapons[k]) return false; if (!this.spend(W.price, W.name)) return false; this.w.giveWeapon(k); return true; }
  buyAmmo(k) { const W = WEAPONS[k]; if (!this.w.player.weapons[k] || !W.ammoPrice || !this.spend(W.ammoPrice, W.name + ' ammo')) return false; this.w.player.weapons[k].ammo += W.mag * 2; return true; }
  buyArmor() { if (this.w.player.armor >= 100 || !this.spend(300, 'Body armour')) return false; this.w.player.armor = 100; return true; }
  eat(id) { const f = FOOD.find(f => f.id === id), P = this.w.player; if (!f || P.hp >= 100 || !this.spend(f.price, f.name)) return false; P.hp = Math.min(100, P.hp + f.hp); return true; }
  buyOutfit(id) { const o = OUTFITS.find(o => o.id === id), w = this.w; if (!o) return false; if (!this.outfits.includes(id)) { if (!this.spend(o.price, o.name)) return false; this.outfits.push(id); } w.player.model = id; w.ev.emit('outfit', id); if (w.player.wanted === 1 && !w.police.seen) w.police.clear(); return true; }
  // ---- cars
  buyCar(type, paint = PAINTS[0]) { const s = VEHICLES[type]; if (!s?.price || this.garage.length >= 8 || !this.spend(s.price, `${s.maker} ${s.name}`)) return null; const c = { type, paint, hp: s.hp }; this.garage.push(c); return this.retrieve(this.garage.length - 1, this.w.city.pois.dealer); }
  retrieve(i, at) {
    const w = this.w, c = this.garage[i]; if (!c) return null; this.sync(); if (this.out) { if (w.player.veh === this.out) return this.out; w.removeVehicle(this.out); }
    const spots = w.city.parking.filter(p => !w.vehicles.some(v => dist(v, p) < 5)).sort((a, b) => dist(a, at) - dist(b, at)), s = spots[0]; if (s.live) s.live = false; s.taken = false; const v = w.addVehicle(c.type, s.x, s.z, s.yaw, { paint: c.paint, owned: true, gi: i, touched: true }); if (c.mods) applyMods(v, c.mods); v.hp = Math.min(c.hp, v.spec.hp); this.out = v; w.ev.emit('toast', `${VEHICLES[c.type].name} is parked at the kerb.`); return v;
  }
  sync() { const v = this.out; if (!v) return; if (v.gone || v.dead) { const c = this.garage[v.gi]; if (c && v.dead) { c.hp = VEHICLES[c.type].hp; c.wrecked = true; } this.out = null; return; } const c = this.garage[v.gi]; if (c) { c.hp = v.hp; c.paint = v.paint; if (v.mods) c.mods = { ...v.mods }; } }
  carValue(v) { return Math.round((VEHICLES[v.type].price || 6000) * .16 * clamp(v.hp / v.spec.hp, .15, 1)); }
  sellCar(v) { if (!v || v.dead || v.mission) return 0; const val = this.carValue(v) * (v.owned ? 3 : 1); if (v.owned) { this.garage.splice(v.gi, 1); this.out = null; } if (this.w.player.veh === v) this.w.unseat(this.w.player); this.w.removeVehicle(v); this.earn(val, `Sold ${v.spec.name}`); return val; }
  repairCost(v) { return Math.round(80 + (1 - v.hp / v.spec.hp) * v.spec.price * .06); }
  respray(v, paint) { const w = this.w; if (!v || v.dead) return false; if (w.police.stars && w.police.seen) { w.ev.emit('toast', 'Not while the police are watching.'); return false; } if (!this.spend(this.repairCost(v), 'Quick Coat')) return false; v.hp = v.spec.hp; v.power = 1; v.flat = false; v.paint = paint; if (w.police.stars) w.police.clear(); w.ev.emit('respray', v); this.sync(); return true; }
  tuneCost(v, k) { const T = TUNE[k], n = v.mods?.[k] || 0; return n >= T.max ? 0 : Math.round((T.base + v.spec.price * T.k) * (n + 1) / 10) * 10; }
  tune(v, k) { if (!v || v.dead || !TUNE[k]) return false; const c = this.tuneCost(v, k); if (!c || !this.spend(c, TUNE[k].name)) return false; applyMods(v, { ...v.mods, [k]: (v.mods?.[k] || 0) + 1 }); v.nos = 1; this.w.ev.emit('tune', { v, k }); this.sync(); return true; }
  buyProperty(key) { const p = this.w.city.pois[key]; if (p?.kind !== 'property' || this.props[key] || !this.spend(p.price, p.name)) return false; this.props[key] = true; this.till[key] = 0; return true; }
  collect(key) { const t = Math.floor(this.till[key] || 0); if (t > 0) { this.till[key] = 0; this.earn(t, this.w.city.pois[key].name); } return t; }
  newDay() { this.w.ev.emit('newday', this.w.day); }
  update(dt) { for (const k in this.props) { const p = this.w.city.pois[k]; this.till[k] = Math.min(p.income * 3, this.till[k] + p.income * dt / this.w.opts.dayLength); } this._s = (this._s || 0) - dt; if (this._s < 0) { this._s = 1; this.sync(); } }
}
