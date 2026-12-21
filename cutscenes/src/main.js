// Катсцены трилогии AI PROTOCOL — настоящие 3D-сцены на движке «Конечной»: тот же мир, те же поезда и люди.
// Лаунчер открывает страницу с #{"s":"k1","lines":[...],...} и ждёт сообщений: ready / end / esc / fail.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { makeTextures, signTexture } from '../../konechnaya/src/textures.js';
import { Weather } from '../../konechnaya/src/weather.js';
import { World } from '../../konechnaya/src/world.js';
import { Train } from '../../konechnaya/src/trains.js';
import { PlayerModel } from '../../konechnaya/src/player.js';
import { makeCast } from '../../konechnaya/src/cast.js';
import { STATION_SPACING as SP, PLATFORM_H as PH, TRACK_Z, PROTO_I } from '../../konechnaya/src/config.js';

const $ = (id) => document.getElementById(id);
const post = (cs, extra) => { try { parent.postMessage(Object.assign({ cs }, extra), '*'); } catch (e) {} };
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const ease = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const vl = (a, b, k) => a.clone().lerp(b, ease(k));

let CFG = {};
try { CFG = JSON.parse(decodeURIComponent(location.hash.slice(1))); } catch (e) {}
const ID = CFG.s || new URLSearchParams(location.search).get('s') || 'intro';
const LINES = CFG.lines || [];
const STEP = 3.8;
const N = Math.max(1, LINES.length);
const END = N * STEP;

// ---------- рендер ----------
const TOUCH = matchMedia('(pointer: coarse)').matches;
let renderer;
try { renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); } catch (e) { post('fail'); throw e; }
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, TOUCH ? 1.5 : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.prepend(renderer.domElement);
const camera = new THREE.PerspectiveCamera(40, innerWidth / innerHeight, 0.08, 4500);

const T = makeTextures();
// лето 2014–2015: тот же мир без снега
class SummerWorld extends World {
  winterize() { this.mLampDead = new THREE.MeshStandardMaterial({ color: 0x6a6d70, roughness: 0.6 }); }
}
function makeSet(summer) {
  const scene = new THREE.Scene();
  const weather = new Weather(scene, renderer);
  weather.sun.shadow.mapSize.set(TOUCH ? 1024 : 2048, TOUCH ? 1024 : 2048);
  if (summer) { weather.snow = weather.snowTarget = 0; weather.force = 0; }
  const world = new (summer ? SummerWorld : World)(scene, T);
  return { scene, weather, world, summer };
}
const SETS = {};
const set = (k) => SETS[k] || (SETS[k] = makeSet(k === 'summer'));

