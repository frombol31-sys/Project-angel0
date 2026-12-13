// Neon Bay — игровая логика: персонажи, машины, ИИ, оружие, полиция, задания, интерфейс.
import {
  THREE, scene, camera, renderer, composer, canvas, rand, randi, pick, clamp, lerp, wrapA, lerpA, $,
  emit, tracer, fireball, updateFX, muzzleLight, keys, mouse, AU, audioInit, sfx, sfxAt, engineSound,
  musicOn, STATIONS, skyFollow, sunFollow, isTouch,
} from './core.js';
import {
  N, B, HR, SIZE, LAND, BEACH_X0, districtOf, groundH, resolveCircle, insideSolid, rayWorld, rayAABB,
  buildWorld, blockAt, cornerPos, mapCanvas, HOSP_SPAWN,
} from './world.js';

try { await Promise.race([document.fonts.load('84px "Russo One"'), new Promise((r) => setTimeout(r, 2500))]); } catch (e) { /* шрифт не обязателен */ }
buildWorld();

const V = new THREE.Vector3(), V2 = new THREE.Vector3(), CAMF = new THREE.Vector3();
let time = 0;

// =====================================================================
// Модели людей
// =====================================================================
const HG = {
  leg: new THREE.BoxGeometry(0.2, 0.9, 0.22).translate(0, -0.45, 0),
  torso: new THREE.BoxGeometry(0.54, 0.64, 0.3),
  sleeve: new THREE.BoxGeometry(0.16, 0.3, 0.18).translate(0, -0.13, 0),
  fore: new THREE.BoxGeometry(0.13, 0.4, 0.14).translate(0, -0.46, 0),
  head: new THREE.BoxGeometry(0.3, 0.32, 0.3),
  hair: new THREE.BoxGeometry(0.33, 0.1, 0.33),
  cap: new THREE.BoxGeometry(0.34, 0.1, 0.44),
};
const lamC = new Map();
const lam = (h) => { let m = lamC.get(h); if (!m) lamC.set(h, (m = new THREE.MeshLambertMaterial({ color: h }))); return m; };

function makeHuman(o) {
  const g = new THREE.Group(), body = new THREE.Group();
  g.add(body);
  const mk = (geo, mat, x, y, z, parent = body) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; };
  const piv = (x, y, z) => { const p = new THREE.Group(); p.position.set(x, y, z); body.add(p); return p; };
  const shirt = o.shirtMat || lam(o.shirt);
  const legL = piv(-0.13, 0.92, 0), legR = piv(0.13, 0.92, 0);
  mk(HG.leg, lam(o.pants), 0, 0, 0, legL); mk(HG.leg, lam(o.pants), 0, 0, 0, legR);
  mk(HG.torso, shirt, 0, 1.24, 0).castShadow = true;
  const armL = piv(-0.35, 1.52, 0), armR = piv(0.35, 1.52, 0);
  for (const a of [armL, armR]) { mk(HG.sleeve, shirt, 0, 0, 0, a); mk(HG.fore, lam(o.skin), 0, 0, 0, a); }
  mk(HG.head, lam(o.skin), 0, 1.74, 0).castShadow = true;
  mk(o.cap ? HG.cap : HG.hair, lam(o.hair), 0, 1.94, o.cap ? 0.05 : 0);
  const gun = new THREE.Group(); gun.position.set(0, -0.62, 0.02); armR.add(gun);
  return { g, body, legL, legR, armL, armR, gun, phase: Math.random() * 6, wid: 0 };
}

// Оружие в руке: коробки [ширина, длина вдоль руки, глубина, x, y, z]
const GUNS = {
  1: { c: '#24262c', p: [[0.07, 0.3, 0.11, 0, -0.1, 0.02], [0.06, 0.08, 0.17, 0, 0.02, -0.07]] },
  2: { c: '#1d1f25', p: [[0.08, 0.42, 0.13, 0, -0.15, 0.02], [0.05, 0.08, 0.26, 0, -0.02, -0.12], [0.04, 0.2, 0.05, 0, -0.1, 0.1]] },
  3: { c: '#3b2a1e', p: [[0.08, 0.86, 0.1, 0, -0.3, 0.03], [0.09, 0.3, 0.13, 0, 0.2, -0.03], [0.06, 0.5, 0.06, 0, -0.35, -0.06]] },
  4: { c: '#2a2d24', p: [[0.08, 0.8, 0.12, 0, -0.28, 0.03], [0.07, 0.1, 0.3, 0, -0.06, -0.12], [0.08, 0.3, 0.14, 0, 0.22, 0]] },
  5: { c: '#4d5a32', p: [[0.17, 1.2, 0.17, 0, -0.2, 0.08], [0.06, 0.1, 0.2, 0, 0.0, -0.07]] },
};
function fillGun(group, wid) {
  while (group.children.length) group.remove(group.children[0]);
  const d = GUNS[wid]; if (!d) return;
  for (const [w, l, dd, x, y, z] of d.p) { const m = new THREE.Mesh(BOX, lam(d.c)); m.scale.set(w, l, dd); m.position.set(x, y, z); group.add(m); }
}
function setGun(h, wid) { h.wid = wid; fillGun(h.gun, wid); }
const TWO_HANDED = new Set([3, 4, 5]);

function animHuman(h, speed, dt, aiming, punchT = 0) {
  if (speed > 0.1) h.phase += dt * (2.2 + speed * 1.6);
  const amp = Math.min(speed / 5, 1) * 0.75, s = Math.sin(h.phase) * amp;
  h.legL.rotation.x = s; h.legR.rotation.x = -s;
  h.armL.rotation.x = -s * 0.8; h.armR.rotation.x = s * 0.8;
  h.armL.rotation.z = 0; h.armR.rotation.z = 0;
  if (aiming) {
    h.armR.rotation.x = -Math.PI / 2;
    if (TWO_HANDED.has(h.wid)) { h.armL.rotation.x = -1.35; h.armL.rotation.z = -0.5; }
  }
  if (punchT > 0) h.armR.rotation.x = -Math.PI / 2 * Math.sin((punchT / 0.25) * Math.PI);
  h.body.position.y = speed > 3 ? Math.abs(Math.sin(h.phase)) * 0.06 : 0;
}

// Рубашка героя: тропический принт
const shirtTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d');
  g.fillStyle = '#16b8aa'; g.fillRect(0, 0, 64, 64);
  for (let i = 0; i < 14; i++) {
    g.fillStyle = pick(['#ff6fae', '#ffe066', '#ffffff', '#ff9a4d']);
    const x = rand(0, 64), y = rand(0, 64);
    for (let k = 0; k < 5; k++) { g.beginPath(); g.arc(x + Math.cos(k * 1.256) * 3, y + Math.sin(k * 1.256) * 3, 2.4, 0, 7); g.fill(); }
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter;
  return t;
})();
const playerShirt = new THREE.MeshLambertMaterial({ map: shirtTex });

// =====================================================================
// Машины
// =====================================================================
const BOX = new THREE.BoxGeometry(1, 1, 1);
const CAR_T = {
  sedan: { L: 4.5, W: 1.95, H: 0.62, cab: 0.52, max: 36, acc: 15, hp: 100, grip: 7, name: 'Бриз' },
  sport: { L: 4.4, W: 2.0, H: 0.5, cab: 0.42, max: 54, acc: 25, hp: 90, grip: 8.5, name: 'Скат' },
  van: { L: 5.2, W: 2.2, H: 1.35, cab: 0.45, max: 28, acc: 11, hp: 150, grip: 6, name: 'Пеликан' },
  taxi: { L: 4.5, W: 1.95, H: 0.62, cab: 0.52, max: 38, acc: 16, hp: 100, grip: 7, name: 'Такси' },
  police: { L: 4.7, W: 2.0, H: 0.62, cab: 0.52, max: 47, acc: 22, hp: 160, grip: 8.5, name: 'Патруль' },
};
const CAR_COLORS = ['#ff7eb6', '#6ee7c5', '#f4f4f4', '#3ec7e0', '#ffe066', '#b28dff', '#e8434b', '#ff9f5a', '#2b2d42', '#7bd389'];
const carMatC = new Map();
const carMat = (h) => { let m = carMatC.get(h); if (!m) carMatC.set(h, (m = new THREE.MeshStandardMaterial({ color: h, metalness: 0.45, roughness: 0.32 }))); return m; };
const glassMat = new THREE.MeshStandardMaterial({ color: '#1b2440', metalness: 0.7, roughness: 0.12, transparent: true, opacity: 0.72 });
const darkMat = lam('#1d1d22'), tireMat = lam('#141414'), rimMat = lam('#cfcfd6'), charMat = lam('#1b1716');
const headMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 2.8, 2.2) });
const tailMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.5, 0.15, 0.2) });
const taxiMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.0, 0.4) });
const sirenR = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 0.1, 0.1) });
const sirenB = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.1, 0.3, 3) });
const wheelGeo = new THREE.CylinderGeometry(0.38, 0.38, 0.3, 14).rotateZ(Math.PI / 2);
const rimGeo = new THREE.CylinderGeometry(0.2, 0.2, 0.32, 8).rotateZ(Math.PI / 2);

function bx(parent, mat, w, h, d, x, y, z) { const m = new THREE.Mesh(BOX, mat); m.scale.set(w, h, d); m.position.set(x, y, z); parent.add(m); return m; }

function makeCarMesh(type, color) {
  const t = CAR_T[type], g = new THREE.Group(), body = new THREE.Group();
  g.add(body); body.position.y = -0.7;
  const bm = carMat(type === 'police' ? '#f4f4f4' : type === 'taxi' ? '#ffd23f' : color);
  const y0 = 0.32;
  bx(body, bm, t.W, t.H, t.L, 0, y0 + t.H / 2, 0).castShadow = true;
  let roofY = y0 + t.H, cz = 0;
  if (type === 'police') bx(body, carMat('#15171f'), t.W + 0.02, t.H * 0.5, t.L * 0.46, 0, y0 + t.H * 0.55, 0);
  if (type === 'taxi') bx(body, darkMat, t.W + 0.02, 0.1, t.L * 0.9, 0, y0 + t.H * 0.75, 0);
  if (type === 'van') {
    bx(body, glassMat, t.W * 0.92, 0.55, 0.1, 0, y0 + t.H - 0.38, t.L / 2 + 0.01);
    bx(body, glassMat, t.W + 0.02, 0.45, 1.1, 0, y0 + t.H - 0.38, t.L / 2 - 0.85);
    bx(body, carMat('#f4f4f4'), t.W + 0.02, 0.18, t.L * 0.98, 0, y0 + 0.5, 0);
  } else {
    const cl = t.L * (type === 'sport' ? 0.4 : 0.5); cz = type === 'sport' ? -0.35 : -0.15;
    bx(body, glassMat, t.W * 0.86, t.cab, cl, 0, y0 + t.H + t.cab / 2, cz);
    bx(body, bm, t.W * 0.88, 0.07, cl * 0.92, 0, y0 + t.H + t.cab + 0.03, cz).castShadow = true;
    roofY = y0 + t.H + t.cab + 0.07;
    if (type === 'sport') bx(body, darkMat, t.W * 0.9, 0.06, 0.4, 0, y0 + t.H + 0.25, -t.L / 2 + 0.25);
  }
  bx(body, darkMat, t.W + 0.05, 0.22, 0.2, 0, y0 + 0.12, t.L / 2 + 0.02);
  bx(body, darkMat, t.W + 0.05, 0.22, 0.2, 0, y0 + 0.12, -t.L / 2 - 0.02);
  for (const s of [-1, 1]) {
    bx(body, headMat, 0.42, 0.14, 0.06, s * t.W * 0.32, y0 + t.H * 0.62, t.L / 2 + 0.01);
    bx(body, tailMat, 0.4, 0.12, 0.06, s * t.W * 0.32, y0 + t.H * 0.62, -t.L / 2 - 0.01);
  }
  if (type === 'taxi') bx(body, taxiMat, 0.7, 0.22, 0.3, 0, roofY + 0.11, cz);
  if (type === 'police') { bx(body, sirenR, 0.55, 0.16, 0.3, 0.3, roofY + 0.08, cz); bx(body, sirenB, 0.55, 0.16, 0.3, -0.3, roofY + 0.08, cz); }
  const wheels = [];
  for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) {
    const pivot = new THREE.Group(); pivot.position.set(sx * (t.W / 2 - 0.12), 0.38, sz * t.L * 0.32);
    const spin = new THREE.Group(); pivot.add(spin);
    spin.add(new THREE.Mesh(wheelGeo, tireMat), new THREE.Mesh(rimGeo, rimMat));
    body.add(pivot); wheels.push({ pivot, spin, front: sz > 0 });
  }
  // водитель (виден сквозь стекло)
  const driver = new THREE.Group();
  const dShirt = bx(driver, lam('#fff'), 0.46, 0.5, 0.26, 0, 0, 0);
  bx(driver, lam('#d9a47f'), 0.26, 0.28, 0.26, 0, 0.42, 0);
  driver.position.set(t.W * 0.22, y0 + t.H + 0.12, cz + 0.05);
  driver.visible = false; body.add(driver);
  return { g, body, wheels, driver, dShirt };
}

