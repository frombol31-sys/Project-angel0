// Ядро: рендер, небо, свет, частицы, трассеры, звук, ввод.
import * as THREE from 'three';
import { EffectComposer } from '../vendor/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from '../vendor/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from '../vendor/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from '../vendor/jsm/postprocessing/OutputPass.js';

export { THREE };

// ---------- утилиты ----------
export const rand = (a, b) => a + Math.random() * (b - a);
export const randi = (a, b) => Math.floor(a + Math.random() * (b - a + 1));
export const pick = (a) => a[Math.floor(Math.random() * a.length)];
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const wrapA = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const lerpA = (a, b, t) => a + wrapA(b - a) * t;
export const $ = (id) => document.getElementById(id);

function mulberry(s) {
  return () => {
    s |= 0; s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const srnd = mulberry(20261213);
export const sr = (a, b) => a + srnd() * (b - a);
export const spick = (a) => a[Math.floor(srnd() * a.length)];

// ---------- рендер ----------
export const isTouch = matchMedia('(pointer: coarse)').matches;
export const canvas = $('c');
export const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, isTouch ? 1.25 : 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

export const scene = new THREE.Scene();
scene.fog = new THREE.Fog(new THREE.Color('#ee9a8e'), 150, 600);
export const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, 0.1, 1600);

export const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
export const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth / 2, innerHeight / 2), 0.6, 0.5, 0.92);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ---------- небо ----------
export const SUN_DIR = new THREE.Vector3(0.85, 0.14, -0.32).normalize();
const sky = new THREE.Mesh(
  new THREE.SphereGeometry(1200, 32, 16),
  new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {
      top: { value: new THREE.Color('#25174f') },
      mid: { value: new THREE.Color('#e2508e') },
      hor: { value: new THREE.Color('#ffae66') },
      sun: { value: SUN_DIR },
    },
    vertexShader: `varying vec3 vP; void main(){ vP=normalize(position); vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position=p.xyww; }`,
    fragmentShader: `uniform vec3 top,mid,hor,sun; varying vec3 vP;
      void main(){ float h=vP.y;
        vec3 c = h>0. ? mix(mix(hor,mid,smoothstep(0.,0.2,h)),top,smoothstep(0.16,0.65,h)) : mix(hor,mid*0.5,smoothstep(0.,-0.25,h));
        float s=max(dot(vP,normalize(sun)),0.);
        c += vec3(1.,.78,.45)*pow(s,900.)*8. + vec3(1.,.45,.3)*pow(s,10.)*.55;
        float band = smoothstep(0.02,0.0,abs(h-0.06-0.02*sin(vP.x*9.+vP.z*5.)));
        c = mix(c, c*vec3(1.1,0.8,0.95), band*0.4);
        gl_FragColor=vec4(c,1.); }`,
  })
);
sky.frustumCulled = false;
sky.renderOrder = -1;
scene.add(sky);
export function skyFollow() { sky.position.copy(camera.position); }

// ---------- свет ----------
scene.add(new THREE.HemisphereLight('#ffd2ea', '#5b3f70', 1.15));
export const sunLight = new THREE.DirectionalLight('#ffc596', 2.7);
sunLight.castShadow = true;
sunLight.shadow.mapSize.setScalar(isTouch ? 1024 : 2048);
{
  const c = sunLight.shadow.camera;
  c.left = -75; c.right = 75; c.top = 75; c.bottom = -75; c.near = 1; c.far = 500;
}
sunLight.shadow.bias = -0.0004;
sunLight.shadow.normalBias = 0.06;
scene.add(sunLight, sunLight.target);
const LIGHT_DIR = new THREE.Vector3(0.7, 0.62, -0.35).normalize();
export function sunFollow(x, z) {
  const sx = Math.round(x / 2) * 2, sz = Math.round(z / 2) * 2;
  sunLight.position.set(sx + LIGHT_DIR.x * 220, LIGHT_DIR.y * 220, sz + LIGHT_DIR.z * 220);
  sunLight.target.position.set(sx, 0, sz);
}

export const muzzleLight = new THREE.PointLight('#ffcf7a', 0, 14, 2);
export const boomLight = new THREE.PointLight('#ff8a3a', 0, 60, 1.6);
scene.add(muzzleLight, boomLight);

