// Citizens of Port Calder. Every one of them is a persistent person with a home, a job and a timetable;
// only those near the player get a body, the rest advance abstractly along the same routes.
import { clamp, wrap, dist, dist2, heading, damp, dampAngle } from './util.js';
import { shortest, signal, groundY, PIER } from './city.js';
import { CIV_MODELS } from './data.js';

const FIRST = 'Ada Milo Ines Theo June Omar Lena Felix Rosa Hugo Nadia Cyrus Willa Dario Mina Otis Petra Rafe Sula Tomas Uma Viktor Yara Zane Bea Caleb Dina Emil Faye Goran Hana Ivo Jonah Kira Luca Marta Noel Opal Pax Quinn'.split(' ');
const LAST = 'Abara Brandt Costa Doyle Ekberg Farrow Grieve Holm Ikeda Jarrow Kessler Lund Moreau Nakata Okafor Pell Quist Rourke Sable Tanaka Ueda Vance Whitlock Yates Zeller Marsh Finch Alder Boone Crane'.split(' ');
const JOBS = [['dock hand', 'industrial', 6, 14], ['analyst', 'downtown', 8.5, 17.5], ['barista', 'mid', 6.5, 14.5], ['nurse', 'mid', 7, 19], ['line cook', 'mid', 12, 22], ['shop clerk', 'mid', 9, 18], ['accountant', 'downtown', 9, 17], ['bartender', 'beach', 18, 26], ['night porter', 'beach', 21, 30], ['welder', 'industrial', 7, 16], ['student', 'brick', 9, 15], ['lifeguard', 'beach', 9, 17], ['retired', null, 0, 0], ['musician', null, 0, 0], ['architect', 'downtown', 9, 18], ['mechanic', 'industrial', 8, 17]];
const LINES = { morning: ['Coffee first. Then words.', 'Late again. The tram people are going to hear about it.', 'Smells like rain and diesel. Morning.'], day: ['Nice jacket.', 'You lost? Grand Parade is that way.', 'Kane Maritime is buying the whole waterfront, I swear.', 'Watch the traffic, nobody brakes here.'], night: ['City never shuts up, does it?', 'Undertow is packed tonight.', 'Keep your hands where I can see them, yeah?'], rain: ['Forgot the umbrella. Again.', 'At least the streets look clean.'], bump: ['Hey! Watch it!', 'Excuse YOU.', 'Seriously?'], wanted: ['I do not want any trouble!', 'Is that... the one from the news?'] };