const cars = [];
const PARKED = { th: 0, st: 0, hb: true };
class Car {
  constructor(type, x, z, heading, color = pick(CAR_COLORS)) {
    this.type = type; this.t = CAR_T[type]; this.color = color;
    this.x = x; this.z = z; this.heading = heading; this.y = groundH(x, z);
    this.vx = 0; this.vz = 0; this.vy = 0; this.sp = 0; this.steer = 0;
    this.hp = this.t.hp; this.dead = false; this.fireT = -1; this.deadT = 0;
    this.rollX = 0; this.rollZ = 0; this.rvx = 0; this.rvz = 0; this.wspin = 0; this.smokeT = 0; this.upsideT = 0;
    this.driver = null; this.ai = { mode: 'parked' }; this.important = false; this.hornT = 0;
    this.m = makeCarMesh(type, color); scene.add(this.m.g);
    cars.push(this);
    this.sync(0);
  }
  get fx() { return Math.sin(this.heading); }
  get fz() { return Math.cos(this.heading); }
  setDriver(kind, shirt) {
    this.driver = kind; this.m.driver.visible = !!kind;
    if (kind === 'player') this.m.dShirt.material = playerShirt;
    else if (shirt) { this.m.dShirt.material = lam(shirt); this.driverShirt = shirt; }
  }
  upright() { return Math.cos(this.rollX) > 0.5 && Math.cos(this.rollZ) > 0.5; }
  update(dt, c) {
    const t = this.t;
    let fx = this.fx, fz = this.fz;
    let sp = this.vx * fx + this.vz * fz, lat = -this.vx * fz + this.vz * fx;
    const gh = groundH(this.x, this.z), onG = this.y <= gh + 0.06;
    if (onG && !this.dead && this.upright()) {
      if (c.th > 0) sp += (sp < -0.5 ? t.acc * 2.4 : t.acc * (1 - Math.max(0, sp) / t.max * 0.55)) * c.th * dt;
      else if (c.th < 0) sp -= (sp > 0.5 ? t.acc * 2.4 : t.acc * 0.7) * -c.th * dt;
      else sp -= sp * 0.45 * dt + Math.sign(sp) * Math.min(Math.abs(sp), 1.2 * dt);
      if (c.hb) sp -= sp * 1.4 * dt;
      sp = clamp(sp, -13, t.max);
      const sf = 1 / (1 + Math.abs(sp) * 0.05);
      this.steer = lerp(this.steer, c.st * 0.6 * sf, Math.min(1, dt * 7));
      this.heading += (sp / 2.7) * Math.tan(this.steer) * dt * (c.hb ? 1.4 : 1);
      lat -= lat * Math.min(1, (c.hb ? 0.9 : t.grip) * dt);
    } else if (onG) { sp -= sp * 2.5 * dt; lat -= lat * Math.min(1, 4 * dt); }
    fx = this.fx; fz = this.fz;
    this.sp = sp;
    this.vx = fx * sp - fz * lat; this.vz = fz * sp + fx * lat;
    this.x += this.vx * dt; this.z += this.vz * dt;

    // столкновения со зданиями: два круга вдоль корпуса
    const r = t.W * 0.5, off = t.L * 0.5 - r;
    let nx = 0, nz = 0, hit = false;
    for (const k of [1, -1]) {
      const o = { x: this.x + fx * off * k, z: this.z + fz * off * k }, bx0 = o.x, bz0 = o.z;
      if (resolveCircle(o, r)) { hit = true; const dx = o.x - bx0, dz = o.z - bz0; this.x += dx; this.z += dz; nx += dx; nz += dz; }
    }
    if (hit) {
      const nl = Math.hypot(nx, nz);
      if (nl > 1e-6) {
        nx /= nl; nz /= nl;
        const vn = this.vx * nx + this.vz * nz;
        if (vn < 0) {
          this.vx -= nx * vn * 1.35; this.vz -= nz * vn * 1.35;
          if (-vn > 7) {
            this.damage(-vn * 1.1, false);
            sfxAt('crash', this.x, this.z, Math.min(1, -vn / 25));
            if (this.driver === 'player') shake(Math.min(0.8, -vn / 25));
            for (let i = 0; i < 6; i++) emit(this.x + fx * t.L * 0.5, this.y + 0.7, this.z + fz * t.L * 0.5, rand(-3, 3), rand(1, 4), rand(-3, 3), 0.3, 0.08, 3, 2.2, 1, 1, 9, 1);
          }
        }
      }
    }
    // вертикаль и кувырки
    if (this.y > gh + 0.02 || this.vy > 0) {
      this.vy -= 22 * dt; this.y += this.vy * dt;
      if (this.y <= gh) { this.y = gh; this.vy = this.vy < -5 ? -this.vy * 0.25 : 0; }
    } else this.y = lerp(this.y, gh, Math.min(1, dt * 12));
    this.rollX += this.rvx * dt; this.rollZ += this.rvz * dt;
    if (this.y <= gh + 0.03 && this.vy === 0) {
      this.rvx *= 0.85; this.rvz *= 0.85;
      this.rollX = lerpA(this.rollX, Math.round(this.rollX / Math.PI) * Math.PI, Math.min(1, dt * 5));
      this.rollZ = lerpA(this.rollZ, Math.round(this.rollZ / Math.PI) * Math.PI, Math.min(1, dt * 5));
    }
    // перевёрнутая машина загорается
    if (!this.dead && !this.upright() && this.y <= gh + 0.05) {
      this.upsideT += dt;
      if (this.upsideT > 2.5 && this.fireT < 0) { this.hp = 0; this.fireT = 3; }
    } else this.upsideT = 0;

    // дым и огонь
    if (!this.dead && this.hp < 40) {
      this.smokeT -= dt;
      if (this.smokeT < 0) {
        this.smokeT = this.fireT >= 0 ? 0.03 : 0.1;
        const hx = this.x + fx * t.L * 0.35, hz = this.z + fz * t.L * 0.35;
        if (this.fireT >= 0) emit(hx + rand(-0.4, 0.4), this.y + 1.1, hz + rand(-0.4, 0.4), rand(-0.5, 0.5), rand(2, 4), rand(-0.5, 0.5), 0.5, 0.7, 4, 1.4, 0.3, 1, -1, 1, -0.8);
        emit(hx, this.y + 1.2, hz, rand(-0.6, 0.6), rand(1.5, 3), rand(-0.6, 0.6), 1.8, 0.9, 0.18, 0.17, 0.18, 0.6, -0.6, 0.6, 2.4, 1);
      }
    }
    if (this.fireT >= 0) { this.fireT -= dt; if (this.fireT <= 0) this.explode(); }
    if (this.dead) {
      this.deadT += dt;
      if (this.deadT < 14 && Math.random() < dt * 8) emit(this.x, this.y + 1.3, this.z, rand(-0.5, 0.5), rand(1.5, 3), rand(-0.5, 0.5), 2.2, 1.2, 0.1, 0.1, 0.1, 0.65, -0.5, 0.5, 3, 1);
      if (this.deadT < 6 && Math.random() < dt * 20) emit(this.x + rand(-1, 1), this.y + 1, this.z + rand(-1.5, 1.5), 0, rand(2, 4), 0, 0.45, 0.6, 4, 1.4, 0.3, 1, -1, 1, -0.5);
    }
    this.hornT -= dt;
    this.sync(dt);
  }
  sync(dt) {
    const m = this.m;
    m.g.position.set(this.x, this.y + 0.7, this.z);
    m.g.rotation.set(this.rollX, this.heading, this.rollZ, 'YXZ');
    this.wspin += (this.sp * dt) / 0.38;
    for (const w of m.wheels) { w.spin.rotation.x = this.wspin; if (w.front) w.pivot.rotation.y = this.steer; }
  }
  damage(d, byPlayer) {
    if (this.dead) return;
    this.hp -= d;
    if (byPlayer) this.byPlayer = true;
    if (byPlayer && this.driver === 'ai' && this.ai) {
      if (Math.random() < 0.35 && Math.abs(this.sp) < 12) this.ejectDriver();
      else this.ai.panic = 8;
    }
    if (this.hp <= 0 && this.fireT < 0) {
      this.fireT = d > 60 ? 0.05 : rand(2.5, 4);
      if (this.driver === 'ai') this.ejectDriver();
    }
  }
  explode() {
    if (this.dead) return;
    this.dead = true; this.fireT = -1; this.hp = 0;
    this.m.body.traverse((o) => { if (o.isMesh && o !== this.m.dShirt) o.material = charMat; });
    this.m.driver.visible = false;
    this.vy = 7.5; this.rvx = rand(-2.5, 2.5); this.rvz = rand(-3.5, 3.5);
    if (this.driver === 'player') damagePlayer(500);
    if (this.driver === 'ai') this.driver = null;
    this.ai = { mode: 'parked' };
    explosion(this.x, this.y + 0.8, this.z, 8, 130, !!this.byPlayer);
    if (this.byPlayer) crime(1);
  }
  ejectDriver() {
    if (this.driver !== 'ai') return;
    const lx = this.fz, lz = -this.fx;
    const ped = new Ped(this.x + lx * (this.t.W / 2 + 0.8), this.z + lz * (this.t.W / 2 + 0.8), this.type === 'police' ? 'cop' : 'civ', { shirt: this.driverShirt });
    if (ped.type === 'cop' && stars() > 0) ped.state = 'attack';
    else ped.flee(player.x, player.z, 8);
    this.setDriver(null);
    this.ai = { mode: 'parked' };
  }
  remove() {
    scene.remove(this.m.g);
    const i = cars.indexOf(this); if (i >= 0) cars.splice(i, 1);
  }
}

// =====================================================================
// Пешеходы
// =====================================================================
const SKINS = ['#f1c7a5', '#d9a47f', '#a8714d', '#6e4a33', '#ffd9b8', '#c68863'];
const SHIRTS = ['#ff6fa5', '#3fd0c9', '#ffd34d', '#ffffff', '#8f6bff', '#ff8a4c', '#4caf50', '#2f80ed', '#ff4d6d', '#00b8a9'];
const PANTS = ['#2b2f3a', '#e9e1d0', '#5a6b8c', '#3c3c3c', '#c2a27c', '#ffffff', '#1f4e79'];
const HAIRS = ['#1b1b1b', '#4a2f1d', '#c9a15b', '#7a4a2a', '#d9d9d9', '#2b1a10'];
const peds = [];