// ---------- частицы ----------
const PCAP = 3000;
const P = {
  pos: new Float32Array(PCAP * 3), col: new Float32Array(PCAP * 4), size: new Float32Array(PCAP),
  vel: new Float32Array(PCAP * 3), life: new Float32Array(PCAP), max: new Float32Array(PCAP),
  s0: new Float32Array(PCAP), grow: new Float32Array(PCAP), grav: new Float32Array(PCAP),
  drag: new Float32Array(PCAP), a0: new Float32Array(PCAP), fadeIn: new Uint8Array(PCAP), next: 0,
};
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute('position', new THREE.BufferAttribute(P.pos, 3).setUsage(THREE.DynamicDrawUsage));
pGeo.setAttribute('col', new THREE.BufferAttribute(P.col, 4).setUsage(THREE.DynamicDrawUsage));
pGeo.setAttribute('size', new THREE.BufferAttribute(P.size, 1).setUsage(THREE.DynamicDrawUsage));
const pMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { uScale: { value: 400 } },
  vertexShader: `attribute float size; attribute vec4 col; varying vec4 vC; uniform float uScale;
    void main(){ vC=col; vec4 mv=modelViewMatrix*vec4(position,1.); gl_PointSize=size*uScale/max(-mv.z,0.1); gl_Position=projectionMatrix*mv; }`,
  fragmentShader: `varying vec4 vC; void main(){ float d=length(gl_PointCoord-.5); float a=smoothstep(.5,.1,d); if(a*vC.a<0.01) discard; gl_FragColor=vec4(vC.rgb,vC.a*a); }`,
});
const pts = new THREE.Points(pGeo, pMat);
pts.frustumCulled = false;
scene.add(pts);

export function emit(x, y, z, vx, vy, vz, life, size, r, g, b, a = 1, grav = 0, drag = 0, grow = 0, fadeIn = 0) {
  const i = P.next; P.next = (P.next + 1) % PCAP;
  P.pos[i * 3] = x; P.pos[i * 3 + 1] = y; P.pos[i * 3 + 2] = z;
  P.vel[i * 3] = vx; P.vel[i * 3 + 1] = vy; P.vel[i * 3 + 2] = vz;
  P.life[i] = life; P.max[i] = life; P.s0[i] = size; P.grow[i] = grow; P.grav[i] = grav; P.drag[i] = drag;
  P.col[i * 4] = r; P.col[i * 4 + 1] = g; P.col[i * 4 + 2] = b; P.a0[i] = a; P.fadeIn[i] = fadeIn;
}
function updateParticles(dt) {
  for (let i = 0; i < PCAP; i++) {
    if (P.life[i] <= 0) { P.size[i] = 0; continue; }
    P.life[i] -= dt;
    const t = Math.max(P.life[i] / P.max[i], 0);
    const k = Math.max(0, 1 - P.drag[i] * dt);
    P.vel[i * 3] *= k; P.vel[i * 3 + 1] = P.vel[i * 3 + 1] * k - P.grav[i] * dt; P.vel[i * 3 + 2] *= k;
    P.pos[i * 3] += P.vel[i * 3] * dt; P.pos[i * 3 + 1] += P.vel[i * 3 + 1] * dt; P.pos[i * 3 + 2] += P.vel[i * 3 + 2] * dt;
    if (P.pos[i * 3 + 1] < 0.03 && P.grav[i] > 0) { P.pos[i * 3 + 1] = 0.03; P.vel[i * 3 + 1] *= -0.3; P.vel[i * 3] *= 0.6; P.vel[i * 3 + 2] *= 0.6; }
    P.size[i] = P.s0[i] + P.grow[i] * (1 - t);
    P.col[i * 4 + 3] = P.a0[i] * (P.fadeIn[i] ? Math.min(1, (1 - t) * 6) * t : t);
  }
  pGeo.attributes.position.needsUpdate = true;
  pGeo.attributes.col.needsUpdate = true;
  pGeo.attributes.size.needsUpdate = true;
}

