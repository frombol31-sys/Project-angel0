// usage: node tools/pack.mjs <chars dir> <anims dir> <out dir>
// Meshopt-compresses avatar GLBs and packs all mocap into one quantised binary.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, prune, dedup, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs'; import path from 'node:path';
const [chars, anims, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
fs.mkdirSync(out + '/chars', { recursive: true });
for (const f of fs.readdirSync(chars)) {
  if (f.endsWith('.webp')) { fs.copyFileSync(`${chars}/${f}`, `${out}/chars/${f}`); continue; }
  if (!f.endsWith('.glb')) continue;
  const doc = await io.read(`${chars}/${f}`);
  await doc.transform(prune({ keepLeaves: true }), dedup(), weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  await io.write(`${out}/chars/${f}`, doc);
}
const n0 = (f) => f.replace('.glb', '');
const STEP = 2; // 30fps -> 15fps, slerped at runtime
const man = { fps: 15, bones: [], clips: {} }; const chunks = []; let off = 0;
for (const f of fs.readdirSync(anims).filter(f => f.endsWith('.glb'))) {
  const n = f.slice(0, -4), doc = await io.read(`${anims}/${f}`), meta = JSON.parse(fs.readFileSync(`${anims}/${n}.json`));
  const an = doc.getRoot().listAnimations()[0]; const tr = {}; let hips, rootQ, nf = 0;
  for (const c of an.listChannels()) {
    const b = c.getTargetNode().getName(), s = c.getSampler();
    if (c.getTargetPath() === 'rotation') { tr[b] = s.getOutput().getArray(); nf = Math.max(nf, s.getOutput().getCount()); }
    if (c.getTargetPath() === 'rotation' && b === 'Bip01') rootQ = s.getOutput().getArray();
    if (c.getTargetPath() === 'translation' && b === 'Bip01') hips = s.getOutput().getArray();
  }
  if (!man.bones.length) man.bones = Object.keys(tr).filter(b => !/Bip01|Helper/.test(b)).sort();
  const N = Math.floor((nf - 1) / STEP) + 1, q = new Int16Array(N * man.bones.length * 4), h = new Float32Array(N * 3);
  // the biped root carries the hip height and body lean: fold it into the pelvis track, minus forward travel
  { const P = tr.Pelvis, n = rootQ.length / 4, o = new Float32Array(n * 4); for (let i = 0; i < n; i++) { const [ax, ay, az, aw] = rootQ.slice(i * 4, i * 4 + 4), j = P.length === 4 ? 0 : i * 4, [bx, by, bz, bw] = P.slice(j, j + 4); o.set([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], i * 4); } tr.Pelvis = o; }
  { const n = hips.length / 3, o = new Float32Array(hips.length), dx = hips[(n - 1) * 3] - hips[0], dz = hips[(n - 1) * 3 + 2] - hips[2]; for (let i = 0; i < n; i++) { const k = i / Math.max(1, n - 1); o[i * 3] = (hips[i * 3] - hips[0] - dx * k) * 100; o[i * 3 + 1] = hips[i * 3 + 1] * 100; o[i * 3 + 2] = (hips[i * 3 + 2] - hips[2] - dz * k) * 100; } hips = o; }
  // performers rarely stand square to the stage: cancel each clip's average heading so +z is always forward
  { const P = tr.Pelvis, n = P.length / 4, rot = ([x, y, z, w], v) => { const [a, b, c] = v, tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx]; }; const h = Math.SQRT1_2, mul = ([ax, ay, az, aw], [bx, by, bz, bw]) => [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], rest = mul([0, -h, 0, h], [h, h, 0, 0]), lf = rot([-rest[0], -rest[1], -rest[2], rest[3]], [0, 0, 1]); let sx = 0, sz = 0; for (let i = 0; i < n; i++) { const f = rot(P.slice(i * 4, i * 4 + 4), lf); sx += f[0]; sz += f[2]; } const yaw = Math.atan2(sx, sz); if (Math.abs(yaw) > .15) console.log(n0(f), 'heading', yaw.toFixed(2)); const r = [0, Math.sin(-yaw / 2), 0, Math.cos(-yaw / 2)]; for (let i = 0; i < n; i++) P.set(mul(r, P.slice(i * 4, i * 4 + 4)), i * 4); for (let i = 0; i < hips.length; i += 3) { const v = rot(r, hips.slice(i, i + 3)); hips.set(v, i); } }
  man.bones.forEach((b, bi) => {
    const a = tr[b], one = !a || a.length === 4;
    for (let i = 0; i < N; i++) for (let k = 0; k < 4; k++) q[(i * man.bones.length + bi) * 4 + k] = Math.round((a ? a[(one ? 0 : i * STEP) * 4 + k] : k === 3 ? 1 : 0) * 32767);
  });
  for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) h[i * 3 + k] = hips[(hips.length === 3 ? 0 : i * STEP) * 3 + k];
  man.clips[n.replace(/_01$/, '')] = { off, frames: N, speed: +meta.speed.toFixed(3) };
  const p = Buffer.concat([Buffer.from(h.buffer), Buffer.from(q.buffer)]); chunks.push(p); off += p.length;
}
fs.writeFileSync(out + '/anims.bin', Buffer.concat(chunks)); fs.writeFileSync(out + '/anims.json', JSON.stringify(man));
console.log('bones', man.bones.length, 'clips', Object.keys(man.clips).length, 'bytes', off);
