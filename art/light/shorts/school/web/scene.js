// 3D-сцены шортса «Что если школу отменили» (three.js). window.renderAt(t) рисует кадр на момент t (сек).
/* global THREE, TL */
const W = 1080, H = 1920;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
document.getElementById('stage').appendChild(renderer.domElement);
const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 200);

const M = (c, r = 0.55, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
const mats = {};
const mat = (c, r, m) => (mats[c + r + m] = mats[c + r + m] || M(c, r, m));
function mesh(geo, color, opts = {}) {
  const o = new THREE.Mesh(geo, mat(color, opts.r ?? 0.55, opts.m ?? 0));
  o.castShadow = opts.cast ?? true; o.receiveShadow = opts.recv ?? true;
  return o;
}
const box = (w, h, d, c, o) => mesh(new THREE.BoxGeometry(w, h, d), c, o);
const sph = (r, c, o) => mesh(new THREE.SphereGeometry(r, 32, 24), c, o);
const cap = (r, l, c, o) => mesh(new THREE.CapsuleGeometry(r, l, 8, 16), c, o);
const cyl = (r1, r2, h, c, o) => mesh(new THREE.CylinderGeometry(r1, r2, h, 32), c, o);

// ---------------------------------------------------------------- персонаж-игрушка
// зрачки и рот всегда внутри глаз и головы (смещение зрачка ограничено)
function person(o) {
  const g = new THREE.Group();
  const s = o.size ?? 1, skin = o.skin ?? '#f1c6a0';
  const body = cap(0.32 * s, 0.5 * s, o.top ?? '#3d7cc0'); body.position.y = 0.95 * s; g.add(body);
  for (const sx of [-1, 1]) {
    const leg = cap(0.11 * s, 0.4 * s, o.pants ?? '#2f3b52'); leg.position.set(0.14 * sx * s, 0.33 * s, 0); g.add(leg);
    const shoe = box(0.2 * s, 0.1 * s, 0.3 * s, '#222'); shoe.position.set(0.14 * sx * s, 0.05 * s, 0.05 * s); g.add(shoe);
    const armPivot = new THREE.Group(); armPivot.position.set(0.38 * sx * s, 1.25 * s, 0); g.add(armPivot);
    const arm = cap(0.09 * s, 0.42 * s, o.top ?? '#3d7cc0'); arm.position.y = -0.28 * s; armPivot.add(arm);
    const hand = sph(0.1 * s, skin); hand.position.y = -0.56 * s; armPivot.add(hand);
    g.userData[sx < 0 ? 'armL' : 'armR'] = armPivot;
  }
  const head = new THREE.Group(); head.position.y = 1.72 * s; g.add(head); g.userData.head = head;
  head.add(sph(0.34 * s, skin));
  const hair = sph(0.355 * s, o.hair ?? '#5a3a22');
  hair.scale.set(1, 0.62, 1); hair.position.set(0, 0.12 * s, -0.03 * s); head.add(hair);
  if (o.pony) { const p = sph(0.12 * s, o.hair ?? '#5a3a22'); p.position.set(0, 0.05 * s, -0.36 * s); head.add(p); }
  if (o.grey) hair.material = mat('#d8d8d2', 0.7, 0);
  const eyes = [];
  for (const sx of [-1, 1]) {
    const white = sph(0.075 * s, '#ffffff', { r: 0.25 }); white.position.set(0.12 * sx * s, 0.03 * s, 0.29 * s); white.scale.z = 0.6; head.add(white);
    const pupil = sph(0.038 * s, '#1a1412', { r: 0.2 }); pupil.position.set(0.12 * sx * s, 0.03 * s, 0.335 * s); head.add(pupil);
    eyes.push(pupil);
  }
  const nose = sph(0.05 * s, '#e8b088'); nose.position.set(0, -0.04 * s, 0.335 * s); head.add(nose);
  const mouth = mesh(new THREE.TorusGeometry(0.075 * s, 0.018 * s, 8, 20, Math.PI), '#7a2a2a');
  mouth.rotation.z = Math.PI; mouth.position.set(0, -0.14 * s, 0.3 * s); head.add(mouth);
  const mouthO = sph(0.05 * s, '#5a1a1a'); mouthO.scale.set(1, 1.2, 0.5); mouthO.position.set(0, -0.15 * s, 0.31 * s); mouthO.visible = false; head.add(mouthO);
  for (const sx of [-1, 1]) { const ch = sph(0.05 * s, '#ef9a8a', { r: 0.8 }); ch.scale.z = 0.3; ch.position.set(0.2 * sx * s, -0.07 * s, 0.27 * s); head.add(ch); }
  if (o.glasses) for (const sx of [-1, 1]) { const r = mesh(new THREE.TorusGeometry(0.09 * s, 0.012 * s, 8, 24), '#222'); r.position.set(0.12 * sx * s, 0.03 * s, 0.33 * s); head.add(r); }
  if (o.cap) { const c = sph(0.36 * s, o.cap); c.scale.set(1, 0.45, 1); c.position.y = 0.2 * s; head.add(c); const v = box(0.4 * s, 0.03 * s, 0.25 * s, o.cap); v.position.set(0, 0.16 * s, 0.32 * s); head.add(v); }
  g.userData.eyes = eyes; g.userData.mouth = mouth; g.userData.mouthO = mouthO; g.userData.s = s; g.userData.ph = Math.random() * 6;
  return g;
}
function pose(p, t, o = {}) {
  const u = p.userData, s = u.s, ph = u.ph;
  const bob = o.jump ? Math.abs(Math.sin(t * 6 + ph)) * 0.35 * s : Math.sin(t * 2.2 + ph) * 0.015 * s;
  p.position.y = (o.y ?? 0) + bob;
  u.head.rotation.y = (o.look ?? 0) + Math.sin(t * 0.9 + ph) * 0.12;
  u.head.rotation.z = Math.sin(t * 1.3 + ph) * 0.04;
  u.armL.rotation.z = -(o.armL ?? 0.15) - (o.wave ? 0 : Math.sin(t * 2 + ph) * 0.05);
  u.armR.rotation.z = (o.armR ?? 0.15) + (o.wave ? Math.sin(t * 8) * 0.4 : Math.sin(t * 2 + ph) * 0.05);
  const blink = ((t + ph) % 3.7) < 0.12;
  const lx = Math.max(-0.018, Math.min(0.018, (o.eyeX ?? 0) * 0.018)), ly = Math.max(-0.012, Math.min(0.012, (o.eyeY ?? 0) * 0.012));
  u.eyes.forEach((e, i) => { e.position.x = (i ? 0.12 : -0.12) * s + lx * s; e.position.y = 0.03 * s + ly * s; e.scale.y = blink ? 0.15 : 1; });
  const talk = o.mouth === 'o' || (o.talk && Math.sin(t * 14 + ph) > 0);
  u.mouth.visible = !talk; u.mouthO.visible = talk;
}

// ---------------------------------------------------------------- окружение
function world(sky = '#9fd8ff', ground = '#8fd17a') {
  const sc = new THREE.Scene();
  sc.background = new THREE.Color(sky);
  sc.fog = new THREE.Fog(sky, 25, 70);
  sc.add(new THREE.HemisphereLight('#ffffff', '#6a8a5a', 0.9));
  const sun = new THREE.DirectionalLight('#fff3dd', 2.2);
  sun.position.set(6, 12, 8); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.camera.left = -14; sun.shadow.camera.right = 14; sun.shadow.camera.top = 14; sun.shadow.camera.bottom = -14;
  sun.shadow.radius = 6; sun.shadow.bias = -0.0005; sc.add(sun);
  const gr = mesh(new THREE.PlaneGeometry(200, 200), ground, { cast: false }); gr.rotation.x = -Math.PI / 2; gr.position.y = -0.005; sc.add(gr);
  return sc;
}
function room(sc, wall = '#f3e3c8', floor = '#c9935e') {
  const f = box(12, 0.1, 10, floor, { cast: false }); f.position.y = -0.03; sc.add(f);  // верх пола на 2 см выше земли — без мерцания
  const back = box(12, 6, 0.2, wall, { cast: false }); back.position.set(0, 3, -4); sc.add(back);
  const side = box(0.2, 6, 10, wall, { cast: false }); side.position.set(-6, 3, 1); sc.add(side);
  return sc;
}
function schoolBuilding(sc, x = 0, z = -6) {
  const g = new THREE.Group(); g.position.set(x, 0, z);
  const b = box(9, 5, 4, '#c96a4a'); b.position.y = 2.5; g.add(b);
  // двускатная крыша: треугольник, вытянутый в глубину
  const tri = new THREE.Shape(); tri.moveTo(-5, 0); tri.lineTo(5, 0); tri.lineTo(0, 2.2); tri.lineTo(-5, 0);
  const roof = mesh(new THREE.ExtrudeGeometry(tri, { depth: 4.6, bevelEnabled: false }), '#8a3a2a'); roof.position.set(0, 5, -2.3); g.add(roof);
  const eave = box(10.2, 0.25, 4.8, '#6e2a1e'); eave.position.y = 5.05; g.add(eave);
  const chim = box(0.7, 1.4, 0.7, '#a0522d'); chim.position.set(2.8, 6.3, -0.6); g.add(chim);
  for (let r = 0; r < 2; r++) for (let c = 0; c < 5; c++) { const w = box(1, 1.1, 0.1, '#bfe3ff', { r: 0.1, m: 0.2 }); w.position.set(-3.6 + c * 1.8, 1.6 + r * 2, 2.03); g.add(w); }
  const door = box(1.4, 2.2, 0.12, '#6b4321'); door.position.set(0, 1.1, 2.04); g.add(door);
  sc.add(g); return g;
}
function signTex(text, bg = '#ffffff', fg = '#1d3b2a', w = 512, h = 160) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
  x.fillStyle = bg; x.fillRect(0, 0, w, h); x.fillStyle = fg; x.font = `900 ${Math.floor(h * 0.5)}px Montserrat, sans-serif`;
  x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(text, w / 2, h / 2 + 4);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function sign(text, w, h, bg, fg) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.08), [mat('#ddd'), mat('#ddd'), mat('#ddd'), mat('#ddd'),
    new THREE.MeshStandardMaterial({ map: signTex(text, bg, fg, 512, Math.round(512 * h / w)) }), mat('#ddd')]);
  m.castShadow = true; return m;
}