// ---------- трассеры ----------
const TCAP = 128;
const tPos = new Float32Array(TCAP * 6), tCol = new Float32Array(TCAP * 6);
const tGeo = new THREE.BufferGeometry();
tGeo.setAttribute('position', new THREE.BufferAttribute(tPos, 3).setUsage(THREE.DynamicDrawUsage));
tGeo.setAttribute('color', new THREE.BufferAttribute(tCol, 3).setUsage(THREE.DynamicDrawUsage));
const tLines = new THREE.LineSegments(tGeo, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9 }));
tLines.frustumCulled = false;
scene.add(tLines);
const tracers = [];
export function tracer(a, b) {
  if (tracers.length >= TCAP) tracers.shift();
  tracers.push({ ax: a.x, ay: a.y, az: a.z, bx: b.x, by: b.y, bz: b.z, t: 0.06 });
}
function updateTracers(dt) {
  let n = 0;
  for (let i = tracers.length - 1; i >= 0; i--) { tracers[i].t -= dt; if (tracers[i].t <= 0) tracers.splice(i, 1); }
  for (const t of tracers) {
    // короткий «хвост» пули вдоль линии
    const k = 1 - t.t / 0.06, k2 = Math.min(1, k + 0.35);
    tPos.set([lerp(t.ax, t.bx, k), lerp(t.ay, t.by, k), lerp(t.az, t.bz, k), lerp(t.ax, t.bx, k2), lerp(t.ay, t.by, k2), lerp(t.az, t.bz, k2)], n * 6);
    tCol.set([3, 2.4, 1.2, 3, 2.6, 1.6], n * 6);
    n++;
  }
  tGeo.setDrawRange(0, n * 2);
  tGeo.attributes.position.needsUpdate = true;
  tGeo.attributes.color.needsUpdate = true;
}

// ---------- огненные шары ----------
const fireballs = [];
const fbGeo = new THREE.SphereGeometry(1, 16, 10);
export function fireball(x, y, z, r) {
  const m = new THREE.Mesh(fbGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 1.8, 0.5), transparent: true, depthWrite: false }));
  m.position.set(x, y, z);
  scene.add(m);
  fireballs.push({ m, t: 0, r });
  boomLight.position.set(x, y + 2, z);
  boomLight.intensity = 900;
}
function updateFireballs(dt) {
  for (let i = fireballs.length - 1; i >= 0; i--) {
    const f = fireballs[i]; f.t += dt;
    const k = f.t / 0.55;
    f.m.scale.setScalar(f.r * (0.3 + Math.sqrt(Math.min(k, 1)) * 0.9));
    f.m.material.opacity = Math.max(0, 1 - k);
    f.m.material.color.setRGB(4 - k * 2.5, 1.8 - k * 1.2, 0.5);
    if (k >= 1) { scene.remove(f.m); f.m.material.dispose(); fireballs.splice(i, 1); }
  }
  boomLight.intensity *= Math.max(0, 1 - dt * 5);
  muzzleLight.intensity *= Math.max(0, 1 - dt * 30);
}

export function updateFX(dt) {
  updateParticles(dt);
  updateTracers(dt);
  updateFireballs(dt);
}

export function onResize() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
  pMat.uniforms.uScale.value = (innerHeight * renderer.getPixelRatio()) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
}
addEventListener('resize', onResize);
onResize();

// ---------- ввод ----------
export const keys = {};
export const mouse = { l: false, r: false, lPressed: false, dx: 0, dy: 0, wheel: 0 };

