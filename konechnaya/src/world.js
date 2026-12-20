import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { decorateStation } from './life.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  STATION_SPACING, PLATFORM_HALF, PLATFORM_RAMP, PLATFORM_H, PLATFORM_HALF_W, TRACK_Z,
  WIRE_Y, MESSENGER_Y, POLE_SPACING, POLE_Z, stationIndexAt, stationName, isEnd, PROTO_I,
} from './config.js';
import { rng, ribbon, boxUVScaled, vnoise } from './util.js';
import { signTexture } from './textures.js';

const SPAN = 2400;           // длина «бегущих» объектов
const CHUNK = 150;
const CHUNK_RANGE = 1050;
const BALLAST_TOP = 0.28;

export class World {
  constructor(scene, T) {
    this.scene = scene;
    this.T = T;
    this.wettable = [];
    this.chunks = new Map();
    this.stations = new Map();
    this.extraBoxes = []; // препятствия лагеря на Конечной (их ставит survival.js)
    this.root = new THREE.Group();
    scene.add(this.root);
    this.makeMaterials();
    this.makeSharedGeo();
    this.makeRunning();
  }

  wetMat(m) { m.userData.baseRough = m.roughness; this.wettable.push(m); return m; }

  // ночь: горят окна домов, на ближайшей станции включаются светильники
  setNight(n, px) {
    if (!this.nightLights) {
      this.nightLights = [-18, 0, 18, 36].map((x) => {
        const l = new THREE.PointLight(0xffe7c4, 0, 20, 2);
        l.userData.x = x; this.scene.add(l); return l;
      });
    }
    this.mFacade.emissiveIntensity = 0.35 + n * 1.5;
    const k = Math.round(px / STATION_SPACING), X = k * STATION_SPACING;
    // на заброшенной Конечной фонари не горят
    for (const l of this.nightLights) { l.position.set(X + l.userData.x, PLATFORM_H + 3.5, 0); l.intensity = isEnd(k) ? 0 : n * (k === PROTO_I ? 20 : 12); }
  }

  setWet(w) {
    for (const m of this.wettable) m.roughness = m.userData.baseRough * (1 - 0.6 * w);
  }

