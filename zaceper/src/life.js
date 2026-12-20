// Жизнь на станциях: лужи с бликами, люди (в дождь — с зонтами), голуби и табло отправлений.
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { PLATFORM_H, PLATFORM_HALF, PLATFORM_HALF_W, STATION_SPACING, stationName } from './config.js';

const rnd = (a, b) => a + Math.random() * (b - a);
const pad = (n) => String(n).padStart(2, '0');

// --- общие ресурсы ---
let R = null;
function res() {
  if (R) return R;
  // лужа: неровное пятно (альфа) + рябь (нормали), рябь сдвигаем во времени
  const ac = document.createElement('canvas'); ac.width = ac.height = 256;
  const ax = ac.getContext('2d');
  ax.fillStyle = '#000'; ax.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 14; i++) {
    const x = 128 + rnd(-60, 60), y = 128 + rnd(-40, 40), r = rnd(30, 70);
    const g = ax.createRadialGradient(x, y, r * 0.3, x, y, r);
    g.addColorStop(0, 'rgba(255,255,255,0.9)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    ax.fillStyle = g; ax.beginPath(); ax.arc(x, y, r, 0, 7); ax.fill();
  }
  const alpha = new THREE.CanvasTexture(ac);
  const nc = document.createElement('canvas'); nc.width = nc.height = 128;
  const nx = nc.getContext('2d'), img = nx.createImageData(128, 128);
  const h = new Float32Array(128 * 128);
  for (let k = 0; k < 40; k++) { // круги ряби от капель
    const cx = Math.random() * 128, cy = Math.random() * 128, rr = rnd(4, 14);
    for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) {
      let dx = x - cx, dy = y - cy; dx -= Math.round(dx / 128) * 128; dy -= Math.round(dy / 128) * 128;
      const d = Math.hypot(dx, dy); h[y * 128 + x] += Math.sin(d * 1.3) * Math.exp(-Math.abs(d - rr) * 0.5) * 0.5;
    }
  }
  for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) {
    const i = y * 128 + x, hx = h[y * 128 + ((x + 1) & 127)] - h[i], hy = h[((y + 1) & 127) * 128 + x] - h[i];
    img.data[i * 4] = 128 + hx * 90; img.data[i * 4 + 1] = 128 + hy * 90; img.data[i * 4 + 2] = 255; img.data[i * 4 + 3] = 255;
  }
  nx.putImageData(img, 0, 0);
  const normal = new THREE.CanvasTexture(nc); normal.wrapS = normal.wrapT = THREE.RepeatWrapping; normal.repeat.set(3, 3);
  const mPuddle = new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.03, metalness: 0.1, alphaMap: alpha, transparent: true, opacity: 0, depthWrite: false, normalMap: normal, normalScale: new THREE.Vector2(0.35, 0.35), polygonOffset: true, polygonOffsetFactor: -2, envMapIntensity: 1.6 });
  const gPuddle = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);

  // люди
  const M = (c, r = 0.85) => new THREE.MeshStandardMaterial({ color: c, roughness: r });
  const coats = [0x2b2f36, 0x3b2a22, 0x1d2a3a, 0x4a4d52, 0x5a1f22, 0x24352a, 0x6b5a45, 0x202020].map((c) => M(c));
  const pants = [0x1a1c20, 0x2a2e38, 0x30302c].map((c) => M(c));
  const skins = [0xe0b89a, 0xc99a7c, 0xa87858].map((c) => M(c, 0.6));
  const hats = [0x111111, 0x3a3a3a, 0x7a1d1d, 0x1f3550].map((c) => M(c));
  const umb = [0x0f0f12, 0x1d3f6e, 0x6e1d26, 0x2c4a2c].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.35, side: THREE.DoubleSide }));
  const mScreen = new THREE.MeshStandardMaterial({ color: 0x0a0a0a, emissive: 0x9fd0ff, emissiveIntensity: 1.6 });
  const G = {
    leg: new THREE.CylinderGeometry(0.06, 0.055, 0.82, 8).translate(0, -0.41, 0),
    shoe: new THREE.BoxGeometry(0.1, 0.06, 0.22),
    coat: new THREE.CylinderGeometry(0.19, 0.25, 0.78, 12).scale(1, 1, 0.7),
    arm: new THREE.CylinderGeometry(0.05, 0.045, 0.62, 8).translate(0, -0.31, 0),
    head: new THREE.SphereGeometry(0.105, 14, 12).scale(0.92, 1.08, 1),
    hat: new THREE.SphereGeometry(0.112, 14, 8, 0, Math.PI * 2, 0, Math.PI * 0.55),
    canopy: new THREE.ConeGeometry(0.62, 0.28, 12, 1, true),
    stick: new THREE.CylinderGeometry(0.012, 0.012, 0.95, 5),
    phone: new THREE.BoxGeometry(0.07, 0.13, 0.012),
    bag: new THREE.BoxGeometry(0.26, 0.3, 0.12),
  };
  // голуби
  const mBird = M(0x6f747c, 0.7), mBird2 = M(0x4f6a63, 0.5), mBeak = M(0x2a2a2a);
  const B = {
    body: new THREE.SphereGeometry(0.09, 10, 8).scale(1, 0.8, 1.45),
    head: new THREE.SphereGeometry(0.045, 8, 6),
    beak: new THREE.ConeGeometry(0.012, 0.035, 5).rotateX(Math.PI / 2),
    wing: new THREE.PlaneGeometry(0.2, 0.09).translate(0.1, 0, 0).rotateX(-Math.PI / 2),
  };
  R = { mPuddle, gPuddle, coats, pants, skins, hats, umb, mScreen, G, mBird, mBird2, mBeak, B };
  return R;
}

