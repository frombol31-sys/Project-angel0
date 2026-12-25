// Versioned save games. Works with any Storage-like object so tests can pass a Map shim.
import { WEAPONS, VEHICLES, OUTFITS, TUNE } from './data.js';
export const VERSION = 2, KEY = 'lowtide.save.';
export function serialize(w) {
  const P = w.player, e = w.eco; e.sync();
  return { v: VERSION, at: Date.now(), day: w.day, hour: +w.clock.hour.toFixed(3), weather: w.weather, player: { x: P.x, z: P.z, yaw: P.yaw, hp: Math.max(1, Math.round(P.hp)), armor: Math.round(P.armor), weapons: JSON.parse(JSON.stringify(P.weapons)), weapon: P.weapon, model: P.model }, cash: e.cash, garage: e.garage.map(c => ({ ...c })), props: { ...e.props }, till: { ...e.till }, outfits: e.outfits.slice(), done: [...w.missions.done], stats: { ...w.stats }, ex: w.ex.save() };
}
export function validate(s) {
  if (!s || typeof s !== 'object' || !s.player || typeof s.cash !== 'number' || !Array.isArray(s.done)) return null; s = JSON.parse(JSON.stringify(s));
  if ((s.v || 1) < 2) { s.till ??= {}; s.outfits ??= ['player']; s.stats ??= {}; s.v = 2; } if (s.v > VERSION) return null;
  const num = (v, d) => Number.isFinite(v) ? v : d; s.cash = Math.max(0, num(s.cash, 0)); s.player.x = num(s.player.x, 0); s.player.z = num(s.player.z, 0); s.player.weapons = Object.fromEntries(Object.entries(s.player.weapons || {}).filter(([k]) => WEAPONS[k])); s.player.weapons.fists ??= { clip: 0, ammo: 0 }; if (!s.player.weapons[s.player.weapon]) s.player.weapon = 'fists';
  s.garage = (s.garage || []).filter(c => VEHICLES[c.type]); for (const c of s.garage) if (c.mods) c.mods = Object.fromEntries(Object.keys(TUNE).map(k => [k, Math.max(0, Math.min(TUNE[k].max, Math.round(num(c.mods[k], 0))))])); if (!OUTFITS.some(o => o.id === s.player.model)) s.player.model = 'player'; return s;
}
export function apply(w, raw) {
  const s = validate(raw); if (!s) return false; const P = w.player; w.missions.abort(); w.police.clear(); if (P.veh) w.unseat(P); for (const v of w.vehicles.slice()) w.removeVehicle(v); for (const c of w.chars.slice()) if (c !== P) w.removeChar(c); w.pickups.length = 0;
  w.day = s.day; w.clock.hour = s.hour; w.weather = s.weather; Object.assign(P, { x: s.player.x, z: s.player.z, yaw: s.player.yaw || 0, hp: s.player.hp, armor: s.player.armor, weapons: s.player.weapons, weapon: s.player.weapon, model: s.player.model, dead: false, vx: 0, vz: 0, move: 0 });
  const e = w.eco; e.cash = s.cash; e.garage = s.garage; e.props = s.props || {}; e.till = s.till; e.outfits = s.outfits; e.out = null; Object.assign(w.stats, s.stats); w.missions.done = new Set(s.done); w.missions.refresh(); w.ex.load(s.ex); w.focus = P; w.populate(); w.ev.emit('outfit', P.model); return true;
}
export const save = (st, slot, w) => { try { st.setItem(KEY + slot, JSON.stringify(serialize(w))); return true; } catch { return false; } };
export const peek = (st, slot) => { try { return validate(JSON.parse(st.getItem(KEY + slot))); } catch { return null; } };
export const load = (st, slot, w) => { const s = peek(st, slot); return s ? apply(w, s) : false; };
export const toCode = (w) => btoa(unescape(encodeURIComponent(JSON.stringify(serialize(w)))));
export const fromCode = (c) => { try { return validate(JSON.parse(decodeURIComponent(escape(atob(c.trim()))))); } catch { return null; } };