  makeMaterials() {
    const T = this.T;
    const groundT = T.ground;
    for (const k of ['map', 'roughnessMap', 'normalMap']) groundT[k].repeat.set(SPAN / 16, 1600 / 16);
    this.mGround = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(groundT), roughness: 1, normalScale: new THREE.Vector2(1.2, 1.2) }));
    this.mBallast = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(T.ballast), roughness: 1, normalScale: new THREE.Vector2(1.5, 1.5) }));
    this.mConcrete = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(T.concrete), roughness: 1 }));
    this.mSleeper = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(T.sleeper), roughness: 1 }));
    this.mRail = this.wetMat(new THREE.MeshStandardMaterial({ color: 0x8d8a86, metalness: 0.9, roughness: 0.38 }));
    this.mSteel = this.wetMat(new THREE.MeshStandardMaterial({ color: 0x6f7378, metalness: 0.7, roughness: 0.5 }));
    this.mWire = new THREE.MeshStandardMaterial({ color: 0x3a3226, metalness: 0.8, roughness: 0.4 });
    this.mPole = this.wetMat(new THREE.MeshStandardMaterial({ color: 0x7b7f80, metalness: 0.4, roughness: 0.6 }));
    this.mInsul = new THREE.MeshStandardMaterial({ color: 0x5a3a24, roughness: 0.3 });
    this.mFence = this.wetMat(new THREE.MeshStandardMaterial({ map: T.fence, roughness: 0.9 }));
    this.mFacade = this.wetMat(new THREE.MeshStandardMaterial({ map: T.facade.map, emissiveMap: T.facade.emissiveMap, emissive: 0xffffff, emissiveIntensity: 0.35, roughness: 0.85 }));
    this.mRoof = new THREE.MeshStandardMaterial({ color: 0x3f3f3d, roughness: 0.9 });
    this.mTrunk = new THREE.MeshStandardMaterial({ color: 0x4a3a2c, roughness: 1 });
    this.mPine = new THREE.MeshStandardMaterial({ color: 0x2c3d2a, roughness: 0.95, flatShading: true });
    this.mBirchBark = new THREE.MeshStandardMaterial({ ...pick(this.T.birch), roughness: 1 });
    this.mBirchLeaf = new THREE.MeshStandardMaterial({ color: 0x5f7038, roughness: 0.9, flatShading: true });
    this.mBush = new THREE.MeshStandardMaterial({ color: 0x46522d, roughness: 1, flatShading: true });
    this.mRust = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(T.rust), roughness: 1, metalness: 0.4 }));
    this.mAsphalt = this.wetMat(new THREE.MeshStandardMaterial({ ...pick(T.asphalt), roughness: 1 }));
    this.mYellow = this.wetMat(new THREE.MeshStandardMaterial({ color: 0xe8b800, roughness: 0.6 }));
    this.mWhite = this.wetMat(new THREE.MeshStandardMaterial({ color: 0xe9e9e4, roughness: 0.6 }));
    this.mDark = new THREE.MeshStandardMaterial({ color: 0x25282b, roughness: 0.6, metalness: 0.3 });
    this.mLamp = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff1d6, emissiveIntensity: 3.5 });
    this.mRed = new THREE.MeshStandardMaterial({ color: 0x300000, emissive: 0xff2200, emissiveIntensity: 4 });
    this.mGreen = new THREE.MeshStandardMaterial({ color: 0x002200, emissive: 0x22ff66, emissiveIntensity: 3 });
    this.mBrick = this.wetMat(new THREE.MeshStandardMaterial({ color: 0x8a4a35, roughness: 0.9 }));
    this.mGlass = new THREE.MeshStandardMaterial({ color: 0x1b252c, metalness: 0.9, roughness: 0.1 });
    this.mWood = new THREE.MeshStandardMaterial({ color: 0x6b4a2e, roughness: 0.8 });
    this.winterize();
  }

  // зима: земля под снегом, у берёз нет листьев, кусты и крыши — белые сугробы
  winterize() {
    const snow = (m, c = 0xe4e9ee) => { m.map = null; m.roughnessMap = null; m.color.setHex(c); m.roughness = 0.95; m.needsUpdate = true; };
    snow(this.mGround, 0xe2e7ec); this.mGround.normalScale.set(0.5, 0.5);
    this.mBush.color.setHex(0xdfe5ea); this.mBush.flatShading = true;
    this.mBirchLeaf.visible = false;
    this.mRoof.color.setHex(0xe8edf1);
    this.mPine.color.setHex(0x34463a);
    this.mBallast.color.setHex(0xb9bec4);
    this.mLampDead = new THREE.MeshStandardMaterial({ color: 0x6a6d70, roughness: 0.6 });
  }

  makeSharedGeo() {
    const pineParts = [new THREE.CylinderGeometry(0.0, 2.6, 4.5, 7).translate(0, 4.2, 0),
      new THREE.CylinderGeometry(0.0, 2.1, 4.0, 7).translate(0, 6.6, 0),
      new THREE.CylinderGeometry(0.0, 1.5, 3.4, 7).translate(0, 8.8, 0),
      new THREE.CylinderGeometry(0.0, 0.9, 2.6, 6).translate(0, 10.6, 0)];
    this.gPineCrown = mergeGeometries(pineParts);
    this.gPineTrunk = new THREE.CylinderGeometry(0.15, 0.28, 9, 6).translate(0, 4.5, 0);
    const blobs = [];
    const R = rng(55);
    for (let i = 0; i < 6; i++) {
      const b = new THREE.IcosahedronGeometry(1.4 + R() * 1.1, 1);
      const p = b.attributes.position;
      for (let k = 0; k < p.count; k++) {
        const s = 0.85 + vnoise(p.getX(k) * 2 + i, p.getY(k) * 2, 64) * 0.35;
        p.setXYZ(k, p.getX(k) * s, p.getY(k) * s, p.getZ(k) * s);
      }
      b.translate((R() - 0.5) * 2.6, 7 + R() * 4.5, (R() - 0.5) * 2.6);
      blobs.push(b);
    }
    this.gBirchCrown = mergeGeometries(blobs);
    this.gBirchCrown.computeVertexNormals();
    this.gBirchTrunk = new THREE.CylinderGeometry(0.11, 0.2, 11, 6).translate(0, 5.5, 0);
    this.gBush = new THREE.IcosahedronGeometry(1, 1);
  }

  // Бегущие (повторяющиеся) объекты, которые двигаются за игроком со шагом привязки
  makeRunning() {
    this.running = [];
    const add = (obj, snap) => { this.root.add(obj); this.running.push({ obj, snap }); };

    const ground = new THREE.Mesh(new THREE.PlaneGeometry(SPAN, 1600).rotateX(-Math.PI / 2), this.mGround);
    ground.receiveShadow = true;
    ground.position.y = -0.02;
    add(ground, 16);

    for (const tz of TRACK_Z) {
      const bal = new THREE.Mesh(ribbon([[-2.5, -0.01], [-1.7, BALLAST_TOP], [1.7, BALLAST_TOP], [2.5, -0.01]], SPAN, 0.5, 0.5), this.mBallast);
      bal.position.z = tz; bal.receiveShadow = true;
      add(bal, 2);
      const railProf = [[-0.075, 0], [-0.075, 0.012], [-0.012, 0.03], [-0.012, 0.12], [-0.036, 0.13], [-0.036, 0.16], [0.036, 0.16], [0.036, 0.13], [0.012, 0.12], [0.012, 0.03], [0.075, 0.012], [0.075, 0]];
      for (const s of [-0.76, 0.76]) {
        const r = new THREE.Mesh(ribbon(railProf, SPAN, 1, 1), this.mRail);
        r.position.set(0, BALLAST_TOP + 0.14, tz + s);
        r.castShadow = true; r.receiveShadow = true;
        add(r, 1);
      }
      // шпалы
      const n = Math.floor(SPAN / 0.6);
      const sl = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.16, 2.7), this.mSleeper, n);
      const m = new THREE.Matrix4();
      for (let i = 0; i < n; i++) { m.makeTranslation(-SPAN / 2 + i * 0.6, BALLAST_TOP + 0.06, tz); sl.setMatrixAt(i, m); }
      sl.receiveShadow = true; sl.frustumCulled = false;
      add(sl, 0.6);
      // провода
      const cw = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, SPAN, 5).rotateZ(Math.PI / 2), this.mWire);
      cw.position.set(0, WIRE_Y, tz); add(cw, POLE_SPACING);
      const ms = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, SPAN, 5).rotateZ(Math.PI / 2), this.mWire);
      ms.position.set(0, MESSENGER_Y, tz); add(ms, POLE_SPACING);
      const nd = SPAN / 10;
      const dr = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.008, 0.008, MESSENGER_Y - WIRE_Y, 3), this.mWire, nd);
      for (let i = 0; i < nd; i++) { m.makeTranslation(-SPAN / 2 + i * 10 + 5, (WIRE_Y + MESSENGER_Y) / 2, tz); dr.setMatrixAt(i, m); }
      dr.frustumCulled = false;
      add(dr, POLE_SPACING);
    }

    // опоры контактной сети с консолями
    const np = SPAN / POLE_SPACING;
    const poleG = mergeGeometries([
      new THREE.CylinderGeometry(0.16, 0.24, 9.6, 8).translate(0, 4.8, 0),
      new THREE.BoxGeometry(0.5, 0.25, 0.5).translate(0, 0.12, 0),
    ]);
    const poles = new THREE.InstancedMesh(poleG, this.mPole, np * 2);
    const armG = mergeGeometries([
      new THREE.CylinderGeometry(0.05, 0.05, 5.4, 6).rotateX(Math.PI / 2).translate(0, MESSENGER_Y + 0.35, -2.5),
      new THREE.CylinderGeometry(0.04, 0.04, 5.0, 6).rotateX(Math.PI / 2).translate(0, WIRE_Y + 0.25, -2.3),
      new THREE.CylinderGeometry(0.03, 0.03, 1.6, 6).translate(0, WIRE_Y + 0.95, -4.3),
      new THREE.CylinderGeometry(0.03, 0.03, 4.3, 6).rotateX(0.55).translate(0, MESSENGER_Y - 0.4, -1.4),
    ]);
    const insG = mergeGeometries([
      new THREE.CylinderGeometry(0.09, 0.09, 0.5, 8).rotateX(Math.PI / 2).translate(0, MESSENGER_Y + 0.35, -0.5),
      new THREE.CylinderGeometry(0.08, 0.08, 0.4, 8).rotateX(Math.PI / 2).translate(0, WIRE_Y + 0.25, -0.4),
    ]);
    const arms = new THREE.InstancedMesh(armG, this.mSteel, np * 2);
    const ins = new THREE.InstancedMesh(insG, this.mInsul, np * 2);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1);
    let k = 0;
    for (let i = 0; i < np; i++) {
      for (const side of [-1, 1]) {
        const x = -SPAN / 2 + i * POLE_SPACING;
        q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), side < 0 ? Math.PI : 0);
        m.compose(new THREE.Vector3(x, 0, side * POLE_Z), q, s);
        poles.setMatrixAt(k, m); arms.setMatrixAt(k, m); ins.setMatrixAt(k, m);
        k++;
      }
    }
    for (const o of [poles, arms, ins]) { o.castShadow = true; o.frustumCulled = false; add(o, POLE_SPACING); }
  }

  heightAt(x, z) {
    let h = 0;
    for (const tz of TRACK_Z) {
      const d = Math.abs(z - tz);
      if (d < 1.7) h = Math.max(h, BALLAST_TOP);
      else if (d < 2.5) h = Math.max(h, BALLAST_TOP * (1 - (d - 1.7) / 0.8));
    }
    if (Math.abs(z) <= PLATFORM_HALF_W) {
      const k = stationIndexAt(x);
      const lx = Math.abs(x - k * STATION_SPACING);
      if (lx <= PLATFORM_HALF) h = Math.max(h, PLATFORM_H);
      else if (lx < PLATFORM_HALF + PLATFORM_RAMP) h = Math.max(h, PLATFORM_H * (1 - (lx - PLATFORM_HALF) / PLATFORM_RAMP));
    }
    return h;
  }

  // На платформе ли точка (для проверки «снесло о платформу»)
  inPlatformX(x) {
    const k = stationIndexAt(x);
    return Math.abs(x - k * STATION_SPACING) < PLATFORM_HALF + 4;
  }

  staticBoxes(x) {
    const st = this.stations.get(stationIndexAt(x));
    const b = st ? st.boxes : [];
    return this.extraBoxes.length && isEnd(stationIndexAt(x)) ? b.concat(this.extraBoxes) : b;
  }

  kioskNear(p) {
    const k = stationIndexAt(p.x);
    if (isEnd(k) || k === PROTO_I) return false;
    const kx = k * STATION_SPACING - 24;
    return Math.abs(p.x - kx) < 4.2 && Math.abs(p.z) < 2.6 && p.y < 3 && p.y > 0.8;
  }

  update(px) {
    for (const r of this.running) r.obj.position.x = Math.round(px / r.snap) * r.snap;
    // чанки
    const c0 = Math.floor((px - CHUNK_RANGE) / CHUNK), c1 = Math.floor((px + CHUNK_RANGE) / CHUNK);
    for (const [c, g] of this.chunks) {
      if (c < c0 - 1 || c > c1 + 1) { this.root.remove(g); disposeGroup(g); this.chunks.delete(c); }
    }
    for (let c = c0; c <= c1; c++) if (!this.chunks.has(c)) { const g = this.buildChunk(c); this.root.add(g); this.chunks.set(c, g); }
    // станции
    const k = stationIndexAt(px);
    for (const [i, st] of this.stations) {
      if (Math.abs(i - k) > 1) { this.root.remove(st.group); disposeGroup(st.group); this.stations.delete(i); }
    }
    for (let i = k - 1; i <= k + 1; i++) if (!this.stations.has(i)) {
      const st = this.buildStation(i);
      if (!isEnd(i) && i !== PROTO_I) decorateStation(st.group, i, (o) => { st.group.userData.owned.push(o); return o; }, st.kind, st.boxes);
      this.root.add(st.group); this.stations.set(i, st);
    }
    // свет у ларьков — постоянный набор ламп, переставляем к ближайшим станциям (число источников не меняется)
    if (!this.kioskLights) this.kioskLights = [0, 1, 2].map(() => { const l = new THREE.PointLight(0xffc070, 6, 9, 2); this.scene.add(l); return l; });
    this.kioskLights.forEach((l, j) => { const i = k - 1 + j; l.position.set(i * STATION_SPACING - 24, PLATFORM_H + 2.3, 0); l.intensity = isEnd(i) || i === PROTO_I ? 0 : 6; });
  }

  buildChunk(c) {
    const g = new THREE.Group();
    g.userData.owned = [];
    const R = rng(c * 7919 + 13);
    const x0 = c * CHUNK, cx = x0 + CHUNK / 2;
    const k = stationIndexAt(cx);
    const nearSt = Math.abs(cx - k * STATION_SPACING) < 420;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0);
    const own = (o) => { g.userData.owned.push(o); return o; };

    // Бетонный забор
    for (const side of [-1, 1]) {
      if (nearSt || R() < 0.35) {
        const geo = own(boxUVScaled(CHUNK, 2.6, 0.16, 16, 2.6));
        const uv = geo.attributes.uv, off = Math.floor(R() * 4) * 0.25;
        for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) + off);
        const f = new THREE.Mesh(geo, this.mFence);
        f.position.set(cx, 1.3, side * (16 + R() * 3));
        f.castShadow = true; f.receiveShadow = true;
        g.add(f);
      }
    }

    // Деревья
    const pines = [], birches = [], bushes = [];
    const nTrees = nearSt ? 18 : 80;
    for (let i = 0; i < nTrees; i++) {
      const side = R() < 0.5 ? -1 : 1;
      const z = side * (21 + Math.pow(R(), 1.6) * 160);
      const x = x0 + R() * CHUNK;
      const sc = 0.8 + R() * 0.7;
      (R() < 0.55 ? pines : birches).push([x, z, sc, R() * 6.28]);
    }
    for (let i = 0; i < 30; i++) {
      const side = R() < 0.5 ? -1 : 1;
      bushes.push([x0 + R() * CHUNK, side * (10.5 + R() * 12), 0.5 + R() * 0.9, R() * 6]);
    }
    const inst = (geo, mat, list, shadow) => {
      if (!list.length) return;
      const im = new THREE.InstancedMesh(geo, mat, list.length);
      const col = new THREE.Color();
      list.forEach((t, i) => {
        q.setFromAxisAngle(up, t[3]);
        m.compose(v.set(t[0], 0, t[1]), q, s.set(t[2], t[2] * (0.9 + (i % 5) * 0.06), t[2]));
        im.setMatrixAt(i, m);
        col.setHSL(0.2 + ((i * 37) % 10) / 120, 0.25, 0.35 + ((i * 13) % 7) / 40);
        im.setColorAt(i, col.multiplyScalar(2.4));
      });
      im.castShadow = shadow; im.receiveShadow = true;
      g.add(im);
    };
    inst(this.gPineTrunk, this.mTrunk, pines, true);
    inst(this.gPineCrown, this.mPine, pines, true);
    inst(this.gBirchTrunk, this.mBirchBark, birches, true);
    inst(this.gBirchCrown, this.mBirchLeaf, birches, true);
    inst(this.gBush, this.mBush, bushes, false);

    // Панельные дома и гаражи у станций
    if (nearSt || R() < 0.15) {
      const nb = nearSt ? 3 : 1;
      for (let i = 0; i < nb; i++) {
        const floors = [5, 9, 9, 12, 16][Math.floor(R() * 5)];
        const w = 24 * (1 + Math.floor(R() * 3)), h = floors * 2.8, d = 12;
        const geo = own(boxUVScaled(w, h, d, 24, 22.4));
        const b = new THREE.Mesh(geo, [this.mFacade, this.mFacade, this.mRoof, this.mRoof, this.mFacade, this.mFacade]);
        const side = R() < 0.5 ? -1 : 1;
        b.position.set(x0 + R() * CHUNK, h / 2, side * (60 + R() * 110));
        b.rotation.y = R() < 0.7 ? 0 : Math.PI / 2;
        b.castShadow = true; b.receiveShadow = true;
        g.add(b);
      }
      if (R() < 0.6) {
        const side = R() < 0.5 ? -1 : 1;
        const n = 4 + Math.floor(R() * 6);
        for (let i = 0; i < n; i++) {
          const gar = new THREE.Mesh(new THREE.BoxGeometry(3.2, 2.5, 6), this.mRust);
          own(gar.geometry);
          gar.position.set(x0 + 20 + i * 3.3, 1.25, side * 30);
          gar.castShadow = true; gar.receiveShadow = true;
          g.add(gar);
        }
      }
    }

    // Автомобильный путепровод
    if (!nearSt && ((c % 9) + 9) % 9 === 4) {
      const deck = new THREE.Mesh(own(boxUVScaled(12, 1.1, 90, 6, 6)), [this.mConcrete, this.mConcrete, this.mAsphalt, this.mConcrete, this.mConcrete, this.mConcrete]);
      deck.position.set(cx, 8.9, 0);
      deck.castShadow = true; deck.receiveShadow = true;
      g.add(deck);
      for (const pz of [-12, 12, -32, 32]) {
        const pier = new THREE.Mesh(own(new THREE.BoxGeometry(1.4, 8.4, 9)), this.mConcrete);
        pier.position.set(cx, 4.2, pz);
        pier.castShadow = true; pier.receiveShadow = true;
        g.add(pier);
      }
      for (const sx of [-5.8, 5.8]) {
        const rail = new THREE.Mesh(own(new THREE.BoxGeometry(0.1, 1, 90)), this.mSteel);
        rail.position.set(cx + sx, 9.95, 0);
        g.add(rail);
      }
    }

    // Светофоры на подходе к станции
    for (const st of [k]) {
      const sx = st * STATION_SPACING;
      for (const [dx, tz] of [[-PLATFORM_HALF - 120, -1], [PLATFORM_HALF + 120, 1]]) {
        const x = sx + dx;
        if (x >= x0 && x < x0 + CHUNK) {
          const z = TRACK_Z[tz < 0 ? 0 : 1] + tz * 2.9;
          const mast = new THREE.Mesh(own(new THREE.CylinderGeometry(0.1, 0.12, 5, 8)), this.mPole);
          mast.position.set(x, 2.5, z); g.add(mast);
          const head = new THREE.Mesh(own(new THREE.BoxGeometry(0.4, 1.2, 0.4)), this.mDark);
          head.position.set(x, 4.6, z); g.add(head);
          const lamp = new THREE.Mesh(own(new THREE.SphereGeometry(0.11, 10, 8)), (c & 1) ? this.mGreen : this.mRed);
          lamp.position.set(x - tz * 0.21, 4.9, z); g.add(lamp);
        }
      }
    }
    return g;
  }

  buildStation(i) {
    const st = this.buildStationBase(i);
    if (isEnd(i)) this.abandon(st);
    if (i === PROTO_I) this.protoStation(st, i);
    return st;
  }

  // Конечная: заброшена лет двадцать — ни ларька, ни света, табличка выцвела
  abandon(st) {
    const g = st.group;
    const k = g.getObjectByName('kiosk'); if (k) g.remove(k);
    st.boxes = st.boxes.filter((b) => !b.kiosk);
    g.traverse((o) => { if (o.isMesh && o.material === this.mLamp) o.material = this.mLampDead; });
    g.traverse((o) => { if (o.isMesh && o.material === this.mGlass) o.material = this.mDark; });
  }

  // закрытая платформа центра AI PROTOCOL: белое здание за забором, холодный свет
  protoStation(st, i) {
    const g = st.group, own = (o) => { g.userData.owned.push(o); return o; }, X = i * STATION_SPACING;
    const k = g.getObjectByName('kiosk'); if (k) g.remove(k);
    st.boxes = st.boxes.filter((b) => !b.kiosk);
    // прячем вокзал/кассы обычной станции (всё, что дальше 10 м от путей)
    for (const o of [...g.children]) if (Math.abs(o.position.z) > 10) g.remove(o);
    st.boxes = st.boxes.filter((b) => Math.abs((b.minZ + b.maxZ) / 2) < 10);
    const white = own(new THREE.MeshStandardMaterial({ color: 0xf1f3f5, roughness: 0.35, metalness: 0.1 }));
    const glow = own(new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xdff2ff, emissiveIntensity: 2.2 }));
    const hall = new THREE.Mesh(own(new THREE.BoxGeometry(70, 14, 20)), white);
    hall.position.set(0, 7, 26); hall.castShadow = true; hall.receiveShadow = true; g.add(hall);
    st.boxes.push(box(X, 0, 35, 14, 10, 26));
    for (let x = -30; x <= 30; x += 6) {
      const strip = new THREE.Mesh(own(new THREE.BoxGeometry(4, 0.12, 0.1)), glow);
      strip.position.set(x, 10.5, 15.95); g.add(strip);
    }
    const sTex = own(signTexture('AI PROTOCOL', { w: 1024, h: 160, bg: '#f1f3f5', fg: '#0b0d10', font: '900 104px Oswald, Impact, Arial' }));
    const sign = new THREE.Mesh(own(new THREE.PlaneGeometry(22, 3.4)), own(new THREE.MeshStandardMaterial({ map: sTex, roughness: 0.4 })));
    sign.position.set(0, 12.6, 15.94); sign.rotation.y = Math.PI; g.add(sign);
    const door = new THREE.Mesh(own(new THREE.PlaneGeometry(4, 3)), own(new THREE.MeshStandardMaterial({ color: 0x101418, emissive: 0x9fd8ff, emissiveIntensity: 0.6 })));
    door.position.set(0, 1.5, 15.94); door.rotation.y = Math.PI; g.add(door);
    // забор между путями и зданием, проход у двери
    const fenceM = own(new THREE.MeshStandardMaterial({ color: 0x9aa1a8, metalness: 0.6, roughness: 0.4 }));
    for (const [cx, len] of [[-22, 36], [22, 36]]) {
      const f = new THREE.Mesh(own(new THREE.BoxGeometry(len, 2.6, 0.08)), fenceM);
      f.position.set(cx, 1.3, 9.5); g.add(f);
      st.boxes.push(box(X + cx, 0, len / 2, 2.6, 0.1, 9.5));
    }
  }

  buildStationBase(i) {
    const g = new THREE.Group();
    g.userData.owned = [];
    const own = (o) => { g.userData.owned.push(o); return o; };
    const X = i * STATION_SPACING;
    g.position.x = X;
    // три вида станций: вокзал (каждая 4-я), обычная, полустанок
    const kind = stationKind(i);
    g.userData.kind = kind;
    const boxes = [];
    const W = PLATFORM_HALF_W * 2;

    // платформа
    const plat = new THREE.Mesh(own(boxUVScaled(PLATFORM_HALF * 2, PLATFORM_H, W, 4, 4)), this.mConcrete);
    plat.position.y = PLATFORM_H / 2;
    plat.castShadow = true; plat.receiveShadow = true;
    g.add(plat);
    for (const sgn of [-1, 1]) {
      const rg = own(new THREE.BoxGeometry(PLATFORM_RAMP, PLATFORM_H, W));
      const p = rg.attributes.position;
      for (let k = 0; k < p.count; k++) if (p.getX(k) * sgn > 0 && p.getY(k) > 0) p.setY(k, -PLATFORM_H / 2 + 0.01);
      rg.computeVertexNormals();
      const ramp = new THREE.Mesh(rg, this.mConcrete);
      ramp.position.set(sgn * (PLATFORM_HALF + PLATFORM_RAMP / 2), PLATFORM_H / 2, 0);
      ramp.receiveShadow = true;
      g.add(ramp);
    }
    // жёлтые линии и белый край
    for (const sz of [-1, 1]) {
      const edge = new THREE.Mesh(own(new THREE.BoxGeometry(PLATFORM_HALF * 2, 0.02, 0.35)), this.mWhite);
      edge.position.set(0, PLATFORM_H + 0.005, sz * (PLATFORM_HALF_W - 0.18));
      g.add(edge);
      const yl = new THREE.Mesh(own(new THREE.BoxGeometry(PLATFORM_HALF * 2, 0.02, 0.12)), this.mYellow);
      yl.position.set(0, PLATFORM_H + 0.006, sz * (PLATFORM_HALF_W - 0.75));
      g.add(yl);
    }

    // навес
    const canopyLen = kind === 'big' ? 150 : kind === 'small' ? 36 : 72, cx = kind === 'big' ? 5 : 10;
    const roof = new THREE.Mesh(own(new THREE.BoxGeometry(canopyLen, 0.22, 4.4)), this.mSteel);
    roof.position.set(cx, PLATFORM_H + 3.9, 0);
    roof.castShadow = true; roof.receiveShadow = true;
    g.add(roof);
    const roofTop = new THREE.Mesh(own(new THREE.BoxGeometry(canopyLen, 0.08, 4.6)), this.mRust);
    roofTop.position.set(cx, PLATFORM_H + 4.05, 0);
    g.add(roofTop);
    for (let x = cx - canopyLen / 2 + 2; x <= cx + canopyLen / 2 - 6; x += 12) {
      const col = new THREE.Mesh(own(new THREE.CylinderGeometry(0.13, 0.13, 3.8, 10)), this.mPole);
      col.position.set(x, PLATFORM_H + 1.9, 0);
      col.castShadow = true;
      g.add(col);
      boxes.push(box(X + x, 0, 0.18, PLATFORM_H + 3.8, 0.18));
      const lamp = new THREE.Mesh(own(new THREE.BoxGeometry(4, 0.06, 0.25)), this.mLamp);
      lamp.position.set(x + 6, PLATFORM_H + 3.76, 0);
      g.add(lamp);
    }
    // фонари вдоль платформы
    for (let x = -140; x <= 140; x += 28) {
      if (x > cx - canopyLen / 2 - 2 && x < cx + canopyLen / 2 + 2) continue;
      const post = new THREE.Mesh(own(new THREE.CylinderGeometry(0.07, 0.09, 4.5, 8)), this.mPole);
      post.position.set(x, PLATFORM_H + 2.25, 0);
      g.add(post);
      const head = new THREE.Mesh(own(new THREE.BoxGeometry(0.7, 0.15, 0.3)), this.mLamp);
      head.position.set(x, PLATFORM_H + 4.5, 0);
      g.add(head);
    }
    // скамейки
    for (const x of [-8, 2, 22, 32]) {
      const b = new THREE.Mesh(own(new THREE.BoxGeometry(2, 0.08, 0.5)), this.mWood);
      b.position.set(x, PLATFORM_H + 0.48, 0.6);
      g.add(b);
      const back = new THREE.Mesh(own(new THREE.BoxGeometry(2, 0.5, 0.06)), this.mWood);
      back.position.set(x, PLATFORM_H + 0.8, 0.84);
      g.add(back);
      for (const lx of [-0.8, 0.8]) {
        const leg = new THREE.Mesh(own(new THREE.BoxGeometry(0.06, 0.48, 0.4)), this.mDark);
        leg.position.set(x + lx, PLATFORM_H + 0.24, 0.6);
        g.add(leg);
      }
    }
    // таблички с названием
    const name = stationName(i);
    const sTex = own(signTexture(name));
    const sMat = own(new THREE.MeshStandardMaterial({ map: sTex, emissive: 0xffffff, emissiveMap: sTex, emissiveIntensity: 0.25, roughness: 0.4 }));
    for (const x of [-60, 60]) {
      const sign = new THREE.Mesh(own(new THREE.BoxGeometry(6.1, 1.0, 0.08)), this.mDark);
      sign.position.set(x, PLATFORM_H + 3.2, 0);
      g.add(sign);
      for (const sz of [-1, 1]) {
        const face = new THREE.Mesh(own(new THREE.PlaneGeometry(6, 0.95)), sMat);
        face.position.set(x, PLATFORM_H + 3.2, sz * 0.045);
        if (sz < 0) face.rotation.y = Math.PI;
        g.add(face);
      }
      for (const lx of [-2.6, 2.6]) {
        const p = new THREE.Mesh(own(new THREE.CylinderGeometry(0.05, 0.05, 3.2, 6)), this.mPole);
        p.position.set(x + lx, PLATFORM_H + 1.6, 0);
        g.add(p);
      }
    }

    // Киоск «СНАРЯГА»
    const kiosk = new THREE.Group();
    const body = new THREE.Mesh(own(new THREE.BoxGeometry(5, 2.7, 2.1)), own(new THREE.MeshStandardMaterial({ color: 0x2b3a2f, roughness: 0.5, metalness: 0.4 })));
    body.position.y = 1.35; body.castShadow = true; body.receiveShadow = true;
    kiosk.add(body);
    const kTex = own(signTexture(TR('СНАРЯГА'), { w: 512, h: 128, bg: '#111', fg: '#ffcc00', font: '900 82px Oswald, Impact, Arial', border: '#ffcc00' }));
    const kMat = own(new THREE.MeshStandardMaterial({ map: kTex, emissive: 0xffffff, emissiveMap: kTex, emissiveIntensity: 1.8 }));
    for (const sz of [-1, 1]) {
      const sg = new THREE.Mesh(own(new THREE.PlaneGeometry(4.2, 0.75)), kMat);
      sg.position.set(0, 2.25, sz * 1.06); if (sz < 0) sg.rotation.y = Math.PI;
      kiosk.add(sg);
      const win = new THREE.Mesh(own(new THREE.PlaneGeometry(3.2, 1.0)), own(new THREE.MeshStandardMaterial({ color: 0x332a1a, emissive: 0xffc070, emissiveIntensity: 0.9, roughness: 0.1, metalness: 0.5 })));
      win.position.set(0, 1.3, sz * 1.06); if (sz < 0) win.rotation.y = Math.PI;
      kiosk.add(win);
    }
    kiosk.position.set(-24, PLATFORM_H, 0);
    kiosk.name = 'kiosk';
    g.add(kiosk);
    const kb = box(X - 24, 0, 2.5, PLATFORM_H + 2.7, 1.05); kb.kiosk = true;
    boxes.push(kb);

    if (kind === 'big') { this.buildTerminal(g, own, boxes, X, name); return { group: g, boxes, kind }; }
    if (kind === 'small') {
      // полустанок: только будка кассы
      const booth = new THREE.Mesh(own(new THREE.BoxGeometry(4, 2.6, 3)), this.mBrick);
      booth.position.set(14, 1.3, 18); booth.castShadow = true; g.add(booth);
      const br = new THREE.Mesh(own(new THREE.BoxGeometry(4.6, 0.25, 3.6)), this.mRoof);
      br.position.set(14, 2.7, 18); g.add(br);
      boxes.push(box(X + 14, 0, 2, 2.6, 1.5, 18));
      return { group: g, boxes, kind };
    }
    // Здание кассы за путём
    const hall = new THREE.Mesh(own(new THREE.BoxGeometry(18, 5, 8)), this.mBrick);
    hall.position.set(10, 2.5, 22);
    hall.castShadow = true; hall.receiveShadow = true;
    g.add(hall);
    const hroof = new THREE.Mesh(own(new THREE.BoxGeometry(19, 0.4, 9)), this.mRoof);
    hroof.position.set(10, 5.2, 22); g.add(hroof);
    for (let x = 3; x <= 17; x += 3.5) {
      const w = new THREE.Mesh(own(new THREE.PlaneGeometry(1.6, 2)), this.mGlass);
      w.position.set(x, 2.8, 17.99); w.rotation.y = Math.PI; g.add(w);
    }
    const ktTex = own(signTexture(TR('КАССЫ'), { w: 512, h: 128 }));
    const kt = new THREE.Mesh(own(new THREE.PlaneGeometry(4, 1)), own(new THREE.MeshStandardMaterial({ map: ktTex, emissive: 0xffffff, emissiveMap: ktTex, emissiveIntensity: 0.4 })));
    kt.position.set(10, 4.3, 17.98); kt.rotation.y = Math.PI; g.add(kt);
    boxes.push(box(X + 10, 0, 9, 5, 4, 22));

    return { group: g, boxes, kind };
  }

  // большой вокзал: здание с башней и часами, пешеходный мост над путями
  buildTerminal(g, own, boxes, X, name) {
    const hall = new THREE.Mesh(own(new THREE.BoxGeometry(56, 9, 12)), this.mBrick);
    hall.position.set(5, 4.5, 26); hall.castShadow = true; hall.receiveShadow = true; g.add(hall);
    const cornice = new THREE.Mesh(own(new THREE.BoxGeometry(57, 0.6, 13)), this.mRoof);
    cornice.position.set(5, 9.2, 26); g.add(cornice);
    for (let x = -20; x <= 30; x += 4) for (const y of [2.6, 6.4]) {
      const w = new THREE.Mesh(own(new THREE.PlaneGeometry(2, 2.4)), this.mGlass);
      w.position.set(x, y, 19.99); w.rotation.y = Math.PI; g.add(w);
    }
    // башня с часами
    const tower = new THREE.Mesh(own(new THREE.BoxGeometry(7, 20, 7)), this.mBrick);
    tower.position.set(5, 10, 26); tower.castShadow = true; g.add(tower);
    const spire = new THREE.Mesh(own(new THREE.ConeGeometry(5.2, 7, 4)), this.mRoof);
    spire.position.set(5, 23.5, 26); spire.rotation.y = Math.PI / 4; g.add(spire);
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const c = cv.getContext('2d');
    c.fillStyle = '#f2ead6'; c.beginPath(); c.arc(64, 64, 60, 0, 7); c.fill();
    c.strokeStyle = '#222'; c.lineWidth = 5; c.stroke();
    for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2; c.fillRect(64 + Math.sin(a) * 48 - 2, 64 - Math.cos(a) * 48 - 2, 5, 5); }
    c.lineWidth = 6; c.beginPath(); c.moveTo(64, 64); c.lineTo(64, 26); c.moveTo(64, 64); c.lineTo(92, 64); c.stroke();
    const ct = own(new THREE.CanvasTexture(cv)); ct.colorSpace = THREE.SRGBColorSpace;
    const clockM = own(new THREE.MeshStandardMaterial({ map: ct, emissive: 0xffffff, emissiveMap: ct, emissiveIntensity: 0.5, transparent: true }));
    const clk = new THREE.Mesh(own(new THREE.CircleGeometry(2.6, 32)), clockM);
    clk.position.set(5, 15, 22.47); clk.rotation.y = Math.PI; g.add(clk);
    const tTex = own(signTexture(TR('ВОКЗАЛ ') + name.toUpperCase(), { w: 1024, h: 128 }));
    const tl = new THREE.Mesh(own(new THREE.PlaneGeometry(20, 2.5)), own(new THREE.MeshStandardMaterial({ map: tTex, emissive: 0xffffff, emissiveMap: tTex, emissiveIntensity: 0.6 })));
    tl.position.set(-14, 8, 19.97); tl.rotation.y = Math.PI; g.add(tl);
    boxes.push(box(X + 5, 0, 28, 9, 6, 26));
    // пешеходный мост над путями (выше проводов)
    const BX = 92, deckY = 9.2;
    const deck = new THREE.Mesh(own(new THREE.BoxGeometry(3.2, 0.35, 40)), this.mConcrete);
    deck.position.set(BX, deckY, 2); deck.castShadow = true; deck.receiveShadow = true; g.add(deck);
    for (const sz of [-1, 1]) {
      const rail = new THREE.Mesh(own(new THREE.BoxGeometry(0.08, 1.2, 40)), this.mSteel);
      rail.position.set(BX + sz * 1.55, deckY + 0.75, 2); g.add(rail);
    }
    const cover = new THREE.Mesh(own(new THREE.BoxGeometry(3.6, 0.15, 40)), this.mRust);
    cover.position.set(BX, deckY + 2.6, 2); g.add(cover);
    for (const z of [-17, 0, 21]) {
      const col = new THREE.Mesh(own(new THREE.BoxGeometry(0.6, deckY, 0.6)), this.mSteel);
      col.position.set(BX, deckY / 2, z); col.castShadow = true; g.add(col);
      boxes.push(box(X + BX, 0, 0.3, deckY, 0.3, z));
    }
    // лестница с моста на платформу
    const stair = new THREE.Mesh(own(new THREE.BoxGeometry(14, 0.3, 2.2)), this.mConcrete);
    stair.position.set(BX - 8.5, PLATFORM_H + (deckY - PLATFORM_H) / 2, 0);
    stair.rotation.z = Math.asin((deckY - PLATFORM_H) / 14);
    stair.position.x = BX - 1.6 - Math.cos(stair.rotation.z) * 7;
    g.add(stair);
    // фонари на мосту
    for (const z of [-12, 2, 16]) {
      const lamp = new THREE.Mesh(own(new THREE.BoxGeometry(0.4, 0.1, 1.2)), this.mLamp);
      lamp.position.set(BX, deckY + 2.5, z); g.add(lamp);
    }
  }
}

export function stationKind(i) {
  const m = ((i % 4) + 4) % 4;
  return m === 0 ? 'big' : m === 2 ? 'small' : 'mid';
}

function box(cx, y0, hx, y1, hz, cz = 0) {
  return { minX: cx - hx, maxX: cx + hx, minY: y0, maxY: y1, minZ: cz - hz, maxZ: cz + hz };
}

function pick(t) { return { map: t.map, roughnessMap: t.roughnessMap, normalMap: t.normalMap }; }

function disposeGroup(g) {
  for (const o of g.userData.owned || []) o.dispose && o.dispose();
  g.traverse((o) => { if (o.isInstancedMesh) o.dispose(); });
}