class Ped {
  constructor(x, z, type = 'civ', o = {}) {
    this.type = type;
    const look = type === 'cop' ? { shirt: '#2f4f9e', pants: '#1c2340', skin: pick(SKINS), hair: '#1c2340', cap: true }
      : type === 'gang' || type === 'guard' ? { shirt: '#7a1fa2', pants: '#16161c', skin: pick(SKINS), hair: '#e0218a', cap: true }
      : type === 'target' ? { shirt: '#f6f2ea', pants: '#f6f2ea', skin: pick(SKINS), hair: '#1b1b1b' }
      : { shirt: o.shirt || pick(SHIRTS), pants: pick(PANTS), skin: pick(SKINS), hair: pick(HAIRS) };
    this.h = makeHuman(look); scene.add(this.h.g);
    this.x = x; this.z = z; this.y = groundH(x, z); this.heading = rand(0, 6.28);
    this.hp = type === 'cop' ? 120 : type === 'target' ? 220 : type === 'guard' ? 130 : 100;
    this.armed = ['cop', 'gang', 'guard', 'target'].includes(type);
    this.aggro = this.armed || Math.random() < 0.22;
    if (this.armed) setGun(this.h, type === 'guard' && Math.random() < 0.5 ? 2 : 1);
    this.state = 'walk'; this.timer = 0; this.fireCd = rand(0.6, 1.4);
    this.dead = false; this.deadT = 0; this.air = false; this.vx = 0; this.vz = 0; this.vy = 0;
    this.speed = 0; this.walkSpeed = rand(1.2, 1.8); this.important = false;
    this.bk = null; this.corner = 0; this.dirSign = Math.random() < 0.5 ? 1 : -1; this.tx = x; this.tz = z;
    this.setRouteNear();
    peds.push(this);
  }
  setRouteNear() {
    if (this.x < -HR + 2 || this.z < -HR + 2 || this.x > SIZE + HR - 2 || this.z > SIZE + HR - 2) {
      this.bk = null; this.state = 'idle'; this.timer = rand(0.5, 3); return;
    }
    this.bk = blockAt(clamp(Math.floor(this.x / B), 0, N - 1), clamp(Math.floor(this.z / B), 0, N - 1));
    let best = 0, bd = 1e9;
    for (let c = 0; c < 4; c++) { const p = cornerPos(this.bk, c), d = Math.hypot(p.x - this.x, p.z - this.z); if (d < bd) { bd = d; best = c; } }
    this.corner = best; const p = cornerPos(this.bk, best); this.tx = p.x; this.tz = p.z;
    this.state = 'walk';
  }
  nextWaypoint() {
    if (!this.bk) {
      this.state = 'idle'; this.timer = rand(1, 5);
      this.tx = clamp(this.x + rand(-15, 15), LAND.x0 + 3, LAND.x1 - 3); this.tz = clamp(this.z + rand(-15, 15), LAND.z0 + 3, LAND.z1 - 3);
      return;
    }
    if (this.crossing) this.crossing = false;
    else if (Math.random() < 0.25) {
      const c = this.corner, horiz = Math.random() < 0.5;
      let ni = this.bk.i, nj = this.bk.j, nc;
      if (horiz) { const m = [[-1, 1], [1, 0], [1, 3], [-1, 2]][c]; ni += m[0]; nc = m[1]; }
      else { const m = [[-1, 3], [-1, 2], [1, 1], [1, 0]][c]; nj += m[0]; nc = m[1]; }
      if (ni >= 0 && nj >= 0 && ni < N && nj < N) {
        this.bk = blockAt(ni, nj); this.corner = nc;
        const p = cornerPos(this.bk, nc); this.tx = p.x; this.tz = p.z; this.crossing = true; return;
      }
    }
    this.corner = (this.corner + this.dirSign + 4) % 4;
    const p = cornerPos(this.bk, this.corner); this.tx = p.x + rand(-0.4, 0.4); this.tz = p.z + rand(-0.4, 0.4);
  }
  flee(fx, fz, t) {
    if (this.dead || (this.state === 'attack' && this.armed)) return;
    this.state = 'flee'; this.fleeX = fx; this.fleeZ = fz; this.timer = t;
  }
  update(dt) {
    if (this.dead) {
      this.deadT += dt;
      if (this.air) {
        this.vy -= 20 * dt; this.x += this.vx * dt; this.z += this.vz * dt; this.y += this.vy * dt;
        resolveCircle(this, 0.3);
        const g = groundH(this.x, this.z); if (this.y <= g) { this.y = g; this.air = false; }
        this.h.g.position.set(this.x, this.y, this.z);
      }
      return;
    }
    const P = player, tx = P.inCar ? P.inCar.x : P.x, tz = P.inCar ? P.inCar.z : P.z;
    const pd = Math.hypot(tx - this.x, tz - this.z);
    let mvx = 0, mvz = 0, spd = 0, aiming = false;
    if (this.type === 'cop' && this.state !== 'attack' && stars() > 0 && pd < 55 && !P.dead) this.state = 'attack';
    switch (this.state) {
      case 'walk': {
        const dx = this.tx - this.x, dz = this.tz - this.z, d = Math.hypot(dx, dz);
        if (d < 0.6) this.nextWaypoint(); else { mvx = dx / d; mvz = dz / d; spd = this.walkSpeed; }
        break;
      }
      case 'idle': this.timer -= dt; if (this.timer < 0) this.state = 'walk'; break;
      case 'flee': {
        this.timer -= dt;
        const dx = this.x - this.fleeX, dz = this.z - this.fleeZ, d = Math.hypot(dx, dz) || 1;
        mvx = dx / d; mvz = dz / d; spd = 5.6;
        if (this.timer < 0) this.setRouteNear();
        break;
      }
      case 'guard': if (pd < 22 && !P.dead) this.state = 'attack'; break;
      case 'attack': {
        if (P.dead || (this.type === 'cop' && stars() === 0)) { this.setRouteNear(); break; }
        const dx = tx - this.x, dz = tz - this.z, d = Math.max(pd, 0.01);
        this.heading = lerpA(this.heading, Math.atan2(dx, dz), Math.min(1, dt * 8));
        if (this.armed) {
          const los = d < 60 && hasLOS(this.x, this.z, tx, tz);
          if (d > 16 || !los) { mvx = dx / d; mvz = dz / d; spd = 5; }
          if (los && d < 32) {
            aiming = true; this.fireCd -= dt;
            if (this.fireCd <= 0) { this.fireCd = this.h.wid === 2 ? rand(0.12, 0.2) : rand(0.55, 0.95); this.shoot(tx, tz, d); }
          }
        } else {
          if (d > 1.3) { mvx = dx / d; mvz = dz / d; spd = 5.2; }
          else if (!P.inCar) {
            this.fireCd -= dt;
            if (this.fireCd <= 0) { this.fireCd = 0.8; this.punchT = 0.25; damagePlayer(7); sfxAt('punch', this.x, this.z); }
          }
          if (d > 45 || P.inCar) this.flee(tx, tz, 4);
        }
        break;
      }
    }
    if (spd > 0) {
      if (!aiming) this.heading = lerpA(this.heading, Math.atan2(mvx, mvz), Math.min(1, dt * 8));
      this.x += mvx * spd * dt; this.z += mvz * spd * dt;
    }
    this.speed = spd;
    resolveCircle(this, 0.35);
    if (!P.inCar && !P.dead) {
      const dx = this.x - P.x, dz = this.z - P.z, d = Math.hypot(dx, dz);
      if (d < 0.7 && d > 1e-4) { const k = ((0.7 - d) / d) * 0.5; this.x += dx * k; this.z += dz * k; }
    }
    this.y = lerp(this.y, groundH(this.x, this.z), Math.min(1, dt * 15));
    if (this.punchT > 0) this.punchT -= dt;
    this.h.g.position.set(this.x, this.y, this.z);
    this.h.g.rotation.y = this.heading;
    animHuman(this.h, spd, dt, aiming, this.punchT || 0);
  }
  shoot(tx, tz, d) {
    const P = player;
    let acc = clamp((this.type === 'cop' ? 0.5 : 0.42) - d * 0.012 + stars() * 0.035, 0.1, 0.75);
    if (P.inCar) acc *= Math.abs(P.inCar.sp) > 15 ? 0.5 : 0.8; else if (P.moving) acc *= 0.75;
    const hit = Math.random() < acc;
    const mz = this.h.gun.getWorldPosition(new THREE.Vector3());
    const ty = P.inCar ? P.inCar.y + 1 : P.y + 1.3;
    tracer(mz, V.set(tx + (hit ? 0 : rand(-1.6, 1.6)), ty + (hit ? 0 : rand(-0.4, 1.2)), tz + (hit ? 0 : rand(-1.6, 1.6))));
    for (let i = 0; i < 3; i++) emit(mz.x, mz.y, mz.z, rand(-1, 1), rand(-1, 1), rand(-1, 1), 0.05, 0.35, 4, 3, 1.4, 1);
    sfxAt(this.h.wid === 2 ? 'uzi' : 'pistol', this.x, this.z);
    if (hit) damagePlayer(this.h.wid === 2 ? 5 : 8);
  }
  damage(d, kx, kz, byPlayer) {
    if (this.dead) return;
    this.hp -= d;
    for (let i = 0; i < 8; i++) emit(this.x, this.y + 1.2, this.z, kx * 0.6 + rand(-1.2, 1.2), rand(0.5, 2.5), kz * 0.6 + rand(-1.2, 1.2), 0.6, 0.13, 0.55, 0.02, 0.05, 1, 9, 1);
    if (this.hp <= 0) { this.die(kx, kz, byPlayer); return; }
    if (byPlayer) {
      if (this.type === 'cop') crime(1); else if (this.type === 'civ') crime(0.3);
      if (this.aggro) { this.state = 'attack'; alertArea(this.x, this.z, 25, true, true); }
      else this.flee(player.x, player.z, 8);
    }
  }
  die(kx, kz, byPlayer) {
    this.dead = true; this.hp = 0; this.state = 'dead';
    const k = Math.hypot(kx, kz);
    if (k > 4) { this.vx = kx; this.vz = kz; this.vy = Math.min(9, k * 0.45); this.air = true; }
    this.h.body.rotation.x = -Math.PI / 2; this.h.body.position.y = 0.18;
    this.h.legL.rotation.x = 0.2; this.h.legR.rotation.x = -0.15; this.h.armL.rotation.set(0, 0, 0.6); this.h.armR.rotation.set(0, 0, -0.6);
    this.h.g.position.set(this.x, this.y, this.z);
    if (byPlayer) {
      crime(this.type === 'cop' ? 3.5 : this.type === 'civ' ? 1.6 : 0.4);
      if (Math.random() < 0.6 || this.type !== 'civ') addPickup('cash', this.x + rand(-0.5, 0.5), this.z + rand(-0.5, 0.5), { temp: true, amount: this.type === 'target' ? 300 : randi(8, 60) });
    }
    if (this.armed && this.type !== 'cop' && Math.random() < 0.4) addPickup('weapon', this.x + 0.6, this.z, { temp: true, wid: this.h.wid });
  }
  remove() {
    scene.remove(this.h.g);
    const i = peds.indexOf(this); if (i >= 0) peds.splice(i, 1);
  }
}

function hasLOS(ax, az, bx2, bz2) {
  const dx = bx2 - ax, dz = bz2 - az, d = Math.hypot(dx, dz);
  if (d < 0.5) return true;
  return rayWorld(ax, 1.5, az, dx / d, 0, dz / d, d) >= d - 0.6;
}

// Тревога: мирные убегают, полиция и бандиты реагируют на игрока.
function alertArea(x, z, r, byPlayer, gangOnly = false) {
  let copSaw = false;
  for (const p of peds) {
    if (p.dead) continue;
    const d = Math.hypot(p.x - x, p.z - z); if (d > r) continue;
    if (p.type === 'cop') { if (byPlayer && !gangOnly && d < 32) copSaw = true; }
    else if (p.type === 'gang' || p.type === 'guard' || p.type === 'target') { if (byPlayer && (p.type !== 'gang' || d < 20)) p.state = 'attack'; }
    else if (!gangOnly && p.state !== 'attack') p.flee(x, z, rand(6, 10));
  }
  if (copSaw && heat < 1) crime(1);
}

// =====================================================================
// Игрок и оружие
// =====================================================================
const WPN = [
  { name: 'Кулаки', melee: true, dmg: 24, rate: 0.45 },
  { name: 'Пистолет', dmg: 30, rate: 0.26, mag: 12, spread: 0.01, snd: 'pistol', ammo: 36 },
  { name: 'Узи', dmg: 15, rate: 0.075, mag: 30, spread: 0.035, auto: true, snd: 'uzi', ammo: 120 },
  { name: 'Дробовик', dmg: 14, pellets: 8, rate: 0.85, mag: 6, spread: 0.075, snd: 'shotgun', ammo: 18 },
  { name: 'Автомат', dmg: 26, rate: 0.11, mag: 30, spread: 0.018, auto: true, snd: 'rifle', ammo: 90 },
  { name: 'Гранатомёт', rocket: true, dmg: 200, rate: 1.1, mag: 1, snd: 'rocket', ammo: 4 },
];

const player = {
  x: 0, z: 0, y: 0, vy: 0, kx: 0, kz: 0, heading: 0, hp: 100, armor: 0, money: 250,
  inCar: null, dead: false, deadT: 0, cur: 1, has: { 0: true, 1: true }, ammo: { 1: { mag: 12, res: 36 } },
  fireCd: 0, reloadT: 0, punchT: 0, moving: false, grounded: true, lastShot: -9,
  h: makeHuman({ shirtMat: playerShirt, pants: '#f2efe6', skin: '#e0ac83', hair: '#2a1a10' }),
};
scene.add(player.h.g);
setGun(player.h, 1);

function selectWeapon(i) {
  if (!player.has[i] || player.cur === i) return;
  player.cur = i; player.reloadT = 0; setGun(player.h, i); drawWeaponIcon();
}
function cycleWeapon(dir) {
  for (let k = 1; k <= 6; k++) { const i = (player.cur + dir * k + 12) % 6; if (player.has[i]) { selectWeapon(i); return; } }
}
function startReload() {
  const w = WPN[player.cur], a = player.ammo[player.cur];
  if (!a || a.mag >= w.mag || a.res <= 0 || player.reloadT > 0) return;
  player.reloadT = w.rocket ? 1.5 : 1.1; sfx('reload');
}
function giveWeapon(i, quiet) {
  const w = WPN[i];
  if (!player.has[i]) { player.has[i] = true; player.ammo[i] = { mag: w.mag, res: w.ammo - w.mag }; selectWeapon(i); }
  else player.ammo[i].res += w.ammo;
  if (!quiet) sub(`Подобрано: ${w.name}`, 2);
  drawWeaponIcon();
}

const PED_SPH = [[0.55, 0.32, false], [1.15, 0.4, false], [1.74, 0.22, true]];
function raySphere(o, d, cx, cy, cz, r) {
  const lx = cx - o.x, ly = cy - o.y, lz = cz - o.z, tc = lx * d.x + ly * d.y + lz * d.z;
  if (tc < 0) return -1;
  const d2 = lx * lx + ly * ly + lz * lz - tc * tc;
  return d2 > r * r ? -1 : tc - Math.sqrt(r * r - d2);
}
function rayCar(o, d, c) {
  const t = c.t, cs = Math.cos(c.heading), sn = Math.sin(c.heading), rx = o.x - c.x, rz = o.z - c.z;
  return rayAABB(rx * cs - rz * sn, o.y, rx * sn + rz * cs, d.x * cs - d.z * sn, d.y, d.x * sn + d.z * cs,
    -t.W / 2, c.y, -t.L / 2, t.W / 2, c.y + 0.32 + t.H + (c.type === 'van' ? 0 : t.cab), t.L / 2);
}
function raycastAll(o, d, maxT, opt = {}) {
  const minT = opt.minT || 0;
  const res = { t: rayWorld(o.x, o.y, o.z, d.x, d.y, d.z, maxT), type: 'world', obj: null, head: false };
  for (const p of peds) {
    if (p.dead) continue;
    for (const [yy, r, head] of PED_SPH) {
      const t = raySphere(o, d, p.x, p.y + yy, p.z, r);
      if (t > minT && t < res.t) { res.t = t; res.type = 'ped'; res.obj = p; res.head = head; }
    }
  }
  for (const c of cars) {
    if (c === opt.ignoreCar) continue;
    const t = rayCar(o, d, c);
    if (t > minT && t < res.t) { res.t = t; res.type = 'car'; res.obj = c; }
  }
  if (!opt.ignorePlayer && !player.inCar && !player.dead) {
    for (const [yy, r] of PED_SPH) {
      const t = raySphere(o, d, player.x, player.y + yy, player.z, r);
      if (t > minT && t < res.t) { res.t = t; res.type = 'player'; res.obj = player; }
    }
  }
  return res;
}

let hitMarkT = 0;
function applyHit(hit, p, d, dmg, byPlayer) {
  if (hit.type === 'ped') { hit.obj.damage(dmg * (hit.head ? 2.5 : 1), d.x * 3, d.z * 3, byPlayer); if (byPlayer) hitMarkT = 0.15; }
  else if (hit.type === 'car') {
    hit.obj.damage(dmg * 0.45, byPlayer);
    for (let i = 0; i < 6; i++) emit(p.x, p.y, p.z, rand(-4, 4), rand(0, 4), rand(-4, 4), 0.25, 0.08, 3, 2.2, 1, 1, 9, 1);
    if (byPlayer) hitMarkT = 0.1;
  } else if (hit.type === 'player') damagePlayer(dmg);
  else for (let i = 0; i < 4; i++) emit(p.x - d.x * 0.1, p.y - d.y * 0.1, p.z - d.z * 0.1, rand(-2, 2), rand(0.5, 3), rand(-2, 2), 0.35, 0.09, 2.6, 2.1, 1.2, 1, 9, 1);
}