// ---------------------------------------------------------------- сцены: build() один раз, update(t)
const R = Math.random; let seed = 7; Math.random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

const SCENES = {
  hook() {
    const sc = world(); schoolBuilding(sc);
    const st = sign('ОТМЕНЕНО', 5, 1.2, '#e8463c', '#ffffff'); st.position.set(0, 3.2, -3.6); st.rotation.z = -0.12; sc.add(st);
    const kids = [];
    for (let i = 0; i < 9; i++) { const k = person({ size: 0.75, top: ['#e8463c', '#f2c94c', '#3d7cc0', '#2db85c', '#9b59b6'][i % 5], hair: ['#5a3a22', '#1d1d1d', '#c98a3a'][i % 3], pony: i % 2 }); sc.add(k); kids.push(k); }
    return { sc, update(t) {
      kids.forEach((k, i) => { const d = Math.min(1, t / 3.5) * (4 + i * 0.6); k.position.x = -3.2 + (i % 5) * 1.6 + (i > 4 ? 0.8 : 0); k.position.z = -3.5 + d; pose(k, t, { jump: true, mouth: 'o', armL: 2.6, armR: 2.6 }); });
      st.scale.setScalar(t < 1.2 ? 0.001 : Math.min(1, 0.6 + (t - 1.2) * 3)); st.visible = t > 1.2;
      camera.position.set(0, 3.2, 13 - t * 0.6); camera.lookAt(0, 2.4, -2);
    } };
  },
  age7() {
    const sc = world('#ffd9a8', '#e8c39a'); room(sc, '#ffe7c4', '#d39a62');
    const tv = box(2.6, 1.6, 0.2, '#111'); tv.position.set(0, 2.2, -3.8); sc.add(tv);
    const scr = box(2.4, 1.4, 0.05, '#4ac0ff', { r: 0.2 }); scr.position.set(0, 2.2, -3.68); sc.add(scr);
    const sofa = box(3.4, 0.7, 1.2, '#e8463c'); sofa.position.set(0, 0.35, 1.5); sc.add(sofa);
    const kid = person({ size: 0.8, top: '#f2c94c', hair: '#5a3a22' }); sc.add(kid);
    const toys = [];
    for (let i = 0; i < 6; i++) { const b = box(0.4, 0.4, 0.4, ['#e8463c', '#3d7cc0', '#2db85c', '#f2c94c'][i % 4]); b.position.set(-3 + i * 1.2, 0.2, -1 + (i % 2)); sc.add(b); toys.push(b); }
    return { sc, update(t) {
      kid.position.set(0, 0, 0); pose(kid, t, { jump: true, mouth: 'o', armL: 2.4, armR: 2.4 });
      scr.material.color.setHSL((t * 0.3) % 1, 0.7, 0.55);
      toys.forEach((b, i) => { b.rotation.y = t + i; });
      camera.position.set(2.5 * Math.sin(t * 0.25), 2.6, 6.5); camera.lookAt(0, 1.5, -1);
    } };
  },
  age12() {
    const sc = world('#cfe8ff', '#b8cfe0'); room(sc, '#dbe9f5', '#9a7a5a');
    const desk = box(3, 0.12, 1.4, '#8a5a2b'); desk.position.set(0, 1.2, -1.5); sc.add(desk);
    for (const sx of [-1, 1]) { const l = box(0.1, 1.2, 0.1, '#5a3c26'); l.position.set(1.4 * sx, 0.6, -1.5); sc.add(l); }
    const lap = box(1.2, 0.06, 0.8, '#3a3f48', { m: 0.4 }); lap.position.set(0, 1.29, -1.5); sc.add(lap);
    const lid = box(1.2, 0.8, 0.05, '#3a3f48', { m: 0.4 }); lid.position.set(0, 1.7, -1.9); lid.rotation.x = -0.15; sc.add(lid);
    const play = sign('▶', 1.0, 0.65, '#e8463c', '#ffffff'); play.position.set(0, 1.7, -1.86); play.rotation.x = -0.15; sc.add(play);
    const teen = person({ size: 0.95, top: '#2db85c', hair: '#1d1d1d' }); teen.position.set(0.3, 0, -0.3); teen.rotation.y = Math.PI * 0.75; sc.add(teen);
    const q = sign('7 × 8 = ?', 2.4, 0.8, '#ffffff', '#e8463c'); q.position.set(0, 3.6, -2); sc.add(q);
    return { sc, update(t) {
      pose(teen, t, { armL: 0.6, armR: 0.6, look: Math.sin(t) * 0.2 });
      q.visible = t > 5.2; q.position.y = 3.6 + Math.sin(t * 3) * 0.08; q.rotation.y = Math.sin(t * 1.5) * 0.15;
      camera.position.set(-4.2 + t * 0.15, 3.0, 3.2); camera.lookAt(0, 1.7, -1.2);
    } };
  },
  age16() {
    const sc = world('#fff4d6', '#d9cfb8'); room(sc, '#f7edd3', '#bfb39a');
    const counter = box(5, 1.1, 1, '#3d7cc0'); counter.position.set(0, 0.55, -1.2); sc.add(counter);
    const reg = box(0.8, 0.5, 0.6, '#222', { m: 0.3 }); reg.position.set(-1.2, 1.35, -1.2); sc.add(reg);
    const cash = person({ size: 0.9, top: '#e8463c', hair: '#c98a3a', pony: 1 }); cash.position.set(-1.2, 0, -2.4); sc.add(cash);
    const c1 = person({ size: 0.9, top: '#9b59b6', hair: '#1d1d1d' }); c1.position.set(1, 0, 1.2); c1.rotation.y = Math.PI; sc.add(c1);
    const c2 = person({ size: 0.9, top: '#2db85c', hair: '#5a3a22' }); c2.position.set(2.6, 0, 1.0); c2.rotation.y = Math.PI * 0.9; sc.add(c2);
    const s1 = sign('1/2', 1.0, 0.7, '#ffffff', '#1d3b2a'); s1.position.set(1, 2.9, 1.2); sc.add(s1);
    const s2 = sign('1/3', 1.0, 0.7, '#ffffff', '#1d3b2a'); s2.position.set(2.4, 2.9, 1.0); sc.add(s2);
    const coins = []; for (let i = 0; i < 10; i++) { const c = cyl(0.12, 0.12, 0.04, '#f2c94c', { m: 0.6, r: 0.3 }); sc.add(c); coins.push(c); }
    return { sc, update(t) {
      pose(cash, t, { mouth: 'o', armL: 1.2 + Math.sin(t * 5) * 0.3, armR: 1.2 + Math.cos(t * 5) * 0.3 });
      pose(c1, t, { talk: true, armR: 1.4 + Math.sin(t * 4) * 0.3 }); pose(c2, t + 1, { talk: true, armL: 1.4 + Math.sin(t * 4) * 0.3 });
      s1.visible = s2.visible = t > 4.8;
      coins.forEach((c, i) => { const k = ((t * 0.9 + i * 0.1) % 1); c.position.set(-1.2 + Math.sin(i) * 0.8, 3 - k * 2, -1.2 + Math.cos(i) * 0.4); c.rotation.x = t * 5 + i; });
      camera.position.set(2.2, 3.4, 8.0); camera.lookAt(0.8, 1.6, -0.6);
    } };
  },
  age25() {
    const sc = world('#bfe3ff', '#8fd17a');
    const water = mesh(new THREE.PlaneGeometry(30, 6), '#4aa8ff', { cast: false, r: 0.15, m: 0.2 }); water.rotation.x = -Math.PI / 2; water.position.set(0, 0.02, -3); sc.add(water);
    const b1 = box(4, 0.4, 1.6, '#9a9a96'); b1.position.set(-3.6, 1.6, -3); sc.add(b1);
    const b2 = box(3, 0.4, 1.6, '#9a9a96'); b2.position.set(2.6, 1.1, -3); b2.rotation.z = 0.35; sc.add(b2);
    const plane = new THREE.Group(); plane.add(cap(0.5, 4, '#ffffff')); plane.children[0].rotation.z = Math.PI / 2;
    const wing = box(1.2, 0.1, 5, '#e8e8e8'); plane.add(wing); const tail = box(0.8, 1.2, 0.1, '#e8463c'); tail.position.set(-2.2, 0.6, 0); plane.add(tail);
    plane.position.set(-2, 1.0, -9); plane.traverse(o => { o.castShadow = true; }); sc.add(plane);
    const dr = sign('ВРАЧЕЙ НЕТ', 3, 0.9, '#ffffff', '#e8463c'); dr.position.set(1.2, 3.4, 0.5); dr.rotation.y = -0.15; sc.add(dr);
    const guy = person({ size: 1, top: '#3d7cc0', hair: '#5a3a22' }); guy.position.set(-1, 0, 1.6); sc.add(guy);
    return { sc, update(t) {
      pose(guy, t, { mouth: 'o', look: Math.sin(t * 0.8) * 0.5, armL: 0.4, armR: 0.4 });
      dr.visible = t > 3.6;
      camera.position.set(-1.5 + t * 0.2, 4.2, 10.5); camera.lookAt(0, 1.6, -2);
    } };
  },
  gather() {
    const sc = world('#ffe9c4', '#a8d98f');
    const people = [];
    for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; const p = person({ size: 0.85, top: ['#e8463c', '#f2c94c', '#3d7cc0', '#2db85c', '#9b59b6', '#e88a3a'][i % 6], hair: ['#5a3a22', '#1d1d1d', '#c98a3a', '#7a4a2a'][i % 4], grey: i % 5 === 0, glasses: i % 4 === 0 }); p.position.set(Math.cos(a) * 3.2, 0, Math.sin(a) * 3.2 - 1); p.lookAt(0, 0, -1); sc.add(p); people.push(p); }
    const board = sign('8:30  9:15  10:00', 3.2, 0.9, '#2f5a46', '#ffffff'); board.position.set(0, 2.6, -1); sc.add(board);
    const clock = cyl(0.6, 0.6, 0.1, '#ffffff'); clock.rotation.x = Math.PI / 2; clock.position.set(0, 3.8, -1); sc.add(clock);
    const hand = box(0.05, 0.45, 0.04, '#222'); hand.position.set(0, 3.8, -0.93); sc.add(hand);
    return { sc, update(t) {
      people.forEach((p, i) => pose(p, t + i, { talk: i === 0 || i === 6, armR: i % 3 === 0 ? 2.2 : 0.2 }));
      board.visible = t > 5.4; clock.visible = hand.visible = t > 3.0;
      hand.rotation.z = -t * 2; hand.position.x = Math.sin(t * 2) * 0.2; hand.position.y = 3.8 + Math.cos(t * 2) * 0.2;
      camera.position.set(Math.sin(t * 0.15) * 8, 5.5, Math.cos(t * 0.15) * 8 + 2); camera.lookAt(0, 1.2, -1);
    } };
  },
  reveal() {
    const sc = world();
    const sb = schoolBuilding(sc, 0, -6);
    const sg = sign('ШКОЛА', 3.6, 0.9, '#ffffff', '#1d3b2a'); sg.position.set(0, 3.0, -3.88); sc.add(sg);
    const conf = []; for (let i = 0; i < 70; i++) { const c = box(0.12, 0.02, 0.2, ['#e8463c', '#f2c94c', '#3d7cc0', '#2db85c'][i % 4], { cast: false }); sc.add(c); conf.push([c, Math.random() * 10 - 5, Math.random() * 4, Math.random()]); }
    const crowd = []; for (let i = 0; i < 6; i++) { const p = person({ size: 0.8, top: ['#e8463c', '#3d7cc0', '#2db85c'][i % 3], hair: '#5a3a22' }); p.position.set(-3 + i * 1.2, 0, 1); p.rotation.y = Math.PI; sc.add(p); crowd.push(p); }
    return { sc, update(t) {
      const k = Math.min(1, t / 0.8); sb.scale.set(1, 0.2 + 0.8 * (1 - Math.pow(1 - k, 3)), 1); sg.visible = t > 0.8;
      sg.scale.setScalar(t < 0.8 ? 0.001 : Math.min(1, (t - 0.8) * 4));
      conf.forEach(([c, x, z, p]) => { const y = 9 - ((t * 2.5 + p * 9) % 9); c.position.set(x + Math.sin(t + p * 10) * 0.3, y, z - 2); c.rotation.set(t * 3 + p * 5, t * 2, p); });
      crowd.forEach((p, i) => pose(p, t + i, { jump: true, armL: 2.6, armR: 2.6 }));
      camera.position.set(0, 3.2, 19 - t * 0.4); camera.lookAt(0, 4.2, -5);
    } };
  },
  outro() {
    const sc = world('#2db85c', '#25a352');
    const kid = person({ size: 1.1, top: '#f2c94c', hair: '#5a3a22' }); kid.position.set(0, 0, 0); sc.add(kid);
    return { sc, update(t) { pose(kid, t, { wave: true, armR: 2.4, talk: false }); camera.position.set(0, 3.2, 7.5); camera.lookAt(0, 3.4, 0); } };
  },
};

let cur = null, curName = '';
window.renderAt = function (t) {
  let seg = TL.segs[0];
  for (const s of TL.segs) if (t >= s.t0) seg = s;
  if (seg.scene !== curName) { seed = 7; cur = SCENES[seg.scene](); curName = seg.scene; }
  cur.update(t - seg.t0);
  renderer.render(cur.sc, camera);
  window.overlay(t, seg);
  return true;
};