// ---------- реквизит ----------
function glowTex(inner, outer) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, inner); r.addColorStop(1, outer);
  g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
}
const FLAME = glowTex('rgba(255,220,150,1)', 'rgba(255,90,20,0)');
function makeActionCam(scene) {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.08, 0.06), new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.4, metalness: 0.4 }));
  body.castShadow = true; g.add(body);
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.024, 0.02, 20).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x050607, roughness: 0.1, metalness: 0.8 }));
  lens.position.set(0.02, 0, 0.038); g.add(lens);
  const led = new THREE.Mesh(new THREE.SphereGeometry(0.006, 8, 6), new THREE.MeshStandardMaterial({ color: 0x220000, emissive: 0xff1a1a, emissiveIntensity: 6 }));
  led.position.set(-0.035, 0.028, 0.031); g.add(led);
  const cap = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.04, 0.08), new THREE.MeshStandardMaterial({ color: 0xeef2f6, roughness: 0.95 }));
  cap.position.y = 0.055; cap.scale.y = 0.001; g.add(cap);
  scene.add(g);
  return { g, led, cap };
}
function makeFire(scene) {
  const g = new THREE.Group();
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.28, 0.85, 20, 1, true), new THREE.MeshStandardMaterial({ color: 0x2a2623, roughness: 0.9, metalness: 0.4, side: THREE.DoubleSide }));
  barrel.position.y = 0.425; barrel.castShadow = true; g.add(barrel);
  const coal = new THREE.Mesh(new THREE.CircleGeometry(0.27, 16).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x220800, emissive: 0xff5a10, emissiveIntensity: 3 }));
  coal.position.y = 0.78; g.add(coal);
  const light = new THREE.PointLight(0xff8a3a, 18, 14, 2); light.position.y = 1.3; light.castShadow = !TOUCH; g.add(light);
  const flames = [];
  for (let i = 0; i < 14; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: FLAME, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0xffffff }));
    s.userData.ph = Math.random(); s.userData.x = (Math.random() - 0.5) * 0.3; s.userData.z = (Math.random() - 0.5) * 0.3;
    g.add(s); flames.push(s);
  }
  scene.add(g);
  return {
    g,
    update(t) {
      light.intensity = 16 + Math.sin(t * 17) * 2.5 + Math.sin(t * 7.3) * 3;
      for (const s of flames) {
        const f = (t * 1.4 + s.userData.ph) % 1;
        s.position.set(s.userData.x * (1 - f) + Math.sin(t * 4 + s.userData.ph * 9) * 0.05, 0.8 + f * 0.9, s.userData.z * (1 - f));
        s.scale.setScalar((1 - f) * 0.55 + 0.1);
        s.material.opacity = (1 - f) * 0.9;
      }
    },
  };
}
// табло с часами 23:58 на столбе
function makeClock(scene) {
  const g = new THREE.Group();
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 3.2, 10), new THREE.MeshStandardMaterial({ color: 0x2b2f33, metalness: 0.6, roughness: 0.5 }));
  post.position.y = 1.6; g.add(post);
  const box = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.5, 0.16), new THREE.MeshStandardMaterial({ color: 0x0b0c0e, roughness: 0.6 }));
  box.position.y = 3.35; g.add(box);
  const c = document.createElement('canvas'); c.width = 256; c.height = 96; const x = c.getContext('2d');
  x.fillStyle = '#060606'; x.fillRect(0, 0, 256, 96); x.fillStyle = '#ff2b2b'; x.font = '700 72px monospace'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('23:58', 128, 52);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 0.42), new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture(c), emissive: 0xffffff, emissiveMap: new THREE.CanvasTexture(c), emissiveIntensity: 2.2 }));
  for (const s of [1, -1]) { const f = face.clone(); f.position.set(0, 3.35, s * 0.081); if (s < 0) f.rotation.y = Math.PI; g.add(f); }
  scene.add(g);
  return g;
}
// серверная AI PROTOCOL: ряды стоек с красными огоньками и белая дверь
function makeServerRoom(scene, at) {
  const g = new THREE.Group(); g.position.copy(at);
  const dark = new THREE.MeshStandardMaterial({ color: 0x0c0a0b, roughness: 0.7, metalness: 0.3 });
  const room = new THREE.Mesh(new THREE.BoxGeometry(16, 5, 40), new THREE.MeshStandardMaterial({ color: 0x0a0809, roughness: 0.9, side: THREE.BackSide }));
  room.position.set(0, 2.5, -14); room.receiveShadow = true; g.add(room);
  const rack = new THREE.BoxGeometry(0.9, 2.3, 1.1);
  const racks = new THREE.InstancedMesh(rack, dark, 2 * 16);
  const ledGeo = new THREE.BoxGeometry(0.04, 0.025, 0.01);
  const leds = new THREE.InstancedMesh(ledGeo, new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), 2 * 16 * 24);
  const m = new THREE.Matrix4(), col = new THREE.Color();
  let k = 0, l = 0;
  const ledInfo = [];
  for (const side of [-1, 1]) for (let i = 0; i < 16; i++) {
    const x = side * 2.4, z = -i * 1.15 + 2;
    m.makeTranslation(x, 1.15, z); racks.setMatrixAt(k++, m);
    for (let j = 0; j < 24; j++) {
      m.makeTranslation(x - side * 0.455, 0.25 + (j % 12) * 0.16, z - 0.4 + Math.floor(j / 12) * 0.8 + ((j * 7) % 5) * 0.03);
      leds.setMatrixAt(l, m); ledInfo.push(Math.random()); leds.setColorAt(l, col.setHex(0x300000)); l++;
    }
  }
  g.add(racks, leds);
  const door = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 2.6), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }));
  door.position.set(0, 1.3, -16.9); g.add(door);
  const dl = new THREE.PointLight(0xffffff, 30, 30, 1.6); dl.position.set(0, 1.6, -15.5); g.add(dl);
  const red = new THREE.PointLight(0xff2020, 14, 26, 1.5); red.position.set(0, 4, -4); g.add(red);
  scene.add(g);
  return {
    g,
    update(t) {
      for (let i = 0; i < ledInfo.length; i++) {
        const r = ledInfo[i], on = Math.sin(t * (2 + r * 9) + r * 50) > 0.2;
        leds.setColorAt(i, col.setHex(on ? (r > 0.9 ? 0xffb020 : 0xff2020) : 0x2a0000));
      }
      leds.instanceColor.needsUpdate = true;
      red.intensity = 12 + Math.sin(t * 2) * 4;
    },
  };
}

