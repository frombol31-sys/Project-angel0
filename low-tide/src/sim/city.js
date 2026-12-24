// Port Calder: deterministic city layout. Pure data - no rendering, no DOM.
// x = east, z = south. Beach + ocean to the south, harbour to the east, hills north and west.
import { RNG, clamp } from './util.js';

export const XS = [-400, -310, -215, -120, -20, 80, 180, 280, 380];
export const ZS = [-300, -205, -110, -10, 90, 185, 270];
const WIDE_X = new Set([2, 4, 6]), WIDE_Z = new Set([3, 6]);
export const LANE = 3.5, WALK = 4, CURB = 0.15, WATER = -0.9;
export const roadW = (axis, i) => (axis === 'x' ? WIDE_X : WIDE_Z).has(i) ? 20 : 12;
export const BOUNDS = { x0: -432, x1: 402, z0: -326, z1: 336 };
export const PIER = { x0: -30, x1: -10, z0: 300, z1: 420 };
export const BEACH_Z = 296;

// road segments removed to form superblocks: [axis, line index, from cell]
const REMOVED = new Set(['x5:2', 'z4:7', 'z5:7', 'x1:4']);
const NAMES_X = ['Orchard Ave', 'Linden St', 'Meridian Blvd', 'Foundry St', 'Calder Avenue', 'Tallow St', 'Exchange Blvd', 'Cannery Row', 'Quayside'];
const NAMES_Z = ['Hillcrest Rd', 'Ashgrove St', 'Marlin St', 'Grand Parade', 'Lantern St', 'Saltmarsh St', 'Ocean Drive'];

export const ZONE_NAMES = { downtown: 'Exchange District', brick: 'Ashgrove', mid: 'Lantern Quarter', industrial: 'Cannery Row', beach: 'Ocean Drive', park: 'Marlin Gardens', port: 'Calder Docks', plaza: 'Founders Square' };

export class SpatialHash {
  constructor(cell = 16) { this.c = cell; this.m = new Map(); this.stamp = 0; }
  k(i, j) { return i * 73856093 ^ j * 19349663; }
  insert(o, x0, z0, x1, z1) {
    for (let i = Math.floor(x0 / this.c); i <= Math.floor(x1 / this.c); i++) for (let j = Math.floor(z0 / this.c); j <= Math.floor(z1 / this.c); j++) {
      const k = this.k(i, j); let a = this.m.get(k); if (!a) this.m.set(k, a = []); a.push(o);
    }
  }
  query(x0, z0, x1, z1, out = []) {
    const s = ++this.stamp; out.length = 0;
    for (let i = Math.floor(x0 / this.c); i <= Math.floor(x1 / this.c); i++) for (let j = Math.floor(z0 / this.c); j <= Math.floor(z1 / this.c); j++) {
      const a = this.m.get(this.k(i, j)); if (a) for (const o of a) if (o._s !== s) { o._s = s; out.push(o); }
    }
    return out;
  }
}