// ---------- звук ----------
export const AU = { ctx: null, station: 0, listener: { x: 0, z: 0 } };
export function audioInit() {
  if (AU.ctx) { AU.ctx.resume(); return; }
  const C = new (window.AudioContext || window.webkitAudioContext)();
  AU.ctx = C;
  AU.master = C.createGain(); AU.master.gain.value = 0.7; AU.master.connect(C.destination);
  AU.sfx = C.createGain(); AU.sfx.connect(AU.master);
  AU.music = C.createGain(); AU.music.gain.value = 0; AU.music.connect(AU.master);
  const len = C.sampleRate;
  const b = C.createBuffer(1, len, C.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
  AU.noise = b;
  AU.eng = C.createOscillator(); AU.eng.type = 'sawtooth';
  AU.eng2 = C.createOscillator(); AU.eng2.type = 'square';
  AU.engF = C.createBiquadFilter(); AU.engF.type = 'lowpass'; AU.engF.frequency.value = 260;
  AU.engG = C.createGain(); AU.engG.gain.value = 0;
  AU.eng.connect(AU.engF); AU.eng2.connect(AU.engF); AU.engF.connect(AU.engG).connect(AU.sfx);
  AU.eng.start(); AU.eng2.start();
  AU.nextT = C.currentTime + 0.1; AU.step = 0;
  setInterval(radioTick, 40);
}
function noiseHit(vol, dur, freq, type = 'lowpass', q = 1, dest) {
  const C = AU.ctx; if (!C || vol < 0.01) return;
  const s = C.createBufferSource(); s.buffer = AU.noise;
  const f = C.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
  const g = C.createGain(); const t = C.currentTime;
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  s.connect(f).connect(g).connect(dest || AU.sfx);
  s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.05);
}
function tone(freq, dur, type, vol, delay = 0, slide = 0, dest) {
  const C = AU.ctx; if (!C || vol < 0.01) return;
  const o = C.createOscillator(); o.type = type;
  const g = C.createGain(); const t = C.currentTime + delay;
  o.frequency.setValueAtTime(freq, t);
  if (slide) o.frequency.exponentialRampToValueAtTime(slide, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  o.connect(g).connect(dest || AU.sfx); o.start(t); o.stop(t + dur + 0.05);
}
export const SND = {
  pistol: (v) => { noiseHit(0.9 * v, 0.18, 2400); tone(170, 0.09, 'square', 0.22 * v, 0, 60); },
  uzi: (v) => { noiseHit(0.6 * v, 0.08, 2800); tone(140, 0.05, 'square', 0.12 * v, 0, 70); },
  shotgun: (v) => { noiseHit(1.3 * v, 0.4, 1200); tone(95, 0.25, 'sine', 0.6 * v, 0, 40); },
  rifle: (v) => { noiseHit(0.9 * v, 0.13, 3200); tone(130, 0.08, 'sawtooth', 0.2 * v, 0, 60); },
  rocket: (v) => { noiseHit(0.7 * v, 0.7, 700, 'bandpass', 0.7); },
  boom: (v) => { noiseHit(1.7 * v, 1.5, 450); tone(75, 1.0, 'sine', 1.1 * v, 0, 22); },
  punch: (v) => { tone(130, 0.09, 'sine', 0.7 * v, 0, 55); noiseHit(0.35 * v, 0.06, 900); },
  click: () => tone(1300, 0.03, 'square', 0.08),
  pickup: () => { tone(660, 0.09, 'triangle', 0.3); tone(990, 0.14, 'triangle', 0.3, 0.08); },
  cash: () => { tone(1320, 0.06, 'square', 0.12); tone(1760, 0.12, 'square', 0.12, 0.06); },
  crash: (v) => { noiseHit(1.1 * v, 0.45, 700); tone(60, 0.3, 'sine', 0.5 * v, 0, 35); },
  horn: (v) => { tone(415, 0.42, 'square', 0.16 * v); tone(523, 0.42, 'square', 0.12 * v); },
  hurt: () => tone(220, 0.14, 'sawtooth', 0.15, 0, 110),
  reload: () => { tone(500, 0.04, 'square', 0.1); tone(350, 0.05, 'square', 0.1, 0.25); },
  win: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.25, 'triangle', 0.25, i * 0.11)),
  fail: () => [392, 330, 262, 196].forEach((f, i) => tone(f, 0.3, 'sawtooth', 0.12, i * 0.14)),
};
export function sfxAt(name, x, z, mul = 1) {
  if (!AU.ctx) return;
  const d = Math.hypot(x - AU.listener.x, z - AU.listener.z);
  const v = clamp(1 - d / 110, 0, 1);
  if (v > 0.02) SND[name](v * v * mul);
}
export function sfx(name) { if (AU.ctx) SND[name](1); }
export function engineSound(on, speed) {
  if (!AU.ctx) return;
  const t = AU.ctx.currentTime, s = Math.abs(speed);
  AU.engG.gain.setTargetAtTime(on ? 0.05 + s * 0.0012 : 0, t, 0.1);
  AU.eng.frequency.setTargetAtTime(38 + s * 3.1 + (s % 12) * 1.5, t, 0.08);
  AU.eng2.frequency.setTargetAtTime(19 + s * 1.55, t, 0.08);
  AU.engF.frequency.setTargetAtTime(220 + s * 18, t, 0.1);
}