export function makeCitizens(w, n) {
  const r = w.rng, B = w.city.buildings, by = (z) => B.filter(b => b.zone === z && !b.poi); const zones = { downtown: by('downtown'), mid: by('mid'), brick: by('brick'), beach: by('beach'), industrial: by('industrial') }, homes = [...zones.brick, ...zones.beach, ...zones.mid], food = Object.values(w.city.pois).filter(p => p.kind === 'food'); const out = [];
  for (let i = 0; i < n; i++) {
    const home = r.pick(homes), j = r.pick(JOBS); let work = null; if (j[1]) { let c = zones[j[1]].slice().sort((a, b) => dist2(a, home) - dist2(b, home)); work = c[Math.floor(r.next() ** 2 * Math.min(c.length, 14))]; }
    const model = j[0] === 'dock hand' || j[0] === 'welder' ? 'worker' : j[1] === 'downtown' ? r.pick(['f5', 'm5', 'f2', 'fixer']) : r.pick(CIV_MODELS.filter(m => m !== 'worker'));
    out.push({ id: i, name: `${r.pick(FIRST)} ${r.pick(LAST)}`, model, job: j[0], home, work, from: j[2], to: j[3], food: food.slice().sort((a, b) => dist2(a, work || home) - dist2(b, work || home))[0], brave: r.next(), late: r.range(-.6, .8), hobby: r.pick(['park', 'beach', 'plaza', 'stroll', 'shop', 'stroll']), act: null, place: null, x: home.door.x, z: home.door.z, inside: true, path: null, pi: 0, body: null, cash: r.int(5, 140), errand: 0 });
  }
  return out;
}
/** What does this person want to be doing at this hour? */
export function activityFor(c, hour) {
  const h = (hour + c.late * .5 + 24) % 24, inn = (a, b) => { const x = h < a - .001 && b > 24 ? h + 24 : h; return x >= a && x < b; };
  if (c.work && inn(c.from, c.to)) { const mid = (c.from + c.to) / 2; return inn(mid - .1, mid + .9) ? 'lunch' : 'work'; }
  const wake = c.from > 16 ? 13 : 7, bed = c.from > 16 ? 5 : 22.5; const asleep = c.from > 16 ? h >= bed && h < wake : h >= bed || h < wake - 1; if (asleep) return 'sleep';
  if (Math.floor(h + c.id * .37) % 4 === 0) return 'home'; return 'leisure';
}
function placeFor(w, c, act) {
  const r = w.rng, door = (b) => ({ x: b.door.x, z: b.door.z, kind: 'door' });
  if (act === 'work') return door(c.work); if (act === 'lunch') return c.food && r.chance(.7) ? { ...pick(w, c.food, 6), kind: 'stand', eat: true } : spot(w, c, 90);
  if (act === 'leisure') { if (c.hobby === 'stroll') { const n = r.pick(w.city.walk.nodes); return { x: n.x, z: n.z, kind: 'stroll' }; } if (c.hobby === 'shop') { const s = r.pick(w.shops); return door(s); } return spot(w, c, 260); }
  return door(c.home);
}
const pick = (w, p, R) => ({ x: p.x + p.nz * w.rng.range(-R, R), z: p.z + p.nx * w.rng.range(-R, R) });
function spot(w, c, R) { const S = w.city.spots, near = S.filter(s => !s.by && dist2(s, c) < R * R); if (!near.length) { const n = w.rng.pick(w.city.walk.nodes); return { x: n.x, z: n.z, kind: 'stroll' }; } const s = w.rng.pick(near); return { x: s.x, z: s.z, yaw: s.yaw, kind: s.kind, spot: s }; }
export function walkPath(w, a, b) {
  const W = w.city.walk, near = (p) => { let bi = 0, bd = 1e9; for (let i = 0; i < W.nodes.length; i++) { const d = dist2(W.nodes[i], p); if (d < bd) { bd = d; bi = i; } } return bi; };
  if (dist2(a, b) < 400 && Math.min(Math.abs(a.x - b.x), Math.abs(a.z - b.z)) < 4) return [{ x: b.x, z: b.z }];
  const p = shortest(W.nodes.length, near(a), near(b), (u, f) => { for (const e of W.adj[u]) f(e.to, e.d + (e.cross ? 8 : 0)); }) || []; const out = [];
  for (let i = 0; i < p.length; i++) { const n = W.nodes[p[i]], e = i + 1 < p.length ? W.adj[p[i]].find(q => q.to === p[i + 1]) : null; out.push({ x: n.x, z: n.z, cross: e?.cross || null }); }
  if (out.length > 1 && dist2(a, out[1]) < dist2(out[0], out[1]) && !out[0].cross) out.shift(); out.push({ x: b.x, z: b.z }); return out;
}
function retask(w, c) {
  const act = activityFor(c, w.clock.hour); if (act === c.act && c.errand > 0) return; if (c.place?.spot) c.place.spot.by = null; c.act = act; c.place = placeFor(w, c, act); if (c.place.spot) c.place.spot.by = c; c.errand = w.rng.range(50, 160); c.path = walkPath(w, c, c.place); c.pi = 0; c.inside = false; c.arrived = false;
}
export function updateCitizens(w, dt) {
  const P = w.focus, tick = w._ct = ((w._ct || 0) + 1) % 8;
  for (const c of w.citizens) {
    if (c.dead) { if ((c.dead -= dt) <= 0) { c.dead = 0; c.act = null; c.inside = true; c.x = c.home.door.x; c.z = c.home.door.z; } continue; }
    if (c.body) { c.x = c.body.x; c.z = c.body.z; }
    if (c.id % 8 === tick) { c.errand -= dt * 8; const act = activityFor(c, w.clock.hour); if ((act !== c.act || (c.arrived && c.errand <= 0 && act === 'leisure')) && !(c.body && c.body.state !== 'routine')) { c.errand = 0; c.act = null; if (act === 'sleep' && c.inside && dist2(c, c.home.door) < 9) c.act = act; else retask(w, c); } }
    if (!c.body && !c.arrived && c.path) { let m = 1.4 * 3 * dt; while (m > 0 && c.pi < c.path.length) { const q = c.path[c.pi], d = dist(c, q); if (d <= m) { c.x = q.x; c.z = q.z; m -= d; c.pi++; } else { c.x += (q.x - c.x) / d * m; c.z += (q.z - c.z) / d * m; m = 0; } } if (c.pi >= c.path.length) arrive(c); }
    const d2 = dist2(c, P), R = w.opts.pedRange;
    if (!c.body && !c.inside && d2 < R * R && (d2 > (R * .62) ** 2 || w.boot || !w.visible(c)) && w.bodies < w.opts.peds) embody(w, c);
    else if (c.body && (d2 > (R + 14) ** 2 || c.inside) && !(c.inside === false && c.body.state !== 'routine' && d2 < 130 ** 2)) disembody(w, c);
  }
  // keep streets alive: people indoors nearby decide to go out
  w._st = (w._st || 0) - dt; if (w._st <= 0 && !w.opts.noSpawn) { w._st = .35; const h = w.clock.hour, want = w.opts.peds * (h < 5.5 ? .28 : h < 8 ? .7 : h < 22 ? 1 : .6) * (1 - w.rain * .3); if (w.bodies < want) { const n = w.rng.pick(w.nearWalk()); if (n) { const c = w.rng.pick(w.citizens); if (!c.body && !c.dead && dist2(c, P) > 160 ** 2) { if (c.place?.spot) c.place.spot.by = null; c.x = n.x; c.z = n.z; c.inside = false; c.arrived = false; c.act = activityFor(c, h); const S = w.rng.chance(.45) ? spot(w, c, 70) : null, g = w.rng.pick(w.city.walk.nodes.filter(q => { const d = dist2(q, P); return d < 110 ** 2 && dist2(q, c) > 900; })) || n; c.place = S && S.spot ? S : { x: g.x, z: g.z, kind: 'stroll' }; if (c.place.spot) c.place.spot.by = c; c.errand = w.rng.range(60, 140); c.path = walkPath(w, c, c.place); c.pi = 0; } } } }
}
function arrive(c) { c.arrived = true; if (c.place.kind === 'door') c.inside = true; else if (c.place.kind === 'stroll') { c.errand = 0; c.act = null; } }
export function embody(w, c) { const b = w.spawnChar('civ', c.x, c.z, 0, { model: c.model, cz: c, state: 'routine' }); b.brave = c.brave; b.cash = c.cash; b.name = c.name; b.pace = 1.15 + (c.id % 7) * .07; b.off = ((c.id * 37) % 17) / 17 * 2.0 - 1.0; if (c.path && c.pi < c.path.length) { const q = c.path[c.pi]; b.yaw = heading(q.x - c.x, q.z - c.z); } c.body = b; return b; }
function disembody(w, c) { const b = c.body; c.body = null; c.x = b.x; c.z = b.z; w.removeChar(b); }