export function buildCity(seed = 1987) {
  const r = new RNG(seed);
  const city = { seed, nodes: [], segs: [], blocks: [], buildings: [], props: [], colliders: [], hash: new SpatialHash(16), pois: {}, walk: { nodes: [], adj: [] }, parking: [], spots: [], lights: [] };
  const NX = XS.length, NZ = ZS.length, nid = (i, j) => j * NX + i;
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) city.nodes.push({ id: nid(i, j), i, j, x: XS[i], z: ZS[j], hw: roadW('x', i) / 2, hd: roadW('z', j) / 2, out: [], in: [], offset: ((i * 7 + j * 11) % 5) * 6, arms: { n: false, s: false, e: false, w: false } });
  // ---- road segments + directed lanes
  const addSeg = (a, b, axis, line) => {
    const w = roadW(axis, line), s = { id: city.segs.length, a: a.id, b: b.id, axis, line, w, name: axis === 'x' ? NAMES_X[line] : NAMES_Z[line], lanes: w > 14 ? 2 : 1 };
    city.segs.push(s);
    for (const [f, t] of [[a, b], [b, a]]) {
      const dx = Math.sign(t.x - f.x), dz = Math.sign(t.z - f.z), rx = -dz, rz = dx; // right-hand side of travel
      const fo = axis === 'x' ? f.hd : f.hw, to = axis === 'x' ? t.hd : t.hw;
      for (let l = 0; l < s.lanes; l++) {
        const off = (w > 14 ? 0.5 : 0) + LANE / 2 + l * LANE;
        const ln = { id: 0, seg: s.id, from: f.id, to: t.id, idx: l, dx, dz, axis, x0: f.x + dx * (fo + 5.5) + rx * off, z0: f.z + dz * (fo + 5.5) + rz * off, x1: t.x - dx * (to + 5.5) + rx * off, z1: t.z - dz * (to + 5.5) + rz * off };
        ln.len = Math.hypot(ln.x1 - ln.x0, ln.z1 - ln.z0); ln.id = (city.lanes ??= []).push(ln) - 1; f.out.push(ln.id); t.in.push(ln.id);
      }
    }
    if (axis === 'x') { a.arms.s = true; b.arms.n = true; } else { a.arms.e = true; b.arms.w = true; }
  };
  const has = (axis, line, cell) => !REMOVED.has(`${axis}${line}:${cell}`);
  for (let i = 0; i < NX; i++) for (let j = 0; j < NZ - 1; j++) if (has('x', i, j)) addSeg(city.nodes[nid(i, j)], city.nodes[nid(i, j + 1)], 'x', i);
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX - 1; i++) if (has('z', j, i)) addSeg(city.nodes[nid(i, j)], city.nodes[nid(i + 1, j)], 'z', j);
  // connections lane -> next lanes
  for (const ln of city.lanes) {
    const n = city.nodes[ln.to];
    ln.next = n.out.filter(o => { const q = city.lanes[o]; if (q.to === ln.from) return false; const cr = ln.dx * q.dz - ln.dz * q.dx, str = ln.dx * q.dx + ln.dz * q.dz > .5;
      const multi = city.segs[ln.seg].lanes > 1, qm = city.segs[q.seg].lanes > 1;
      if (str) return !(multi && qm) || q.idx === ln.idx; // keep lane
      if (cr > 0) return (!multi || ln.idx === 1) && (!qm || q.idx === 1); // right turn from outer lane
      return (!multi || ln.idx === 0) && (!qm || q.idx === 0); });
    if (!ln.next.length) ln.next = n.out.filter(o => city.lanes[o].to !== ln.from);
  }
  // ---- colliders
  const box = (x0, z0, x1, z1, h, ref) => { const c = { t: 0, x0, z0, x1, z1, h, ref }; city.colliders.push(c); city.hash.insert(c, x0, z0, x1, z1); return c; };
  const post = (x, z, rad, h, ref) => { const c = { t: 1, x, z, r: rad, h, ref }; city.colliders.push(c); city.hash.insert(c, x - rad, z - rad, x + rad, z + rad); return c; };
  const BREAK = { hydrant: [.2, .8], bin: [.3, .95], mailbox: [.35, 1.3], newsbox: [.35, 1], sign: [.08, 2.9], cone: [.2, .7], cafe: [.6, .8], umbrella: [.2, 2.2], bench: [.7, .9] };
  const SOLID = { lamp: [.16, 7], plamp: [.16, 3.5], signal: [.18, 6], tree_a: [.24, 5], tree_b: [.2, 4], palm: [.26, 8] };
  const prop = (type, x, z, yaw = 0, extra = {}) => {
    const p = { id: city.props.length, type, x, z, yaw, s: 1, y: groundY(x, z), broken: false, ...extra }; city.props.push(p);
    if (BREAK[type]) { p.col = post(x, z, BREAK[type][0], BREAK[type][1], p); p.col.soft = true; }
    if (SOLID[type]) p.col = post(x, z, SOLID[type][0] * p.s, SOLID[type][1], p);
    return p;
  };
  city.prop = prop;
  // ---- blocks
  const used = new Set();
  const zoneOf = (i, j) => {
    if (i === 4 && j === 2) return 'park'; if (i === 7 && j >= 3) return 'port'; if (i === 3 && j === 2) return 'plaza';
    if (i === 7) return 'industrial'; if (j === 5) return 'beach'; if (i >= 3 && i <= 6 && j >= 1 && j <= 3) return 'downtown';
    if (j <= 1 || i === 0) return 'brick'; return 'mid';
  };
  for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) {
    if (used.has(nid(i, j))) continue;
    let i1 = i + 1, j1 = j + 1;
    while (i1 < NX - 1 && !has('x', i1, j)) i1++;
    while (j1 < NZ - 1 && !has('z', j1, i)) j1++;
    for (let a = i; a < i1; a++) for (let b = j; b < j1; b++) used.add(nid(a, b));
    const b = { id: city.blocks.length, i, j, x0: XS[i] + roadW('x', i) / 2, x1: XS[i1] - roadW('x', i1) / 2, z0: ZS[j] + roadW('z', j) / 2, z1: ZS[j1] - roadW('z', j1) / 2, zone: zoneOf(i, j) };
    city.blocks.push(b); fillBlock(b);
  }
  function addBuilding(o) {
    const b = { id: city.buildings.length, shop: null, tiers: [], seed: r.next(), ...o };
    b.floors = Math.max(1, Math.round((b.h - 4.4) / 3.4) + 1); b.h = 4.4 + (b.floors - 1) * 3.4;
    city.buildings.push(b); b.col = box(b.x - b.w / 2, b.z - b.d / 2, b.x + b.w / 2, b.z + b.d / 2, b.h, b);
    // front door: the face closest to its block edge
    const bl = b.block, f = [[b.x - b.w / 2 - bl.x0, -1, 0], [bl.x1 - b.x - b.w / 2, 1, 0], [b.z - b.d / 2 - bl.z0, 0, -1], [bl.z1 - b.z - b.d / 2, 0, 1]].sort((p, q) => p[0] - q[0])[b.faceAlt || 0];
    b.door = { x: b.x + f[1] * (b.w / 2 + 1.1), z: b.z + f[2] * (b.d / 2 + 1.1), nx: f[1], nz: f[2] };
    return b;
  }
  function styleFor(zone) {
    return { downtown: () => r.pick(['glass', 'glass', 'stone', 'concrete', 'glass2']), mid: () => r.pick(['brick', 'stone', 'concrete', 'stucco', 'glass2']), brick: () => r.pick(['brick', 'brick', 'brick2', 'stone']), beach: () => r.pick(['deco', 'deco', 'stucco', 'deco2']), industrial: () => r.pick(['metal', 'brick2', 'concrete']), port: () => 'metal', plaza: () => 'stone', park: () => 'stone' }[zone]();
  }
  function heightFor(zone) {
    return { downtown: () => r.range(38, 118), mid: () => r.range(12, 34), brick: () => r.range(10, 22), beach: () => r.range(12, 38), industrial: () => r.range(7, 13), port: () => 9, plaza: () => 24, park: () => 5 }[zone]();
  }
  function fillBlock(b) {
    const x0 = b.x0 + WALK, x1 = b.x1 - WALK, z0 = b.z0 + WALK, z1 = b.z1 - WALK, W = x1 - x0, D = z1 - z0;
    if (b.zone === 'park') return park(b, x0, z0, x1, z1);
    if (b.zone === 'plaza') return plaza(b, x0, z0, x1, z1);
    if (b.zone === 'port') return port(b, x0, z0, x1, z1);
    const dt = b.zone === 'downtown', lotW = dt ? r.range(30, 44) : b.zone === 'industrial' ? r.range(26, 38) : r.range(15, 23);
    const n = Math.max(1, Math.round(W / lotW)), alley = dt ? 5 : 8, dep = (D - alley) / 2;
    for (const row of [0, 1]) {
      let x = x0;
      const cuts = []; for (let k = 0; k < n; k++) cuts.push(r.range(.82, 1.18)); const sum = cuts.reduce((a, c) => a + c);
      for (let k = 0; k < n; k++) {
        const w = W * cuts[k] / sum, gap = r.chance(.12) && !dt && k > 0 && k < n - 1;
        const cx = x + w / 2, dd = dep - (dt ? 0 : r.range(0, 3)), cz = row ? z1 - dd / 2 : z0 + dd / 2; x += w;
        if (gap) { b.lots = [...(b.lots || []), { x: cx, z: row ? z1 - dep / 2 : z0 + dep / 2, w, d: dep, row }]; prop('tree_b', cx, cz, r.range(0, 6)); prop('bench', cx + 3, cz, row ? Math.PI : 0); prop('dumpster', cx - w / 2 + 3, row ? z1 - dep + 2 : z0 + dep - 2, 0); box(cx - w / 2 + 2, (row ? z1 - dep + 2 : z0 + dep - 2) - .6, cx - w / 2 + 4, (row ? z1 - dep + 2 : z0 + dep - 2) + .6, 1.4); continue; }
        const h = heightFor(b.zone) * (dt && r.chance(.2) ? 1.35 : 1), bw = w - (dt ? 2.5 : .25), B = addBuilding({ block: b, x: cx, z: cz, w: bw, d: dd, h, style: styleFor(b.zone), zone: b.zone });
        if (dt && B.h > 60 && r.chance(.65)) B.tiers.push({ k: r.range(.6, .78), from: r.range(.45, .7) });
        if (b.zone !== 'industrial' && (r.chance(dt ? .5 : .62))) B.shop = { name: null, seed: r.next() };
      }
    }
  }
  function park(b, x0, z0, x1, z1) {
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; b.pond = { x: cx + 30, z: cz, rx: 24, rz: 15 };
    for (let k = 0; k < 14; k++) { const a = k / 14 * 6.283; post(b.pond.x + Math.cos(a) * 21, b.pond.z + Math.sin(a) * 12.5, 4, .5); }
    post(b.pond.x, b.pond.z, 13, .5); post(b.pond.x - 9, b.pond.z, 11, .5); post(b.pond.x + 9, b.pond.z, 11, .5);
    let n = 0; while (n < 74) { const x = r.range(x0 + 2, x1 - 2), z = r.range(z0 + 2, z1 - 2); if (((x - b.pond.x) / 28) ** 2 + ((z - b.pond.z) / 19) ** 2 < 1 || Math.abs(z - cz) < 3 || Math.abs(x - cx) < 4) continue; prop(r.chance(.6) ? 'tree_a' : 'tree_b', x, z, r.range(0, 6.3), { s: r.range(.8, 1.35) }); n++; }
    for (let x = x0 + 12; x < cx - 4; x += 16) { prop('bench', x, cz - 3.2, 0); prop('bench', x + 8, cz + 3.2, Math.PI); prop('plamp', x + 4, cz - 3, 0); city.spots.push({ x, z: cz - 2.3, yaw: 0, kind: 'sit' }, { x: x + 8, z: cz + 2.3, yaw: Math.PI, kind: 'sit' }); }
    for (let k = 0; k < 14; k++) city.spots.push({ x: r.range(x0 + 5, cx - 5), z: cz + r.range(-2, 2), yaw: r.range(0, 6), kind: 'stand' });
  }
  function plaza(b, x0, z0, x1, z1) {
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; b.fountain = { x: cx, z: cz, r: 6 }; post(cx, cz, 6.2, 1);
    addBuilding({ block: b, x: cx, z: z0 + 9, w: 52, d: 16, h: 21, style: 'stone', zone: 'plaza', civic: 'bank' });
    for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { prop('tree_b', cx + sx * (20 + (k % 2) * 7), cz - 4 + k * 9, k); prop('bench', cx + sx * 15, cz - 4 + k * 8, sx > 0 ? -Math.PI / 2 : Math.PI / 2); city.spots.push({ x: cx + sx * 14.1, z: cz - 4 + k * 8, yaw: sx > 0 ? -Math.PI / 2 : Math.PI / 2, kind: 'sit' }); }
    for (let k = 0; k < 6; k++) { const a = k / 6 * 6.28; prop('plamp', cx + Math.cos(a) * 11, cz + Math.sin(a) * 11, a); city.spots.push({ x: cx + Math.cos(a + .5) * 8.4, z: cz + Math.sin(a + .5) * 8.4, yaw: a, kind: 'stand' }); }
  }
  function port(b, x0, z0, x1, z1) {
    addBuilding({ block: b, x: x0 + 13, z: z0 + 24, w: 24, d: 44, h: 11, style: 'metal', zone: 'port', civic: 'warehouse' });
    addBuilding({ block: b, x: x0 + 13, z: z1 - 26, w: 24, d: 40, h: 9, style: 'metal', zone: 'port', civic: 'chop' });
    for (let cx = x0 + 40; cx < x1 - 4; cx += 14) for (let z = z0 + 8; z < z1 - 6; z += 8) {
      if (r.chance(.2) || Math.abs(z - (z0 + z1) / 2) < 14) continue;
      const lv = r.int(1, 3); for (let k = 0; k < lv; k++) prop('container', cx + r.range(-.2, .2), z, r.chance(.5) ? 0 : Math.PI, { y: CURB + k * 2.62, paint: r.pick([0x7a2018, 0x1d4a6b, 0x2f6045, 0xb0701c, 0x8a8c8e, 0x5b2a4a, 0x274a8c]) });
      box(cx - 3.05, z - 1.24, cx + 3.05, z + 1.24, 2.6 * lv);
    }
    b.yard = { x: x0 + 40, z: (z0 + z1) / 2 };
  }
  // ---- street furniture
  for (const s of city.segs) {
    const a = city.nodes[s.a], b = city.nodes[s.b], vert = s.axis === 'x', hw = s.w / 2, st = vert ? a.hd : a.hw, en = vert ? b.hd : b.hw;
    const t0 = (vert ? a.z : a.x) + st + 7, t1 = (vert ? b.z : b.x) - en - 7, c = vert ? a.x : a.z;
    const at = (t, off) => vert ? [c + off, t] : [t, c + off];
    for (const side of [-1, 1]) {
      const yawLamp = vert ? (side > 0 ? Math.PI : 0) : (side > 0 ? Math.PI / 2 : -Math.PI / 2);
      let k = 0;
      const coastal = !vert && s.line === 6, quay = vert && s.line === 8 && side > 0;
      for (let t = t0 + 4; t < t1; t += 11, k++) {
        const [x, z] = at(t, side * (hw + .7));
        if ((k + (side > 0 ? 1 : 0)) % 2 === 0) { prop('lamp', x, z, yawLamp); city.lights.push({ x: x + (vert ? -side * 2.2 : 0), z: z + (vert ? 0 : -side * 2.2), r: 15, c: [1, .72, .42], i: 1 }); }
        else if (coastal || (s.line === 4 && vert)) prop('palm', x, z, r.range(0, 6), { s: r.range(.85, 1.1) });
        else if (!quay && r.chance(.62)) prop(r.chance(.5) ? 'tree_a' : 'tree_b', x, z, r.range(0, 6), { s: r.range(.62, .85) });
        else { const ty = r.pick(['bin', 'hydrant', 'mailbox', 'newsbox', 'sign', 'bin']); prop(ty, x, z, vert ? (side > 0 ? -Math.PI / 2 : Math.PI / 2) : (side > 0 ? Math.PI : 0)); }
      }
      // parking bays
      for (let t = t0 + 6; t < t1 - 5; t += 6.6) { const [x, z] = at(t, side * (hw - 1.3)); city.parking.push({ x, z, yaw: vert ? (side > 0 ? Math.PI : 0) : (side > 0 ? Math.PI / 2 : -Math.PI / 2), taken: r.chance(.42) }); }
    }
    if (s.w > 14 && r.chance(.8)) { const [x, z] = at((t0 + t1) / 2, hw + 1.6); prop('busstop', x, z, vert ? Math.PI / 2 : 0); box(x - (vert ? .8 : 1.7), z - (vert ? 1.7 : .8), x + (vert ? .8 : 1.7), z + (vert ? 1.7 : .8), 2.5); city.spots.push({ x: x + (vert ? 1.4 : 0), z: z + (vert ? 0 : 1.4), yaw: 0, kind: 'stand' }); }
  }
  // signals (one per approach, far side)
  for (const n of city.nodes) {
    const ox = n.hw + .8, oz = n.hd + .8;
    if (n.arms.s) prop('signal', n.x + ox, n.z - oz, Math.PI, { node: n.id, ax: 'x' }); if (n.arms.n) prop('signal', n.x - ox, n.z + oz, 0, { node: n.id, ax: 'x' });
    if (n.arms.w) prop('signal', n.x + ox, n.z + oz, Math.PI / 2, { node: n.id, ax: 'z' }); if (n.arms.e) prop('signal', n.x - ox, n.z - oz, -Math.PI / 2, { node: n.id, ax: 'z' });
  }
  // ---- walk graph: the four corner points of each junction
  const W = city.walk, wn = (n, sx, sz) => n.id * 4 + (sx > 0 ? 1 : 0) + (sz > 0 ? 2 : 0);
  for (const n of city.nodes) for (const sz of [-1, 1]) for (const sx of [-1, 1]) { W.nodes[wn(n, sx, sz)] = { x: n.x + sx * (n.hw + 2.1), z: n.z + sz * (n.hd + 2.1) }; W.adj[wn(n, sx, sz)] = []; }
  const link = (a, b, cross) => { const d = Math.hypot(W.nodes[a].x - W.nodes[b].x, W.nodes[a].z - W.nodes[b].z); W.adj[a].push({ to: b, d, cross }); W.adj[b].push({ to: a, d, cross }); };
  for (const n of city.nodes) {
    link(wn(n, 1, -1), wn(n, 1, 1), n.arms.e ? { node: n.id, ax: 'z' } : null); link(wn(n, -1, -1), wn(n, -1, 1), n.arms.w ? { node: n.id, ax: 'z' } : null);
    link(wn(n, -1, -1), wn(n, 1, -1), n.arms.n ? { node: n.id, ax: 'x' } : null); link(wn(n, -1, 1), wn(n, 1, 1), n.arms.s ? { node: n.id, ax: 'x' } : null);
  }
  for (const s of city.segs) { const a = city.nodes[s.a], b = city.nodes[s.b]; if (s.axis === 'x') { link(wn(a, -1, 1), wn(b, -1, -1), null); link(wn(a, 1, 1), wn(b, 1, -1), null); } else { link(wn(a, 1, -1), wn(b, -1, -1), null); link(wn(a, 1, 1), wn(b, -1, 1), null); } }
  // ---- waterfront dressing
  for (let x = -395; x < 380; x += 13) { if (x > PIER.x0 - 4 && x < PIER.x1 + 4) continue; prop('palm', x + r.range(-2, 2), 290 + r.range(0, 5), r.range(0, 6), { s: r.range(.8, 1.15) }); if (r.chance(.75)) { const ux = x + r.range(-4, 4), uz = 304 + r.range(0, 14); prop('umbrella', ux, uz, r.range(0, 6)); city.spots.push({ x: ux + 1.5, z: uz, yaw: 0, kind: 'stand' }); } }
  for (let z = PIER.z0 + 8; z < PIER.z1 - 4; z += 13) for (const sx of [-1, 1]) { prop('plamp', -20 + sx * 9.2, z, 0); city.lights.push({ x: -20 + sx * 8.6, z, r: 9, c: [1, .8, .55], i: .8 }); }
  for (const p of city.props) if (p.type === 'plamp' && p.z < 290) city.lights.push({ x: p.x, z: p.z, r: 10, c: [1, .82, .58], i: .8 });
  for (const z of [140, 215]) prop('crane', 395, z, 0, { y: 0 });
  box(386.5, -330, 404, -330 + 1, 3);
  for (let k = 0; k < 9; k++) prop('boat', -260 + k * 62 + r.range(-9, 9), 392 + r.range(0, 34), r.range(0, 6), { y: WATER, s: r.range(.9, 1.5), float: 1 });
  for (let k = 0; k < 4; k++) prop('boat', 424 + r.range(0, 12), -200 + k * 60, r.range(-.3, .3), { y: WATER, s: 1.4, float: 1 });
  // ---- shops & story locations: claim buildings near desired spots
  const claimed = new Set();
  const claim = (key, x, z, info) => {
    let best, bd = 1e9; for (const b of city.buildings) { if (claimed.has(b.id) || b.civic || b.zone === 'industrial' && !info.ind) continue; const d = Math.hypot(b.door.x - x, b.door.z - z) + (b.h > 45 ? 60 : 0); if (d < bd) { bd = d; best = b; } }
    claimed.add(best.id); best.shop = { name: info.name, key, seed: .5, color: info.color }; best.poi = key; city.pois[key] = { key, ...info, x: best.door.x, z: best.door.z, nx: best.door.nx, nz: best.door.nz, bld: best.id };
  };
  claim('safehouse', -20, 200, { name: 'Lantern Arms Apartments', kind: 'safehouse', color: 0x5fb37a });
  claim('diner', 60, 100, { name: 'Blue Plate Diner', kind: 'food', color: 0x3aa0d8 });
  claim('noodle', -130, 60, { name: 'Night Heron Noodles', kind: 'food', color: 0xd85a3a });
  claim('cafe', 100, -120, { name: 'Second Cup', kind: 'food', color: 0xc58a4a });
  claim('guns', -200, 30, { name: 'Ironclad Supply', kind: 'guns', color: 0xd8a03a });
  claim('guns2', 230, -190, { name: 'Ironclad Supply East', kind: 'guns', color: 0xd8a03a });
  claim('clothes', 170, 60, { name: 'Threadbare', kind: 'clothes', color: 0xc05a9a });
  claim('dealer', -225, 130, { name: 'Meridian Motors', kind: 'dealer', color: 0xe04a3a });
  claim('spray', 170, 170, { name: 'Quick Coat Auto', kind: 'spray', color: 0x46c0c0 });
  claim('spray2', -300, -120, { name: 'Quick Coat West', kind: 'spray', color: 0x46c0c0 });
  claim('hospital', -110, -100, { name: 'Calder General', kind: 'hospital', color: 0xe8e8ee });
  claim('police', 190, -60, { name: 'Calder Police HQ', kind: 'police', color: 0x4a78e0 });
  claim('arcade', -40, 255, { name: 'Tilt! Arcade', kind: 'property', price: 9000, income: 420, color: 0xa04ae0 });
  claim('laundry', -320, 20, { name: 'Spin City Laundry', kind: 'property', price: 4500, income: 210, color: 0x4ab0e0 });
  claim('club', 90, 255, { name: 'Club Undertow', kind: 'property', price: 24000, income: 1250, color: 0xff3a8a });
  claim('mara', 60, 20, { name: 'Voss Bail Bonds', kind: 'story', color: 0xe0c04a });
  claim('kane', 170, -120, { name: 'Kane Maritime', kind: 'story', color: 0x9ab0c8 });
  const civ = (k) => city.buildings.find(b => b.civic === k), civPoi = (key, k, info) => { const b = civ(k); city.pois[key] = { key, ...info, x: b.door.x, z: b.door.z, nx: b.door.nx, nz: b.door.nz, bld: b.id }; };
  { const b = civ('bank'); b.door = { x: b.x, z: b.z + b.d / 2 + 1.1, nx: 0, nz: 1 }; } civPoi('bank', 'bank', { name: 'Calder Trust', kind: 'story', color: 0xd8c070 });
  { const b = civ('chop'); b.door = { x: b.x + b.w / 2 + 3, z: b.z, nx: 1, nz: 0 }; } civPoi('chop', 'chop', { name: "Rusk's Salvage", kind: 'chop', color: 0xc0702a });
  { const b = civ('warehouse'); b.door = { x: b.x + b.w / 2 + 2, z: b.z, nx: 1, nz: 0 }; } civPoi('warehouse', 'warehouse', { name: 'Warehouse 9', kind: 'story', color: 0x8a8a8a });
  city.pois.pier = { key: 'pier', name: 'Calder Pier', kind: 'story', x: -20, z: 372, nx: 0, nz: 1, color: 0x9ad0ff };
  city.pois.courier = { key: 'courier', name: 'Gull Courier Co.', kind: 'job', x: 262, z: -21.8 + 0, nx: 0, nz: 1, color: 0xffd24a };
  { const c = city.pois.courier, w = [...city.buildings].filter(b => !b.poi && !b.civic).sort((a, b) => Math.hypot(a.door.x - 262, a.door.z + 20) - Math.hypot(b.door.x - 262, b.door.z + 20))[0]; Object.assign(c, { x: w.door.x, z: w.door.z, nx: w.door.nx, nz: w.door.nz, bld: w.id }); w.shop = { name: c.name, key: 'courier', color: c.color, seed: .4 }; w.poi = 'courier'; }
  // cafe terraces in front of food shops
  for (const k of ['diner', 'cafe', 'noodle']) { const p = city.pois[k]; for (const s of [-1, 1]) { const x = p.x + p.nz * s * 5 + p.nx * .4, z = p.z + p.nx * s * 5 + p.nz * .4; prop('cafe', x, z, 0); city.spots.push({ x: x + p.nz * 1.6, z: z + p.nx * 1.6, yaw: 0, kind: 'stand' }); } }
  const GEN = ['Corner Books', 'Pawn & Loan', 'Green Grocer', 'Vinyl Reef', 'Calder Pharmacy', 'Harbor Hardware', 'Lucky Nails', 'Baker & Daughter', 'Tide Bank', 'Copper Kettle', 'Paper Moon', 'Cobbler Bros', 'The Loft', 'Barbershop', 'Flora', 'Electronics', 'Tidewater Inn', 'Bao House', 'Optic', 'Salt & Vine'];
  for (const b of city.buildings) if (b.shop && !b.shop.name) b.shop.name = GEN[Math.floor(b.shop.seed * GEN.length)];
  for (const b of city.buildings) if (b.shop) city.lights.push({ x: b.door.x + b.door.nx, z: b.door.z + b.door.nz, r: 8, c: hex(b.shop.color ?? [0xff5a7a, 0x59c8ff, 0xffc46a, 0x7affb0, 0xd09aff][Math.floor(b.shop.seed * 5)]), i: b.shop.key ? 1 : .6 });
  return city;
}
const hex = (h) => [(h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255];

/** Ground elevation: kerbs, beach slope, pier deck. */
export function groundY(x, z) {
  if (x > PIER.x0 && x < PIER.x1 && z > PIER.z0 - 4) return CURB;
  if (z > BEACH_Z) return CURB - (z - BEACH_Z) * 0.035;
  if (x > 386 || z > ZS[6] + 10 || x < XS[0] - 6 || z < ZS[0] - 6) return CURB;
  for (let i = 0; i < XS.length; i++) { const w = roadW('x', i) / 2; if (Math.abs(x - XS[i]) < w && !gone('x', i, z, ZS)) return 0; }
  for (let j = 0; j < ZS.length; j++) { const w = roadW('z', j) / 2; if (Math.abs(z - ZS[j]) < w && !gone('z', j, x, XS)) return 0; }
  return CURB;
}
function gone(axis, line, t, arr) {
  for (let c = 0; c < arr.length - 1; c++) { const o = axis === 'x' ? 'z' : 'x'; if (t > arr[c] + roadW(o, c) / 2 && t < arr[c + 1] - roadW(o, c + 1) / 2) return REMOVED.has(`${axis}${line}:${c}`); }
  return false;
}
export function clampToWorld(p, rad = .4) {
  if (p.x > PIER.x0 && p.x < PIER.x1 && p.z > BOUNDS.z1 - rad) { p.x = clamp(p.x, PIER.x0 + rad + .3, PIER.x1 - rad - .3); p.z = Math.min(p.z, PIER.z1 - rad); return; }
  p.x = clamp(p.x, BOUNDS.x0 + rad, BOUNDS.x1 - rad); p.z = clamp(p.z, BOUNDS.z0 + rad, BOUNDS.z1 - rad);
}
/** 0 green, 1 yellow, 2 red for traffic travelling along an axis ('x' roads run north-south). */
export function signal(node, axis, t) {
  const c = (t + node.offset) % 32, mine = axis === 'x' ? c : (c + 16) % 32;
  return mine < 11 ? 0 : mine < 13.5 ? 1 : 2;
}
export function districtAt(city, x, z) { for (const b of city.blocks) if (x > b.x0 - 10 && x < b.x1 + 10 && z > b.z0 - 10 && z < b.z1 + 10) return ZONE_NAMES[b.zone]; return z > 280 ? (z > 336 ? 'Calder Pier' : 'South Beach') : x > 380 ? 'Quayside' : 'Port Calder'; }
export function streetAt(city, x, z) { let best = null, d = 16; for (const s of city.segs) { const a = city.nodes[s.a], b = city.nodes[s.b], e = s.axis === 'x' ? Math.abs(x - a.x) + Math.max(0, a.z - z, z - b.z) : Math.abs(z - a.z) + Math.max(0, a.x - x, x - b.x); if (e < d) { d = e; best = s; } } return best?.name; }
/** Generic Dijkstra used for both sidewalks and roads. */
export function shortest(n, start, goal, neighbours) {
  const D = new Float64Array(n).fill(Infinity), P = new Int32Array(n).fill(-1), done = new Uint8Array(n), Q = [start]; D[start] = 0;
  while (Q.length) { let bi = 0; for (let i = 1; i < Q.length; i++) if (D[Q[i]] < D[Q[bi]]) bi = i; const u = Q.splice(bi, 1)[0]; if (done[u]) continue; done[u] = 1; if (u === goal) break;
    neighbours(u, (v, w) => { if (D[u] + w < D[v]) { D[v] = D[u] + w; P[v] = u; Q.push(v); } }); }
  if (D[goal] === Infinity) return null; const path = []; for (let u = goal; u !== -1; u = P[u]) path.push(u); return path.reverse();
}