// ---------- радио: генеративные станции ----------
export const STATIONS = [
  { name: 'Закат FM', bpm: 104, prog: [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], style: 'synth' },
  { name: 'Ретро Волна', bpm: 122, prog: [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]], style: 'disco' },
  { name: 'Тихий Бриз', bpm: 82, prog: [[52, 55, 59], [57, 60, 64], [50, 53, 57], [55, 59, 62]], style: 'chill' },
];
const mtof = (m) => 440 * 2 ** ((m - 69) / 12);
function mNote(m, t, dur, type, vol, cutoff) {
  const C = AU.ctx;
  const o = C.createOscillator(); o.type = type; o.frequency.value = mtof(m);
  const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = cutoff;
  const g = C.createGain();
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.01); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  o.connect(f).connect(g).connect(AU.music); o.start(t); o.stop(t + dur + 0.05);
}
function mDrum(kind, t, vol) {
  const C = AU.ctx;
  if (kind === 'k') {
    const o = C.createOscillator(); const g = C.createGain();
    o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(40, t + 0.15);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    o.connect(g).connect(AU.music); o.start(t); o.stop(t + 0.3);
  } else {
    const s = C.createBufferSource(); s.buffer = AU.noise;
    const f = C.createBiquadFilter(); f.type = kind === 's' ? 'bandpass' : 'highpass'; f.frequency.value = kind === 's' ? 1800 : 7000;
    const g = C.createGain(); const d = kind === 's' ? 0.18 : kind === 'o' ? 0.12 : 0.04;
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + d);
    s.connect(f).connect(g).connect(AU.music); s.start(t, Math.random() * 0.5); s.stop(t + d + 0.02);
  }
}
function radioTick() {
  const C = AU.ctx; if (!C) return;
  const st = STATIONS[AU.station];
  if (!st) { AU.nextT = C.currentTime + 0.1; return; }
  const sixteenth = 60 / st.bpm / 4;
  if (AU.nextT < C.currentTime - 0.2) AU.nextT = C.currentTime + 0.05;
  while (AU.nextT < C.currentTime + 0.15) {
    const s = AU.step, t = AU.nextT, bar = Math.floor(s / 16) % 4, ch = st.prog[bar], b16 = s % 16;
    if (st.style === 'synth') {
      if (b16 % 4 === 0) mDrum('k', t, 0.9);
      if (b16 % 8 === 4) mDrum('s', t, 0.5);
      if (b16 % 2 === 0) mDrum('h', t, 0.15);
      if (b16 % 2 === 0) mNote(ch[0] - 24, t, sixteenth * 1.8, 'sawtooth', 0.22, 500);
      mNote(ch[s % 3] + (Math.floor(s / 3) % 2 ? 12 : 0), t, sixteenth * 0.9, 'square', 0.05, 2400);
      if (b16 === 0) ch.forEach((m) => mNote(m, t, sixteenth * 15, 'sawtooth', 0.03, 1200));
    } else if (st.style === 'disco') {
      if (b16 % 4 === 0) mDrum('k', t, 0.9);
      if (b16 % 8 === 4) mDrum('s', t, 0.45);
      if (b16 % 4 === 2) mDrum('o', t, 0.22);
      if (b16 % 2 === 0) mNote(ch[0] - 24 + (b16 % 4 === 2 ? 12 : 0), t, sixteenth * 1.5, 'sawtooth', 0.22, 700);
      if ([0, 3, 6, 10, 12].includes(b16)) ch.forEach((m) => mNote(m + 12, t, sixteenth * 1.2, 'square', 0.03, 3000));
    } else {
      if (b16 === 0 || b16 === 10) mDrum('k', t, 0.6);
      if (b16 === 8) mDrum('s', t, 0.25);
      if (b16 % 4 === 2) mDrum('h', t, 0.08);
      if (b16 === 0) { ch.forEach((m) => mNote(m, t, sixteenth * 16, 'sine', 0.07, 1500)); mNote(ch[0] - 24, t, sixteenth * 8, 'sine', 0.25, 400); }
      if (b16 % 3 === 0) mNote(ch[(s >> 1) % 3] + 24, t, sixteenth * 2, 'triangle', 0.04, 3000);
    }
    AU.step++; AU.nextT += sixteenth;
  }
}
export function musicOn(on) {
  if (!AU.ctx) return;
  AU.music.gain.setTargetAtTime(on && STATIONS[AU.station] ? 0.32 : 0, AU.ctx.currentTime, 0.3);
}
