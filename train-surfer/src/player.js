import * as THREE from 'three';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// Модель зацепера с простой процедурной анимацией
export class PlayerModel {
  constructor(scene) {
    this.root = new THREE.Group();
    scene.add(this.root);
    const M = (c, r = 0.8, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
    this.mHoodie = M(0x24272b, 0.9);
    this.mPants = M(0x2e3a4f, 0.85);
    this.mSkin = M(0xc99b7d, 0.6);
    this.mShoe = M(0x151515, 0.6);
    this.mGlove = M(0x3a3a3a, 0.8);
    this.mPack = M(0x3d4a34, 0.9);
    this.mHelmet = M(0xe0a400, 0.35, 0.1);
    this.mBoots = M(0xc2a019, 0.5);
    this.mCam = M(0x111111, 0.3, 0.5);

    const cap = (r, h, mat) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, h, 4, 10), mat); m.castShadow = true; return m; };
    this.body = new THREE.Group(); // поворачивается целиком
    this.root.add(this.body);
    this.hips = new THREE.Group(); this.hips.position.y = 0.92; this.body.add(this.hips);

    this.torso = cap(0.2, 0.38, this.mHoodie); this.torso.position.y = 0.33; this.torso.scale.set(1.1, 1, 0.75);
    this.hips.add(this.torso);
    this.pack = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.42, 0.16), this.mPack); this.pack.position.set(0, 0.38, -0.2); this.pack.castShadow = true;
    this.hips.add(this.pack);
    this.neck = new THREE.Group(); this.neck.position.y = 0.66; this.hips.add(this.neck);
    this.head = new THREE.Mesh(new THREE.SphereGeometry(0.12, 16, 12), this.mSkin); this.head.position.y = 0.12; this.head.castShadow = true;
    this.neck.add(this.head);
    this.hood = new THREE.Mesh(new THREE.SphereGeometry(0.14, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.62), this.mHoodie);
    this.hood.position.set(0, 0.13, -0.015); this.hood.rotation.x = -0.35; this.neck.add(this.hood);
    this.helmet = new THREE.Mesh(new THREE.SphereGeometry(0.15, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), this.mHelmet);
    this.helmet.position.set(0, 0.15, 0); this.helmet.visible = false; this.neck.add(this.helmet);
    this.cam = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.08), this.mCam);
    this.cam.position.set(0, 0.3, 0.02); this.cam.visible = false; this.neck.add(this.cam);

    const limb = (len, mat, r) => {
      const g = new THREE.Group();
      const m = cap(r, len, mat); m.position.y = -len / 2 - r * 0.3; g.add(m);
      return g;
    };
    this.legs = [];
    for (const s of [-1, 1]) {
      const thigh = limb(0.36, this.mPants, 0.085); thigh.position.set(s * 0.11, 0, 0);
      const shin = limb(0.36, this.mPants, 0.075); shin.position.y = -0.46; thigh.add(shin);
      const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.08, 0.26), this.mShoe); shoe.position.set(0, -0.44, 0.05); shoe.castShadow = true; shin.add(shoe);
      this.hips.add(thigh);
      this.legs.push({ thigh, shin, shoe });
    }
    this.arms = [];
    for (const s of [-1, 1]) {
      const up = limb(0.26, this.mHoodie, 0.07); up.position.set(s * 0.27, 0.56, 0);
      const lo = limb(0.24, this.mHoodie, 0.06); lo.position.y = -0.36; up.add(lo);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 8), this.mSkin); hand.position.y = -0.34; lo.add(hand);
      this.hips.add(up);
      this.arms.push({ up, lo, hand });
    }
    this.phase = 0;
    this.lean = 0;
  }

  equip(owned) {
    this.helmet.visible = owned.has('helmet');
    this.hood.visible = !owned.has('helmet');
    this.cam.visible = owned.has('camera') || owned.has('camera2');
    const gl = owned.has('gloves') || owned.has('gloves2');
    for (const a of this.arms) a.hand.material = gl ? this.mGlove : this.mSkin;
    this.mHoodie.color.set(owned.has('raincoat') ? 0xd9a50f : 0x24272b);
    this.mHoodie.roughness = owned.has('raincoat') ? 0.35 : 0.9;
    for (const l of this.legs) l.shoe.material = owned.has('boots') || owned.has('suit') ? this.mBoots : this.mShoe;
    this.mPants.color.set(owned.has('suit') ? 0x4f5a30 : 0x2e3a4f);
  }

  update(dt, st) {
    const { pos, yaw, speed, crouch, mode, air, side, windLean } = st;
    this.root.position.copy(pos);
    this.body.rotation.y = yaw;
    const L = this.legs, A = this.arms;
    const k = Math.min(1, dt * 12);
    const set = (o, x, z = 0) => { o.rotation.x += (x - o.rotation.x) * k; o.rotation.z += (z - o.rotation.z) * k; };
    let hipY = 0.92, lean = 0;
    if (mode === 'hang' || mode === 'climb') {
      // висит на поручне: руки вверх, тело отклонено
      hipY = 0.92;
      set(A[0].up, -2.7, 0.15); set(A[1].up, -2.9, -0.15);
      set(A[0].lo, -0.25); set(A[1].lo, -0.15);
      set(L[0].thigh, -0.25); set(L[1].thigh, 0.35); set(L[0].shin, 0.4); set(L[1].shin, 0.1);
      lean = -0.18 + Math.sin(this.phase * 0.5) * 0.04;
      this.phase += dt * 3;
      if (mode === 'climb') { hipY = 0.92 + st.climbT * 3.0; set(L[0].thigh, -1.2); set(L[0].shin, 1.6); }
    } else if (air) {
      set(A[0].up, -1.4, 0.4); set(A[1].up, -1.2, -0.4);
      set(L[0].thigh, -0.9); set(L[1].thigh, 0.2); set(L[0].shin, 1.2); set(L[1].shin, 0.5);
      set(A[0].lo, -0.5); set(A[1].lo, -0.5);
    } else {
      this.phase += dt * speed * 2.4;
      const sw = Math.sin(this.phase) * Math.min(1, speed / 3) * (crouch ? 0.5 : 0.75);
      if (crouch) {
        hipY = 0.5; lean = 0.55;
        set(L[0].thigh, -1.5 + sw); set(L[1].thigh, -1.5 - sw);
        set(L[0].shin, 2.0); set(L[1].shin, 2.0);
        set(A[0].up, -0.9, 0.3); set(A[1].up, -0.9, -0.3);
        set(A[0].lo, -0.6); set(A[1].lo, -0.6);
      } else {
        set(L[0].thigh, sw); set(L[1].thigh, -sw);
        set(L[0].shin, Math.max(0, -sw) * 1.2 + 0.05); set(L[1].shin, Math.max(0, sw) * 1.2 + 0.05);
        set(A[0].up, -sw * 0.9, 0.08); set(A[1].up, sw * 0.9, -0.08);
        set(A[0].lo, -0.3 - Math.abs(sw) * 0.4); set(A[1].lo, -0.3 - Math.abs(sw) * 0.4);
        lean = Math.min(0.25, speed * 0.03) + (windLean || 0);
      }
      hipY += Math.abs(Math.cos(this.phase)) * 0.03 * Math.min(1, speed / 3);
    }
    if (st.reach != null && mode === 'walk') {
      // тянется рукой туда, куда смотрит
      set(A[1].up, clamp(-(Math.PI / 2 + st.reach) - this.lean, -3.05, -0.3), -0.12);
      set(A[1].lo, 0);
    }
    this.hips.position.y += (hipY - this.hips.position.y) * k;
    this.lean += (lean - this.lean) * k;
    this.hips.rotation.x = this.lean;
    this.hips.rotation.z = mode === 'hang' ? side * 0.25 : 0;
  }
}