const DO = { sit: ['sit'], stand: ['phone', 'text', 'talk', 'listen', 'idle', 'drink'] };
export function civAI(w, b, dt) {
  const P = w.player, c = b.cz; b.think -= dt; b.sayT = Math.max(0, (b.sayT || 0) - dt);
  if (b.state === 'hurt') { b.stun -= dt; b.anim = 'idle'; b.move = 0; if (b.stun <= 0) { b.state = b.brave > .8 && !P.wanted && P.weapon === 'fists' ? 'fight' : 'flee'; b.fear = 14; } return; }
  if (b.state === 'flee') {
    b.fear -= dt; if (b.fear <= 0) { b.state = 'routine'; if (c) { c.path = walkPath(w, b, c.place || b); c.pi = 0; } return; }
    if (b.brave < .22 && b.fear < 11) { b.anim = 'cower'; b.move = 0; b.crouch = true; return; } b.crouch = false;
    if (b.think <= 0) { b.think = .5; const s = b.src || P, a = heading(b.x - s.x, b.z - s.z); let best = a, bs = -1e9; for (let k = -3; k <= 3; k++) { const y = a + k * .45, r = w.ray(b.x, 1, b.z, Math.sin(y), 0, Math.cos(y), 12), sc = r.t - Math.abs(k) * 1.4; if (sc > bs) { bs = sc; best = y; } } b.goalYaw = best; }
    go(b, b.goalYaw ?? b.yaw, 4.6 + b.brave, dt); return;
  }
  if (b.state === 'fight') { b.fear -= dt; const d = dist(b, P); if (P.veh || P.dead || d > 14 || b.fear <= 0) { b.state = 'routine'; return; } const a = heading(P.x - b.x, P.z - b.z); if (d > 1.25) go(b, a, 3.2, dt); else { b.move = 0; b.yaw = dampAngle(b.yaw, a, 10, dt); b.anim = 'fight'; w.melee(b); } return; }
  // dodge oncoming cars
  for (const v of w.vehicles) { const sp = Math.hypot(v.vx, v.vz); if (sp < 5) continue; const dx = b.x - v.x, dz = b.z - v.z, d2 = dx * dx + dz * dz; if (d2 > (sp * 1.1 + 4) ** 2) continue; const ux = v.vx / sp, uz = v.vz / sp, al = dx * ux + dz * uz, la = dx * uz - dz * ux; if (al < 0 || Math.abs(la) > 1.7) continue; if (b.reflex === undefined) b.reflex = w.rng.range(.2, 1); if (b.reflex > .25 && al / sp < .9 * b.reflex + .25) { b.dodge = .55; b.dodgeYaw = heading(uz * Math.sign(la || 1), -ux * Math.sign(la || 1)); } }
  if (b.dodge > 0) { b.dodge -= dt; go(b, b.dodgeYaw, 5, dt); return; }
  if (!c) { b.move = 0; b.anim = b.pose || 'idle'; return; }
  if (b.chat > 0) { b.chat -= dt; b.move = 0; b.yaw = dampAngle(b.yaw, heading(b.chatTo.x - b.x, b.chatTo.z - b.z), 6, dt); b.anim = b.chatRole; return; }
  if (c.arrived) { if (c.inside) return; const k = c.place.kind; if (c.place.yaw !== undefined && k === 'sit') { b.yaw = dampAngle(b.yaw, c.place.yaw, 6, dt); b.x = damp(b.x, c.place.x, 4, dt); b.z = damp(b.z, c.place.z, 4, dt); b.ghost = true; } b.move = 0; if (!b.doing || b.think <= 0) { b.think = w.rng.range(8, 20); b.doing = c.place.eat ? 'drink' : w.rng.pick(DO[k] || DO.stand); if (k !== 'sit' && /talk|listen/.test(b.doing)) { const o = w.chars.find(q => q !== b && q.kind === 'civ' && q.cz?.arrived && q.state === 'routine' && dist2(q, b) < 9); if (o) b.face = o; else b.doing = 'phone'; } } b.anim = b.doing; if (b.face && !b.face.gone && k !== 'sit') b.yaw = dampAngle(b.yaw, heading(b.face.x - b.x, b.face.z - b.z), 4, dt); return; }
  b.ghost = false; b.doing = null; if (!c.path) { retask(w, c); return; }
  const q = c.path[c.pi]; if (!q) { arrive(c); return; } const last = c.pi === c.path.length - 1, prev = c.path[c.pi - 1] || c; let tx = q.x, tz = q.z; if (!last) { const a = heading(q.x - b.x, q.z - b.z); tx += Math.cos(a) * b.off * .8; tz -= Math.sin(a) * b.off * .8; }
  const d = Math.hypot(tx - b.x, tz - b.z); if (d < (last ? .5 : 1.3)) { if (q.cross) { const n = w.city.nodes[q.cross.node], s = signal(n, q.cross.ax, w.time), s2 = signal(n, q.cross.ax, w.time + 7); if (s !== 2 || s2 !== 2) { b.move = 0; b.anim = 'idle'; const nx = c.path[c.pi + 1]; b.yaw = dampAngle(b.yaw, heading(nx.x - b.x, nx.z - b.z), 4, dt); return; } } c.pi++; if (last) arrive(c); return; }
  // a passer-by stops to chat now and then
  if (b.think <= 0) { b.think = w.rng.range(3, 7); if (w.rng.chance(.12)) { const o = w.chars.find(o => o !== b && o.kind === 'civ' && o.state === 'routine' && !(o.chat > 0) && o.cz && !o.cz.arrived && dist2(o, b) < 6 && groundY(b.x, b.z) > 0); if (o) { const T = w.rng.range(6, 13); b.chat = o.chat = T; b.chatTo = o; o.chatTo = b; b.chatRole = 'talk'; o.chatRole = 'listen'; return; } } b.phoneWalk = w.rng.chance(.2); }
  go(b, heading(tx - b.x, tz - b.z), b.pace * (w.rain > .4 ? 1.5 : 1) * (q.cross === null && prev.cross ? 1.2 : 1), dt);
  // stuck detection
  b.stk = Math.hypot(b.x - (b.lx ?? 0), b.z - (b.lz ?? 0)) < .25 * dt ? (b.stk || 0) + dt : Math.max(0, (b.stk || 0) - dt); b.lx = b.x; b.lz = b.z; if (b.stk > 1.5) { b.stk = 0; b.dodge = .8; b.dodgeYaw = b.yaw + w.rng.pick([1.6, -1.6]); b.jam = (b.jam || 0) + 1; if (b.jam > 5) { b.jam = 0; c.pi = Math.min(c.pi + 1, c.path.length - 1); } }
}
export function go(b, yaw, sp, dt) { b.yaw = dampAngle(b.yaw, yaw, 7, dt); b.move = damp(b.move || 0, sp, 6, dt); b.anim = 'move'; }
export function say(w, b, key) { if (b.sayT > 0) return; const h = w.clock.hour; key ??= w.player.wanted ? 'wanted' : w.rain > .4 ? 'rain' : h < 11 && h > 5 ? 'morning' : h > 20 || h < 5 ? 'night' : 'day'; b.sayT = 5; b.line = w.rng.pick(LINES[key]); w.ev.emit('say', { who: b, text: b.line }); }
export { clamp, wrap, PIER };