function person(r) {
  const p = new THREE.Group(), body = new THREE.Group(); p.add(body);
  const coat = r.coats[(Math.random() * r.coats.length) | 0], pant = r.pants[(Math.random() * r.pants.length) | 0], skin = r.skins[(Math.random() * r.skins.length) | 0];
  const tall = rnd(0.92, 1.08);
  body.scale.setScalar(tall);
  const add = (g, m, par, x, y, z) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; par.add(o); return o; };
  for (const s of [-1, 1]) { add(r.G.leg, pant, body, s * 0.09, 0.86, 0); add(r.G.shoe, r.pants[0], body, s * 0.09, 0.03, 0.04); }
  add(r.G.coat, coat, body, 0, 1.22, 0);
  const head = new THREE.Group(); head.position.y = 1.72; body.add(head);
  add(r.G.head, skin, head, 0, 0, 0);
  if (Math.random() < 0.6) add(r.G.hat, r.hats[(Math.random() * r.hats.length) | 0], head, 0, 0.02, -0.005);
  const arms = [-1, 1].map((s) => { const a = new THREE.Group(); a.position.set(s * 0.23, 1.56, 0); body.add(a); add(r.G.arm, coat, a, 0, 0, 0); a.rotation.z = s * 0.08; return a; });
  const pose = Math.random();
  const u = { p, body, head, arms, pose: pose < 0.35 ? 'phone' : pose < 0.55 ? 'bag' : 'idle', t: Math.random() * 10 };
  // телефон в руке — светится экран
  if (u.pose === 'phone') { arms[1].rotation.x = -1.2; arms[1].rotation.z = 0.35; const ph = add(r.G.phone, r.mScreen, arms[1], 0, -0.6, 0.02); ph.rotation.x = 1.1; head.rotation.x = 0.35; }
  if (u.pose === 'bag') add(r.G.bag, r.pants[1], arms[0], 0, -0.7, 0);
  // зонт — виден только под дождём
  const um = new THREE.Group(); um.position.set(0.18, 1.5, 0.05); body.add(um);
  add(r.G.stick, r.pants[0], um, 0, 0.45, 0);
  add(r.G.canopy, r.umb[(Math.random() * r.umb.length) | 0], um, 0, 0.98, 0).castShadow = true;
  um.rotation.z = 0.12; um.visible = false;
  u.umb = um;
  if (u.pose !== 'phone') { arms[1].rotation.x = -0.5; arms[1].rotation.z = 0.2; }
  return u;
}