function playerFire() {
  const w = WPN[player.cur];
  if (player.fireCd > 0 || player.reloadT > 0 || player.dead) return;
  if (w.melee) { if (!player.inCar) { player.fireCd = w.rate; punch(); } return; }
  const a = player.ammo[player.cur];
  if (!a) return;
  if (a.mag <= 0) { if (a.res > 0) startReload(); else { sfx('click'); player.fireCd = 0.3; } return; }
  a.mag--; player.fireCd = w.rate; player.lastShot = time;
  if (touchMode && !player.inCar) aimAssist();
  camera.getWorldDirection(CAMF);
  const o = camera.position.clone();
  const muzzle = player.inCar ? new THREE.Vector3(player.inCar.x, player.inCar.y + 1.6, player.inCar.z) : player.h.gun.getWorldPosition(new THREE.Vector3()).addScaledVector(CAMF, 0.5);
  const minT = player.inCar ? 4 : camDist - 0.3;
  muzzleLight.position.copy(muzzle); muzzleLight.intensity = 60;
  for (let i = 0; i < 4; i++) emit(muzzle.x, muzzle.y, muzzle.z, CAMF.x * 3 + rand(-1, 1), CAMF.y * 3 + rand(-1, 1), CAMF.z * 3 + rand(-1, 1), 0.05, 0.4, 4, 3, 1.4, 1);
  sfx(w.snd);
  if (w.rocket) {
    const hit = raycastAll(o, CAMF, 300, { ignorePlayer: true, ignoreCar: player.inCar, minT });
    const aim = o.clone().addScaledVector(CAMF, hit.t);
    spawnRocket(muzzle, aim.sub(muzzle).normalize());
    shake(0.25);
  } else {
    for (let k = 0; k < (w.pellets || 1); k++) {
      const d = V.copy(CAMF);
      d.x += rand(-1, 1) * w.spread; d.y += rand(-1, 1) * w.spread; d.z += rand(-1, 1) * w.spread; d.normalize();
      const hit = raycastAll(o, d, 220, { ignorePlayer: true, ignoreCar: player.inCar, minT });
      const p = o.clone().addScaledVector(d, hit.t);
      tracer(muzzle, p);
      applyHit(hit, p, d, w.dmg, true);
    }
    if (w.pellets) shake(0.18);
  }
  alertArea(player.x, player.z, 40, true);
  if (a.mag <= 0 && a.res > 0) startReload();
}

function punch() {
  player.punchT = 0.25; player.heading = camYaw;
  const fx = Math.sin(player.heading), fz = Math.cos(player.heading);
  let best = null, bd = 1.9;
  for (const p of peds) {
    if (p.dead) continue;
    const dx = p.x - player.x, dz = p.z - player.z, d = Math.hypot(dx, dz);
    if (d < bd && dx * fx + dz * fz > 0.2 * d) { best = p; bd = d; }
  }
  if (best) { best.damage(WPN[0].dmg, fx * 2, fz * 2, true); sfxAt('punch', best.x, best.z); hitMarkT = 0.12; }
}

// ракеты
const rockets = [];
const rocketGeo = new THREE.CylinderGeometry(0.08, 0.1, 0.7, 6).rotateX(Math.PI / 2);
function spawnRocket(pos, dir) {
  const m = new THREE.Mesh(rocketGeo, lam('#4d5a32'));
  m.position.copy(pos); m.lookAt(pos.clone().add(dir)); scene.add(m);
  rockets.push({ m, pos: pos.clone(), dir: dir.clone(), age: 0 });
}
function updateRockets(dt) {
  for (let i = rockets.length - 1; i >= 0; i--) {
    const r = rockets[i]; r.age += dt;
    const step = 60 * dt;
    const hit = raycastAll(r.pos, r.dir, step, { ignorePlayer: r.age < 0.3, ignoreCar: r.age < 0.5 ? player.inCar : null });
    if (hit.t < step || r.age > 5) {
      const p = r.pos.addScaledVector(r.dir, Math.min(hit.t, step));
      explosion(p.x, p.y, p.z, 7, 170, true);
      scene.remove(r.m); rockets.splice(i, 1); continue;
    }
    r.pos.addScaledVector(r.dir, step); r.m.position.copy(r.pos);
    emit(r.pos.x, r.pos.y, r.pos.z, rand(-0.3, 0.3), rand(0, 0.6), rand(-0.3, 0.3), 1.2, 0.5, 0.6, 0.58, 0.6, 0.5, -0.3, 0.5, 1.6);
    emit(r.pos.x, r.pos.y, r.pos.z, 0, 0, 0, 0.08, 0.5, 4, 2, 0.6, 1);
  }
}

let shakeAmt = 0;
function shake(a) { shakeAmt = Math.min(1.5, shakeAmt + a); }

function explosion(x, y, z, r, dmg, byPlayer) {
  fireball(x, y + 0.5, z, r * 0.8);
  sfxAt('boom', x, z, 1.5);
  const px = player.inCar ? player.inCar.x : player.x, pz = player.inCar ? player.inCar.z : player.z;
  shake(clamp(1 - Math.hypot(px - x, pz - z) / 70, 0, 1) * 1.2);
  for (let i = 0; i < 40; i++) emit(x, y + 0.5, z, rand(-8, 8), rand(2, 12), rand(-8, 8), rand(0.4, 0.9), rand(0.5, 1.2), 4, 1.6, 0.4, 1, 6, 2.5, 1.5);
  for (let i = 0; i < 30; i++) emit(x, y + 1, z, rand(-3, 3), rand(1, 5), rand(-3, 3), rand(2, 4), rand(1.5, 3), 0.15, 0.13, 0.14, 0.75, -0.5, 1, 4, 1);
  for (let i = 0; i < 16; i++) emit(x, y + 0.5, z, rand(-10, 10), rand(4, 12), rand(-10, 10), rand(1, 2), 0.15, 0.08, 0.07, 0.07, 1, 18, 0.2);
  for (const p of peds) {
    if (p.dead) continue;
    const dx = p.x - x, dz = p.z - z, d = Math.hypot(dx, dz) || 0.1;
    if (d < r * 1.4) { const k = 1 - d / (r * 1.4); p.damage(dmg * k, (dx / d) * 16 * k, (dz / d) * 16 * k, byPlayer); }
  }
  for (const c of cars) {
    const dx = c.x - x, dz = c.z - z, d = Math.hypot(dx, dz) || 0.1;
    if (d < r * 1.3) {
      const k = 1 - d / (r * 1.3);
      c.vx += (dx / d) * 10 * k; c.vz += (dz / d) * 10 * k; c.vy = Math.max(c.vy, 7 * k);
      c.rvx += rand(-2, 2) * k; c.rvz += rand(-3, 3) * k;
      c.damage(dmg * k, byPlayer);
    }
  }
  if (!player.inCar && !player.dead) {
    const dx = player.x - x, dz = player.z - z, d = Math.hypot(dx, dz) || 0.1;
    if (d < r * 1.3) { const k = 1 - d / (r * 1.3); damagePlayer(dmg * k * 0.6); player.kx = (dx / d) * 12 * k; player.kz = (dz / d) * 12 * k; player.vy = 6 * k; }
  }
  alertArea(x, z, 60, byPlayer);
  if (byPlayer) crime(0.5);
}

let dmgFlash = 0, hurtSnd = 0;
function damagePlayer(d) {
  if (player.dead || state !== 'play') return;
  if (player.inCar && d < 400) { player.inCar.damage(d * 0.5, false); d *= 0.35; }
  const a = Math.min(player.armor, d * 0.75);
  player.armor -= a; d -= a; player.hp -= d;
  dmgFlash = Math.min(1, dmgFlash + 0.35);
  if (hurtSnd <= 0) { sfx('hurt'); hurtSnd = 0.25; }
  if (player.hp <= 0) killPlayer();
}

function killPlayer() {
  player.hp = 0; player.dead = true; player.deadT = 0;
  if (player.inCar) exitCar(true);
  player.h.body.rotation.x = -Math.PI / 2; player.h.body.position.y = 0.18;
  $('dead').classList.remove('hidden');
  if (mission) failMission('Ты погиб');
  musicOn(false);
}
function respawn() {
  player.dead = false; player.hp = 100; player.armor = 0;
  const loss = Math.min(player.money, 100); player.money -= loss;
  player.x = HOSP_SPAWN.x; player.z = HOSP_SPAWN.z; player.y = groundH(player.x, player.z); player.heading = 0; camYaw = 0;
  player.h.body.rotation.x = 0; player.h.body.position.y = 0;
  heat = 0;
  for (let i = peds.length - 1; i >= 0; i--) if (peds[i].type === 'cop') peds[i].remove();
  for (let i = cars.length - 1; i >= 0; i--) if (cars[i].type === 'police' && cars[i].driver !== 'player') cars[i].remove();
  $('dead').classList.add('hidden');
  sub(`Больница Неон-Бэй. Счёт за лечение: $${loss}`, 4);
}

// =====================================================================
// Вход и выход из машины
// =====================================================================
function tryEnterExit() {
  if (player.dead) return;
  if (player.inCar) {
    if (Math.abs(player.inCar.sp) > 9) { sub('Слишком быстро — сначала притормози', 1.5); return; }
    exitCar(); return;
  }
  let best = null, bd = 4.2;
  for (const c of cars) {
    if (c.dead || !c.upright()) continue;
    const d = Math.hypot(c.x - player.x, c.z - player.z);
    if (d < bd) { best = c; bd = d; }
  }
  if (!best) return;
  if (best.driver === 'ai') {
    best.ejectDriver();
    if (best.type === 'police') crime(2.5);
    else if (peds.some((p) => p.type === 'cop' && !p.dead && Math.hypot(p.x - player.x, p.z - player.z) < 25)) crime(1);
  }
  enterCar(best);
}
function enterCar(c) {
  player.inCar = c; c.setDriver('player'); c.ai = null; c.important = true;
  player.h.g.visible = false;
  musicOn(true); showRadio();
  sub(`${c.t.name}. W/S — газ и тормоз, A/D — руль, Пробел — ручник`, 3);
}
function exitCar(force) {
  const c = player.inCar; if (!c) return;
  const lx = c.fz, lz = -c.fx;
  const o = { x: c.x + lx * (c.t.W / 2 + 0.8), z: c.z + lz * (c.t.W / 2 + 0.8) };
  resolveCircle(o, 0.4);
  player.x = o.x; player.z = o.z; player.y = groundH(o.x, o.z); player.heading = c.heading;
  c.setDriver(null); c.ai = { mode: 'parked' }; c.important = mission && mission.car === c;
  player.inCar = null; player.h.g.visible = true;
  musicOn(false); engineSound(false, 0);
  if (!force) camYaw = c.heading;
}

// =====================================================================
// ИИ водителей
// =====================================================================
const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];
function laneTarget(i, j, dir) { const [dx, dz] = DIRS[dir]; return { x: i * B - dz * 4, z: j * B + dx * 4 }; }

function aheadDist(c, range) {
  const fx = c.fx, fz = c.fz; let best = Infinity, byPlayer = false;
  const test = (x, z, w, isP) => {
    const dx = x - c.x, dz = z - c.z, f = dx * fx + dz * fz;
    if (f <= 0.5 || f > range) return;
    if (Math.abs(-dx * fz + dz * fx) < w && f < best) { best = f; byPlayer = isP; }
  };
  for (const o of cars) if (o !== c) test(o.x, o.z, 2.3, o.driver === 'player');
  for (const p of peds) if (!p.dead) test(p.x, p.z, 1.6, false);
  if (!player.inCar && !player.dead) test(player.x, player.z, 1.6, true);
  return { d: best - c.t.L / 2, byPlayer };
}

function trafficCtrl(c, dt) {
  const a = c.ai;
  if (Math.hypot(a.tx - c.x, a.tz - c.z) < 4.5) {
    const opts = [];
    for (let k = 0; k < 4; k++) {
      if (k === (a.dir + 2) % 4) continue;
      const ni = a.ni + DIRS[k][0], nj = a.nj + DIRS[k][1];
      if (ni >= 0 && nj >= 0 && ni <= N && nj <= N) opts.push(k);
    }
    const nd = opts.includes(a.dir) && Math.random() < 0.55 ? a.dir : pick(opts);
    a.dir = nd; a.ni += DIRS[nd][0]; a.nj += DIRS[nd][1];
    const p = laneTarget(a.ni, a.nj, nd); a.tx = p.x; a.tz = p.z;
  }
  const diff = wrapA(Math.atan2(a.tx - c.x, a.tz - c.z) - c.heading);
  let st = clamp(diff * 2.5, -1, 1);
  if (a.panic > 0) a.panic -= dt;
  let target = a.panic > 0 ? 30 : 15;
  if (Math.abs(diff) > 0.35) target = Math.min(target, 7);
  const ah = aheadDist(c, 14);
  if (ah.d < 14) {
    target = Math.min(target, Math.max(0, (ah.d - 2.5) * 1.6));
    if (ah.byPlayer && ah.d < 6 && c.hornT <= 0) { c.hornT = rand(2, 4); sfxAt('horn', c.x, c.z); }
  }
  if (a.rev > 0) { a.rev -= dt; return { th: -1, st: -st, hb: false }; }
  if (Math.abs(c.sp) < 0.6 && target > 3) { a.stuck += dt; if (a.stuck > 2) { a.stuck = 0; a.rev = 1.3; } } else a.stuck = 0;
  const th = target > c.sp + 0.5 ? 1 : c.sp > target + 1 ? -0.7 : 0;
  return { th, st, hb: false };
}

function toTraffic(c) {
  let best = null, bd = 1e9;
  for (let k = 0; k < 4; k++) {
    const ni = clamp(Math.round(c.x / B) + DIRS[k][0], 0, N), nj = clamp(Math.round(c.z / B) + DIRS[k][1], 0, N);
    const p = laneTarget(ni, nj, k), d = Math.hypot(p.x - c.x, p.z - c.z);
    if (d < bd && d > 5) { bd = d; best = { mode: 'traffic', ni, nj, dir: k, tx: p.x, tz: p.z, stuck: 0, rev: 0, panic: 0 }; }
  }
  c.ai = best || { mode: 'parked' };
}

