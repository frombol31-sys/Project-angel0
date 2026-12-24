import { test, expect } from 'vitest';
import { buildCity, groundY, signal, WALK } from '../src/sim/city.js';
const c = buildCity();
test('layout is deterministic', () => { const d = buildCity(); expect(d.buildings.map(b => [b.x, b.h])).toEqual(c.buildings.map(b => [b.x, b.h])); });
test('no building overlaps a road, sidewalk or another building', () => {
  for (const b of c.buildings) { const k = b.block; expect(b.x - b.w / 2).toBeGreaterThanOrEqual(k.x0 + WALK - .3); expect(b.x + b.w / 2).toBeLessThanOrEqual(k.x1 - WALK + .3); expect(b.z - b.d / 2).toBeGreaterThanOrEqual(k.z0 + WALK - .3); expect(b.z + b.d / 2).toBeLessThanOrEqual(k.z1 - WALK + .3);
    for (const o of c.buildings) if (o.id > b.id) expect(Math.abs(b.x - o.x) < (b.w + o.w) / 2 - .05 && Math.abs(b.z - o.z) < (b.d + o.d) / 2 - .05).toBe(false); }
});
test('every lane leads somewhere and lies on asphalt', () => { for (const l of c.lanes) { expect(l.next.length).toBeGreaterThan(0); expect(groundY((l.x0 + l.x1) / 2, (l.z0 + l.z1) / 2)).toBe(0); } });
test('road and sidewalk networks are fully connected', () => {
  const flood = (n, adj) => { const s = new Set([0]), q = [0]; while (q.length) for (const v of adj(q.pop())) if (!s.has(v)) { s.add(v); q.push(v); } return s.size === n; };
  expect(flood(c.nodes.length, u => c.nodes[u].out.map(l => c.lanes[l].to))).toBe(true); expect(flood(c.walk.nodes.length, u => c.walk.adj[u].map(e => e.to))).toBe(true);
});
test('signals never show green both ways', () => { for (const n of c.nodes) for (let t = 0; t < 64; t += .25) expect(signal(n, 'x', t) < 2 && signal(n, 'z', t) < 2).toBe(false); });
test('all shop doors are reachable, outside of walls', () => { for (const p of Object.values(c.pois)) for (const b of c.buildings) expect(Math.abs(p.x - b.x) < b.w / 2 && Math.abs(p.z - b.z) < b.d / 2, p.key).toBe(false); });