function pigeon(r) {
  const g = new THREE.Group();
  const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); g.add(o); return o; };
  add(r.B.body, Math.random() < 0.3 ? r.mBird2 : r.mBird, 0, 0.09, 0);
  const head = new THREE.Group(); head.position.set(0, 0.16, 0.1); g.add(head);
  head.add(new THREE.Mesh(r.B.head, r.mBird2)); const bk = new THREE.Mesh(r.B.beak, r.mBeak); bk.position.set(0, -0.005, 0.05); head.add(bk);
  const wings = [-1, 1].map((s) => { const w = new THREE.Mesh(r.B.wing, r.mBird); w.position.set(s * 0.06, 0.12, 0); w.scale.x = s; g.add(w); w.visible = false; return w; });
  return { g, head, wings, t: Math.random() * 5, state: 'peck', vel: new THREE.Vector3() };
}

// табло отправлений
function makeBoard() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 160;
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 16;
  const mat = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 1.3, roughness: 0.4 });
  return { c, tex, mat };
}
function drawBoard(b, name, rows, clockStr) {
  const x = b.c.getContext('2d');
  x.fillStyle = '#07080a'; x.fillRect(0, 0, 512, 160);
  x.fillStyle = '#ffb21c'; x.font = '600 22px Oswald, Arial Narrow, Arial'; x.textBaseline = 'middle';
  x.fillText(TR('ОТПРАВЛЕНИЕ'), 14, 18); x.textAlign = 'right'; x.fillText(clockStr, 498, 18); x.textAlign = 'left';
  x.fillStyle = '#ffb21c33'; x.fillRect(10, 33, 492, 2);
  x.font = '500 21px Oswald, Arial Narrow, Arial';
  const list = rows.length ? rows : [{ t: '--:--', n: TR('Ожидайте объявления'), s: '' }];
  list.slice(0, 4).forEach((r, i) => {
    const y = 54 + i * 28;
    x.fillStyle = r.hot ? '#7dff6a' : '#ffb21c';
    x.fillText(r.t, 14, y); x.fillText(r.n, 92, y); x.textAlign = 'right'; x.fillText(r.s, 498, y); x.textAlign = 'left';
  });
  b.tex.needsUpdate = true;
}