function policeCtrl(c, dt) {
  const a = c.ai;
  if (stars() === 0 || player.dead) { toTraffic(c); return PARKED; }
  const T = player.inCar || player;
  const dx = T.x - c.x, dz = T.z - c.z, d = Math.hypot(dx, dz);
  const diff = wrapA(Math.atan2(dx, dz) - c.heading);
  let st = clamp(diff * 2.5, -1, 1), th = 1;
  if (!player.inCar && d < 16) {
    th = c.sp > 1 ? -1 : 0;
    if (Math.abs(c.sp) < 2.5) {
      for (const s of [1, -1]) {
        const p = new Ped(c.x + c.fz * s * 2.2, c.z - c.fx * s * 2.2, 'cop'); p.state = 'attack';
      }
      c.setDriver(null); c.ai = { mode: 'parked' };
      return PARKED;
    }
  }
  if (Math.abs(diff) > 2.2 && d < 25) { th = -1; st = -st; }
  if (a.rev > 0) { a.rev -= dt; return { th: -1, st: -st, hb: false }; }
  if (Math.abs(c.sp) < 1 && th > 0) { a.stuck = (a.stuck || 0) + dt; if (a.stuck > 1.6) { a.stuck = 0; a.rev = 1.2; } } else a.stuck = 0;
  return { th, st, hb: Math.abs(diff) > 1.1 && c.sp > 16 };
}

function playerCarCtrl() {
  return {
    th: clamp((keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) + joy.y, -1, 1),
    st: clamp((keys.KeyA || keys.ArrowLeft ? 1 : 0) - (keys.KeyD || keys.ArrowRight ? 1 : 0) - joy.x, -1, 1),
    hb: !!keys.Space,
  };
}

// столкновения машин между собой и с людьми
function carCircles(c) {
  const off = c.t.L * 0.5 - c.t.W * 0.5;
  return [[c.x + c.fx * off, c.z + c.fz * off], [c.x - c.fx * off, c.z - c.fz * off]];
}
function carCollisions() {
  for (let i = 0; i < cars.length; i++) {
    const A = cars[i];
    for (let j = i + 1; j < cars.length; j++) {
      const Bc = cars[j];
      if (Math.abs(A.x - Bc.x) > 7 || Math.abs(A.z - Bc.z) > 7) continue;
      const R = (A.t.W + Bc.t.W) / 2;
      for (const ca of carCircles(A)) for (const cb of carCircles(Bc)) {
        let dx = ca[0] - cb[0], dz = ca[1] - cb[1]; const d = Math.hypot(dx, dz);
        if (d >= R || d < 1e-5) continue;
        dx /= d; dz /= d; const pen = (R - d) / 2;
        A.x += dx * pen; A.z += dz * pen; Bc.x -= dx * pen; Bc.z -= dz * pen;
        const vr = (A.vx - Bc.vx) * dx + (A.vz - Bc.vz) * dz;
        if (vr < 0) {
          const jI = -vr * 0.55;
          A.vx += dx * jI; A.vz += dz * jI; Bc.vx -= dx * jI; Bc.vz -= dz * jI;
          if (-vr > 6) {
            const byP = A.driver === 'player' || Bc.driver === 'player';
            A.damage(-vr * 0.7, byP && Bc.driver === 'player'); Bc.damage(-vr * 0.7, byP && A.driver === 'player');
            sfxAt('crash', A.x, A.z, Math.min(1, -vr / 20));
            if (byP) shake(Math.min(0.6, -vr / 30));
            if (A.ai && A.ai.mode === 'traffic' && Bc.driver === 'player') A.ai.panic = 6;
            if (Bc.ai && Bc.ai.mode === 'traffic' && A.driver === 'player') Bc.ai.panic = 6;
          }
        }
      }
    }
  }
}
function carVsPeople(c) {
  const sp = Math.hypot(c.vx, c.vz), cs = Math.cos(c.heading), sn = Math.sin(c.heading);
  const hw = c.t.W / 2 + 0.35, hl = c.t.L / 2 + 0.35;
  const test = (e, isPlayer) => {
    const rx = e.x - c.x, rz = e.z - c.z;
    let lx = rx * cs - rz * sn, lz = rx * sn + rz * cs;
    if (Math.abs(lx) >= hw || Math.abs(lz) >= hl) return;
    if (sp > 4.5 && !c.dead && c.upright()) {
      const dmg = sp * 5;
      if (isPlayer) { damagePlayer(dmg * 0.6); player.kx = c.vx * 0.7; player.kz = c.vz * 0.7; player.vy = Math.min(7, sp * 0.3); }
      else e.damage(dmg, c.vx * 0.75, c.vz * 0.75, c.driver === 'player');
      sfxAt('punch', e.x, e.z);
      c.vx *= 0.94; c.vz *= 0.94;
      if (!isPlayer && e.dead) return;
    }
    if (hw - Math.abs(lx) < hl - Math.abs(lz)) lx = Math.sign(lx || 1) * hw; else lz = Math.sign(lz || 1) * hl;
    e.x = c.x + lx * cs + lz * sn; e.z = c.z - lx * sn + lz * cs;
  };
  for (const p of peds) if (!p.dead && Math.abs(p.x - c.x) < 4 && Math.abs(p.z - c.z) < 4) test(p, false);
  if (!player.inCar && !player.dead && Math.abs(player.x - c.x) < 4 && Math.abs(player.z - c.z) < 4) test(player, true);
}

// =====================================================================
// Розыск
// =====================================================================
let heat = 0, lastCrime = -99, copsSee = false, starFlash = 0;
function stars() { return heat >= 25 ? 5 : heat >= 16 ? 4 : heat >= 9 ? 3 : heat >= 4 ? 2 : heat >= 1 ? 1 : 0; }
function crime(a) {
  if (player.dead) return;
  const before = stars();
  heat = Math.min(30, heat + a); lastCrime = time;
  if (stars() > before) starFlash = 2.5;
}
function updateWanted(dt) {
  if (heat > 0 && time - lastCrime > 10 && !copsSee) heat = Math.max(0, heat - dt * 0.45);
  if (starFlash > 0) starFlash -= dt;
  sirenR.color.setRGB(Math.sin(time * 18) > 0 ? 3 : 0.2, 0.05, 0.05);
  sirenB.color.setRGB(0.05, 0.1, Math.sin(time * 18) > 0 ? 0.2 : 3);
}

// =====================================================================
// Появление и исчезновение людей и машин
// =====================================================================
const TARGET_PEDS = 44, TARGET_CARS = 26;
function refPos() { return player.inCar ? player.inCar : player; }

function sidewalkSpot(px, pz) {
  if (px > SIZE - 60 && Math.random() < 0.45) return { x: rand(BEACH_X0 + 3, LAND.x1 - 6), z: clamp(pz + rand(-130, 130), LAND.z0 + 4, LAND.z1 - 4) };
  const bk = blockAt(clamp(Math.floor(px / B) + randi(-3, 3), 0, N - 1), clamp(Math.floor(pz / B) + randi(-3, 3), 0, N - 1));
  const c = randi(0, 3), p = cornerPos(bk, c), q = cornerPos(bk, (c + 1) % 4), t = Math.random();
  return { x: lerp(p.x, q.x, t), z: lerp(p.z, q.z, t) };
}
function spawnPed(init, minD = 50, maxD = 150, type) {
  const r = refPos(), s = sidewalkSpot(r.x, r.z), d = Math.hypot(s.x - r.x, s.z - r.z);
  if (d > maxD || (!init && d < minD)) return null;
  type = type || (Math.random() < 0.05 ? 'cop' : districtOf(s.x, s.z) === 'Порт Мангров' && Math.random() < 0.3 ? 'gang' : 'civ');
  return new Ped(s.x, s.z, type);
}
function spawnCar(init, minD = 60, maxD = 170, police = false) {
  const r = refPos();
  const i = clamp(Math.round(r.x / B) + randi(-3, 3), 0, N), j = clamp(Math.round(r.z / B) + randi(-3, 3), 0, N);
  const dir = randi(0, 3), ni = i + DIRS[dir][0], nj = j + DIRS[dir][1];
  if (ni < 0 || nj < 0 || ni > N || nj > N) return null;
  const A = laneTarget(i, j, dir), Bp = laneTarget(ni, nj, dir), t = rand(0.18, 0.72);
  const parked = !police && Math.random() < 0.22;
  let x = lerp(A.x, Bp.x, t), z = lerp(A.z, Bp.z, t);
  if (parked) { x += -DIRS[dir][1] * 2.6; z += DIRS[dir][0] * 2.6; }
  const d = Math.hypot(x - r.x, z - r.z);
  if (d > maxD || d < (init ? 12 : minD)) return null;
  for (const c of cars) if (Math.abs(c.x - x) < 9 && Math.abs(c.z - z) < 9) return null;
  const rr = Math.random();
  const type = police ? 'police' : rr < 0.12 ? 'taxi' : rr < 0.3 ? 'sport' : rr < 0.45 ? 'van' : 'sedan';
  const c = new Car(type, x, z, Math.atan2(DIRS[dir][0], DIRS[dir][1]));
  if (!parked) {
    c.setDriver('ai', police ? '#2f4f9e' : pick(SHIRTS));
    c.ai = police ? { mode: 'police', stuck: 0, rev: 0 } : { mode: 'traffic', ni, nj, dir, tx: Bp.x, tz: Bp.z, stuck: 0, rev: 0, panic: 0 };
    c.vx = DIRS[dir][0] * 10; c.vz = DIRS[dir][1] * 10;
  }
  return c;
}
function spawnTick(init = false) {
  const r = refPos();
  for (let i = peds.length - 1; i >= 0; i--) {
    const p = peds[i], d = Math.hypot(p.x - r.x, p.z - r.z);
    if ((d > 190 && !p.important) || (p.dead && p.deadT > 30 && !p.important)) p.remove();
  }
  for (let i = cars.length - 1; i >= 0; i--) {
    const c = cars[i], d = Math.hypot(c.x - r.x, c.z - r.z);
    if (c.driver !== 'player' && !c.important && (d > 230 || (c.dead && c.deadT > 60 && d > 50))) c.remove();
  }
  let civ = 0; for (const p of peds) if (!p.dead && p.type !== 'cop' && !p.important) civ++;
  for (let k = 0; k < 25 && civ < TARGET_PEDS; k++) if (spawnPed(init)) civ++;
  let tr = 0; for (const c of cars) if (!c.dead && !c.important && c.driver !== 'player' && !(c.ai && c.ai.mode === 'police')) tr++;
  for (let k = 0; k < 40 && tr < TARGET_CARS; k++) if (spawnCar(init)) tr++;
  const s = stars();
  if (s > 0 && !player.dead) {
    let cops = 0; for (const p of peds) if (p.type === 'cop' && !p.dead && p.state === 'attack') cops++;
    if (cops < Math.min(2 + s * 2, 12)) for (let k = 0; k < 6; k++) { const p = spawnPed(false, 38, 75, 'cop'); if (p) { p.state = 'attack'; break; } }
    let pc = 0; for (const c of cars) if (c.ai && c.ai.mode === 'police') pc++;
    if (s >= 2 && pc < Math.min(s, 4)) for (let k = 0; k < 8; k++) if (spawnCar(false, 70, 140, true)) break;
  }
  copsSee = false;
  for (const p of peds) if (p.type === 'cop' && !p.dead && p.state === 'attack' && Math.hypot(p.x - r.x, p.z - r.z) < 42 && hasLOS(p.x, p.z, r.x, r.z)) { copsSee = true; break; }
  if (!copsSee) for (const c of cars) if (c.ai && c.ai.mode === 'police' && Math.hypot(c.x - r.x, c.z - r.z) < 35) { copsSee = true; break; }
}

// =====================================================================
// Подбираемые предметы
// =====================================================================
const pickups = [];
const ringGeo = new THREE.TorusGeometry(0.75, 0.06, 6, 24).rotateX(Math.PI / 2);
function pickupMesh(kind, wid) {
  const g = new THREE.Group(), inner = new THREE.Group(); g.add(inner);
  const col = kind === 'weapon' ? '#ffd23f' : kind === 'health' ? '#ff3a5a' : kind === 'armor' ? '#3ab8ff' : '#45ff8a';
  g.add(new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(2.2) })));
  if (kind === 'weapon') { const gg = new THREE.Group(); fillGun(gg, wid); gg.rotation.x = Math.PI / 2; gg.scale.setScalar(2); inner.add(gg); }
  else if (kind === 'health') { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 0.2, 0.3) }); bx(inner, m, 0.6, 0.2, 0.2, 0, 0, 0); bx(inner, m, 0.2, 0.6, 0.2, 0, 0, 0); }
  else if (kind === 'armor') { const m = new THREE.MeshLambertMaterial({ color: '#2a6fd6', emissive: '#103a80' }); bx(inner, m, 0.55, 0.65, 0.22, 0, 0, 0); bx(inner, lam('#1a3d75'), 0.2, 0.2, 0.25, 0, 0.36, 0); }
  else { const m = new THREE.MeshLambertMaterial({ color: '#3fbf5f', emissive: '#0d4d1c' }); bx(inner, m, 0.6, 0.12, 0.32, 0, -0.1, 0); bx(inner, m, 0.6, 0.12, 0.32, 0.05, 0.04, 0.03); }
  inner.position.y = 0.9;
  return g;
}
function addPickup(kind, x, z, o = {}) {
  const m = pickupMesh(kind, o.wid);
  const y = groundH(x, z);
  m.position.set(x, y + 0.05, z); scene.add(m);
  const p = { kind, wid: o.wid, amount: o.amount || 0, x, z, m, active: true, temp: !!o.temp, timer: 0, ttl: 40 };
  pickups.push(p); return p;
}
function seedPickups() {
  const list = [['weapon', 1], ['weapon', 1], ['weapon', 2], ['weapon', 2], ['weapon', 2], ['weapon', 3], ['weapon', 3], ['weapon', 3], ['weapon', 4], ['weapon', 4], ['weapon', 5], ['weapon', 5],
    ['health'], ['health'], ['health'], ['health'], ['health'], ['health'], ['armor'], ['armor'], ['armor'], ['armor'], ['cash'], ['cash'], ['cash'], ['cash']];
  for (const [kind, wid] of list) {
    const bk = blockAt(randi(0, N - 1), randi(0, N - 1)), c = randi(0, 3), p = cornerPos(bk, c, 1.9), q = cornerPos(bk, (c + 1) % 4, 1.9), t = rand(0.15, 0.85);
    addPickup(kind, lerp(p.x, q.x, t), lerp(p.z, q.z, t), { wid, amount: 150 });
  }
}
function updatePickups(dt) {
  const r = refPos();
  for (let i = pickups.length - 1; i >= 0; i--) {
    const p = pickups[i];
    if (!p.active) { p.timer -= dt; if (p.timer <= 0) { p.active = true; p.m.visible = true; } continue; }
    p.m.children[0].rotation.y += dt * 2; p.m.children[0].position.y = 0.9 + Math.sin(time * 3 + i) * 0.12;
    if (p.temp) { p.ttl -= dt; if (p.ttl <= 0) { scene.remove(p.m); pickups.splice(i, 1); continue; } }
    if (player.dead) continue;
    const d = Math.hypot(p.x - r.x, p.z - r.z);
    if (d > (player.inCar ? 2.6 : 1.3)) continue;
    if (p.kind === 'weapon' && player.inCar) continue;
    if (p.kind === 'health') { if (player.hp >= 100) continue; player.hp = 100; sub('Здоровье восстановлено', 2); sfx('pickup'); }
    else if (p.kind === 'armor') { if (player.armor >= 100) continue; player.armor = 100; sub('Бронежилет', 2); sfx('pickup'); }
    else if (p.kind === 'cash') { player.money += p.amount; sfx('cash'); }
    else { giveWeapon(p.wid); sfx('pickup'); }
    if (p.temp) { scene.remove(p.m); pickups.splice(i, 1); }
    else { p.active = false; p.m.visible = false; p.timer = 45; }
  }
}

