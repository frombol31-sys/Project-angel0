import * as THREE from 'three';
import { WIRE_Y } from './config.js';

// ---------------- Частицы ----------------
// Пул частиц на шейдере: искры (аддитивно), кровь/пыль/дым (обычное смешивание)
class Pool {
  constructor(scene, n, additive) {
    this.n = n;
    this.pos = new Float32Array(n * 3);
    this.col = new Float32Array(n * 4);
    this.size = new Float32Array(n);
    this.vel = new Float32Array(n * 3);
    this.life = new Float32Array(n);
    this.max = new Float32Array(n);
    this.kind = new Uint8Array(n);
    this.base = new Float32Array(n * 4);
    this.grow = new Float32Array(n);
    this.i = 0;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('aCol', new THREE.BufferAttribute(this.col, 4).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('aSize', new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    this.geo = g;
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
      uniforms: { uScale: { value: 600 } },
      vertexShader: `attribute vec4 aCol; attribute float aSize; varying vec4 vC; uniform float uScale;
        void main(){ vC=aCol; vec4 mv = modelViewMatrix*vec4(position,1.); gl_PointSize = aSize*uScale/max(0.1,-mv.z); gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `varying vec4 vC; void main(){ vec2 d = gl_PointCoord-0.5; float r = length(d); if(r>0.5) discard; float a = smoothstep(0.5,0.0,r); gl_FragColor = vec4(vC.rgb, vC.a*a); }`,
    });
    this.mat = m;
    this.pts = new THREE.Points(g, m);
    this.pts.frustumCulled = false;
    scene.add(this.pts);
  }
  spawn(x, y, z, vx, vy, vz, life, size, r, g, b, a, kind = 0, grow = 0) {
    const i = this.i; this.i = (this.i + 1) % this.n;
    this.pos.set([x, y, z], i * 3); this.vel.set([vx, vy, vz], i * 3);
    this.life[i] = life; this.max[i] = life; this.size[i] = size; this.kind[i] = kind; this.grow[i] = grow;
    this.base.set([r, g, b, a], i * 4);
  }
  clear() { this.life.fill(0); }
}

// виды: 0 искра, 1 кровь, 2 пыль/щебень, 3 дым, 4 тлеющий уголёк
export class FX {
  constructor(scene, world) {
    this.scene = scene;
    this.world = world;
    this.add = new Pool(scene, 1500, true);
    this.norm = new Pool(scene, 2500, false);
    this.onBlood = null;
    // пятна на земле
    const N = 90;
    this.decals = new THREE.InstancedMesh(
      new THREE.CircleGeometry(1, 20).rotateX(-Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: 0x3a0405, roughness: 0.15, metalness: 0.1, transparent: true, opacity: 0.92, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }),
      N,
    );
    this.decals.count = 0;
    this.decals.frustumCulled = false;
    this.decals.renderOrder = 1;
    scene.add(this.decals);
    this.decalData = [];
    this.maxDecals = N;
    this.m4 = new THREE.Matrix4();
  }

  setScale(h, fov) { const s = h / (2 * Math.tan((fov * Math.PI) / 360)); this.add.mat.uniforms.uScale.value = s; this.norm.mat.uniforms.uScale.value = s; }

  sparks(p, n = 40, speed = 6, up = 2) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.28, e = Math.random() * 2 - 1, s = speed * (0.3 + Math.random());
      const c = Math.sqrt(1 - e * e);
      this.add.spawn(p.x, p.y, p.z, Math.cos(a) * c * s, e * s + up, Math.sin(a) * c * s, 0.25 + Math.random() * 0.6, 0.035 + Math.random() * 0.03,
        0.7 + Math.random() * 0.3, 0.8 + Math.random() * 0.2, 1, 1, 0);
    }
    this.add.spawn(p.x, p.y, p.z, 0, 0, 0, 0.12, 1.6, 0.6, 0.8, 1, 1, 0);
  }

  embers(p, n = 6) {
    for (let i = 0; i < n; i++) this.add.spawn(p.x + (Math.random() - 0.5) * 0.4, p.y, p.z + (Math.random() - 0.5) * 0.4, (Math.random() - 0.5) * 0.4, 0.6 + Math.random(), (Math.random() - 0.5) * 0.4, 0.8 + Math.random() * 0.8, 0.025, 1, 0.45, 0.1, 1, 4);
  }

  blood(p, v, n = 60, spread = 3) {
    for (let i = 0; i < n; i++) {
      this.norm.spawn(p.x, p.y, p.z,
        v.x * (0.5 + Math.random() * 0.6) + (Math.random() - 0.5) * spread,
        v.y * 0.5 + Math.random() * spread * 0.8,
        v.z * 0.5 + (Math.random() - 0.5) * spread,
        2.5, 0.03 + Math.random() * 0.05, 0.32 + Math.random() * 0.12, 0.01, 0.01, 0.95, 1);
    }
  }

  dust(p, v, n = 25) {
    for (let i = 0; i < n; i++) {
      const sh = 0.35 + Math.random() * 0.2;
      this.norm.spawn(p.x, p.y + 0.1, p.z, v.x * 0.3 + (Math.random() - 0.5) * 3, Math.random() * 2.5, v.z * 0.3 + (Math.random() - 0.5) * 3,
        1.2 + Math.random(), 0.04 + Math.random() * 0.05, sh, sh * 0.9, sh * 0.8, 0.9, 2);
    }
    for (let i = 0; i < 5; i++) this.norm.spawn(p.x, p.y + 0.3, p.z, v.x * 0.15 + (Math.random() - 0.5), 0.4 + Math.random() * 0.4, (Math.random() - 0.5), 2.5, 0.5, 0.45, 0.42, 0.38, 0.35, 3, 0.9);
  }

  // брызги воды из-под колёс и с крыши
  spray(p, v, n = 5) {
    for (let i = 0; i < n; i++) {
      const c = 0.7 + Math.random() * 0.15;
      this.norm.spawn(p.x, p.y, p.z, v.x * 0.35 + (Math.random() - 0.5) * 2.5, 0.6 + Math.random() * 2.4, v.z + (Math.random() - 0.5) * 1.5,
        0.45 + Math.random() * 0.4, 0.018 + Math.random() * 0.02, c, c + 0.04, c + 0.08, 0.55, 2);
    }
    const m = 0.62 + Math.random() * 0.1;
    this.norm.spawn(p.x, p.y + 0.2, p.z, v.x * 0.2, 0.3 + Math.random() * 0.4, v.z * 0.6, 1.1 + Math.random() * 0.6, 0.35, m, m + 0.03, m + 0.06, 0.16, 3, 1.4);
  }

  smoke(p, dark = 0.18) {
    this.norm.spawn(p.x + (Math.random() - 0.5) * 0.3, p.y, p.z + (Math.random() - 0.5) * 0.3, (Math.random() - 0.5) * 0.3 + 0.4, 0.7 + Math.random() * 0.5, (Math.random() - 0.5) * 0.3,
      2.5 + Math.random() * 2, 0.25, dark, dark, dark * 1.05, 0.5, 3, 0.7);
  }

  decal(x, z, r) {
    if (this.decalData.length >= this.maxDecals) this.decalData.shift();
    const y = this.world.heightAt(x, z) + 0.012 + this.decalData.length * 0.0002;
    this.decalData.push({ x, y, z, r, target: r, rot: Math.random() * 6.28, sx: 0.7 + Math.random() * 0.6 });
    return this.decalData[this.decalData.length - 1];
  }

  clearDecals() { this.decalData.length = 0; this.decals.count = 0; this.add.clear(); this.norm.clear(); }

  updatePool(P, dt) {
    for (let i = 0; i < P.n; i++) {
      if (P.life[i] <= 0) { P.col[i * 4 + 3] = 0; continue; }
      P.life[i] -= dt;
      const k = P.kind[i], j = i * 3;
      let vx = P.vel[j], vy = P.vel[j + 1], vz = P.vel[j + 2];
      if (k === 3) { vy += 0.1 * dt; vx *= 1 - dt * 0.3; vz *= 1 - dt * 0.3; P.size[i] += P.grow[i] * dt; }
      else if (k === 4) { vy -= 0.4 * dt; }
      else { vy -= 9.8 * dt; const drag = k === 0 ? 0.6 : 0.15; vx *= 1 - drag * dt; vz *= 1 - drag * dt; }
      let x = P.pos[j] + vx * dt, y = P.pos[j + 1] + vy * dt, z = P.pos[j + 2] + vz * dt;
      if (k !== 3 && k !== 4) {
        const h = this.world.heightAt(x, z);
        if (y < h + 0.01) {
          if (k === 1) {
            P.life[i] = 0;
            if (Math.random() < 0.35) this.decal(x, z, 0.04 + Math.random() * 0.12);
            continue;
          }
          y = h + 0.01; vy = -vy * 0.3; vx *= 0.5; vz *= 0.5;
        }
      }
      P.pos[j] = x; P.pos[j + 1] = y; P.pos[j + 2] = z;
      P.vel[j] = vx; P.vel[j + 1] = vy; P.vel[j + 2] = vz;
      const t = P.life[i] / P.max[i];
      const a = k === 3 ? P.base[i * 4 + 3] * Math.min(1, t * 2) * Math.min(1, (1 - t) * 6) : P.base[i * 4 + 3] * (k === 0 || k === 4 ? t : Math.min(1, t * 4));
      P.col.set([P.base[i * 4], P.base[i * 4 + 1], P.base[i * 4 + 2], a], i * 4);
    }
    P.geo.attributes.position.needsUpdate = true;
    P.geo.attributes.aCol.needsUpdate = true;
    P.geo.attributes.aSize.needsUpdate = true;
  }

  update(dt) {
    this.updatePool(this.add, dt);
    this.updatePool(this.norm, dt);
    const q = new THREE.Quaternion(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3();
    this.decalData.forEach((d, i) => {
      if (d.r < d.target) d.r = Math.min(d.target, d.r + dt * 0.08);
      q.setFromAxisAngle(up, d.rot);
      this.m4.compose(v.set(d.x, d.y, d.z), q, s.set(d.r * d.sx, 1, d.r));
      this.decals.setMatrixAt(i, this.m4);
    });
    this.decals.count = this.decalData.length;
    this.decals.instanceMatrix.needsUpdate = true;
  }
}

// ---------------- Рэгдолл ----------------
// Верле-физика: 16 точек, связи-кости, столкновения с землёй, платформой и вагонами
const BONES = [
  [0, 1], [1, 2], [2, 3], [1, 4], [1, 7], [4, 7], [4, 2], [7, 2],
  [4, 5], [5, 6], [7, 8], [8, 9],
  [3, 10], [3, 13], [10, 13], [10, 2], [13, 2], [4, 10], [7, 13],
  [10, 11], [11, 12], [13, 14], [14, 15], [0, 2],
];
const MINS = [[4, 6, 0.45], [7, 9, 0.45], [10, 12, 0.55], [13, 15, 0.55], [0, 3, 0.75], [6, 3, 0.2], [9, 3, 0.2]];
const LIMBS = [[4, 5, 0.07, 'hoodie'], [5, 6, 0.06, 'hoodie'], [7, 8, 0.07, 'hoodie'], [8, 9, 0.06, 'hoodie'],
  [10, 11, 0.085, 'pants'], [11, 12, 0.075, 'pants'], [13, 14, 0.085, 'pants'], [14, 15, 0.075, 'pants'], [1, 0, 0.05, 'skin']];

export class Ragdoll {
  constructor(scene, model, world, trains) {
    this.scene = scene; this.model = model; this.world = world; this.trains = trains;
    this.active = false;
    this.p = []; this.o = [];
    for (let i = 0; i < 16; i++) { this.p.push(new THREE.Vector3()); this.o.push(new THREE.Vector3()); }
    this.group = new THREE.Group();
    this.group.visible = false;
    scene.add(this.group);
    this.acc = 0;
    this.carriedBy = new Array(16).fill(null);
  }

  // снимаем позу с модели игрока
  start(vel, impulse, opts = {}) {
    const M = this.model;
    M.root.updateMatrixWorld(true);
    const wp = (o, out) => o.getWorldPosition(out);
    const P = this.p;
    wp(M.head, P[0]); wp(M.neck, P[1]); wp(M.hips, P[3]);
    P[2].lerpVectors(P[3], P[1], 0.5);
    wp(M.arms[0].up, P[4]); wp(M.arms[0].lo, P[5]); wp(M.arms[0].hand, P[6]);
    wp(M.arms[1].up, P[7]); wp(M.arms[1].lo, P[8]); wp(M.arms[1].hand, P[9]);
    wp(M.legs[0].thigh, P[10]); wp(M.legs[0].shin, P[11]); wp(M.legs[0].shoe, P[12]);
    wp(M.legs[1].thigh, P[13]); wp(M.legs[1].shin, P[14]); wp(M.legs[1].shoe, P[15]);
    this.rest = BONES.map(([a, b]) => P[a].distanceTo(P[b]));
    this.mins = MINS.map(([a, b, k]) => [a, b, P[a].distanceTo(P[b]) * k]);
    const h = 1 / 120;
    // начальные скорости: общая + импульс (сильнее в верхней части тела — кувырок)
    P.forEach((q, i) => {
      const w = 0.6 + (q.y - P[3].y + 1) * 0.35;
      this.o[i].copy(q).addScaledVector(vel, -h).addScaledVector(impulse, -h * w * (0.85 + Math.random() * 0.3));
    });
    this.buildMeshes(opts);
    this.group.visible = true;
    this.active = true;
    this.convulse = opts.convulse || 0;
    this.char = 0;
    this.charTarget = opts.char ? 1 : 0;
    this.impactCb = opts.onImpact || null;
    this.lastImpact = 0;
    this.carriedBy.fill(null);
  }

  stop() { this.active = false; this.group.visible = false; }

  buildMeshes(opts) {
    for (const c of this.group.children.slice()) { this.group.remove(c); c.geometry && c.geometry.dispose(); }
    const M = this.model;
    this.mats = {
      hoodie: M.mHoodie.clone(), pants: M.mPants.clone(), skin: M.mSkin.clone(), shoe: (M.legs[0].shoe.material).clone(),
      pack: M.mPack.clone(), helmet: M.mHelmet.clone(),
    };
    for (const m of Object.values(this.mats)) { m.userData.c0 = m.color.clone(); m.emissive = new THREE.Color(0); }
    this.limbs = LIMBS.map(([a, b, r, mk]) => {
      const len = this.p[a].distanceTo(this.p[b]);
      const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(r, Math.max(0.02, len - r), 4, 10), this.mats[mk]);
      mesh.castShadow = true; this.group.add(mesh);
      return { a, b, mesh };
    });
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.3, 4, 12), this.mats.hoodie);
    torso.castShadow = true; this.group.add(torso); this.torso = torso;
    const pack = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.42, 0.16), this.mats.pack); pack.castShadow = true; this.group.add(pack); this.pack = pack;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.12, 16, 12), this.mats.skin); head.castShadow = true; this.group.add(head); this.head = head;
    this.helmet = null;
    if (M.helmet.visible) { this.helmet = new THREE.Mesh(new THREE.SphereGeometry(0.15, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), this.mats.helmet); this.group.add(this.helmet); }
    this.shoes = [12, 15].map((i) => { const s = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.08, 0.26), this.mats.shoe); s.castShadow = true; this.group.add(s); return { i, s }; });
    this.hands = [6, 9].map((i) => { const s = new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 8), M.arms[0].hand.material === M.mGlove ? M.mGlove : this.mats.skin); this.group.add(s); return { i, s }; });
  }

  center(out) { return out.copy(this.p[2]); }

  collide(i, q, o) {
    const r = 0.09;
    // вагоны
    for (const t of this.trains.trains) {
      if (Math.abs(q.z - t.z) > 2.2) continue;
      const lo = Math.min(t.x, t.tailX()), hi = Math.max(t.x, t.tailX());
      if (q.x < lo - 1 || q.x > hi + 1) continue;
      for (let k = 0; k < t.cars.length; k++) {
        const c = t.cars[k], cx = t.carCenterX(k);
        const dx = c.len / 2 + r - Math.abs(q.x - cx), dz = c.halfW + r - Math.abs(q.z - t.z);
        if (dx <= 0 || dz <= 0 || q.y > c.roofY + r) continue;
        const tv = t.velX() / 120;
        if (o.y >= c.roofY - 0.05) {
          // лежит на крыше — едет вместе с поездом, с трением
          q.y = c.roofY + r;
          const vx = q.x - o.x;
          o.x = q.x - (vx + (tv - vx) * 0.12);
          o.z += (q.z - o.z) * 0.12;
          o.y = q.y;
        } else if (dz < dx) {
          // удар бортом/носом — вышвыривает вбок и вперёд
          q.z += Math.sign(q.z - t.z) * dz;
          const vx = q.x - o.x;
          if (Math.abs(tv - vx) > 0.02) { o.x = q.x - (tv * 1.05); o.z = q.z - Math.sign(q.z - t.z) * Math.abs(tv) * 0.25; o.y = q.y - Math.abs(tv) * 0.15; this.impact(Math.abs(tv - vx) * 120, q); }
        } else {
          q.x += Math.sign(q.x - cx) * dx;
          o.x = q.x - tv * 1.1;
          o.y = q.y - Math.abs(tv) * 0.12;
          this.impact(Math.abs(tv) * 120, q);
        }
      }
    }
    const h = this.world.heightAt(q.x, q.z) + r;
    if (q.y < h) {
      const vy = q.y - o.y;
      if (vy < -0.04) this.impact(-vy * 120, q);
      q.y = h;
      const fr = 0.18;
      o.x += (q.x - o.x) * fr; o.z += (q.z - o.z) * fr;
      o.y = q.y + vy * 0.25;
    }
  }

  impact(speed, q) {
    if (speed > 5 && this.impactCb && performance.now() - this.lastImpact > 90) { this.lastImpact = performance.now(); this.impactCb(speed, q.clone()); }
  }

  step(h) {
    const P = this.p, O = this.o;
    const g = 9.8 * h * h;
    for (let i = 0; i < 16; i++) {
      const q = P[i], o = O[i];
      const vx = (q.x - o.x) * 0.999, vy = (q.y - o.y) * 0.999, vz = (q.z - o.z) * 0.999;
      o.copy(q);
      q.x += vx; q.y += vy - g; q.z += vz;
    }
    if (this.convulse > 0) {
      for (let i = 0; i < 16; i++) P[i].addScaledVector(new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.3, Math.random() - 0.5), 0.012);
    }
    const d = new THREE.Vector3();
    for (let it = 0; it < 8; it++) {
      BONES.forEach(([a, b], k) => {
        d.subVectors(P[b], P[a]);
        const l = d.length() || 1e-4, diff = (l - this.rest[k]) / l * 0.5;
        P[a].addScaledVector(d, diff); P[b].addScaledVector(d, -diff);
      });
      for (const [a, b, m] of this.mins) {
        d.subVectors(P[b], P[a]);
        const l = d.length() || 1e-4;
        if (l < m) { const diff = (l - m) / l * 0.5; P[a].addScaledVector(d, diff); P[b].addScaledVector(d, -diff); }
      }
      for (let i = 0; i < 16; i++) this.collide(i, P[i], O[i]);
    }
  }

  update(dt) {
    if (!this.active) return;
    this.acc += dt;
    const h = 1 / 120;
    let n = 0;
    while (this.acc >= h && n < 12) { this.step(h); this.acc -= h; n++; }
    if (this.convulse > 0) this.convulse -= dt;
    // обугливание
    this.char += (this.charTarget - this.char) * Math.min(1, dt * 1.5);
    if (this.char > 0.01) {
      const burnt = new THREE.Color(0x14100c);
      for (const m of Object.values(this.mats)) {
        m.color.copy(m.userData.c0).lerp(burnt, this.char * 0.92);
        m.roughness = 0.95;
        m.emissive.setRGB(0.6, 0.15, 0.02).multiplyScalar(this.char * (0.15 + Math.random() * 0.25) * Math.max(0, 1 - (this.burnT = (this.burnT || 0) + dt) / 8));
      }
    }
    this.sync();
  }

  sync() {
    const P = this.p;
    const up = new THREE.Vector3(0, 1, 0), d = new THREE.Vector3();
    for (const L of this.limbs) {
      d.subVectors(P[L.b], P[L.a]);
      L.mesh.position.lerpVectors(P[L.a], P[L.b], 0.5);
      L.mesh.quaternion.setFromUnitVectors(up, d.normalize());
    }
    // туловище: ось таз→шея, плечи задают поворот
    const yAx = d.subVectors(P[1], P[3]).normalize().clone();
    const xAx = new THREE.Vector3().subVectors(P[7], P[4]);
    xAx.addScaledVector(yAx, -xAx.dot(yAx)).normalize();
    const zAx = new THREE.Vector3().crossVectors(xAx, yAx);
    const m = new THREE.Matrix4().makeBasis(xAx, yAx, zAx);
    this.torso.quaternion.setFromRotationMatrix(m);
    this.torso.position.lerpVectors(P[3], P[1], 0.45);
    this.torso.scale.set(1.1, 1, 0.75);
    this.pack.quaternion.copy(this.torso.quaternion);
    this.pack.position.copy(this.torso.position).addScaledVector(zAx, -0.2);
    this.head.position.copy(P[0]);
    this.head.quaternion.copy(this.torso.quaternion);
    if (this.helmet) { this.helmet.position.copy(P[0]).addScaledVector(yAx, 0.03); this.helmet.quaternion.copy(this.torso.quaternion); }
    for (const { i, s } of this.shoes) { s.position.copy(P[i]); s.quaternion.copy(this.torso.quaternion); }
    for (const { i, s } of this.hands) s.position.copy(P[i]);
  }
}

// ---------------- Молния ----------------
export function makeBolt(scene) {
  const g = new THREE.BufferGeometry();
  const N = 40;
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3));
  const line = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xe8f0ff, fog: false, transparent: true, blending: THREE.AdditiveBlending }));
  line.frustumCulled = false; line.visible = false;
  scene.add(line);
  return {
    line,
    strike(cam) {
      const p = g.attributes.position;
      const a = Math.random() * Math.PI * 2, dist = 700 + Math.random() * 900;
      let x = cam.x + Math.cos(a) * dist, z = cam.z + Math.sin(a) * dist, y = 520;
      const pts = [];
      let k = 0;
      const seg = (x0, y0, z0, x1, y1, z1) => { if (k < N) { p.setXYZ(k * 2, x0, y0, z0); p.setXYZ(k * 2 + 1, x1, y1, z1); k++; } };
      while (y > 0 && k < N - 8) {
        const nx = x + (Math.random() - 0.5) * 60, ny = y - 20 - Math.random() * 30, nz = z + (Math.random() - 0.5) * 60;
        seg(x, y, z, nx, ny, nz);
        if (Math.random() < 0.18) pts.push([nx, ny, nz]);
        x = nx; y = ny; z = nz;
      }
      for (const [bx, by, bz] of pts) {
        let X = bx, Y = by, Z = bz;
        for (let j = 0; j < 3; j++) { const nx = X + (Math.random() - 0.5) * 70, ny = Y - 25, nz = Z + (Math.random() - 0.5) * 70; seg(X, Y, Z, nx, ny, nz); X = nx; Y = ny; Z = nz; }
      }
      for (; k < N; k++) { p.setXYZ(k * 2, 0, -999, 0); p.setXYZ(k * 2 + 1, 0, -999, 0); }
      p.needsUpdate = true;
    },
  };
}

export { WIRE_Y };
