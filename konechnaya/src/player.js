import * as THREE from 'three';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const DOWN = new THREE.Vector3(0, -1, 0);
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3();
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();
const _pv = new THREE.Vector3();

// Сужающийся цилиндр со скруглёнными концами — сегмент конечности, растёт вниз от шарнира
function segGeo(len, r0, r1, seg = 12) {
  const pts = [];
  const n = 5;
  for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI / 2; pts.push(new THREE.Vector2(Math.sin(a) * r1, -len - Math.cos(a) * r1 * 0.9)); }
  for (let i = n; i >= 0; i--) { const a = (i / n) * Math.PI / 2; pts.push(new THREE.Vector2(Math.sin(a) * r0, Math.cos(a) * r0 * 0.9)); }
  pts.sort((a, b) => a.y - b.y);
  return new THREE.LatheGeometry(pts, seg);
}

// Модель зацепера: худи с капюшоном, балаклава, рюкзак, джинсы, кроссовки.
// Руки умеют дотягиваться до точки в мире (двухзвенный IK).
export class PlayerModel {
  constructor(scene) {
    this.root = new THREE.Group();
    scene.add(this.root);
    const M = (c, r = 0.8, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
    this.mHoodie = M(0x2a2d31, 0.92);
    this.mHoodie2 = M(0x1c1e21, 0.95);
    this.mPants = M(0x2f3d55, 0.88);
    this.mSkin = M(0xc99b7d, 0.62);
    this.mMask = M(0x121314, 0.95);
    this.mShoe = M(0x1a1a1a, 0.6);
    this.mSole = M(0xe8e6e0, 0.7);
    this.mGlove = M(0x3a3a3a, 0.8);
    this.mPack = M(0x3d4a34, 0.9);
    this.mStrap = M(0x16181a, 0.8);
    this.mHelmet = M(0xe0a400, 0.35, 0.1);
    this.mBoots = M(0xc2a019, 0.5);
    this.mCam = M(0x111111, 0.3, 0.5);
    this.mMetal = M(0xb8bcc2, 0.3, 0.9);
    this.mPad = M(0x101010, 0.5);
    this.mEye = new THREE.MeshStandardMaterial({ color: 0x0b0b0b, roughness: 0.2 });
    const mesh = (g, m, parent, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; parent.add(o); return o; };

    this.body = new THREE.Group(); this.root.add(this.body);
    this.hips = new THREE.Group(); this.hips.position.y = 0.95; this.body.add(this.hips);

    // таз и ремень
    mesh(new THREE.CapsuleGeometry(0.15, 0.1, 4, 12).rotateZ(Math.PI / 2).scale(1, 1, 0.78), this.mPants, this.hips, 0, 0.02, 0);
    mesh(new THREE.CylinderGeometry(0.175, 0.17, 0.05, 16).scale(1, 1, 0.74), this.mStrap, this.hips, 0, 0.1, 0);

    // туловище — силуэт худи через Lathe: узкая талия, широкая грудь, покатые плечи
    this.chest = new THREE.Group(); this.chest.position.y = 0.1; this.hips.add(this.chest);
    const prof = [[0.0, 0], [0.175, 0], [0.18, 0.08], [0.17, 0.18], [0.19, 0.3], [0.205, 0.4], [0.2, 0.47], [0.16, 0.53], [0.08, 0.56], [0.0, 0.565]]
      .map(([r, y]) => new THREE.Vector2(r, y));
    this.torso = mesh(new THREE.LatheGeometry(prof, 20).scale(1.12, 1, 0.66), this.mHoodie, this.chest);
    mesh(new THREE.CylinderGeometry(0.19, 0.2, 0.07, 18).scale(1.12, 1, 0.68), this.mHoodie2, this.chest, 0, 0.02, 0); // резинка снизу
    mesh(new THREE.BoxGeometry(0.24, 0.12, 0.03), this.mHoodie2, this.chest, 0, 0.16, 0.12); // карман-кенгуру
    // шнурки капюшона: висят на шарнире у горла и болтаются на ветру
    this.strings = [-1, 1].map((s) => { const piv = new THREE.Group(); piv.position.set(s * 0.04, 0.5, 0.135); this.chest.add(piv); mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.16, 5), this.mSole, piv, 0, -0.08, 0); return piv; });
    // капюшон, лежащий на спине
    this.hoodBack = mesh(new THREE.TorusGeometry(0.1, 0.045, 8, 16, Math.PI * 1.3).rotateZ(-Math.PI * 0.15).rotateX(Math.PI / 2 - 0.4), this.mHoodie, this.chest, 0, 0.55, -0.05);

