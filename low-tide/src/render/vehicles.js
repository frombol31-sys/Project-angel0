// All vehicles in a handful of instanced draws, plus lamps, beams and siren lights.
import * as THREE from 'three';
import { kitMaterial, kitInstanced } from './kit.js';
import { U } from './shared.js';
const CAP = { hi: 14, lo: 46, wheel: 190 };
export class VehicleView {
  constructor(kit, q) {
    this.kit = kit; this.q = q; this.root = new THREE.Group(); const near = kitMaterial({ clearcoat: q.clearcoat ? 1 : 0 }), far = kitMaterial(); this.im = {};
    for (const n in kit) { const wheel = n.startsWith('wheel'), lo = n.endsWith('_lo'), m = kitInstanced(kit[n].geometry, wheel || lo ? far : near, wheel ? CAP.wheel : lo ? CAP.lo : CAP.hi); m.count = 0; m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.im[n] = m; this.root.add(m); }
    // soft headlight pools on the road
    const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d'), id = g.createImageData(64, 128); for (let y = 0; y < 128; y++) for (let x = 0; x < 64; x++) { const v = 1 - y / 127, u = (x / 63 - .5) * 2, w = .3 + v * .62; let a = Math.exp(-((u / w) ** 2) * 2.2) * Math.min(1, v * 9) * (1 - v) ** 1.4 * 1.5; a = Math.min(1, a); const i = (y * 64 + x) * 4; id.data[i] = 255 * a; id.data[i + 1] = 240 * a; id.data[i + 2] = 205 * a; id.data[i + 3] = 255; } g.putImageData(id, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    this.beam = new THREE.InstancedMesh(new THREE.PlaneGeometry(9, 19).rotateX(-Math.PI / 2).rotateY(Math.PI).translate(0, 0, 11.6), new THREE.MeshBasicMaterial({ map: t, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8, fog: false }), 40); this.beam.frustumCulled = false; this.beam.count = 0; this.beam.renderOrder = 3; this.root.add(this.beam);
    this.spot = new THREE.SpotLight(0xfff0d8, 0, 60, .5, .7, 1.2); this.root.add(this.spot, this.spot.target); this.pts = [0, 1].map(() => { const l = new THREE.PointLight(0xff2010, 0, 26, 1.6); this.root.add(l); return l; });
    this.o = new THREE.Object3D(); this.w = new THREE.Object3D(); this.o.rotation.order = 'YXZ'; this.w.rotation.order = 'YXZ'; this.col = new THREE.Color(); this.sph = new THREE.Sphere(new THREE.Vector3(), 3.2);
  }
  push(n, mtx, st, paint) { const m = this.im[n], i = m.count; if (i >= m.instanceMatrix.count) return; m.count++; mtx.toArray(m.instanceMatrix.array, i * 16); m.geometry.attributes.aState.setXYZW(i, ...st); m.geometry.attributes.aPaint.setXYZ(i, paint.r, paint.g, paint.b); }
  update(world, cam, frustum, glow, time) {
    for (const n in this.im) this.im[n].count = 0; this.beam.count = 0; const P = world.player, night = U.uNight.value, O = this.o, W = this.w, sir = [];
    const L = world.vehicles.map(v => [v, (v.x - cam.x) ** 2 + (v.z - cam.z) ** 2]).sort((a, b) => a[1] - b[1]);
    for (const [v, d2] of L) {
      const d = Math.sqrt(d2); if (v.siren && d < 160) sir.push(v); if (d > 230 * this.q.dist) break; this.sph.center.set(v.x, 1, v.z); this.sph.radius = d < 60 ? 9 : 4; if (!frustum.intersectsSphere(this.sph)) continue;
      const meta = this.kit[v.type].meta, hi = d < 26 * this.q.dist && this.im[v.type].count < CAP.hi, dmg = v.dead ? 1 : Math.max(0, 1 - v.hp / v.spec.hp) * .55, bob = Math.abs(v.speed) > 1 ? Math.sin(time * 13 + v.id) * .004 : 0;
      O.position.set(v.x, v.y + bob + (v.exploded ? -.07 : 0), v.z); O.rotation.set(v.pitch, v.yaw, -v.roll); O.updateMatrix(); this.col.setHex(v.exploded ? 0x0a0908 : v.paint); const on = v.lights && !v.dead ? 1 : 0, state = [on, v.brakeLight ? 1 : 0, v.siren ? 2 : v.signal ? 1 : 0, dmg]; this.push(hi ? v.type : v.type + '_lo', O.matrix, state, this.col);
      if (d < 130) { const wn = meta.rim === 'apex' ? 'wheel_apex' : 'wheel' + meta.rim, wm = this.kit[wn].meta, sc = meta.wr / wm.r, sw = meta.tw / .22 * (meta.rim === 'apex' ? .79 : 1), sm = .62 / (1 + (v.speed / 15) ** 2 * .9); O.rotation.set(0, v.yaw, 0); O.updateMatrix(); for (let k = 0; k < 4; k++) { if (v.exploded && k === v.id % 4) continue; const q = meta.wheels[k >> 1], sx = k & 1 ? -1 : 1; W.position.set(sx * q[0], q[1], q[2]); W.rotation.set(0, (k < 2 ? -v.steer * sm : 0) + (sx < 0 ? Math.PI : 0), 0); W.scale.set(sw, sc, sc); W.updateMatrix(); m4.makeRotationX((sx < 0 ? -1 : 1) * v.spin * .35 / meta.wr); W.matrix.multiply(m4).premultiply(O.matrix); this.push(wn, W.matrix, [0, 0, 0, 0], WHITE); } }
      const s = Math.sin(v.yaw), c = Math.cos(v.yaw), at = (x, y, z) => [v.x + c * x + s * z, v.y + y, v.z - s * x + c * z], H = v.spec.h * .46;
      if (on && night > .1 && d < 190) { const fx = (cam.x - v.x) * s + (cam.z - v.z) * c, fr = fx / (d + .1); if (fr > .1) for (const x of [-.68, .68]) glow.add(...at(x, H, v.spec.hl), 1, .92, .75, 1.5 * fr * night * (d < 5 ? 0 : 1)); else for (const x of [-.7, .7]) glow.add(...at(x, H + .1, -v.spec.hl), 1, .06, .03, (v.brakeLight ? .95 : .38) * -fr * night); if (d < 110 && this.beam.count < 40) { O.position.y = v.z > 290 ? -9 : .035; O.updateMatrix(); this.beam.setMatrixAt(this.beam.count++, O.matrix); } }
      if (v.siren) { const p = Math.floor(time * 4.2) % 2; glow.add(...at(p ? .4 : -.4, v.spec.h + .08, 0), p ? 1 : .1, .1, p ? .06 : 1, 2.4); }
    }
    this.beam.material.color.setScalar(night * 1.1); this.beam.instanceMatrix.needsUpdate = true; for (const n in this.im) { const m = this.im[n]; m.visible = m.count > 0; if (m.count) { m.instanceMatrix.needsUpdate = m.geometry.attributes.aState.needsUpdate = m.geometry.attributes.aPaint.needsUpdate = true; } }
    const v = P.veh; if (v && v.lights && !v.dead && night > .05) { const s = Math.sin(v.yaw), c = Math.cos(v.yaw); this.spot.position.set(v.x + s * v.spec.hl, .75, v.z + c * v.spec.hl); this.spot.target.position.set(v.x + s * 18, .1, v.z + c * 18); this.spot.intensity = 95 * night; } else this.spot.intensity = 0;
    this.pts.forEach((l, i) => { const q = sir[i]; if (!q) { l.intensity = 0; return; } const p = Math.floor(time * 4.2 + i) % 2; l.position.set(q.x, 2.4, q.z); l.color.setRGB(p ? 1 : .05, .06, p ? .03 : 1); l.intensity = (time * 8.4 % 1 < .7 ? 46 : 6) * (.35 + night); });
  }
}
const m4 = new THREE.Matrix4(), WHITE = new THREE.Color(1, 1, 1);