// вызывается из World.buildStation
export function decorateStation(g, i, own, kind, boxes) {
  const r = res();
  const X = i * STATION_SPACING;
  const L = { people: [], birds: [], puddles: [], board: null, i };
  // лужи на платформе
  const np = kind === 'big' ? 14 : kind === 'small' ? 6 : 10;
  // маска тех же луж для настоящих отражений: 2048×32 на всю платформу
  const mc = document.createElement('canvas'); mc.width = 2048; mc.height = 32;
  const mx = mc.getContext('2d'); mx.fillStyle = '#000'; mx.fillRect(0, 0, 2048, 32);
  const PL = PLATFORM_HALF * 2, PW = PLATFORM_HALF_W * 2;
  for (let k = 0; k < np; k++) {
    const m = new THREE.Mesh(r.gPuddle, r.mPuddle);
    const px = rnd(-140, 140), pz = rnd(-1.9, 1.9), sx = rnd(1.2, 3.6), sz = rnd(0.8, 1.8), ry = rnd(0, 3.14);
    m.position.set(px, PLATFORM_H + 0.012, pz);
    m.scale.set(sx, 1, sz); m.rotation.y = ry;
    m.renderOrder = 2; m.receiveShadow = true;
    g.add(m);
    mx.save(); mx.translate((px / PL + 0.5) * 2048, (pz / PW + 0.5) * 32); mx.rotate(-ry); mx.scale(sx * 2048 / PL * 0.42, sz * 32 / PW * 0.42);
    const gr = mx.createRadialGradient(0, 0, 0.2, 0, 0, 1); gr.addColorStop(0, '#fff'); gr.addColorStop(0.75, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    mx.fillStyle = gr; mx.beginPath(); mx.arc(0, 0, 1, 0, 7); mx.fill(); mx.restore();
  }
  const maskTex = own(new THREE.CanvasTexture(mc));
  // люди под навесом
  const canopyLen = kind === 'big' ? 150 : kind === 'small' ? 36 : 72, cx = kind === 'big' ? 5 : 10;
  const nPeople = kind === 'big' ? 9 : kind === 'small' ? 3 : 6;
  for (let k = 0; k < nPeople; k++) {
    const u = person(r);
    let x;
    do { x = cx + rnd(-canopyLen / 2 + 3, canopyLen / 2 - 3); } while (Math.abs(x + 24) < 4.5);
    const z = rnd(-1.2, 1.2);
    u.p.position.set(x, PLATFORM_H, z);
    u.yaw0 = (z > 0 ? 0 : Math.PI) + rnd(-0.6, 0.6) + Math.PI / 2 * (Math.random() < 0.5 ? 1 : -1) * 0;
    u.p.rotation.y = z > 0 ? 0 : Math.PI; // смотрят на «свой» путь
    u.p.rotation.y += rnd(-0.7, 0.7);
    u.yaw0 = u.p.rotation.y;
    u.night = Math.random() < 0.7; // ночью большинство расходится
    boxes.push({ minX: X + x - 0.25, maxX: X + x + 0.25, minZ: z - 0.25, maxZ: z + 0.25, minY: 0, maxY: PLATFORM_H + 1.8 });
    g.add(u.p); L.people.push(u);
  }
  // голуби у скамеек
  for (const bx of [-8, 22]) {
    const n = 3 + ((Math.random() * 3) | 0);
    for (let k = 0; k < n; k++) {
      const b = pigeon(r);
      b.home = new THREE.Vector3(bx + rnd(-2.2, 2.2), PLATFORM_H, rnd(-1.6, 0.1));
      b.g.position.copy(b.home); b.g.rotation.y = rnd(0, 6.28);
      g.add(b.g); L.birds.push(b);
    }
  }
  // табло под навесом (с двух сторон)
  const bd = makeBoard(); own(bd.tex); own(bd.mat);
  const bx = cx + (kind === 'small' ? 0 : 14);
  const frame = new THREE.Mesh(own(new THREE.BoxGeometry(3.3, 1.08, 0.14)), new THREE.MeshStandardMaterial({ color: 0x1b1d20, roughness: 0.5, metalness: 0.5 }));
  own(frame.material);
  frame.position.set(bx, PLATFORM_H + 3.1, 0); g.add(frame);
  for (const sz of [-1, 1]) {
    const f = new THREE.Mesh(own(new THREE.PlaneGeometry(3.15, 0.98)), bd.mat);
    f.position.set(bx, PLATFORM_H + 3.1, sz * 0.075); if (sz < 0) f.rotation.y = Math.PI; g.add(f);
  }
  for (const lx of [-1.2, 1.2]) { const rod = new THREE.Mesh(own(new THREE.CylinderGeometry(0.02, 0.02, 0.5, 5)), frame.material); rod.position.set(bx + lx, PLATFORM_H + 3.62, 0); g.add(rod); }
  L.board = bd; L.boardT = 0; L.mask = maskTex;
  drawBoard(bd, stationName(i), [], '--:--');
  g.userData.life = L;
}

// обновление: анимации людей и голубей, табло, вода в лужах
// настоящие отражения: зеркальная плоскость над платформой ближайшей станции, видна только в лужах
const ReflShader = {
  name: 'PuddleReflector',
  uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, tMask: { value: null }, tRipple: { value: null }, uOp: { value: 0 }, uTime: { value: 0 } },
  vertexShader: `uniform mat4 textureMatrix; varying vec4 vUv; varying vec2 vM;
    void main(){ vUv = textureMatrix * vec4(position, 1.0); vM = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse, tMask, tRipple; uniform float uOp, uTime; varying vec4 vUv; varying vec2 vM;
    void main(){
      float m = texture2D(tMask, vM).r * uOp;
      if (m < 0.03) discard;
      vec2 rp = texture2D(tRipple, vM * vec2(90.0, 1.4) + vec2(uTime * 0.02, uTime * 0.03)).xy - 0.5;
      vec4 uv = vUv; uv.xy += rp * 0.035 * uv.w;
      vec3 c = texture2DProj(tDiffuse, uv).rgb;
      gl_FragColor = vec4(c * 0.8, m * 0.85);
    }`,
};