    // рюкзак с лямками
    this.pack = mesh(new THREE.BoxGeometry(0.3, 0.4, 0.15), this.mPack, this.chest, 0, 0.3, -0.19);
    mesh(new THREE.BoxGeometry(0.24, 0.14, 0.05), this.mPack, this.chest, 0, 0.18, -0.28);
    mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.3, 12, 1, false, 0, Math.PI).rotateZ(Math.PI / 2).scale(1, 1, 0.5), this.mPack, this.chest, 0, 0.5, -0.19);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.04, 0.46, 0.02), this.mStrap, this.chest, s * 0.11, 0.3, 0.125).rotation.x = -0.08;

    // шея и голова
    this.neck = new THREE.Group(); this.neck.position.y = 0.55; this.chest.add(this.neck);
    mesh(new THREE.CylinderGeometry(0.05, 0.055, 0.1, 10), this.mSkin, this.neck, 0, 0.04, 0);
    this.head = new THREE.Group(); this.head.position.y = 0.17; this.neck.add(this.head);
    mesh(new THREE.SphereGeometry(0.11, 20, 16).scale(0.92, 1.08, 1), this.mSkin, this.head);
    // балаклава: нижняя половина лица и шея
    mesh(new THREE.SphereGeometry(0.113, 20, 12, 0, Math.PI * 2, Math.PI * 0.52, Math.PI * 0.48).scale(0.93, 1.1, 1.02), this.mMask, this.head);
    mesh(new THREE.CylinderGeometry(0.075, 0.065, 0.12, 12), this.mMask, this.head, 0, -0.12, 0);
    for (const s of [-1, 1]) {
      mesh(new THREE.SphereGeometry(0.014, 8, 6), this.mEye, this.head, s * 0.038, 0.01, 0.1);
      mesh(new THREE.BoxGeometry(0.035, 0.008, 0.01), this.mMask, this.head, s * 0.04, 0.035, 0.103).rotation.z = s * -0.15; // брови
    }
    mesh(new THREE.BoxGeometry(0.022, 0.035, 0.03), this.mMask, this.head, 0, -0.02, 0.11); // нос под маской
    // капюшон на голове
    this.hood = mesh(new THREE.SphereGeometry(0.132, 20, 14, -Math.PI * 0.78, Math.PI * 1.56, 0, Math.PI * 0.72).scale(0.98, 1.08, 1.06), this.mHoodie, this.head, 0, 0.012, -0.012);
    this.hood.rotation.y = -Math.PI / 2;
    this.helmet = new THREE.Group(); this.helmet.visible = false; this.head.add(this.helmet);
    mesh(new THREE.SphereGeometry(0.14, 20, 10, 0, Math.PI * 2, 0, Math.PI * 0.5).scale(1, 0.95, 1.08), this.mHelmet, this.helmet, 0, 0.03, 0);
    mesh(new THREE.CylinderGeometry(0.155, 0.155, 0.015, 20).scale(1, 1, 1.12), this.mHelmet, this.helmet, 0, 0.03, 0.01);
    mesh(new THREE.BoxGeometry(0.02, 0.05, 0.25), this.mHelmet, this.helmet, 0, 0.16, 0);
    this.cam = mesh(new THREE.BoxGeometry(0.06, 0.045, 0.07), this.mCam, this.head, 0.0, 0.17, 0.06);
    mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.02, 10).rotateX(Math.PI / 2), this.mMetal, this.cam, 0, 0, 0.04);
    this.cam.visible = false;

    // руки: плечо → локоть → кисть
    this.arms = [];
    for (const s of [-1, 1]) {
      const up = new THREE.Group(); up.position.set(s * 0.215, 0.47, 0); this.chest.add(up);
      mesh(new THREE.SphereGeometry(0.075, 12, 10), this.mHoodie, up).scale.set(1, 0.9, 0.9);
      mesh(segGeo(0.27, 0.068, 0.056), this.mHoodie, up);
      const lo = new THREE.Group(); lo.position.y = -0.28; up.add(lo);
      mesh(segGeo(0.23, 0.056, 0.045), this.mHoodie, lo);
      mesh(new THREE.CylinderGeometry(0.047, 0.047, 0.035, 10), this.mHoodie2, lo, 0, -0.22, 0); // манжета
      const hand = new THREE.Group(); hand.position.y = -0.255; lo.add(hand);
      const palm = mesh(new THREE.BoxGeometry(0.075, 0.09, 0.035), this.mSkin, hand, 0, -0.04, 0);
      const fing = mesh(new THREE.BoxGeometry(0.072, 0.06, 0.03), this.mSkin, hand, 0, -0.1, 0.012); fing.rotation.x = 0.5;
      const thumb = mesh(new THREE.CapsuleGeometry(0.014, 0.035, 3, 6), this.mSkin, hand, -s * 0.042, -0.04, 0.02); thumb.rotation.z = -s * 0.6;
      this.arms.push({ up, lo, hand, parts: [palm, fing, thumb], L1: 0.28, L2: 0.32, s, w: 0 });
    }

    // ноги
    this.legs = [];
    for (const s of [-1, 1]) {
      const thigh = new THREE.Group(); thigh.position.set(s * 0.1, 0, 0); this.hips.add(thigh);
      mesh(segGeo(0.4, 0.088, 0.068), this.mPants, thigh);
      const shin = new THREE.Group(); shin.position.y = -0.42; thigh.add(shin);
      mesh(segGeo(0.4, 0.068, 0.052), this.mPants, shin);
      const pad = mesh(new THREE.SphereGeometry(0.07, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.55).rotateX(Math.PI / 2).scale(0.9, 1.2, 0.7), this.mPad, shin, 0, 0.0, 0.045);
      pad.visible = false;
      const shoe = new THREE.Group(); shoe.position.y = -0.44; shin.add(shoe);
      const upper = mesh(new THREE.CapsuleGeometry(0.05, 0.16, 4, 10).rotateX(Math.PI / 2).scale(1.05, 0.85, 1), this.mShoe, shoe, 0, -0.005, 0.045);
      const sole = mesh(new THREE.BoxGeometry(0.105, 0.03, 0.27), this.mSole, shoe, 0, -0.045, 0.045);
      this.legs.push({ thigh, shin, shoe, upper, sole, pad });
    }
    // снаряжение на поясе
    this.chalk = mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.09, 10), M(0x8a2b2b, 0.9), this.hips, -0.15, 0.03, -0.13); this.chalk.visible = false;
    this.hook = mesh(new THREE.TorusGeometry(0.04, 0.008, 6, 14).scale(0.7, 1.2, 1), this.mMetal, this.hips, 0.17, 0.0, 0.05); this.hook.visible = false;

    // совместимость с рэгдоллом: материал обуви берётся из legs[i].shoe.material
    for (const l of this.legs) l.shoe.material = this.mShoe;
    for (const a of this.arms) a.hand.material = this.mSkin;
    this.phase = 0;
    this.lean = 0;
  }

  equip(owned) {
    this.helmet.visible = owned.has('helmet');
    this.hood.visible = !owned.has('helmet');
    this.cam.visible = owned.has('camera') || owned.has('camera2');
    const gl = owned.has('gloves') || owned.has('gloves2');
    for (const a of this.arms) { a.hand.material = gl ? this.mGlove : this.mSkin; for (const p of a.parts) p.material = a.hand.material; }
    this.mGlove.color.set(owned.has('gloves2') ? 0x3b3f2a : 0x3a3a3a);
    const coat = owned.has('jacket'); // ватник — грязно-зелёный, без него старая серая куртка
    this.mHoodie.color.set(coat ? 0x3f4634 : 0x3a3631);
    this.mHoodie.roughness = 0.95;
    this.mHoodie2.color.set(coat ? 0x30362a : 0x2a2723);
    const boots = owned.has('boots') || owned.has('suit');
    for (const l of this.legs) {
      l.shoe.material = boots ? this.mBoots : this.mShoe;
      l.upper.material = l.shoe.material;
      l.upper.scale.set(1, boots ? 1.4 : 1, 1);
      l.pad.visible = owned.has('pads');
    }
    this.mSole.color.set(owned.has('sneakers') && !boots ? 0xff5a1f : 0xe8e6e0);
    if (owned.has('sneakers') && !boots) this.mShoe.color.set(0x2b2f6b); else this.mShoe.color.set(0x1a1a1a);
    this.mPants.color.set(owned.has('suit') ? 0x4f5a30 : 0x2f3d55);
    this.chalk.visible = owned.has('chalk');
    this.hook.visible = owned.has('hook');
  }

  // двухзвенный IK: тянем руку a к мировой точке target, локоть уводим к pole (в локали груди)
  reach(a, target, k) {
    const parent = a.up.parent;
    parent.updateMatrixWorld(true);
    _m.copy(parent.matrixWorld).invert();
    const t = _v1.copy(target).applyMatrix4(_m);           // цель в локали груди
    const sh = a.up.position;
    const d = _v2.subVectors(t, sh);
    const L1 = a.L1, L2 = a.L2;
    const dist = clamp(d.length(), 0.08, L1 + L2 - 0.002);
    d.normalize();
    const pole = _v3.set(a.s * 0.6, -0.6, -0.5).normalize();
    const axis = _v4.crossVectors(d, pole);
    if (axis.lengthSq() < 1e-5) axis.set(1, 0, 0); axis.normalize();
    const cosA = clamp((L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist), -1, 1);
    const upDir = d.clone().applyAxisAngle(axis, -Math.acos(cosA));
    if (upDir.dot(pole) < d.dot(pole)) upDir.copy(d).applyAxisAngle(axis, Math.acos(cosA));
    _q1.setFromUnitVectors(DOWN, upDir);
    a.up.quaternion.slerp(_q1, k);
    const elbow = upDir.multiplyScalar(L1).add(sh);
    const loDir = t.sub(elbow).normalize().applyQuaternion(_q2.copy(a.up.quaternion).invert());
    _q1.setFromUnitVectors(DOWN, loDir);
    a.lo.quaternion.slerp(_q1, k);
  }

  update(dt, st) {
    const { pos, yaw, speed, crouch, mode, air, side, windLean } = st;
    // ветер: капюшон на спине хлопает, шнурки и капюшон на голове треплет — сильнее на скорости
    const wind = Math.min(1, (st.wind || 0) / 45);
    this.flapT = (this.flapT || 0) + dt * (6 + wind * 22);
    const f1 = Math.sin(this.flapT) * 0.5 + Math.sin(this.flapT * 2.3 + 1) * 0.3;
    this.hoodBack.rotation.x = -wind * 0.55 + f1 * wind * 0.22;
    this.hoodBack.scale.set(1, 1 + wind * 0.08 * (1 + f1), 1);
    this.hood.rotation.x = f1 * wind * 0.07;
    this.strings.forEach((s, i) => { s.rotation.x = -wind * 1.1 + Math.sin(this.flapT * 1.3 + i * 2) * (0.08 + wind * 0.35); s.rotation.z = Math.sin(this.flapT * 0.9 + i) * (0.05 + wind * 0.25); });
    this.root.position.copy(pos);
    this.body.rotation.y = yaw;
    const L = this.legs, A = this.arms;
    const k = Math.min(1, dt * 12);
    const set = (o, x, z = 0) => { o.rotation.x += (x - o.rotation.x) * k; o.rotation.y += (0 - o.rotation.y) * k; o.rotation.z += (z - o.rotation.z) * k; };
    let hipY = 0.95, lean = 0;
    if (mode === 'hang' || mode === 'climb') {
      // висит: ноги на подножке, колени согнуты, тело отклонено от вагона
      lean = -0.22 + Math.sin(this.phase * 0.5) * 0.04;
      this.phase += dt * 3;
      set(L[0].thigh, -0.35); set(L[1].thigh, 0.2); set(L[0].shin, 0.55); set(L[1].shin, 0.25);
      if (mode === 'climb') { set(L[0].thigh, -1.3); set(L[0].shin, 1.7); lean = 0.3; }
    } else if (air) {
      set(L[0].thigh, -0.9); set(L[1].thigh, 0.2); set(L[0].shin, 1.2); set(L[1].shin, 0.5);
    } else {
      this.phase += dt * speed * 2.4;
      const sw = Math.sin(this.phase) * Math.min(1, speed / 3) * (crouch ? 0.5 : 0.75);
      if (crouch) {
        hipY = 0.52; lean = 0.55;
        set(L[0].thigh, -1.5 + sw); set(L[1].thigh, -1.5 - sw);
        set(L[0].shin, 2.0); set(L[1].shin, 2.0);
      } else {
        set(L[0].thigh, sw); set(L[1].thigh, -sw);
        set(L[0].shin, Math.max(0, -sw) * 1.2 + 0.05); set(L[1].shin, Math.max(0, sw) * 1.2 + 0.05);
        lean = Math.min(0.25, speed * 0.03) + (windLean || 0);
      }
      hipY += Math.abs(Math.cos(this.phase)) * 0.03 * Math.min(1, speed / 3);
      this.armSwing = sw;
    }
    for (const l of L) set(l.shoe, -l.thigh.rotation.x - l.shin.rotation.x * 0.6 + (mode === 'walk' && !air ? 0 : 0.3));
    this.hips.position.y += (hipY - this.hips.position.y) * k;
    this.lean += (lean - this.lean) * k;
    this.hips.rotation.x = this.lean;
    this.hips.rotation.z = mode === 'hang' ? side * 0.12 : 0;
    this.neck.rotation.x = -this.lean * 0.6 + (st.look || 0) * 0.5;

    // руки: если есть цель — IK, иначе обычная анимация
    const targets = st.hands || [];
    this.root.updateMatrixWorld(true);
    A.forEach((a, i) => {
      let tg = targets[1 - i]; // руки в игре: 0 — левая, 1 — правая; у модели правая рука с -x
      if (!tg && this.phoneArm === i) {
        // телефон: кисть перед лицом, чуть к своей стороне
        this.head.getWorldPosition(_pv);
        const sy = Math.sin(yaw), cy = Math.cos(yaw);
        tg = _pv.set(_pv.x + sy * 0.3 - cy * a.s * 0.06, _pv.y - 0.2, _pv.z + cy * 0.3 + sy * a.s * 0.06);
      }
      if (tg) {
        a.w = Math.min(1, a.w + dt * 8);
        this.reach(a, tg, Math.min(1, dt * 16));
        set(a.hand, 0.2);
      } else {
        a.w = Math.max(0, a.w - dt * 6);
        const sw = this.armSwing || 0;
        if (air && mode === 'walk') { set(a.up, -1.3, a.s * -0.45); set(a.lo, -0.5); }
        else if (mode === 'walk' && crouch) { set(a.up, -0.9, a.s * -0.3); set(a.lo, -0.6); }
        else if (mode === 'walk') { set(a.up, (a.s > 0 ? sw : -sw) * 0.9, a.s * -0.08); set(a.lo, -0.3 - Math.abs(sw) * 0.4); }
        else { set(a.up, -0.4, a.s * -0.2); set(a.lo, -0.5); }
        set(a.hand, 0);
      }
    });
  }
}