// персонаж: модель игры + удобная «постановка»
function actor(model) {
  return {
    m: model, pos: new THREE.Vector3(), yaw: 0, speed: 0, crouch: false, mode: 'walk', side: 0, wind: 0, look: 0,
    show(v) { model.root.visible = v; },
    tick(dt) { model.update(dt, { pos: this.pos, yaw: this.yaw, speed: this.speed, crouch: this.crouch, mode: this.mode, air: false, side: this.side, windLean: this.wind ? 0.2 : 0, wind: this.wind, look: this.look }); },
  };
}
const FACE_X = Math.PI / 2, FACE_NX = -Math.PI / 2, FACE_Z = 0, FACE_NZ = Math.PI; // куда смотрит модель

// ---------- постобработка ----------
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, samples: TOUCH ? 0 : 4 }));
composer.setPixelRatio(renderer.getPixelRatio());
const renderPass = new RenderPass(new THREE.Scene(), camera);
composer.addPass(renderPass);
const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.6, 0.5, 0.9);
composer.addPass(bloom);
composer.addPass(new OutputPass());
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uFade: { value: 1 }, uFadeCol: { value: new THREE.Color(0, 0, 0) }, uGlitch: { value: 0 }, uTint: { value: new THREE.Color(1, 1, 1) }, uSat: { value: 1 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float uTime,uFade,uGlitch,uSat; uniform vec3 uFadeCol,uTint; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
    void main(){
      vec2 uv = vUv;
      float row = floor(uv.y*60.), tt = floor(uTime*14.);
      float g = step(1.0 - uGlitch*0.25, h(vec2(row, tt)));
      uv.x += g*(h(vec2(tt,row))-0.5)*0.08*uGlitch;
      vec3 c = vec3(texture2D(tDiffuse, uv + vec2(uGlitch*0.004,0.)).r, texture2D(tDiffuse, uv).g, texture2D(tDiffuse, uv - vec2(uGlitch*0.004,0.)).b);
      c += g*vec3(0.35,0.,0.)*uGlitch;
      float l = dot(c, vec3(0.299,0.587,0.114));
      c = mix(vec3(l), c, uSat) * uTint;
      vec2 q = vUv-0.5; c *= 1.0 - smoothstep(0.3, 0.85, length(q))*0.6;
      c += (h(vUv*vec2(1733.,977.)+fract(uTime)*37.)-0.5)*0.04;
      c = mix(c, uFadeCol, uFade);
      gl_FragColor = vec4(c, 1.);
    }`,
});
composer.addPass(grade);
addEventListener('resize', () => {
  renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
});

// ---------- постановка ----------
// каждая сцена — список планов [начало, конец, мир, функция(локальное время, dt)]; между планами — затемнение
const st = {}; // общий реквизит текущей сцены
let cur = null; // активный мир
const camVel = new THREE.Vector3(), camPrev = new THREE.Vector3();
function use(k) {
  cur = set(k); renderPass.scene = cur.scene;
}
function clock(h) { // часы → тьма и закат, как в игре
  const ss = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  h = ((h % 24) + 24) % 24;
  const dark = 1 - ss(5.2, 7.4, h) + ss(19.3, 21.6, h);
  const dusk = Math.max(0, 1 - Math.abs(h - 6.3) / 1.2, 1 - Math.abs(h - 20.2) / 1.3);
  return { dark: clamp01(dark), dusk };
}
function setHour(h, px) { const c = clock(h); cur.weather.setTime(c.dark, c.dusk); cur.world.setNight(c.dark, px); return c; }
function look(pos, at, fov) { camera.position.copy(pos); camera.lookAt(at); if (fov && camera.fov !== fov) { camera.fov = fov; camera.updateProjectionMatrix(); } }
function train(setKey, type, track, x) {
  const s = set(setKey); const t = new Train(type, track, x, s.scene, 7);
  t.place = (x) => { t.x = x; t.group.position.x = x; };
  return t;
}
const roof = (t, i) => ({ x: t.carCenterX(i), y: t.cars[i].roofY, z: t.z });

// --- общие планы, которые повторяются в финале ---
const S_RIDE = 2 * SP + 900; // перегон за Берёзками
function rideSetup() {
  if (st.ride) return;
  const tr = train('summer', 'elektrichka', 0, S_RIDE);
  const lexa = actor(makeCast(set('summer').scene, 'lexa')); lexa.show(true);
  const hero = actor(new PlayerModel(set('summer').scene));
  st.ride = { tr, lexa, hero };
}
function rideTick(t, dt, cam) {
  const { tr, lexa, hero } = st.ride;
  tr.place(S_RIDE + t * 21);
  const r = roof(tr, 2);
  lexa.pos.set(r.x + 7.2, r.y, r.z + 0.35); lexa.yaw = FACE_X; lexa.crouch = true; lexa.wind = 30;
  hero.pos.set(r.x + 4.6, r.y, r.z - 0.3); hero.yaw = FACE_X; hero.crouch = true; hero.wind = 30;
  lexa.tick(dt); hero.tick(dt);
  setHour(20.9, r.x);
  st.tint = [1.06, 0.84, 0.7];
  cam(r, t);
  return r;
}

const SCENES = {
  intro: [
    [0, STEP, 'summer', (t, dt) => {
      rideSetup();
      rideTick(t + 0.2, dt, (r) => {
        const cx = S_RIDE + 95;
        look(V(cx, 1.3, -0.4), V(lerp(r.x + 30, cx - 25, ease(t / STEP)), 2.8, TRACK_Z[0]), 40);
      });
    }],
    [STEP, 2 * STEP, 'summer', (t, dt) => {
      rideTick(STEP + t, dt, (r) => look(V(r.x + 10 - t * 0.6, r.y + 2.9, r.z - 5.6), V(r.x + 5.8, r.y + 0.5, r.z), 42));
    }],
    [2 * STEP, 4 * STEP, 'summer', (t, dt) => {
      rideTick(2 * STEP + t, dt, (r) => look(V(r.x - 8 - t * 1.5, r.y + 2.5 + t * 1.6, r.z + 2.5 + t * 0.6), V(r.x + 12, r.y + 0.6, r.z), 46));
    }],
  ],

  k1: [
    // июнь 2015: электричка уходит с Конечной, на платформе остаётся камера
    [0, STEP, 'summer', (t, dt) => {
      if (!st.k1) {
        const s = set('summer');
        const tr = train('summer', 'elektrichka', 1, -70);
        const cam = makeActionCam(s.scene); cam.g.position.set(5, PH + 0.04, 1.6); cam.g.rotation.y = 0.5;
        st.k1 = { tr, cam };
      }
      const { tr, cam } = st.k1;
      tr.place(-70 - Math.max(0, t - 0.4) ** 2 * 1.4);
      cam.led.material.emissiveIntensity = (t * 1.6) % 1 < 0.5 ? 6 : 0.2;
      setHour(19.9, 0);
      look(V(5.9 - t * 0.05, PH + 0.2, 0.75), V(4.75, PH + 0.1, 2.3), 34);
    }],
    // годы летят: день-ночь, камера отъезжает
    [STEP, 2 * STEP, 'summer', (t, dt) => {
      const { tr, cam } = st.k1; tr.group.visible = false;
      cam.led.material.emissiveIntensity = t < 0.8 && (t * 1.6) % 1 < 0.5 ? 6 : 0;
      setHour(19.9 + t * 24 * 1.7, 0);
      const k = t / STEP;
      look(vl(V(5.9, PH + 0.2, 0.75), V(11, PH + 2.4, -2.4), k), vl(V(4.75, PH + 0.1, 2.3), V(5, PH + 0.1, 1.6), k), lerp(34, 44, k));
    }],
    [2 * STEP, 3 * STEP, 'winter', (t, dt) => {
      const s = set('winter');
      if (!st.k1w) { const cam = makeActionCam(s.scene); cam.g.position.set(5, PH + 0.04, 1.6); cam.g.rotation.y = 0.5; st.k1w = { cam }; }
      const k = t / STEP;
      s.weather.force = 0.4 + k * 0.5;
      st.k1w.cam.cap.scale.y = 0.2 + k; st.k1w.cam.led.material.emissiveIntensity = 0;
      setHour(8 + t * 24 * 1.6, 0);
      look(vl(V(11, PH + 2.4, -2.4), V(19, PH + 5, -6), k), V(5, PH + 0.1, 1.6), 44);
    }],
    // зима 2040: ночь, бочка с огнём, у неё кто-то сидит
    [3 * STEP, 5 * STEP, 'winter', (t, dt) => {
      const s = set('winter');
      if (!st.fire) {
        const fire = makeFire(s.scene); fire.g.position.set(12, PH, -0.9);
        const hero = actor(new PlayerModel(s.scene));
        st.fire = { fire, hero };
      }
      s.weather.force = 0.55;
      st.k1w && (st.k1w.cam.cap.scale.y = 1.25);
      const { fire, hero } = st.fire;
      fire.update(performance.now() / 1000);
      hero.pos.set(11.1, PH, -1.75); hero.yaw = Math.atan2(12 - 11.1, -0.9 + 1.75); hero.crouch = true; hero.look = 0.3; hero.tick(dt);
      setHour(23.2, 12);
      const k = Math.min(1, t / (STEP * 1.4));
      look(vl(V(19, PH + 2.8, -6.5), V(15.2, PH + 1.6, -4.4), k), V(11.7, PH + 0.9, -1.2), 40);
    }],
  ],

  k2: [
    // 23:58: без огней подходит состав без номера
    [0, STEP, 'winter', (t, dt) => {
      const s = set('winter');
      if (!st.k2) {
        const clk = makeClock(s.scene); clk.position.set(29, PH, 0.6);
        const moon = new THREE.PointLight(0x9fb8ff, 14, 40, 1.4); moon.position.set(24, 6, -1); s.scene.add(moon);
        const red = new THREE.PointLight(0xff3030, 3, 10, 2); red.position.set(29, PH + 3.3, 0.2); s.scene.add(red);
        const tr = train('winter', 'protocol', 1, 400);
        const hero = actor(new PlayerModel(s.scene));
        st.k2 = { clk, tr, hero, moon };
      }
      s.weather.force = 0.5;
      const { tr, hero } = st.k2;
      const stopX = -40, k = clamp01((t + 0.4) / (STEP + 0.6));
      tr.place(stopX + (1 - ease(k)) * 330);
      hero.pos.set(19, PH, 1.1); hero.yaw = FACE_X + 0.5; hero.speed = 0; hero.mode = 'walk'; hero.crouch = false; hero.tick(dt);
      setHour(23.95, 20);
      look(V(13 + t * 0.4, PH + 1.6, -1.6), V(40, PH + 1.4, 2.4), 38);
    }],
    // бег, зацеп, состав уходит в белое
    [STEP, 2 * STEP, 'winter', (t, dt) => {
      const { tr, hero } = st.k2;
      const stopX = -40, go = Math.max(0, t - 1.4) ** 2 * 2.2;
      tr.place(stopX - go);
      const door = tr.carCenterX(1) - 10.2; // дверь второго вагона
      if (t < 1.4) {
        const k = t / 1.4;
        hero.pos.set(lerp(19, door + 0.6, k), PH, lerp(1.1, 2.3, k)); hero.yaw = Math.atan2(door - 19, 1.2); hero.speed = 6; hero.mode = 'walk';
      } else {
        hero.pos.set(door - go + 0.2, PH + 0.15, TRACK_Z[1] - 1.92); hero.yaw = FACE_NX; hero.speed = 0; hero.mode = 'hang'; hero.side = -1;
      }
      hero.tick(dt);
      setHour(23.97, hero.pos.x); st.k2.moon.position.set(hero.pos.x + 3, 6, -1);
      look(V(hero.pos.x + 7 - t * 0.5, PH + 1.9, -2.6), V(hero.pos.x, PH + 1.1, 2.4), 40);
      grade.uniforms.uFadeCol.value.setRGB(1, 1, 1);
      st.white = clamp01((t - STEP + 0.7) / 0.7);
    }],
    // платформа «НИЦ Протокол»: белое здание, дверь, которой раньше не было
    [2 * STEP, 3 * STEP, 'winter', (t, dt) => {
      const s = set('winter'), X = PROTO_I * SP;
      if (!st.proto) {
        const hero = actor(st.k2.hero.m);
        const tr = train('winter', 'protocol', 0, X + 70);
        const pl = new THREE.PointLight(0xdff2ff, 14, 30, 1.6); pl.position.set(X, 7, 12); s.scene.add(pl);
        const fill = new THREE.PointLight(0xcfe6ff, 9, 16, 1.6); fill.position.set(X + 2, 2.6, 13.5); s.scene.add(fill);
        st.proto = { hero, tr };
        st.k2.tr.group.visible = false;
      }
      s.weather.force = 0.35;
      const { hero } = st.proto;
      const k = t / STEP;
      const z = lerp(1.5, 11.8, k);
      const hy = z < 2.6 ? PH : Math.max(0, PH - (z - 2.6) * 1.6);
      hero.pos.set(X + 0.4, hy, z); hero.yaw = FACE_Z; hero.speed = 1.4; hero.mode = 'walk'; hero.side = 0; hero.tick(dt);
      setHour(0.1, X);
      // камера идёт за героем чуть сбоку, дверь впереди — над его плечом
      // двор между забором и зданием: герой идёт на камеру через проход в заборе, за ним — чёрный состав
      look(V(X + 3.4 - k * 1.2, 1.7, 14.6), V(X + 0.4, hy + 1.2, z), 44 - k * 6);
      st.tint = [0.86, 0.92, 1.04];
      st.white = 0;
    }],
    // серверная
    [3 * STEP, 5 * STEP, 'winter', (t, dt) => {
      const s = set('winter'), at = V(-5000, 260, 0);
      if (!st.room) { st.room = makeServerRoom(s.scene, at); }
      st.room.update(performance.now() / 1000);
      const hero = st.proto.hero;
      hero.pos.set(at.x, at.y, at.z - 6 - Math.min(t, 6) * 0.5); hero.yaw = FACE_NZ; hero.speed = t < 6 ? 1.2 : 0; hero.tick(dt);
      look(V(at.x + 0.6, at.y + 1.5, at.z + 3.5 - t * 0.35), V(at.x, at.y + 1.3, at.z - 16), 50);
      st.glitch = 0.25 + clamp01(t / (STEP * 2)) * 0.7;
      st.tint = [1.15, 0.85, 0.85];
    }],
  ],

  end: [
    [0, STEP, 'summer', (t, dt) => { rideSetup(); rideTick(STEP + t, dt, (r) => look(V(r.x + 10 - t * 0.6, r.y + 2.9, r.z - 5.6), V(r.x + 5.8, r.y + 0.5, r.z), 42)); }],
    [STEP, 2 * STEP, 'winter', (t, dt) => {
      const s = set('winter');
      if (!st.fire) { const fire = makeFire(s.scene); fire.g.position.set(12, PH, -0.9); st.fire = { fire, hero: actor(new PlayerModel(s.scene)) }; }
      s.weather.force = 0.55;
      const { fire, hero } = st.fire; fire.update(performance.now() / 1000);
      hero.pos.set(11.1, PH, -1.75); hero.yaw = Math.atan2(0.9, 0.85); hero.crouch = true; hero.look = 0.3; hero.tick(dt);
      setHour(23.2, 12);
      look(vl(V(17, PH + 2.2, -5.6), V(15.2, PH + 1.6, -4.4), t / STEP), V(11.7, PH + 0.9, -1.2), 40);
    }],
    [2 * STEP, 3 * STEP, 'winter', (t, dt) => {
      const s = set('winter'), at = V(-5000, 260, 0);
      if (!st.room) st.room = makeServerRoom(s.scene, at);
      if (!st.tester) st.tester = actor(new PlayerModel(s.scene));
      st.room.update(performance.now() / 1000);
      const h = st.tester; h.pos.set(at.x, at.y, at.z - 12); h.yaw = FACE_NZ; h.speed = 0; h.tick(dt);
      look(V(at.x + 0.4, at.y + 1.6, at.z + 2 - t * 0.6), V(at.x, at.y + 1.3, at.z - 16), 50);
      st.glitch = 0.5; st.tint = [1.15, 0.85, 0.85];
    }],
    // рассвет над линией: провод гудит
    [3 * STEP, 5 * STEP, 'summer', (t, dt) => {
      const s = set('summer'), X = 4 * SP + 700;
      if (!st.dawn) {
        const glint = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), new THREE.MeshBasicMaterial({ color: 0xcfe8ff, toneMapped: false }));
        glint.scale.set(14, 1, 1); s.scene.add(glint);
        const pl = new THREE.PointLight(0xbfe0ff, 4, 8, 2); glint.add(pl);
        st.dawn = { glint };
      }
      const { glint } = st.dawn;
      glint.position.set(X - 40 + ((t * 38) % 160), 6.35, TRACK_Z[0]);
      setHour(5.6 + t * 0.12, X);
      const k = clamp01(t / (STEP * 2)); st.tint = [lerp(0.6, 1.12, k), lerp(0.62, 0.95, k), lerp(0.85, 0.78, k)];
      look(V(X - 30 + t * 1.2, 7.2, TRACK_Z[0] - 1.8), V(X + 60, 6.0, TRACK_Z[0] + 0.5), 38);
      st.glitch = 0;
    }],
  ],
};
const PLAN = SCENES[ID] || SCENES.intro;

// ---------- текст и время ----------
document.title = 'AI PROTOCOL';
$('skip').textContent = CFG.skip || 'ПРОПУСТИТЬ ›';
$('lines').innerHTML = LINES.map((l) => `<p class="${l.mono ? 'mono' : ''}">${String(l.text || l).replace(/</g, '&lt;')}</p>`).join('');
const ps = [...$('lines').children];
const yearAt = (t) => CFG.steps ? CFG.steps[Math.min(N - 1, Math.floor(t / STEP))] : Math.round(lerp(CFG.y0 || 2014, CFG.y1 || CFG.y0 || 2014, ease((t - 0.6) / (END - 1.2))));
let TT = 0, ended = false, shown = -1;
const jump = () => { if (TT < END) TT = Math.min(END, (Math.floor(TT / STEP) + 1) * STEP); };
addEventListener('click', (e) => { if (e.target.id === 'skip') { TT = END; return; } jump(); });
addEventListener('keydown', (e) => { if (e.code === 'Escape') post('esc'); else if (e.code === 'Space' || e.code === 'Enter' || e.code === 'ArrowRight') { e.preventDefault(); jump(); } });
addEventListener('message', (e) => { if (e.data && e.data.cs === 'skip') TT = END; });

// ---------- цикл ----------
let last = performance.now(), firstFrame = true, planIdx = -1;
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (document.body.classList.contains('ready')) TT += dt;
  // строчки
  const line = Math.min(N - 1, Math.floor(Math.max(0, TT - 0.5) / STEP));
  if (TT > 0.5 && line > shown) { for (let i = 0; i <= line && i < ps.length; i++) { ps[i].classList.add('on'); ps[i].classList.toggle('old', i < line); } shown = line; }
  $('year').textContent = yearAt(TT);
  if (TT >= END + 0.3 && !ended) { ended = true; document.body.classList.add('fin'); post('end'); }
  // план
  let i = PLAN.findIndex((p) => TT >= p[0] && TT < p[1]); if (i < 0) i = PLAN.length - 1;
  const p = PLAN[i];
  if (i !== planIdx) { planIdx = i; use(p[2]); const wasWhite = (st.white || 0) > 0.5; st.glitch = 0; st.tint = null; st.white = 0; grade.uniforms.uFadeCol.value.setRGB(wasWhite ? 1 : 0, wasWhite ? 1 : 0, wasWhite ? 1 : 0); }
  const lt = TT - p[0];
  try { p[3](lt, dt); } catch (e) { console.error(e); }
  // затемнение на склейках и в начале
  const fin = Math.max(0, 1 - lt / 0.45), fout = i < PLAN.length - 1 ? Math.max(0, 1 - (p[1] - TT) / 0.3) : 0;
  grade.uniforms.uFade.value = Math.max(firstFrame ? 1 : 0, i === 0 ? Math.max(0, 1 - TT / 1.2) : fin, fout * (st.white ? 0 : 1), st.white || 0);
  grade.uniforms.uGlitch.value = st.glitch || 0;
  if (st.tint) grade.uniforms.uTint.value.setRGB(...st.tint); else grade.uniforms.uTint.value.setRGB(1, 1, 1);
  grade.uniforms.uTime.value += dt;
  cur.world.update(camera.position.x);
  camVel.copy(camera.position).sub(camPrev).divideScalar(Math.max(dt, 1e-3)); if (camVel.length() > 80) camVel.set(0, 0, 0); camPrev.copy(camera.position);
  cur.weather.update(dt, camera.position, camVel);
  composer.render(dt);
  if (firstFrame) { firstFrame = false; document.body.classList.add('ready', 'on'); post('ready'); }
  if (!window.__csManual) requestAnimationFrame(frame);
}
// сначала оба мира (нужные этой сцене) — потом пуск, чтобы не было рывков на склейке
for (const p of PLAN) set(p[2]);
if (window.__csManual) { last = 0; } else requestAnimationFrame((t) => { last = t; frame(t); });
window.__cs = { step: (d) => frame(last + d * 1000), jump: (t) => { TT = t; }, get t() { return TT; }, st, SETS, clock };