export class LifeSystem {
  constructor() { this.t = 0; this.refl = null; }
  setReflections(on, renderer) {
    if (on && !this.refl) {
      const r = res(), pr = renderer.getPixelRatio();
      const geo = new THREE.PlaneGeometry(PLATFORM_HALF * 2, PLATFORM_HALF_W * 2);
      this.refl = new Reflector(geo, { shader: ReflShader, textureWidth: Math.round(innerWidth * pr * 0.5), textureHeight: Math.round(innerHeight * pr * 0.5), clipBias: 0.003, multisample: 0 });
      this.refl.rotation.x = -Math.PI / 2;
      this.refl.position.y = PLATFORM_H + 0.016;
      Object.assign(this.refl.material, { transparent: true, depthWrite: false });
      this.refl.material.uniforms.tRipple.value = r.mPuddle.normalMap;
      this.refl.renderOrder = 3;
      this.refl.visible = false;
      this.scene.add(this.refl);
    } else if (!on && this.refl) {
      this.scene.remove(this.refl); this.refl.dispose(); this.refl = null;
    }
  }
  update(dt, { world, trains, player, weather, clock }) {
    this.t += dt;
    const r = res();
    // лужи проявляются по мере намокания, рябь бежит под дождём
    r.mPuddle.opacity = Math.min(0.92, weather.wet * 0.95);
    r.mPuddle.normalMap.offset.set(this.t * 0.013 * (0.3 + weather.rain), this.t * 0.021 * (0.3 + weather.rain));
    r.mPuddle.normalScale.setScalar(0.15 + weather.rain * 0.45);
    const raining = weather.rain > 0.3;
    if (this.refl) {
      const k = Math.round(player.x / STATION_SPACING), st = world.stations.get(k), L = st && st.group.userData.life;
      const on = !!L && weather.wet > 0.15 && Math.abs(player.x - k * STATION_SPACING) < 400;
      this.refl.visible = on;
      if (on) { this.refl.position.x = k * STATION_SPACING; const u = this.refl.material.uniforms; u.tMask.value = L.mask; u.uOp.value = Math.min(1, weather.wet); u.uTime.value = this.t; }
    }
    for (const st of world.stations.values()) {
      const L = st.group.userData.life; if (!L) continue;
      const X = st.group.position.x;
      if (Math.abs(X - player.x) > 700) continue;
      // люди: дышат, переминаются, поворачивают голову к игроку и к поезду
      for (const u of L.people) {
        u.p.visible = !this.quiet && !(clock.noCommuter && u.night);
        if (!u.p.visible) continue;
        u.t += dt;
        u.umb.visible = raining;
        u.body.position.y = Math.sin(u.t * 1.6) * 0.006;
        u.body.rotation.z = Math.sin(u.t * 0.45) * 0.025;
        const wx = X + u.p.position.x, wz = u.p.position.z;
        const dp = Math.hypot(player.x - wx, player.z - wz);
        let look = Math.sin(u.t * 0.3) * 0.35;
        if (dp < 4) look = Math.atan2(player.x - wx, player.z - wz) - u.p.rotation.y;
        look = Math.atan2(Math.sin(look), Math.cos(look));
        look = Math.max(-1.1, Math.min(1.1, look));
        u.head.rotation.y += (look - u.head.rotation.y) * Math.min(1, dt * 3);
        // проносится поезд — отшатываются
        let lean = 0;
        for (const t of trains) if (t.v > 15 && Math.abs(t.z - wz) < 6 && wx < Math.max(t.x, t.tailX()) + 5 && wx > Math.min(t.x, t.tailX()) - 5) lean = Math.sign(wz - t.z) * 0.08;
        u.body.rotation.x += (lean * (u.p.rotation.y === 0 ? 1 : 1) - u.body.rotation.x) * Math.min(1, dt * 4);
      }
      // голуби: клюют; если подошёл игрок или мчится поезд — улетают, потом возвращаются
      for (const b of L.birds) {
        b.t += dt;
        const wx = X + b.g.position.x, wz = b.g.position.z;
        if (b.state === 'peck') {
          b.head.position.y = 0.16 - Math.max(0, Math.sin(b.t * 5)) * 0.07 * (Math.sin(b.t * 0.7) > 0 ? 1 : 0);
          b.head.position.z = 0.1 + Math.max(0, Math.sin(b.t * 5)) * 0.03;
          if (Math.random() < dt * 0.15) b.g.rotation.y += rnd(-1, 1);
          let scare = Math.hypot(player.x - wx, player.z - wz) < 3.2;
          for (const t of trains) if (t.v > 12 && Math.abs(t.z - wz) < 6 && wx < Math.max(t.x, t.tailX()) + 25 && wx > Math.min(t.x, t.tailX()) - 25) scare = true;
          if (scare) {
            b.state = 'fly'; b.t = 0;
            const a = Math.atan2(wx - player.x, wz - player.z) + rnd(-0.7, 0.7);
            b.vel.set(Math.sin(a) * rnd(3, 5), rnd(3, 4.5), Math.cos(a) * rnd(3, 5));
            b.g.rotation.y = a;
            b.wings.forEach((w) => { w.visible = true; });
          }
        } else if (b.state === 'fly') {
          b.g.position.addScaledVector(b.vel, dt); b.vel.y += dt * 0.6;
          const fl = Math.sin(b.t * 38) * 0.9;
          b.wings[0].rotation.z = fl; b.wings[1].rotation.z = -fl;
          if (b.t > 5) { b.state = 'gone'; b.g.visible = false; b.t = 0; }
        } else if (b.state === 'gone' && b.t > 25 && Math.hypot(player.x - (X + b.home.x), player.z - b.home.z) > 12) {
          b.state = 'peck'; b.g.visible = true; b.g.position.copy(b.home); b.wings.forEach((w) => { w.visible = false; });
        }
      }
      // табло: ближайшие поезда к этой станции
      if ((L.boardT -= dt) <= 0) {
        L.boardT = 1.5;
        const rows = [];
        for (const t of trains) {
          if (t.state === 'dwell' && Math.abs(t.x - t.stopX(L.i)) < 2) rows.push({ eta: -1, t: TR('СЕЙЧАС'), n: t.type.name, s: TR`путь ${t.track + 1}`, hot: true });
          else if (t.state !== 'dwell' && t.stopIdx === L.i) {
            const d = Math.abs(t.stopX(L.i) - t.x), eta = d / Math.max(8, t.v || t.type.vmax * 0.6) / 60 * clock.rate * 60;
            const m = Math.floor(clock.min + eta + 0.5) % 1440;
            rows.push({ eta, t: `${pad(Math.floor(m / 60))}:${pad(m % 60)}`, n: t.type.name, s: TR`путь ${t.track + 1}` });
          }
        }
        rows.sort((a, b) => a.eta - b.eta);
        drawBoard(L.board, stationName(L.i), rows, clock.time);
      }
    }
  }
}