// =====================================================================
// Задания
// =====================================================================
const MSPOTS = [
  { kind: 'race', who: 'Рико', title: 'Уличная гонка', letter: 'Г', bk: [8, 2], c: 3 },
  { kind: 'hit', who: 'Мадам Флора', title: 'Заказ', letter: 'З', bk: [2, 5], c: 1 },
  { kind: 'steal', who: 'Шестерёнка', title: 'Угон под заказ', letter: 'У', bk: [5, 1], c: 2 },
];
const GARAGE = (() => { const p = cornerPos(blockAt(1, 8), 1, 2.6); return { x: p.x, z: p.z }; })();
const beamMat = (c) => new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(1.6), transparent: true, opacity: 0.32, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
for (const s of MSPOTS) {
  const p = cornerPos(blockAt(s.bk[0], s.bk[1]), s.c, 2.5); s.x = p.x; s.z = p.z;
  const g = new THREE.Group();
  g.add(new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 5, 20, 1, true).translate(0, 2.5, 0), beamMat('#ff4fa3')));
  const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.45), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 0.6, 1.6) }));
  gem.position.y = 1.6; g.add(gem); s.gem = gem;
  g.position.set(s.x, groundH(s.x, s.z), s.z); scene.add(g); s.m = g;
}
const garageMesh = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, 6, 24, 1, true).translate(0, 3, 0), beamMat('#45ff8a'));
garageMesh.visible = false; scene.add(garageMesh);
const cpMesh = new THREE.Mesh(new THREE.CylinderGeometry(5, 5, 40, 28, 1, true).translate(0, 20, 0), beamMat('#ffd23f'));
cpMesh.visible = false; scene.add(cpMesh);
const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.6, 1.3, 4).rotateX(Math.PI), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 2.4, 0.3) }));
arrow.visible = false; scene.add(arrow);

let mission = null, mCool = 2;
function objective() {
  if (!mission) return null;
  if (mission.kind === 'race') return mission.cps[mission.idx];
  if (mission.kind === 'hit') return mission.target;
  if (mission.kind === 'steal') return mission.stage === 0 ? mission.car : GARAGE;
  return null;
}
function startMission(s) {
  const r = refPos();
  if (s.kind === 'race') {
    if (!player.inCar) { sub(`${s.who}: «Без колёс на гонку не приходят. Подъезжай на машине»`, 3.5); mCool = 4; return; }
    let i = clamp(Math.round(r.x / B), 0, N), j = clamp(Math.round(r.z / B), 0, N);
    const cps = []; let total = 8, px = r.x, pz = r.z;
    while (cps.length < 6) {
      const ni = clamp(i + randi(-3, 3), 0, N), nj = clamp(j + randi(-3, 3), 0, N);
      if (Math.abs(ni - i) + Math.abs(nj - j) < 2) continue;
      i = ni; j = nj; const x = i * B, z = j * B;
      total += (Math.abs(x - px) + Math.abs(z - pz)) / 19; px = x; pz = z;
      cps.push({ x, z });
    }
    mission = { kind: 'race', cps, idx: 0, timer: Math.round(total), reward: 700 };
    showMessage('УЛИЧНАЯ ГОНКА', `${s.who}: «Шесть точек. Не успеешь — не приходи»`);
  } else if (s.kind === 'hit') {
    let bk = null;
    for (let k = 0; k < 60; k++) { const b = blockAt(randi(0, N - 1), randi(0, N - 1)); if (!b.park && Math.hypot(b.cx - r.x, b.cz - r.z) > 200) { bk = b; break; } }
    if (!bk) bk = blockAt(N - 1, 0);
    const p = cornerPos(bk, randi(0, 3));
    const target = new Ped(p.x, p.z, 'target'); target.state = 'guard'; target.important = true;
    const guards = [];
    for (let k = 0; k < 3; k++) { const g = new Ped(p.x + rand(-3, 3), p.z + rand(-3, 3), 'guard'); g.state = 'guard'; g.important = true; resolveCircle(g, 0.4); guards.push(g); }
    mission = { kind: 'hit', target, guards, timer: 240, reward: 1200 };
    showMessage('ЗАКАЗ', `${s.who}: «Человек в белом костюме. Он мне должен»`);
  } else {
    let car = null;
    for (let k = 0; k < 80 && !car; k++) {
      const c = spawnCar(false, 170, 320);
      if (c) { c.remove(); car = new Car('sport', c.x, c.z, c.heading, '#ffcc33'); }
    }
    if (!car) car = new Car('sport', 9 * B - 4, 2 * B + 30, 0, '#ffcc33');
    car.important = true;
    mission = { kind: 'steal', car, stage: 0, timer: 260, reward: 900 };
    showMessage('УГОН ПОД ЗАКАЗ', `${s.who}: «Золотой «Скат». Без единой царапины — ну, почти»`);
  }
  sfx('pickup');
}
function cleanupMission() {
  if (!mission) return;
  if (mission.guards) for (const g of mission.guards) g.important = false;
  if (mission.target) mission.target.important = false;
  if (mission.car) mission.car.important = player.inCar === mission.car;
  cpMesh.visible = false; garageMesh.visible = false; arrow.visible = false;
  mission = null; mCool = 6; $('mtimer').textContent = '';
}
function completeMission() {
  player.money += mission.reward;
  showMessage('ЗАДАНИЕ ВЫПОЛНЕНО', `+$${mission.reward}`);
  sfx('win'); cleanupMission();
}
function failMission(why) { showMessage('ЗАДАНИЕ ПРОВАЛЕНО', why); sfx('fail'); cleanupMission(); }

function updateMission(dt) {
  const r = refPos();
  for (const s of MSPOTS) { s.m.visible = !mission; s.gem.rotation.y += dt * 2; s.gem.position.y = 1.6 + Math.sin(time * 3) * 0.2; }
  if (!mission) {
    mCool -= dt;
    if (mCool <= 0 && !player.dead) for (const s of MSPOTS) if (Math.hypot(s.x - r.x, s.z - r.z) < 2.6) { startMission(s); break; }
    return;
  }
  mission.timer -= dt;
  $('mtimer').textContent = `${Math.floor(Math.max(0, mission.timer) / 60)}:${String(Math.floor(Math.max(0, mission.timer) % 60)).padStart(2, '0')}`;
  if (mission.timer <= 0) { failMission('Время вышло'); return; }
  if (mission.kind === 'race') {
    const cp = mission.cps[mission.idx];
    cpMesh.visible = true; cpMesh.position.set(cp.x, 0, cp.z);
    if (!player.inCar) { mission.out = (mission.out || 0) + dt; if (mission.out > 10) { failMission('Ты бросил машину'); return; } sub('Вернись в машину!', 0.5); }
    else mission.out = 0;
    if (player.inCar && Math.hypot(cp.x - r.x, cp.z - r.z) < 7) {
      mission.idx++; sfx('pickup');
      if (mission.idx >= mission.cps.length) { completeMission(); return; }
      sub(`Точка ${mission.idx} из ${mission.cps.length}`, 1.5);
    }
  } else if (mission.kind === 'hit') {
    if (mission.target.dead) { completeMission(); return; }
    if (Math.hypot(mission.target.x - r.x, mission.target.z - r.z) > 400) { failMission('Цель скрылась'); return; }
  } else if (mission.kind === 'steal') {
    const c = mission.car;
    if (c.dead) { failMission('Машина уничтожена'); return; }
    if (mission.stage === 0 && player.inCar === c) { mission.stage = 1; sub('Отгони «Скат» в гараж в Порту Мангров — зелёная отметка', 4); }
    if (mission.stage === 1) {
      garageMesh.visible = true; garageMesh.position.set(GARAGE.x, 0, GARAGE.z);
      if (player.inCar !== c) sub('Вернись в золотой «Скат»', 0.5);
      if (Math.hypot(c.x - GARAGE.x, c.z - GARAGE.z) < 5 && Math.abs(c.sp) < 7) {
        if (player.inCar === c) exitCar();
        mission.car = null; completeMission(); c.remove(); return;
      }
    }
  }
  const o = objective();
  if (o && mission.kind !== 'race') {
    arrow.visible = true;
    arrow.position.set(o.x, (o.y || 0) + (o === GARAGE ? 7 : 3.4) + Math.sin(time * 4) * 0.25, o.z);
    arrow.rotation.y += dt * 2;
  } else arrow.visible = false;
}

// =====================================================================
// Камера
// =====================================================================
let camYaw = 0, camPitch = -0.15, camDist = 4.6, lookIdle = 9;
const camTarget = new THREE.Vector3();
function updateCamera(dt) {
  let dist, offR;
  if (player.inCar) {
    const c = player.inCar;
    camTarget.set(c.x, c.y + 1.7, c.z);
    dist = 9 + Math.abs(c.sp) * 0.06 + (c.type === 'van' ? 1.5 : 0); offR = 0;
    lookIdle += dt;
    if (lookIdle > 1.2) {
      const want = c.sp < -2 ? c.heading : Math.abs(c.sp) > 1 ? Math.atan2(c.vx, c.vz) : camYaw;
      camYaw = lerpA(camYaw, want, Math.min(1, dt * 2.5));
      camPitch = lerp(camPitch, -0.2, Math.min(1, dt * 2));
    }
  } else {
    camTarget.set(player.x, player.y + 1.55, player.z);
    const aim = mouse.r && !player.dead;
    dist = aim ? 2.4 : 4.6; offR = aim ? 0.75 : 0.45;
  }
  camDist = lerp(camDist, dist, Math.min(1, dt * 8));
  const cp = Math.cos(camPitch), dx = Math.sin(camYaw) * cp, dy = Math.sin(camPitch), dz = Math.cos(camYaw) * cp;
  const rx = -Math.cos(camYaw), rz = Math.sin(camYaw);
  const bx0 = camTarget.x + rx * offR, bz0 = camTarget.z + rz * offR, by0 = camTarget.y;
  // отодвигаем камеру от стен
  let dd = camDist;
  for (let s = 0.4; s <= camDist; s += 0.3) {
    if (insideSolid(bx0 - dx * s, by0 - dy * s, bz0 - dz * s)) { dd = Math.max(0.6, s - 0.4); break; }
  }
  camera.position.set(bx0 - dx * dd, Math.max(0.35, by0 - dy * dd), bz0 - dz * dd);
  camera.lookAt(bx0 + dx * 30, by0 + dy * 30, bz0 + dz * 30);
  if (shakeAmt > 0.01) {
    camera.position.x += rand(-1, 1) * shakeAmt * 0.3; camera.position.y += rand(-1, 1) * shakeAmt * 0.3;
    shakeAmt *= Math.max(0, 1 - dt * 6);
  }
  const tf = player.inCar ? 68 + Math.min(14, Math.abs(player.inCar.sp) * 0.3) : mouse.r ? 55 : 68;
  if (Math.abs(camera.fov - tf) > 0.1) { camera.fov = lerp(camera.fov, tf, Math.min(1, dt * 6)); camera.updateProjectionMatrix(); }
}

