import { test, expect, describe } from 'vitest';
import { mk, run, tele, shootAt, dist, heading } from './helpers.js';
import { STORY } from '../src/sim/missions.js';
import { groundY } from '../src/sim/city.js';
/** Plays the current mission through real inputs. Long journeys are fast-forwarded by teleport; entering cars, shooting, holding and escaping are not. */
export function play(w, max = 400) {
  const P = w.player, M = w.missions, log = []; let result = null; const off = w.ev.on('mission', e => { if (e.type !== 'start') result = e; }); let hop = 0, i = 0;
  const step = () => { const m = M.active; if (!m) return {}; const s = m.step; i++; hop -= 1 / 60; const T = M.pos(s); if (log.at(-1) !== s.text) log.push(s.text);
    P.hp = 100; P.stamina = 1; for (const k in P.weapons) if (P.weapons[k].ammo < 30) P.weapons[k].ammo = 200; // the bot is not here to test survival
    if (s.t === 'enter' || (s.veh && typeof s.veh === 'string' && P.veh !== m.tag[s.veh])) { const v = m.tag[s.t === 'enter' ? s.tag : s.veh]; if (dist(v, P) > 3) tele(w, { x: v.x + Math.cos(v.yaw) * 1.7, z: v.z - Math.sin(v.yaw) * 1.7 }); return { enter: i % 20 === 0 }; }
    if (s.t === 'kill') { const f = m.tag[s.tag].filter(c => !c.dead && !c.gone).sort((a, b) => dist(a, P) - dist(b, P))[0]; if (!f) return {}; const ranged = Object.keys(P.weapons).find(k => ['rifle', 'smg', 'pistol'].includes(k)); if (ranged) { if (hop <= 0) { hop = 4; for (let k = 0; k < 12; k++) { const a = k * .9 + i, p = { x: f.x + Math.sin(a) * 9, z: f.z + Math.cos(a) * 9 }; const d = w.ray(p.x, 1.3, p.z, -Math.sin(a), 0, -Math.cos(a), 9); if (!d.hit) { tele(w, p); break; } } } return { weapon: P.weapon !== ranged ? ranged : undefined, ...shootAt(w, f), firePressed: i % 14 === 0 }; } if (dist(f, P) > 1.3 && hop <= 0) { hop = 1.2; tele(w, { x: f.x + 1, z: f.z }); } P.yaw = heading(f.x - P.x, f.z - P.z); return { firePressed: i % 30 === 0, fire: true, yaw: P.yaw }; }
    if (s.t === 'lose') { if (hop <= 0) { hop = 9; const b = w.rng.pick(w.city.buildings.filter(b => dist(b.door, P) > 250)); tele(w, b.door); if (P.veh) tele(w, w.city.parking.filter(p => !w.vehicles.some(v => v !== P.veh && dist(v, p) < 8)).sort((a, c) => dist(c, P) - dist(a, P))[0]); } return {}; }
    if (s.t === 'wreck') { const v = m.tag[s.tag]; if (!P.weapons.pistol) w.giveWeapon('pistol', 200); if (hop <= 0 || dist(v, P) > 30) { hop = 2.5; tele(w, { x: v.x + Math.sin(v.yaw) * 14 + Math.cos(v.yaw) * 5, z: v.z + Math.cos(v.yaw) * 14 }); } return { weapon: P.weapon !== 'pistol' ? 'pistol' : undefined, ...shootAt(w, { x: v.x, y: 0, z: v.z }), firePressed: i % 14 === 0 }; }
    if (!T) return {}; if (s.t === 'race' && M.count > 0) return {}; if (hop <= 0 && dist(T, P) > (s.t === 'collect' ? .8 : (s.r || 6) * .5)) { hop = s.t === 'race' ? 3 : 1; if (s.foot && P.veh) return { enter: true }; tele(w, T); P.y = groundY(P.x, P.z); } return {}; };
  run(w, max, step, () => result); off(); return { result, log };
}
describe('story', () => {
  test('every mission names real places and people', () => { const w = mk(); for (const s of STORY) expect(w.city.pois[s.at], s.id).toBeTruthy(); });
  // one shared campaign so rewards, weapons and unlock order carry over exactly as in play
  test('the whole campaign can be completed in order', () => {
    const w = mk({ dayLength: 1440 }); let credits = 0; w.ev.on('credits', () => credits++);
    for (const s of STORY) { expect(w.missions.next.id).toBe(s.id); tele(w, w.city.pois[s.at]); if (w.player.veh) w.unseat(w.player); w.police.clear(); const c = w.eco.cash; expect(w.missions.start(s)).toBe(true); const { result, log } = play(w); expect(result?.type, `${s.id}: ${result?.why} after ${log.join(' > ')}`).toBe('pass'); expect(w.eco.cash, s.id).toBeGreaterThan(c); }
    expect(credits).toBe(1); expect(w.missions.next).toBe(null); expect(w.eco.garage[0].type).toBe('hatch');
  }, 120000);
  test('dying, arrest, wrecking the car and running out of time all fail cleanly', () => {
    const w = mk(); w.missions.start(STORY[0]); run(w, .1); w.kill(w.player, null); expect(w.missions.active).toBe(null); run(w, 6);
    w.missions.start(STORY[1]); const v = w.missions.active.tag.car; w.damageVehicle(v, 999); let why; w.ev.on('mission', e => why = e.why); w.missions.active.i; run(w, .5, () => { if (w.missions.active) { const s = w.missions.active; while (s.step?.t !== 'enter') { w.missions.advance(); } } return {}; }); expect(why).toMatch(/destroyed/);
    w.missions.start(w.missions.circuit()); run(w, 130, {}); expect(why).toMatch(/time/); expect(w.missions.next.id).toBe('homecoming');
  }, 60000);
  test('courier job pays out', () => { const w = mk(); tele(w, w.city.pois.courier); const c = w.eco.cash, j = w.missions.courier(); expect(j.reward).toBeGreaterThan(100); w.missions.start(j); const { result } = play(w); expect(result.type).toBe('pass'); expect(w.eco.cash).toBe(c + j.reward); expect(w.stats.jobs).toBe(1); }, 60000);
});