// =====================================================================
// Игрок: перемещение пешком
// =====================================================================
function updatePlayer(dt) {
  if (player.fireCd > 0) player.fireCd -= dt;
  if (player.punchT > 0) player.punchT -= dt;
  if (hurtSnd > 0) hurtSnd -= dt;
  if (player.reloadT > 0) {
    player.reloadT -= dt;
    if (player.reloadT <= 0) { const w = WPN[player.cur], a = player.ammo[player.cur]; const n = Math.min(w.mag - a.mag, a.res); a.mag += n; a.res -= n; }
  }
  if (player.dead) {
    player.deadT += dt;
    player.h.g.position.set(player.x, player.y, player.z);
    if (player.deadT > 4.5) respawn();
    return;
  }
  const w = WPN[player.cur];
  if (mouse.l && (w.auto || mouse.lPressed || w.melee)) playerFire();
  mouse.lPressed = false;
  if (player.inCar) {
    const c = player.inCar;
    player.x = c.x; player.z = c.z; player.y = c.y;
    if (keys.KeyH && c.hornT <= 0) { c.hornT = 0.45; sfx('horn'); for (const p of peds) if (!p.dead && Math.hypot(p.x - c.x, p.z - c.z) < 12 && p.type === 'civ') p.flee(c.x, c.z, 3); }
    return;
  }
  const f = clamp((keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) + joy.y, -1, 1);
  const s = clamp((keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + joy.x, -1, 1);
  const fx = Math.sin(camYaw), fz = Math.cos(camYaw), rx = -fz, rz = fx;
  let mx = fx * f + rx * s, mz = fz * f + rz * s;
  const ml = Math.hypot(mx, mz);
  const aiming = (mouse.r || time - player.lastShot < 0.6) && !w.melee;
  const sprint = keys.ShiftLeft || keys.ShiftRight || Math.hypot(joy.x, joy.y) > 0.92;
  const spd = (aiming ? 3.4 : sprint ? 8.5 : 4.6) * Math.min(1, ml);
  player.moving = ml > 0;
  if (ml > 0) { mx /= ml; mz /= ml; player.x += mx * spd * dt; player.z += mz * spd * dt; }
  if (aiming || player.punchT > 0) player.heading = lerpA(player.heading, camYaw, Math.min(1, dt * 18));
  else if (ml > 0) player.heading = lerpA(player.heading, Math.atan2(mx, mz), Math.min(1, dt * 10));
  player.x += player.kx * dt; player.z += player.kz * dt;
  player.kx *= Math.max(0, 1 - dt * 4); player.kz *= Math.max(0, 1 - dt * 4);
  const gh = groundH(player.x, player.z);
  if (keys.Space && player.grounded) { player.vy = 6.2; player.grounded = false; }
  player.vy -= 18 * dt; player.y += player.vy * dt;
  if (player.y <= gh) { player.y = gh; player.vy = 0; player.grounded = true; }
  resolveCircle(player, 0.38);
  player.h.g.position.set(player.x, player.y, player.z);
  player.h.g.rotation.y = player.heading;
  animHuman(player.h, ml > 0 ? spd : 0, dt, aiming, player.punchT);
}

// =====================================================================
// Интерфейс
// =====================================================================
const el = {
  money: $('money'), hp: $('hpbar'), ar: $('arbar'), arw: $('arw'), wname: $('wname'), wammo: $('wammo'), stars: $('stars'),
  clock: $('clock'), district: $('district'), msg: $('msg'), sub: $('sub'), hint: $('hint'), cross: $('cross'),
  speedo: $('speedo'), radio: $('radio'), dmg: $('dmg'),
};
const cache = {};
const setText = (k, node, v) => { if (cache[k] !== v) { cache[k] = v; node.textContent = v; } };
let msgT = 0, subT = 0, distT = 0, radioT = 0, lastDistrict = '', shownMoney = 250;
function showMessage(big, small = '', dur = 3.5) {
  el.msg.replaceChildren();
  const b = document.createElement('b'); b.textContent = big; el.msg.append(b);
  if (small) { const s = document.createElement('span'); s.textContent = small; el.msg.append(s); }
  el.msg.classList.add('show'); msgT = dur;
}
function sub(text, dur = 3) { el.sub.textContent = text; el.sub.classList.add('show'); subT = dur; }
function showRadio() {
  const st = STATIONS[AU.station];
  el.radio.textContent = st ? `Радио: ${st.name}` : 'Радио выключено';
  el.radio.classList.add('show'); radioT = 2.5;
}
function nextStation() {
  AU.station = (AU.station + 1) % (STATIONS.length + 1);
  AU.step = 0;
  if (player.inCar) { musicOn(true); showRadio(); }
}

const wctx = $('wicon').getContext('2d');
function drawWeaponIcon() {
  const g = wctx, id = player.cur;
  g.clearRect(0, 0, 110, 64);
  g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 2;
  const R = (x, y, w, h) => { g.fillRect(x, y, w, h); g.strokeRect(x, y, w, h); };
  if (id === 0) { g.beginPath(); g.roundRect(36, 18, 38, 30, 8); g.fill(); g.stroke(); for (let k = 0; k < 4; k++) g.strokeRect(38 + k * 9, 14, 8, 12); }
  else if (id === 1) { R(30, 22, 48, 11); R(32, 31, 13, 20); }
  else if (id === 2) { R(26, 22, 56, 12); R(48, 32, 10, 22); R(30, 32, 9, 14); }
  else if (id === 3) { R(14, 24, 82, 8); R(18, 32, 50, 6); R(72, 26, 22, 16); }
  else if (id === 4) { R(10, 22, 70, 10); R(78, 22, 20, 18); R(44, 32, 10, 18); R(26, 32, 8, 14); }
  else if (id === 5) { R(10, 24, 86, 14); R(40, 38, 10, 14); g.fillStyle = '#ff5a5a'; g.beginPath(); g.moveTo(96, 24); g.lineTo(106, 31); g.lineTo(96, 38); g.fill(); g.stroke(); }
}

const mm = $('minimap'), mg = mm.getContext('2d'), MR = mm.width / 2, MZ = 0.9;
function miniXY(x, z, px, pz, th, clampR) {
  const dx = (x - px) * MZ, dz = (z - pz) * MZ, c = Math.cos(th), s = Math.sin(th);
  let X = dx * c - dz * s, Y = dx * s + dz * c;
  const d = Math.hypot(X, Y), lim = MR - 12;
  if (d > lim) { if (!clampR) return null; X *= lim / d; Y *= lim / d; }
  return [MR + X, MR + Y];
}
function dot(p, col, r) { if (!p) return; mg.fillStyle = col; mg.beginPath(); mg.arc(p[0], p[1], r, 0, 7); mg.fill(); mg.strokeStyle = '#000'; mg.lineWidth = 1.5; mg.stroke(); }
function letter(p, ch, col) {
  if (!p) return;
  mg.fillStyle = col; mg.beginPath(); mg.arc(p[0], p[1], 8, 0, 7); mg.fill(); mg.strokeStyle = '#000'; mg.lineWidth = 1.5; mg.stroke();
  mg.fillStyle = '#fff'; mg.font = '11px "Russo One", sans-serif'; mg.textAlign = 'center'; mg.textBaseline = 'middle'; mg.fillText(ch, p[0], p[1] + 1);
}
function drawMinimap() {
  const r = refPos(), px = r.x, pz = r.z;
  const th = -Math.PI / 2 - Math.atan2(Math.cos(camYaw), Math.sin(camYaw));
  mg.clearRect(0, 0, mm.width, mm.height);
  mg.save();
  mg.beginPath(); mg.arc(MR, MR, MR - 3, 0, 7); mg.clip();
  mg.fillStyle = '#1b6f8a'; mg.fillRect(0, 0, mm.width, mm.height);
  mg.translate(MR, MR); mg.rotate(th); mg.scale(MZ, MZ);
  mg.drawImage(mapCanvas, -(px + mapCanvas.ox), -(pz + mapCanvas.oz));
  mg.restore();
  for (const p of pickups) if (p.active && !p.temp) dot(miniXY(p.x, p.z, px, pz, th), p.kind === 'weapon' ? '#ffd23f' : p.kind === 'health' ? '#ff3a5a' : p.kind === 'armor' ? '#3ab8ff' : '#45ff8a', 3);
  const flash = Math.sin(time * 14) > 0;
  for (const p of peds) if (p.type === 'cop' && !p.dead && p.state === 'attack') dot(miniXY(p.x, p.z, px, pz, th), '#ff3030', 3.5);
  for (const c of cars) if (c.ai && c.ai.mode === 'police') dot(miniXY(c.x, c.z, px, pz, th), flash ? '#ff3030' : '#3a7bff', 5);
  if (!mission) for (const s of MSPOTS) letter(miniXY(s.x, s.z, px, pz, th, true), s.letter, '#ff3fa4');
  const o = objective();
  if (o) dot(miniXY(o.x, o.z, px, pz, th, true), '#ffd23f', 6);
  if (mission && mission.kind === 'steal' && mission.stage === 1) dot(miniXY(GARAGE.x, GARAGE.z, px, pz, th, true), '#45ff8a', 6);
  // игрок
  const h = player.inCar ? player.inCar.heading : player.heading;
  mg.save(); mg.translate(MR, MR); mg.rotate(th + Math.atan2(Math.cos(h), Math.sin(h)) + Math.PI / 2);
  mg.fillStyle = '#fff'; mg.strokeStyle = '#000'; mg.lineWidth = 2;
  mg.beginPath(); mg.moveTo(0, -9); mg.lineTo(6.5, 7); mg.lineTo(0, 3.5); mg.lineTo(-6.5, 7); mg.closePath(); mg.fill(); mg.stroke();
  mg.restore();
  // север
  const nx = MR + Math.cos(th - Math.PI / 2) * (MR - 12), ny = MR + Math.sin(th - Math.PI / 2) * (MR - 12);
  letter([nx, ny], 'С', '#2b1650');
  mg.strokeStyle = '#120826'; mg.lineWidth = 5; mg.beginPath(); mg.arc(MR, MR, MR - 3, 0, 7); mg.stroke();
  mg.strokeStyle = '#ff4fa3'; mg.lineWidth = 2; mg.beginPath(); mg.arc(MR, MR, MR - 6, 0, 7); mg.stroke();
}

function drawBigMap() {
  const cv = $('bigmapc'), W = mapCanvas.width, H = mapCanvas.height;
  const sc = Math.min((innerWidth * 0.94) / W, (innerHeight * 0.9) / H);
  cv.width = Math.floor(W * sc); cv.height = Math.floor(H * sc);
  const g = cv.getContext('2d');
  g.drawImage(mapCanvas, 0, 0, cv.width, cv.height);
  const P = (x, z) => [(x + mapCanvas.ox) * sc, (z + mapCanvas.oz) * sc];
  const circ = (x, z, col, r) => { const [a, b] = P(x, z); g.fillStyle = col; g.beginPath(); g.arc(a, b, r, 0, 7); g.fill(); g.strokeStyle = '#000'; g.lineWidth = 1.5; g.stroke(); };
  g.font = `${Math.max(12, 15 * sc * 1.4)}px "Russo One", sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  for (const [name, x, z] of [['Даунтаун', 2 * B, 2 * B], ['Порт Мангров', 2 * B, 7.4 * B], ['Старый квартал', 5.5 * B, 2.6 * B], ['Пальмовые холмы', 5.5 * B, 7.6 * B], ['Бульвар Фламинго', 8.5 * B, 6.4 * B], ['Коралловый пляж', SIZE + 48, 2.2 * B]]) {
    const [a, b] = P(x, z); g.fillStyle = 'rgba(20,8,40,.7)'; g.fillText(name, a + 1.5, b + 1.5); g.fillStyle = '#fff'; g.fillText(name, a, b);
  }
  for (const p of pickups) if (p.active && !p.temp) circ(p.x, p.z, p.kind === 'weapon' ? '#ffd23f' : p.kind === 'health' ? '#ff3a5a' : p.kind === 'armor' ? '#3ab8ff' : '#45ff8a', 4);
  if (!mission) for (const s of MSPOTS) { circ(s.x, s.z, '#ff3fa4', 10); const [a, b] = P(s.x, s.z); g.fillStyle = '#fff'; g.font = '13px "Russo One", sans-serif'; g.fillText(s.letter, a, b + 1); }
  const o = objective(); if (o) circ(o.x, o.z, '#ffd23f', 8);
  if (mission && mission.kind === 'steal' && mission.stage === 1) circ(GARAGE.x, GARAGE.z, '#45ff8a', 8);
  const [qx, qz] = P(HOSP_SPAWN.x, HOSP_SPAWN.z); g.fillStyle = '#ff3a5a'; g.fillRect(qx - 7, qz - 2, 14, 4); g.fillRect(qx - 2, qz - 7, 4, 14);
  const r = refPos(), h = player.inCar ? player.inCar.heading : player.heading, [ax, az] = P(r.x, r.z);
  g.save(); g.translate(ax, az); g.rotate(Math.atan2(Math.cos(h), Math.sin(h)) + Math.PI / 2);
  g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, -11); g.lineTo(8, 9); g.lineTo(0, 4); g.lineTo(-8, 9); g.closePath(); g.fill(); g.stroke();
  g.restore();
}

function updateHUD(dt) {
  shownMoney = Math.abs(player.money - shownMoney) < 1 ? player.money : lerp(shownMoney, player.money, Math.min(1, dt * 6));
  setText('m', el.money, '$' + String(Math.max(0, Math.round(shownMoney))).padStart(8, '0'));
  const hp = `${clamp(player.hp, 0, 100)}%`; if (cache.hp !== hp) { cache.hp = hp; el.hp.style.width = hp; }
  const ar = `${clamp(player.armor, 0, 100)}%`; if (cache.ar !== ar) { cache.ar = ar; el.ar.style.width = ar; el.arw.style.visibility = player.armor > 0 ? 'visible' : 'hidden'; }
  const w = WPN[player.cur], a = player.ammo[player.cur];
  setText('wn', el.wname, w.name);
  setText('wa', el.wammo, w.melee ? '' : player.reloadT > 0 ? 'перезарядка' : `${a.mag} | ${a.res}`);
  const s = stars(), st = '★'.repeat(5);
  const sh = `<b>${st.slice(0, s)}</b>${st.slice(s)}`;
  if (cache.st !== sh) { cache.st = sh; el.stars.innerHTML = sh; }
  el.stars.classList.toggle('flash', starFlash > 0);
  const mins = Math.floor(18 * 60 + 30 + time) % 1440;
  setText('cl', el.clock, `${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}`);
  const r = refPos(), dname = districtOf(r.x, r.z);
  if (dname !== lastDistrict) { lastDistrict = dname; el.district.textContent = dname; el.district.classList.add('show'); distT = 3; }
  if ((distT -= dt) <= 0) el.district.classList.remove('show');
  if ((msgT -= dt) <= 0) el.msg.classList.remove('show');
  if ((subT -= dt) <= 0) el.sub.classList.remove('show');
  if ((radioT -= dt) <= 0) el.radio.classList.remove('show');
  // подсказки
  let hint = '';
  if (!player.inCar && !player.dead) {
    for (const c of cars) if (!c.dead && c.upright() && Math.hypot(c.x - player.x, c.z - player.z) < 4.2) { hint = touchMode ? (c.driver === 'ai' ? 'Кнопка «Машина» — вытащить водителя и угнать' : 'Кнопка «Машина» — сесть') : c.driver === 'ai' ? '<kbd>F</kbd> вытащить водителя и угнать' : '<kbd>F</kbd> сесть в машину'; break; }
  } else if (player.inCar && !touchMode) hint = '<kbd>F</kbd> выйти  <kbd>Q</kbd> радио  <kbd>H</kbd> гудок';
  if (cache.hint !== hint) { cache.hint = hint; el.hint.innerHTML = hint; el.hint.classList.toggle('show', !!hint); }
  el.speedo.classList.toggle('hidden', !player.inCar);
  if (player.inCar) setText('sp', el.speedo, `${Math.round(Math.abs(player.inCar.sp) * 3.6)} км/ч`);
  el.cross.style.display = player.dead || (player.inCar && WPN[player.cur].melee) ? 'none' : '';
  el.cross.classList.toggle('aim', mouse.r);
  if (hitMarkT > 0) hitMarkT -= dt;
  el.cross.classList.toggle('hitm', hitMarkT > 0);
  dmgFlash = Math.max(0, dmgFlash - dt * 1.5);
  el.dmg.style.opacity = Math.max(dmgFlash, player.hp < 25 && !player.dead ? 0.35 + Math.sin(time * 6) * 0.15 : 0);
  updateTouchUI();
  drawMinimap();
}

// =====================================================================
// Ввод, пауза, запуск
// =====================================================================
let state = 'title', paused = false, lockFailed = false, bigMap = false, bloomOn = !isTouch;
const overlay = $('overlay'), playBtn = $('play');

function requestLock() {
  if (lockFailed) return;
  try { const r = canvas.requestPointerLock(); if (r && r.catch) r.catch(() => { lockFailed = true; setPaused(false); }); }
  catch (e) { lockFailed = true; }
}
function setPaused(p) {
  paused = p;
  if (p) {
    overlay.classList.remove('hidden');
    $('tag').textContent = 'Пауза';
    playBtn.textContent = 'Продолжить';
    musicOn(false); engineSound(false, 0);
  } else {
    overlay.classList.add('hidden');
    if (player.inCar) musicOn(true);
  }
}
document.addEventListener('pointerlockchange', () => {
  if (document.pointerLockElement === canvas) { if (state === 'play' && !bigMap) setPaused(false); }
  else if (state === 'play' && !lockFailed && !bigMap) setPaused(true);
});
document.addEventListener('pointerlockerror', () => { lockFailed = true; if (state === 'play') setPaused(false); });

playBtn.addEventListener('click', () => {
  audioInit();
  if (touchMode) {
    lockFailed = true;
    const de = document.documentElement;
    try { const r = de.requestFullscreen && de.requestFullscreen({ navigationUI: 'hide' }); if (r && r.then) r.then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); } catch (e) { /* без полного экрана */ }
  }
  if (state === 'title') {
    state = 'play';
    $('hud').classList.remove('hidden');
    overlay.classList.add('hidden');
    drawWeaponIcon();
    showMessage('НЕОН-БЭЙ', 'Город твой. Розовые столбы света — задания');
    sub(touchMode ? 'Рядом стоит спорткар — подойди и нажми «Машина»' : 'Рядом стоит спорткар — подойди и нажми F', 5);
  } else setPaused(false);
  requestLock();
});

addEventListener('keydown', (e) => {
  keys[e.code] = true;
  if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault();
  if (state !== 'play' || e.repeat) return;
  if (e.code === 'KeyM') {
    toggleMap();
    return;
  }
  if (bigMap && e.code === 'Escape') { bigMap = false; $('bigmap').classList.add('hidden'); return; }
  if (paused || bigMap) return;
  switch (e.code) {
    case 'KeyF': case 'Enter': tryEnterExit(); break;
    case 'KeyR': startReload(); break;
    case 'KeyQ': nextStation(); break;
    case 'KeyB': bloomOn = !bloomOn; sub(bloomOn ? 'Свечение включено' : 'Свечение выключено', 1.5); break;
    case 'KeyP': case 'Escape': if (lockFailed || !document.pointerLockElement) setPaused(true); break;
    default:
      if (/^Digit[1-6]$/.test(e.code)) selectWeapon(+e.code[5] - 1);
  }
});
addEventListener('keyup', (e) => { keys[e.code] = false; });
addEventListener('blur', () => { for (const k in keys) keys[k] = false; mouse.l = mouse.r = false; });
canvas.addEventListener('mousedown', (e) => {
  if (state !== 'play' || paused) return;
  if (!document.pointerLockElement && !lockFailed) requestLock();
  if (e.button === 0) { mouse.l = true; mouse.lPressed = true; }
  if (e.button === 2) mouse.r = true;
});
addEventListener('mouseup', (e) => { if (e.button === 0) mouse.l = false; if (e.button === 2) mouse.r = false; });
addEventListener('mousemove', (e) => {
  if (state !== 'play' || paused || bigMap) return;
  if (document.pointerLockElement !== canvas && !lockFailed) return;
  camYaw -= e.movementX * 0.0023;
  camPitch = clamp(camPitch - e.movementY * 0.0023, -1.1, 0.75);
  lookIdle = 0;
});
addEventListener('wheel', (e) => { if (state === 'play' && !paused) cycleWeapon(e.deltaY > 0 ? 1 : -1); }, { passive: true });
addEventListener('contextmenu', (e) => e.preventDefault());

// =====================================================================
// Сенсорное управление (телефон, планшет)
// =====================================================================
const joy = { x: 0, y: 0 };
let touchMode = false, joyId = null, joyOX = 0, joyOY = 0, lookId = null, lookX = 0, lookY = 0;
const jb = $('joyBase'), jk = $('joyKnob');
function enableTouch() { touchMode = true; document.body.classList.add('touch'); }
if (isTouch) enableTouch();
addEventListener('touchstart', () => { if (!touchMode) enableTouch(); }, { passive: true });

function toggleMap() {
  bigMap = !bigMap; $('bigmap').classList.toggle('hidden', !bigMap);
  if (bigMap) drawBigMap();
}
$('bigmap').addEventListener('click', () => { if (bigMap) toggleMap(); });

// Автоприцел для пальцев: ближайшая цель в конусе перед камерой, враги в приоритете.
function aimAssist() {
  let best = null, bs = 0.6;
  for (const p of peds) {
    if (p.dead) continue;
    const dx = p.x - player.x, dz = p.z - player.z, d = Math.hypot(dx, dz);
    if (d > 32 || d < 0.8) continue;
    const ang = Math.abs(wrapA(Math.atan2(dx, dz) - camYaw));
    if (ang > 0.6) continue;
    const score = ang + (p.state === 'attack' ? 0 : 0.2) + d * 0.004;
    if (score < bs && hasLOS(player.x, player.z, p.x, p.z)) { bs = score; best = p; }
  }
  if (!best) return;
  const dx = best.x - player.x, dz = best.z - player.z;
  camYaw = Math.atan2(dx, dz);
  camPitch = clamp(Math.atan2(best.y + 1.15 - (player.y + 1.55), Math.hypot(dx, dz)), -1.1, 0.75);
  player.heading = camYaw;
  updateCamera(0);
  camera.lookAt(best.x, best.y + 1.15, best.z);
  camera.updateMatrixWorld();
}

const tzone = $('tzone');
tzone.addEventListener('touchstart', (e) => {
  e.preventDefault();
  for (const t of e.changedTouches) {
    if (t.clientX < innerWidth * 0.42 && joyId === null) {
      joyId = t.identifier; joyOX = t.clientX; joyOY = t.clientY;
      jb.style.left = joyOX + 'px'; jb.style.top = joyOY + 'px'; jb.classList.add('act');
    } else if (lookId === null) { lookId = t.identifier; lookX = t.clientX; lookY = t.clientY; }
  }
}, { passive: false });
tzone.addEventListener('touchmove', (e) => {
  e.preventDefault();
  for (const t of e.changedTouches) {
    if (t.identifier === joyId) {
      let dx = t.clientX - joyOX, dy = t.clientY - joyOY;
      const d = Math.hypot(dx, dy), R = 55;
      if (d > R) { dx *= R / d; dy *= R / d; }
      jk.style.transform = `translate(${dx}px,${dy}px)`;
      if (d / R < 0.12) { joy.x = 0; joy.y = 0; } else { joy.x = dx / R; joy.y = -dy / R; }
    } else if (t.identifier === lookId) {
      if (state === 'play' && !paused && !bigMap) {
        camYaw -= (t.clientX - lookX) * 0.006;
        camPitch = clamp(camPitch - (t.clientY - lookY) * 0.004, -1.1, 0.75);
        lookIdle = 0;
      }
      lookX = t.clientX; lookY = t.clientY;
    }
  }
}, { passive: false });
const touchEnd = (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === joyId) {
      joyId = null; joy.x = 0; joy.y = 0;
      jk.style.transform = ''; jb.classList.remove('act'); jb.style.left = ''; jb.style.top = '';
    }
    if (t.identifier === lookId) lookId = null;
  }
};
tzone.addEventListener('touchend', touchEnd);
tzone.addEventListener('touchcancel', touchEnd);

function tbtn(id, down, up) {
  const b = $(id);
  b.addEventListener('touchstart', (e) => {
    e.preventDefault(); e.stopPropagation();
    if (state !== 'play' || paused) return;
    b.classList.add('on'); if (down) down();
  }, { passive: false });
  const off = (e) => { e.preventDefault(); b.classList.remove('on'); if (up) up(); };
  b.addEventListener('touchend', off);
  b.addEventListener('touchcancel', off);
}
tbtn('bFire', () => { mouse.l = true; mouse.lPressed = true; }, () => { mouse.l = false; });
tbtn('bAim', () => { mouse.r = !mouse.r; $('bAim').classList.toggle('lock', mouse.r); });
tbtn('bJump', () => { keys.Space = true; }, () => { keys.Space = false; });
tbtn('bCar', tryEnterExit);
tbtn('bWpn', () => cycleWeapon(1));
tbtn('bRel', startReload);
tbtn('bHorn', () => { keys.KeyH = true; }, () => { keys.KeyH = false; });
tbtn('bRadio', nextStation);
tbtn('bMap', toggleMap);
tbtn('bPause', () => setPaused(true));

function updateTouchUI() {
  if (!touchMode) return;
  setText('bj', $('bJump'), player.inCar ? 'Ручник' : 'Прыжок');
  setText('bc', $('bCar'), player.inCar ? 'Выйти' : 'Машина');
  const inCar = !!player.inCar;
  if (cache.tic !== inCar) { cache.tic = inCar; $('bHorn').classList.toggle('hidden', !inCar); $('bRadio').classList.toggle('hidden', !inCar); }
}

// =====================================================================
// Старт мира и главный цикл
// =====================================================================
{
  const bk = blockAt(8, 4), p = cornerPos(bk, 0, 2.2);
  player.x = p.x + 6; player.z = p.z; player.y = groundH(player.x, player.z);
  camYaw = Math.PI; player.heading = Math.PI;
  const sc = new Car('sport', bk.x0 - 6.6, bk.z0 + 14, 0, '#ff4fa3');
  sc.important = false;
  addPickup('weapon', player.x + 3, player.z + 4, { wid: 2 });
  seedPickups();
  for (let k = 0; k < 4; k++) spawnTick(true);
}

function update(dt) {
  time += dt;
  updatePlayer(dt);
  for (const c of cars) {
    let ctrl = PARKED;
    if (c.driver === 'player') ctrl = player.dead ? PARKED : playerCarCtrl();
    else if (c.driver === 'ai' && c.ai) ctrl = c.ai.mode === 'police' ? policeCtrl(c, dt) : c.ai.mode === 'traffic' ? trafficCtrl(c, dt) : PARKED;
    c.update(dt, ctrl);
  }
  carCollisions();
  for (const c of cars) carVsPeople(c);
  for (let i = peds.length - 1; i >= 0; i--) peds[i].update(dt);
  if (player.inCar) { player.x = player.inCar.x; player.z = player.inCar.z; }
  updateRockets(dt);
  updatePickups(dt);
  updateMission(dt);
  updateWanted(dt);
  spawnTimer -= dt;
  if (spawnTimer <= 0) { spawnTimer = 0.5; spawnTick(); }
  updateCamera(dt);
  const r = refPos();
  AU.listener.x = r.x; AU.listener.z = r.z;
  engineSound(!!player.inCar && !player.inCar.dead, player.inCar ? player.inCar.sp : 0);
  updateHUD(dt);
}
let spawnTimer = 0;

let titleT = 0, last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (state === 'title') {
    titleT += dt * 0.04;
    const cx = SIZE * 0.62, cz = SIZE * 0.5;
    camera.position.set(cx + Math.cos(titleT) * 330, 120, cz + Math.sin(titleT) * 330);
    camera.lookAt(cx, 10, cz);
    sunFollow(cx, cz);
    for (const c of cars) c.update(dt, c.driver === 'ai' && c.ai && c.ai.mode === 'traffic' ? trafficCtrl(c, dt) : PARKED);
    for (const p of peds) p.update(dt);
  } else if (!paused && !bigMap) {
    update(dt);
    sunFollow(camera.position.x, camera.position.z);
  }
  if (!paused && !bigMap) updateFX(dt);
  skyFollow();
  if (bloomOn) composer.render(); else renderer.render(scene, camera);
}
playBtn.disabled = false;
playBtn.textContent = 'Играть';
requestAnimationFrame(frame);

// для отладки из консоли
window.__nb = { player, cars, peds, giveWeapon, crime, damagePlayer, startMission: (i) => startMission(MSPOTS[i]), get mission() { return mission; }, get heat() { return heat; }, step(n) { for (let i = 0; i < n; i++) { update(0.033); updateFX(0.033); } } };
