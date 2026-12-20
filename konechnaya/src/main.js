import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { STATION_SPACING, PLATFORM_H, WIRE_Y, stationIndexAt, stationName, clamp, PROTO_I, isEnd } from './config.js';
import { Survival } from './survival.js';
import { makeTextures } from './textures.js';
import { Weather } from './weather.js';
import { World } from './world.js';
import { TrainManager, TYPES } from './trains.js';
import { GameAudio } from './audio.js';
import { PlayerModel } from './player.js';
import { Game } from './game.js';
import { UI } from './ui.js';
import { FX, Ragdoll, makeBolt } from './fx.js';
import { CONE_AMT } from './trains.js';
import { loadSettings, saveSettings, initMenu } from './menu.js';
import { Phone } from './phone.js';
import { Story, ENDINGS, ENDING_ORDER, unlockedEndings } from './story.js';
import { Intro } from './intro.js';
import { makeCast } from './cast.js';
import { Net } from './net.js';
import { LifeSystem } from './life.js';
import { setTrainWet } from './trains.js';
import { Loader } from './loader.js';
import { PhoneModel } from './phonemodel.js';

const loader = new Loader(document.getElementById('loading'));
const step = (t, pct) => { loader.set(t, pct); return new Promise((r) => setTimeout(r, 16)); };

// Экран «3D не работает» с понятными шагами вместо чёрного экрана
function showNoGL(title, text) {
  document.getElementById('loading').classList.add('hidden');
  for (const id of ['menu', 'pause', 'hud', 'touch', 'shop', 'death']) { const e = document.getElementById(id); if (e) e.classList.add('hidden'); }
  document.getElementById('noglTitle').textContent = title;
  document.getElementById('noglText').textContent = text;
  document.getElementById('nogl').classList.remove('hidden');
}
document.getElementById('btnReload').onclick = () => location.reload();
document.getElementById('btnLowGfx').onclick = () => {
  const st = loadSettings(false); st.q = 'low'; saveSettings(st); location.reload();
};
const QUALITY = {
  // dpr — во сколько раз чётче CSS-пикселя рисуем (ограничено самим экраном)
  ultra: { dpr: 3.0, ss: 1.5, shadow: 4096, msaa: 4, post: true, ao: true, refl: true }, // ss — суперсэмплинг на обычных мониторах
  high: { dpr: 2.0, shadow: 2048, msaa: 4, post: true, ao: true, refl: true },
  mid: { dpr: 1.5, shadow: 2048, msaa: 4, post: true },
  low: { dpr: 1.0, shadow: 0, msaa: 0, post: false },
};
const dprFor = (N) => Math.min(N.dpr, Math.max(devicePixelRatio || 1, N.ss || 0));
function makeRenderer() {
  const tries = [
    { antialias: true, powerPreference: 'high-performance' },
    { antialias: true, powerPreference: 'default' },
    { antialias: false, powerPreference: 'low-power', failIfMajorPerformanceCaveat: false, depth: true },
  ];
  for (const o of tries) {
    try { return new THREE.WebGLRenderer(o); } catch (e) { console.warn('WebGL:', e.message); }
  }
  return null;
}

async function boot() {
  await step(TR('Запуск графики…'), 5);
  const TOUCH = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
  if (TOUCH) document.body.classList.add('touch');
  const settings = loadSettings(TOUCH);
  const Q = QUALITY[settings.q] || QUALITY.mid;
  const DPR = dprFor(Q);
  const renderer = makeRenderer();
  if (!renderer) {
    showNoGL(TR('3D не запускается'), TR('Браузер не дал игре доступ к 3D-графике (WebGL 2). Так бывает, когда отключено аппаратное ускорение, видеокарта в чёрном списке браузера или игра открыта во встроенном окне приложения.'));
    return;
  }
  let usePost = Q.post, shaderFail = false;
  renderer.debug.onShaderError = (gl, prog, vs, fs) => { shaderFail = true; console.error('shader', gl.getProgramInfoLog(prog), gl.getShaderInfoLog(vs), gl.getShaderInfoLog(fs)); };
  renderer.domElement.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    showNoGL(TR('Видеокарта сбросила графику'), TR('Браузер потерял 3D-контекст (часто из-за нехватки видеопамяти или сна устройства). Перезапусти игру, а если повторяется — выбери низкую графику.'));
  });
  const W0 = () => Math.max(1, innerWidth), H0 = () => Math.max(1, innerHeight);
  renderer.setPixelRatio(DPR);
  renderer.setSize(W0(), H0());
  renderer.shadowMap.enabled = Q.shadow > 0;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.getElementById('app').appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(70, W0() / H0(), 0.08, 4500);

  await step(TR('Текстуры…'), 15);
  const T = makeTextures();
  await step(TR('Небо и погода…'), 45);
  const weather = new Weather(scene, renderer);
  if (Q.shadow) weather.sun.shadow.mapSize.set(TOUCH ? Math.min(2048, Q.shadow) : Q.shadow, TOUCH ? Math.min(2048, Q.shadow) : Q.shadow);
  await step(TR('Пути и станции…'), 60);
  const world = new World(scene, T);
  const trains = new TrainManager(scene);
  const audio = new GameAudio();
  const ui = new UI();
  const model = new PlayerModel(scene);
  const game = new Game({ world, trains, audio, weather, ui, model });
  ui.bind(game);
  const surv = new Survival(scene, game, world, ui, audio);
  window.__z = { game, trains, weather, world, renderer, surv };
  const fx = new FX(scene, world);
  const ragdoll = new Ragdoll(scene, model, world, trains);
  const bolt = makeBolt(scene);
  weather.onStrike = () => bolt.strike(camera.position);
  // --- кинематографичная смерть ---
  let timeScale = 1, death = null, deathArc = 0;
  game.onDie = (cause, lost, info) => {
    story.failed();
    const c = cause.cause, tr = cause.obj;
    const vel = info.vel.clone();
    const impulse = new THREE.Vector3();
    const chest = game.p.clone(); chest.y += 1.1;
    const opts = {};
    let gore = 0;
    if (c === 'hit' && tr) {
      const tv = tr.velX(), rel = Math.abs(tv - vel.x);
      const side = Math.sign(game.p.z - tr.z) || 1;
      impulse.set((tv - vel.x) * 1.1, 2.5 + rel * 0.12, side * (1.5 + rel * 0.1));
      gore = Math.min(1, rel / 25);
      audio.crunch(1); shake = 2.2;
      fx.blood(chest, new THREE.Vector3(tv * 0.8, 2, side * 3), Math.round(40 + gore * 140), 2 + gore * 4);
      fx.dust(game.p, new THREE.Vector3(tv * 0.5, 0, 0), 30);
    } else if (c === 'platform' && tr) {
      const tv = tr.velX();
      impulse.set(-tv * 0.35, 3, (Math.sign(tr.z) || 1) * -1.5);
      gore = 0.8;
      audio.crunch(1); shake = 1.8;
      fx.blood(chest, new THREE.Vector3(tv * 0.3, 1, 0), 120, 3);
      fx.sparks(chest, 30, 4, 1);
    } else if (c === 'shock' || c === 'pantograph') {
      const big = c === 'pantograph' || cause.direct;
      const side = tr ? Math.sign(game.p.z - tr.z) || 1 : 1;
      impulse.set((Math.random() - 0.5) * 2, big ? 4.5 : 2.5, side * (big ? 4 : 2));
      opts.convulse = big ? 0.6 : 1.2; opts.char = true;
      deathArc = big ? 0.9 : 1.4;
      fx.sparks(chest, big ? 260 : 120, big ? 9 : 6, 3);
      audio.zap(); audio.zap(); audio.sizzle(3);
      ui.flash(); shake = 1.4;
    } else {
      // падение: тело кувыркается по инерции
      const hs = Math.hypot(vel.x, vel.z);
      impulse.set((Math.random() - 0.5) * 2, 1 + hs * 0.08, (Math.random() - 0.5) * 2);
      gore = Math.min(1, hs / 30);
      audio.crunch(Math.min(1, 0.5 + hs / 30)); shake = 1.2;
      fx.dust(game.p, vel, 40);
      if (hs > 10) fx.blood(chest, vel.clone().multiplyScalar(0.4), Math.round(gore * 80), 2);
    }
    opts.onImpact = (sp, q) => {
      if (sp < 6) return;
      audio.thud(Math.min(1, sp / 20)); if (sp > 12) audio.crunch(Math.min(1, sp / 30) * 0.7);
      fx.dust(q, new THREE.Vector3(), Math.round(Math.min(30, sp * 1.5)));
      if (gore > 0.2 && sp > 9) fx.blood(q, new THREE.Vector3(0, 1, 0), Math.round(sp * gore * 2), 2);
      shake = Math.max(shake, Math.min(1.5, sp / 15));
    };
    ragdoll.start(vel, impulse, opts);
    death = { t: 0, cause, lost, gore, shock: !!opts.char, pool: false, ang: yaw, smoke: 0 };
    timeScale = 0.2;
    audio.deathMuffle(true);
    ui.hurt(0.5);
  };
  weather.onThunder = () => audio.thunder(0.6 + Math.random() * 0.4);

  world.update(game.p.x);
  await step(TR('Поезда выходят на линию…'), 80);
  trains.spawnAtStation('elektrichka', 0, 0, 40);
  const t2 = trains.spawnAtStation('lastochka', 1, 0, 70);
  t2.x += 0; // стоит на втором пути

  // --- постобработка ---
  const maxSamples = renderer.capabilities.maxSamples || 4;
  const rt = new THREE.WebGLRenderTarget(W0(), H0(), { type: THREE.HalfFloatType, samples: Math.min(Q.msaa, maxSamples) });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(DPR);
  composer.addPass(new RenderPass(scene, camera));
  // мягкое затенение в углах и под объектами (на высокой графике и HD)
  const gtao = new GTAOPass(scene, camera, W0(), H0());
  gtao.blendIntensity = 0.85;
  gtao.updateGtaoMaterial({ radius: 0.7, distanceExponent: 1.4, thickness: 1.2, scale: 1.1, samples: TOUCH ? 8 : 12 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: TOUCH ? 8 : 12 });
  gtao.enabled = !!Q.ao;
  composer.addPass(gtao);
  // защита от «битых» пикселей: на некоторых видеочипах (iPhone) яркий блик даёт бесконечность или NaN,
  // свечение размазывает её на весь кадр — и экран чернеет. Обрезаем такие пиксели до свечения.
  composer.addPass(new ShaderPass({
    uniforms: { tDiffuse: { value: null } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `
      uniform sampler2D tDiffuse; varying vec2 vUv;
      float fix1(float v){ return v < 24.0 ? max(v, 0.0) : (v >= 24.0 ? 24.0 : 0.0); }
      void main(){ vec4 c = texture2D(tDiffuse, vUv); gl_FragColor = vec4(fix1(c.r), fix1(c.g), fix1(c.b), 1.0); }`,
  }));
  const bloom = new UnrealBloomPass(new THREE.Vector2(W0(), H0()), 0.5, 0.55, 1.0);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uAb: { value: 0 }, uHurt: { value: 0 }, uWet: { value: 0 }, uFlash: { value: 0 }, uDead: { value: 0 }, uRes: { value: new THREE.Vector2(W0(), H0()) }, uDrops: { value: 0 }, uBlur: { value: 0 }, uSel: { value: 0 }, uSim: { value: 0 }, tMask: { value: null } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `
      uniform sampler2D tDiffuse, tMask; uniform float uTime,uAb,uHurt,uWet,uFlash,uDead,uDrops,uBlur,uSel,uSim; uniform vec2 uRes; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      void main(){
        // капли дождя на «объективе»
        vec2 asp = vec2(uRes.x/uRes.y, 1.);
        vec2 lo = vec2(0.); float rim = 0.;
        for (int L = 0; L < 3; L++) {
          float sc = L == 0 ? 6. : L == 1 ? 11. : 19.;
          vec2 g = vUv*asp*sc + vec2(float(L)*3.7, 0.);
          vec2 id = floor(g); vec2 f = fract(g) - 0.5;
          float n = h(id + float(L)*7.3);
          float life = fract(uTime*(0.05 + 0.12*n) + n*7.);
          float on = step(n, uDrops*0.55) * smoothstep(1.0, 0.7, life) * smoothstep(0.0, 0.04, life);
          vec2 cc = (vec2(h(id+1.7), h(id+3.1)) - 0.5)*0.5;
          cc.y += life*life*0.6*step(0.7, h(id+9.1));
          float rr = mix(0.12, 0.26, h(id+5.3));
          vec2 d = f - cc; d.y *= 1.15; float l = length(d);
          float m = smoothstep(rr, rr*0.6, l) * on;
          lo -= d*m*1.4/sc;
          rim += smoothstep(rr*0.6, rr, l)*m;
        }
        vec2 uv0 = vUv + lo;
        vec2 c = uv0-0.5; float r = length(c);
        vec2 off = c*uAb*0.012*r;
        vec3 col = vec3(0.);
        for (int i = 0; i < 6; i++) {
          vec2 u = uv0 - c*uBlur*0.06*float(i)/5.;
          col += vec3(texture2D(tDiffuse, u+off).r, texture2D(tDiffuse, u).g, texture2D(tDiffuse, u-off).b);
        }
        col /= 6.;
        col += rim*0.04;
        float l = dot(col, vec3(0.299,0.587,0.114));
        col = mix(col, vec3(l), 0.18 + uWet*0.08 + uDead*0.8);
        col = (col-0.5)*1.06+0.5;
        col *= vec3(0.98,1.0,1.03);
        if (uSel > 0.001) {
          // «рисованные» герои: персонаж в цвете с тёмным контуром, фон — светлый и почти серый
          vec2 px = 2.0/uRes;
          float mk = texture2D(tMask, vUv).r;
          float a1 = texture2D(tMask, vUv+vec2(px.x,0.)).r, a2 = texture2D(tMask, vUv-vec2(px.x,0.)).r;
          float a3 = texture2D(tMask, vUv+vec2(0.,px.y)).r, a4 = texture2D(tMask, vUv-vec2(0.,px.y)).r;
          float edge = clamp((max(max(a1,a2),max(a3,a4)) - min(min(a1,a2),min(a3,a4)))*1.6, 0., 1.);
          float lg = dot(col, vec3(0.299,0.587,0.114));
          vec3 bg = vec3(pow(clamp(lg,0.,1.), 0.72)*1.12 + 0.07) * vec3(0.98,1.0,1.02);
          vec3 fg = clamp(mix(vec3(lg), col, 1.3)*1.08, 0., 1.);
          vec3 sc = mix(bg, fg, mk);
          sc = mix(sc, sc*0.18, edge*0.85);
          col = mix(col, sc, uSel);
        }
        if (uSim > 0.001) {
          // симуляция AI PROTOCOL: холодный цвет, сетка пикселей и редкие сбои строк
          float ls = dot(col, vec3(0.299,0.587,0.114));
          vec3 sc2 = vec3(ls)*vec3(0.62,0.9,1.08)*1.08;
          vec2 gg = abs(fract(vUv*uRes/22.)-0.5);
          sc2 += step(0.46, max(gg.x, gg.y))*0.05;
          sc2 += step(0.985, h(vec2(floor(vUv.y*90.), floor(uTime*12.))))*vec3(0.25,0.05,0.05);
          col = mix(col, sc2, uSim*0.8);
        }
        col *= 1.0 - smoothstep(0.35, 0.85, r)*(0.55 - uSel*0.3);
        col += (h(vUv*vec2(1920.,1080.)+fract(uTime)*91.)-0.5)*0.035;
        col = mix(col, vec3(0.55,0.0,0.0), uHurt*smoothstep(0.2,0.75,r)*0.8);
        col += vec3(0.7,0.8,1.0)*uFlash;
        gl_FragColor = vec4(col,1.);
      }`,
  });
  composer.addPass(grade);
  // маска персонажей (слой 2) для «цветных героев на сером фоне» в интро и разговорах
  const maskRT = new THREE.WebGLRenderTarget(2, 2);
  grade.uniforms.tMask.value = maskRT.texture;
  const maskMat = new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false, depthFunc: THREE.LessEqualDepth });
  const maskBlack = new THREE.MeshBasicMaterial({ color: 0x000000, fog: false });
  const maskBg = new THREE.Color(0);
  let talkSel = 0, talkFov = 0;
  function renderMask() {
    const w = Math.max(2, renderer.domElement.width >> 1), h = Math.max(2, renderer.domElement.height >> 1);
    if (maskRT.width !== w || maskRT.height !== h) maskRT.setSize(w, h);
    const bg = scene.background, lm = camera.layers.mask, au = renderer.shadowMap.autoUpdate;
    const rv = life.refl ? life.refl.visible : false, ac = renderer.autoClear;
    if (life.refl) life.refl.visible = false;
    // сначала вся сцена чёрным (глубина — чтобы столбы и прохожие перекрывали героя), потом герои белым
    scene.background = maskBg; scene.overrideMaterial = maskBlack; renderer.shadowMap.autoUpdate = false;
    renderer.setRenderTarget(maskRT); renderer.clear(); renderer.render(scene, camera);
    renderer.autoClear = false; scene.overrideMaterial = maskMat; camera.layers.set(2); renderer.render(scene, camera);
    renderer.setRenderTarget(null); renderer.autoClear = ac;
    scene.background = bg; scene.overrideMaterial = null; camera.layers.mask = lm; renderer.shadowMap.autoUpdate = au;
    if (life.refl) life.refl.visible = rv;
  }

  // --- эффекты дуги и искр ---
  const arcGeo = new THREE.BufferGeometry();
  arcGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(16 * 3), 3));
  const arcLine = new THREE.Line(arcGeo, new THREE.LineBasicMaterial({ color: 0xcfe6ff, transparent: true, blending: THREE.AdditiveBlending }));
  arcLine.frustumCulled = false; arcLine.visible = false;
  scene.add(arcLine);
  const arcLight = new THREE.PointLight(0x9fd0ff, 0, 30, 2);
  scene.add(arcLight);
  const sparkTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(0.25, 'rgba(160,200,255,0.8)'); g.addColorStop(1, 'rgba(120,160,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
  })();
  const life = new LifeSystem();
  life.scene = scene;
  life.setReflections(!!Q.refl, renderer);
  const sprayP = new THREE.Vector3(), sprayV = new THREE.Vector3();
  const headSpot = new THREE.SpotLight(0xfff0d8, 0, 150, 0.32, 0.55, 1.4);
  scene.add(headSpot, headSpot.target);
  const sparks = [];
  for (let i = 0; i < 6; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: sparkTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0xaad4ff }));
    s.visible = false; s.userData.t = 0; scene.add(s); sparks.push(s);
  }

  // --- ввод ---
  const keys = {};
  const pressed = {};
  let yaw = Math.PI * 0.5 + 0.4, pitch = -0.18, firstPerson = false;
  let state = 'menu';
  window.__z.cam = (y, pt) => { yaw = y; pitch = pt; };
  window.__camPos = () => camera.position.clone();
  const canvas = renderer.domElement;
  addEventListener('keydown', (e) => {
    if (e.code === 'Tab') e.preventDefault();
    if (!keys[e.code]) pressed[e.code] = true;
    keys[e.code] = true;
    if (e.code === 'Space') e.preventDefault();
    if (e.code === 'Escape' && state === 'play' && phone.open) { togglePhone(false); return; }
    if (e.code === 'Escape' && state === 'shop') closeShop();
    else if (e.code === 'Escape' && state === 'play' && !document.pointerLockElement) setState('pause');
    else if (e.code === 'Escape' && state === 'pause') { setState('play'); lockPointer(); }
  });
  addEventListener('keyup', (e) => { keys[e.code] = false; });
  // смерть: любое нажатие сразу показывает итог, без долгого замедленного повтора
  for (const ev of ['keydown', 'mousedown', 'touchstart']) addEventListener(ev, (e) => { if (death && !e.repeat) death.skip = true; }, true);
  // свернул игру / пришёл звонок — ставим на паузу, чтобы не погибнуть без тебя
  const autoPause = () => { if (state === 'play') setState('pause'); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) autoPause(); });
  addEventListener('pagehide', autoPause);
  addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
  let dragging = false;
  canvas.addEventListener('mousedown', (e) => {
    if (state !== 'play') return;
    if (phone.open) { togglePhone(false); return; }
    if (e.button === 0) keys.HandR = true;
    if (e.button === 2) keys.HandL = true;
    if (!document.pointerLockElement) {
      try { const p = canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* нет pointer lock */ }
    }
    dragging = true;
  });
  addEventListener('mouseup', (e) => { dragging = false; if (!TOUCH && !phone.open) { if (e.button === 0) keys.HandR = false; if (e.button === 2) keys.HandL = false; } });
  addEventListener('contextmenu', (e) => { if (state === 'play') e.preventDefault(); });
  addEventListener('mousemove', (e) => {
    if (state !== 'play' && state !== 'dead') return;
    if (document.pointerLockElement === canvas || dragging) {
      yaw -= e.movementX * 0.0024 * settings.sens;
      pitch = clamp(pitch - e.movementY * 0.0022 * settings.sens, -1.25, 0.75);
    }
  });
  // --- сенсорное управление ---
  const stick = { id: null, x0: 0, y0: 0, jx: 0, jy: 0 };
  const look = { id: null, x: 0, y: 0 };
  const knob = document.getElementById('knob'), base = document.getElementById('stickBase');
  const touchLayer = document.getElementById('touch');
  touchLayer.addEventListener('touchstart', (e) => {
    e.preventDefault();
    audio.init();
    for (const t of e.changedTouches) {
      if (t.clientX < innerWidth * 0.42 && stick.id === null) {
        stick.id = t.identifier; stick.x0 = t.clientX; stick.y0 = t.clientY; stick.jx = stick.jy = 0;
        base.style.left = t.clientX + 'px'; base.style.top = t.clientY + 'px'; base.classList.add('on');
        knob.style.transform = 'translate(-50%,-50%)';
      } else if (look.id === null) { look.id = t.identifier; look.x = t.clientX; look.y = t.clientY; }
    }
  }, { passive: false });
  touchLayer.addEventListener('touchmove', (e) => {
    e.preventDefault();
    for (const t of e.changedTouches) {
      if (t.identifier === stick.id) {
        let dx = t.clientX - stick.x0, dy = t.clientY - stick.y0;
        const R = 55, l = Math.hypot(dx, dy);
        if (l > R) { dx *= R / l; dy *= R / l; }
        stick.jx = dx / R; stick.jy = -dy / R;
        knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
      } else if (t.identifier === look.id) {
        yaw -= (t.clientX - look.x) * 0.0055 * settings.sens;
        pitch = clamp(pitch - (t.clientY - look.y) * 0.0045 * settings.sens, -1.25, 0.75);
        look.x = t.clientX; look.y = t.clientY;
      }
    }
  }, { passive: false });
  const endTouch = (e) => {
    for (const t of e.changedTouches) {
      if (t.identifier === stick.id) { stick.id = null; stick.jx = stick.jy = 0; base.classList.remove('on'); }
      if (t.identifier === look.id) look.id = null;
    }
  };
  touchLayer.addEventListener('touchend', endTouch);
  touchLayer.addEventListener('touchcancel', endTouch);
  // кнопки: data-key — разовое нажатие, data-hold — удержание
  let lastTouch = -1e9;
  for (const b of document.querySelectorAll('#touch button')) {
    b.addEventListener('touchstart', (e) => {
      e.preventDefault(); e.stopPropagation(); audio.init(); lastTouch = performance.now();
      if (b.dataset.key === 'Pause') { setState('pause'); return; }
      if (b.dataset.key === 'Chat') { net.openChat(); return; }
      if (b.dataset.press) { keys[b.dataset.press] = true; b.classList.add('active'); return; }
      if (b.dataset.hold) { keys[b.dataset.hold] = !keys[b.dataset.hold]; b.classList.toggle('active', keys[b.dataset.hold]); return; }
      pressed[b.dataset.key] = true; b.classList.add('active');
    }, { passive: false });
    b.addEventListener('touchend', (e) => { e.preventDefault(); if (b.dataset.press) keys[b.dataset.press] = false; if (!b.dataset.hold) b.classList.remove('active'); });
    b.addEventListener('click', () => {
      if (performance.now() - lastTouch < 800) return; // после касания браузер шлёт ещё и click — не нажимаем дважды
      if (b.dataset.key === 'Pause') setState('pause');
      else if (b.dataset.key === 'Chat') net.openChat();
      else if (b.dataset.press) { /* только удержание пальцем */ }
      else if (b.dataset.hold) { keys[b.dataset.hold] = !keys[b.dataset.hold]; b.classList.toggle('active', keys[b.dataset.hold]); }
      else pressed[b.dataset.key] = true;
    });
  }
  firstPerson = settings.view === '1';
  const menu = initMenu({
    settings, game, audio,
    onView: (fp) => { firstPerson = fp; },
    onSens: () => {},
    onVol: (v) => audio.setVolume(v),
    onQuality: (v) => applyQuality(v),
    onToMenu: () => { net.leave(); setState('menu'); },
  });
  audio.volume = settings.vol;
  const btnChat = document.getElementById('btnChat'), btnE = document.getElementById('btnE'), btnUp = document.getElementById('btnUp'), handBtns = [document.getElementById('btnHandL'), document.getElementById('btnHandR')];
  game.touch = TOUCH;
  const phone = new Phone({ game, trains, weather, audio });
  const story = new Story({ game, ui, audio, weather });
  // --- сюжетные переезды: закрытая платформа центра, симуляция, состав 23:58 ---
  let simOn = 0, simWant = 0;
  const putAt = (x, y, z) => {
    game.p.set(x, y, z); game.vel.set(0, 0, 0); game.mode = 'walk'; game.carrier = null; game.attach = null; game.hands = [null, null]; game.crouch = false;
    world.update(x);
  };
  const protoScene = () => { trains.clearAll(); putAt(PROTO_I * STATION_SPACING - 10, PLATFORM_H, 0.4); trains.spawnAtStation('protocol', 0, PROTO_I, 1e6); };
  story.hooks = {
    teleportProto: () => surv.fade(() => { protoScene(); game.clock.min = 2 * 60 + 10; weather.force = 0.3; ui.toast(TR`Станция «${stationName(PROTO_I)}»`, 'warn'); }, 1600),
    enterSim: () => surv.fade(() => {
      const k = PROTO_I - 6; trains.clearAll(); putAt(k * STATION_SPACING + 12, PLATFORM_H, 0);
      trains.spawnAtStation('lastochka', 0, k, 30); simWant = 1; story.warmZone = true; weather.force = 0.15; game.clock.min = 12 * 60;
      ui.toast(TR('СИМУЛЯЦИЯ · модель линии по записям 2015 года'), 'warn');
    }, 1400),
    exitSim: () => setTimeout(() => surv.fade(() => { simWant = 0; story.warmZone = false; weather.force = null; protoScene(); ui.toast(TR('Сеанс окончен'), 'warn'); }, 1200), 5000),
    protocolTrain: (k) => {
      const own = trains.trains.find((t) => t.typeKey === 'protocol' && Math.abs(t.x - game.p.x) < 3000);
      if (own) { if (own.state === 'dwell') own.dwell = Math.min(own.dwell, 30); return true; }
      const tr = trains.scriptArrival('protocol', k, game.p.x);
      if (tr) ui.toast(TR('Издалека, без гудка, идёт состав с чёрными окнами'), 'warn');
      return !!tr;
    },
  };
  // Реалити-крашер в симуляции: «Создать» ставит на путь новый состав
  const CRUSH = ['elektrichka', 'lastochka', 'sapsan', 'strizh', 'ivolga', 'aero'];
  const crusherReady = () => story.on && story.cur && story.cur.crusher && story.phase === 'active' && simOn > 0.5;
  function useCrusher() {
    const k = stationIndexAt(game.p.x), ty = CRUSH[Math.floor(Math.random() * CRUSH.length)];
    const tr = trains.scriptArrival(ty, k, game.p.x);
    if (!tr) { ui.toast(TR('Реалити-крашер: путь занят, попробуй ещё раз'), 'bad'); return; }
    surv.flags.created = true; surv.save();
    ui.flash(); audio.tone(880, 0.3, 0.1, 'square'); audio.tone(440, 0.6, 0.08, 'sawtooth', 0.1);
    ui.toast(TR`Реалити-крашер · Создать → «${tr.type.name}»`, 'good');
  }
  // --- мультиплеер ---
  const net = new Net({ scene, game, trains, weather, ui, audio });
  window.__z.net = net;
  { const storyTrick = game.onTrick; game.onTrick = (n) => { if (storyTrick) storyTrick(n); net.trick(n); }; }
  const MPKEY = 'konechnaya.mp.v1';
  let mpSet = {}; try { mpSet = JSON.parse(localStorage.getItem(MPKEY) || '{}') || {}; } catch (e) { /* */ }
  const mpName = document.getElementById('mpName'), mpServer = document.getElementById('mpServer'), mpCode = document.getElementById('mpCode'), mpStatus = document.getElementById('mpStatus');
  mpName.value = mpSet.name || ''; mpServer.value = mpSet.server || '';
  for (const el of [mpName, mpServer, mpCode]) { el.addEventListener('keydown', (e) => e.stopPropagation()); el.addEventListener('keyup', (e) => e.stopPropagation()); }
  mpCode.addEventListener('input', () => { mpCode.value = mpCode.value.replace(/\D/g, '').slice(0, 4); });
  const mpSay = (t, err) => { mpStatus.textContent = t; mpStatus.classList.toggle('err', !!err); };
  async function mpGo(create) {
    const name = mpName.value.trim() || TR('Игрок'), server = mpServer.value.trim(), code = mpCode.value.trim();
    if (!server) { mpSay(TR('Укажи адрес сервера'), true); mpServer.focus(); return; }
    if (!create && code.length !== 4) { mpSay(TR('Код комнаты — 4 цифры'), true); mpCode.focus(); return; }
    try { localStorage.setItem(MPKEY, JSON.stringify({ name, server })); } catch (e) { /* */ }
    mpSay(TR('Подключаюсь…'));
    try {
      const w = await net.connect(server, name, create ? null : code);
      mpSay('');
      story.stop(); audio.init();
      if (!net.isHost) net.needTeleport = true; // гостя — к хосту
      setState('play'); lockPointer();
      ui.toast(create ? TR`Комната ${w.room} создана — скажи код друзьям` : TR`Ты в комнате ${w.room}`);
    } catch (e) { mpSay(e.message || TR('Ошибка подключения'), true); }
  }
  document.getElementById('mpCreate').onclick = () => mpGo(true);
  document.getElementById('mpJoin').onclick = () => mpGo(false);
  net.onTeleport = (x) => {
    const k = stationIndexAt(x);
    game.p.set(k * STATION_SPACING + 8 + Math.random() * 8, PLATFORM_H, (Math.random() - 0.5) * 2);
    game.vel.set(0, 0, 0); game.mode = 'walk'; game.carrier = null; game.attach = null; game.hands = [null, null];
    ui.toast(TR`Ты на станции «${stationName(k)}», рядом с хостом`);
  };
  // --- Лёха на месте встречи и разговор сценкой ---
  const npcs = {}, NPC_WITH = { lexa: TR('Лёхой'), vika: TR('Викой'), guard: TR('Серёгой'), driver: TR('Петровичем'), valera: TR('Валерой'), sci: TR('Мариной'), dir: TR('директором') };
  const npcOf = (k) => npcs[k] || (npcs[k] = makeCast(scene, k));
  let lexaNpc = npcOf('lexa');
  model.root.traverse((o) => { if (o.isMesh) o.layers.enable(2); });
  let talk = null, nearLexa = false;
  const talkEl = document.getElementById('talk'), tkWho = document.getElementById('tkWho'), tkText = document.getElementById('tkText');
  const tA = new THREE.Vector3(), tB = new THREE.Vector3(), tC = new THREE.Vector3(), tP = new THREE.Vector3();
  function startTalk() {
    const lines = story.talkLines(), m = story.waiting;
    if (!lines || !m || talk) return;
    talk = { lines, m, i: -1, lt: 0, npc: story.npc };
    story.subs = []; story.subT = Math.min(story.subT, 0.01);
    game.vel.set(0, 0, 0);
    talkEl.classList.remove('hidden'); requestAnimationFrame(() => talkEl.classList.add('on'));
    document.body.classList.add('talking');
    nextLine();
  }
  function nextLine() {
    if (!talk) return;
    const now = performance.now();
    if (talk.i >= 0 && now - talk.at < 350) return; // случайный двойной тап
    talk.i++; talk.lt = 0; talk.at = now;
    if (talk.i >= talk.lines.length) { endTalk(); return; }
    const [who, text] = talk.lines[talk.i];
    tkWho.textContent = who; tkWho.className = who !== TR('Ты') ? 'lx' : 'me'; tkText.textContent = text;
    talk.dur = 2.6 + text.length * 0.055;
    if (audio.tone) audio.tone(who !== TR('Ты') ? 520 : 700, 0.05, 0.025, 'sine');
  }
  function endTalk() {
    talkEl.classList.remove('on'); setTimeout(() => { if (!talk) talkEl.classList.add('hidden'); }, 500);
    talk = null; talkFov = 0; document.body.classList.remove('talking');
    story.talked();
  }
  addEventListener('pointerdown', () => { if (talk && state === 'play') nextLine(); }, { capture: true });
  function updLexa(dt) {
    const W = talk ? talk.m : story.waiting;
    nearLexa = false;
    const key = talk ? talk.npc : story.npc;
    for (const k in npcs) if (k !== key) npcs[k].root.visible = false;
    lexaNpc = npcOf(key);
    if (!W || state === 'intro' || Math.abs(W.x - game.p.x) > 400) { lexaNpc.root.visible = false; return; }
    const dx = game.p.x - W.x, dz = game.p.z - W.z, d = Math.hypot(dx, dz);
    lexaNpc.root.visible = true;
    const yaw = d < 25 ? Math.atan2(dx, dz) : Math.PI / 2 + Math.sin(performance.now() / 4000) * 0.6;
    lexaNpc.phoneArm = talk || key !== 'lexa' ? -1 : 0;
    let hands = null;
    if (talk && talk.lines[talk.i] && talk.lines[talk.i][0] !== TR('Ты')) {
      // жестикулирует, пока говорит
      const sy = Math.sin(yaw), cy = Math.cos(yaw), a = lexaNpc.arms[1], w = Math.sin(talk.lt * 3.2) * 0.06;
      hands = [null, null];
      hands[0] = tP.set(W.x + a.s * -cy * 0.22 + sy * 0.32, W.y + 1.12 + w, W.z + a.s * sy * 0.22 + cy * 0.32);
    }
    tC.set(W.x, W.y, W.z);
    lexaNpc.update(dt, { pos: tC, yaw, speed: 0, crouch: false, mode: 'walk', air: false, side: 0, windLean: 0, wind: 4, look: 0, hands });
    nearLexa = !talk && d < 2.6 && game.mode === 'walk' && !game.carrier && Math.abs(game.p.y - W.y) < 1.3;
  }
  const phoneModel = new PhoneModel(); scene.add(phoneModel.group, phoneModel.glow);
  phone.story = story;
  phone.onClose = () => togglePhone(false);
  window.__z.story = story;
  function togglePhone(on = !phone.open) {
    phone.toggle(on);
    if (on) { if (document.pointerLockElement) document.exitPointerLock(); }
    else lockPointer();
  }
  const clockT = document.getElementById('clockT'), clockD = document.getElementById('clockD');
  const aimV = new THREE.Vector3(), aimP = new THREE.Vector3(), aimRay = { origin: new THREE.Vector3(), dir: new THREE.Vector3() };
  const reticle = document.getElementById('reticle');
  let shoulder = 0;
  // метка поручня, до которого тянется рука
  const markCv = document.createElement('canvas'); markCv.width = markCv.height = 64;
  { const c = markCv.getContext('2d'); c.strokeStyle = '#fff'; c.lineWidth = 6; c.beginPath(); c.arc(32, 32, 24, 0, 7); c.stroke(); c.fillStyle = '#fff'; c.beginPath(); c.arc(32, 32, 6, 0, 7); c.fill(); }
  const reachMark = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(markCv), depthTest: false, transparent: true, fog: false }));
  reachMark.renderOrder = 10; reachMark.visible = false; scene.add(reachMark);

  let hadLock = false;
  document.addEventListener('pointerlockchange', () => {
    if (document.pointerLockElement) hadLock = true;
    else if (hadLock && state === 'play' && !phone.open) setState('pause');
  });

  function setState(s) {
    state = s;
    if (s !== 'play' && phone.open) phone.toggle(false);
    if (menu) menu.closePanel();
    if (s === 'menu') menu.selectFirst('mnav');
    if (s === 'pause') menu.selectFirst('pnav');
    ui.show('menu', s === 'menu');
    ui.show('pause', s === 'pause');
    ui.show('shop', s === 'shop');
    ui.show('death', s === 'dead');
    ui.show('hud', s === 'play' || s === 'dead');
    ui.show('touch', TOUCH && s === 'play');
    if (s !== 'play' && document.pointerLockElement && s !== 'dead') document.exitPointerLock();
  }
  const lockPointer = () => { if (TOUCH) return; try { const p = canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ } };
  ui.on('play', () => { story.stop(); audio.init(); setState('play'); lockPointer(); ui.toast(TOUCH ? TR('Кнопки «Л» и «П» — руки. Дотянись до поручня поезда') : TR('ЛКМ — правая рука, ПКМ — левая. Дотянись до поручня')); });
  ui.on('resume', () => { audio.init(); setState('play'); lockPointer(); });
  ui.on('respawn', () => { ragdoll.stop(); fx.clearDecals(); audio.deathMuffle(false); timeScale = 1; death = null; deathArc = 0; game.respawn();
    const k = Math.round(game.p.x / STATION_SPACING);
    if (!trains.remote && !trains.trains.some((t) => t.state === 'dwell' ? Math.abs(t.x - game.p.x) < 400 : Math.abs(t.x - game.p.x) < 2600)) {
      let ty = trains.pickType(); for (let n = 0; n < 12 && ((k % TYPES[ty].stopEvery) + TYPES[ty].stopEvery) % TYPES[ty].stopEvery; n++) ty = trains.pickType();
      const tr = Math.random() < 0.5 ? 0 : 1;
      if (trains.trains.every((t) => t.track !== tr || Math.abs(t.x - game.p.x) > 900)) trains.spawnAtStation(ty, tr, k, 35);
    }
    setState('play'); lockPointer(); });
  ui.on('dead', () => { net.died(); setState('dead'); if (document.pointerLockElement) document.exitPointerLock(); });
  ui.on('closeShop', () => closeShop());
  ui.on('openShop', () => { });
  let shopFrom = 'play';
  ui.openShop = (from = 'play') => {
    shopFrom = from;
    ui.renderShop(from === 'play' ? TR`Ларёк на станции «${stationName(stationIndexAt(game.p.x))}»` : TR('Заказ с доставкой на станцию'));
    setState('shop');
  };
  ui.on('tick', () => audio.tone && audio.tone(1800, 0.02, 0.04, 'square'));
  const btnStory = document.getElementById('btnStory');
  btnStory.onclick = () => {
    net.leave();
    audio.init(); story.start(); setState('play'); lockPointer();
    if (story.idx < story.missions.length) ui.toast(TOUCH ? TR('Сюжет: цель — вверху экрана, заметки — в телефоне') : TR('Сюжет: цель — вверху экрана, Tab — заметки в телефоне'));
  };
  ui.on('reset', () => { story.reset(); surv.reset(); });
  // --- выбор в финале и концовки ---
  story.onChoice = (opts, meta = {}) => {
    setState('cine');
    document.querySelector('#choice .chin i').textContent = meta.sub || TR('Решай');
    const h2 = document.querySelector('#choice .chin h2'); h2.textContent = meta.title || TR('Что дальше?'); h2.classList.toggle('q', h2.textContent.length > 24);
    const box = document.getElementById('chOpts');
    box.innerHTML = '';
    for (const o of opts) {
      const b = document.createElement('button'); b.textContent = o.text; if (o.secret) b.className = 'secret';
      b.onclick = () => {
        document.getElementById('choice').classList.add('hidden');
        if (o.id === 'run' || meta.keepPlay) { setState('play'); lockPointer(); }
        story.choose(o.id);
      };
      box.appendChild(b);
    }
    document.getElementById('choice').classList.remove('hidden');
    audio.tone(392, 1.2, 0.08, 'sine'); audio.tone(311, 1.6, 0.06, 'sine', 0.3);
  };
  story.onEnding = (id) => {
    const E = ENDINGS[id], el = document.getElementById('ending'), line = document.getElementById('enLine'), card = document.getElementById('enCard');
    setState('cine');
    document.getElementById('choice').classList.add('hidden');
    ui.show('death', false);
    el.classList.remove('hidden'); card.classList.add('hidden'); line.classList.remove('hidden');
    requestAnimationFrame(() => el.classList.add('on'));
    let i = -1, timer = 0;
    const next = () => {
      clearTimeout(timer);
      if (++i < E.lines.length) {
        line.textContent = E.lines[i]; line.classList.remove('show'); void line.offsetWidth; line.classList.add('show');
        timer = setTimeout(next, 2600 + E.lines[i].length * 45);
        return;
      }
      el.onclick = null; line.classList.add('hidden'); document.getElementById('enSkip').classList.add('hidden');
      const got = unlockedEndings();
      document.getElementById('enKind').textContent = TR`Концовка · ${E.kind}`;
      document.getElementById('enName').textContent = `«${E.name}»`;
      document.getElementById('enGrid').innerHTML = ENDING_ORDER.map((k) => {
        const e = ENDINGS[k], has = got.includes(k);
        return `<div class="${has ? 'got' : ''} ${k === id ? 'now' : ''}"><b>${has ? e.name : '???'}</b>${e.kind}</div>`;
      }).join('') ;
      card.classList.remove('hidden');
      audio.tone(220, 2.5, 0.07, 'sawtooth'); audio.tone(330, 2.5, 0.05, 'sawtooth', 0.05);
    };
    document.getElementById('enSkip').classList.remove('hidden');
    el.onclick = next;
    setTimeout(next, 900);
    const close = () => { clearTimeout(timer); el.classList.add('hidden'); el.classList.remove('on'); };
    document.getElementById('enMenu').onclick = (e) => { e.stopPropagation(); close(); story.stop(); if (game.mode === 'dead') ui.emit('respawn'); setState('menu'); };
    document.getElementById('enAgain').onclick = (e) => { e.stopPropagation(); close(); story.reset(); story.stop(); if (game.mode === 'dead') ui.emit('respawn'); setState('menu'); };
  };
  function closeShop() {
    if (shopFrom === 'play') { setState('play'); lockPointer(); } else setState(shopFrom);
  }

  // смена качества на лету — без перезагрузки страницы (из-за неё был чёрный экран)
  function applyQuality(q) {
    const N = QUALITY[q] || QUALITY.mid;
    const dpr = dprFor(N);
    renderer.setPixelRatio(dpr); composer.setPixelRatio(dpr);
    const sh = N.shadow > 0;
    if (sh) {
      const sz = TOUCH ? Math.min(2048, N.shadow) : N.shadow;
      if (weather.sun.shadow.mapSize.x !== sz) {
        weather.sun.shadow.mapSize.set(sz, sz);
        if (weather.sun.shadow.map) { weather.sun.shadow.map.dispose(); weather.sun.shadow.map = null; }
      }
    }
    if (renderer.shadowMap.enabled !== sh) {
      renderer.shadowMap.enabled = sh;
      scene.traverse((o) => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; });
    }
    usePost = N.post; blackChecks = 0; checkFrames = 0;
    gtao.enabled = !!N.ao; life.setReflections(!!N.refl, renderer);
    lastW = 0; syncSize();
    const ms = Math.min(N.msaa, maxSamples);
    if (composer.renderTarget1.samples !== ms) for (const r of [composer.renderTarget1, composer.renderTarget2]) { r.samples = ms; r.dispose(); }
    ui.toast(TR`Графика: ${q === 'ultra' ? TR('HD (ультра)') : q === 'high' ? TR('высокая') : q === 'low' ? TR('низкая') : TR('средняя')}`);
  }
  // размер окна проверяем каждый кадр: во встроенных окнах resize может не прийти, а стартовый размер бывает нулевым
  let lastW = 0, lastH = 0;
  function syncSize() {
    const w = W0(), h = H0();
    if (w === lastW && h === lastH) return;
    lastW = w; lastH = h;
    camera.aspect = w / h; camera.updateProjectionMatrix();
    grade.uniforms.uRes.value.set(w, h);
    renderer.setSize(w, h); composer.setSize(w, h);
  }
  // проверка «чёрного экрана»: читаем пиксели после отрисовки
  let checkFrames = 0, blackChecks = 0, playCheck = 3, playBlack = 0;
  function looksBlack() {
    const gl = renderer.getContext();
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(4);
    let sum = 0;
    for (const [fx2, fy] of [[0.5, 0.5], [0.25, 0.7], [0.75, 0.7], [0.5, 0.85], [0.8, 0.3]]) {
      gl.readPixels(Math.floor(w * fx2), Math.floor(h * fy), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      sum += px[0] + px[1] + px[2];
    }
    return sum < 20;
  }

  // --- цикл ---
  const clock = new THREE.Clock();
  const camPrev = new THREE.Vector3();
  const camVel = new THREE.Vector3();
  const wv = new THREE.Vector3();
  const camRay = new THREE.Raycaster(), camDir = new THREE.Vector3(), camCols = []; let camColT = 0;
  let camDist = 4.2, menuT = 0, shake = 0;
  const ped = {};

  await step(TR('Готово'), 100);
  await loader.waitKey(window.__fastBoot ? 0 : 2500);
  audio.init();
  loader.hide();
  // кинематографичное интро; любая клавиша — пропустить
  const intro = new Intro({ scene, camera, trains, world, game, fx, audio, weather, model });
  window.__z.intro = intro;
  let eatClick = 0;
  const introKey = (e) => {
    if (state !== 'intro') return;
    if (e.type === 'click') { if (performance.now() - eatClick < 900) { e.stopImmediatePropagation(); e.preventDefault(); } return; }
    if (e.repeat) return;
    e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault();
    eatClick = performance.now();
    intro.press();
  };
  for (const ev of ['keydown', 'pointerdown', 'touchstart', 'click']) addEventListener(ev, introKey, { capture: true, passive: false });
  const playIntro = () => { setState('intro'); intro.start(() => { setState('menu'); eatClick = performance.now(); }); };
  document.getElementById('btnIntro').onclick = () => { if (menu) menu.closePanel(); playIntro(); };
  if (window.__noIntro) setState('menu'); else playIntro();

  let errCount = 0, menuTick = 0;
  function frame() {
    requestAnimationFrame(frame);
    try { frameBody(); errCount = 0; } catch (e) {
      console.error(e);
      if (++errCount > 5) { showNoGL(TR('Игра упала'), TR('Ошибка: ') + e.message + TR('. Перезапусти игру; если повторяется — включи низкую графику.')); errCount = -1e9; }
    }
  }
  function frameBody() {
    syncSize();
    const rdt = Math.min(clock.getDelta(), 0.05);
    if (death) {
      death.t += rdt;
      timeScale = death.t < 1.3 ? 0.2 : Math.min(1, 0.2 + (death.t - 1.3) * 0.7);
      if ((death.t > 3.8 || (death.skip && death.t > 0.8)) && !death.shown) { death.shown = true; ui.showDeath(death.cause, death.lost); }
    }
    const dt = rdt * timeScale * (state === 'intro' ? intro.timeScale : 1);
    // в мультиплеере мир не останавливается на паузе: поезда должны идти у всех
    const running = state === 'play' || state === 'dead' || state === 'menu' || state === 'intro' || (net.active && (state === 'pause' || state === 'shop'));
    const input = {
      f: keys.KeyW || keys.ArrowUp, b: keys.KeyS || keys.ArrowDown, l: keys.KeyA || keys.ArrowLeft, r: keys.KeyD || keys.ArrowRight,
      jx: stick.jx, jy: stick.jy,
      run: keys.ShiftLeft || keys.ShiftRight || Math.hypot(stick.jx, stick.jy) > 0.95, jump: pressed.Space, climb: pressed.KeyF,
      crouchToggle: pressed.KeyC || pressed.ControlLeft,
      selfie: keys.KeyR,
      hands: [!!keys.HandL, !!keys.HandR],
    };
    if (talk) { for (const k in input) input[k] = 0; input.hands = [false, false]; }
    if (state === 'play') {
      if (talk) { if (pressed.KeyE || pressed.Space || pressed.Enter) nextLine(); for (const k in pressed) delete pressed[k]; }
      if (net.active && (pressed.Enter || pressed.KeyT) && !talk) { for (const k in keys) keys[k] = false; net.openChat(); for (const k in pressed) delete pressed[k]; }
      if (pressed.Tab) togglePhone();
      if (pressed.KeyE) { if (nearLexa) startTalk(); else if (crusherReady()) useCrusher(); else game.interact(); }
      if (pressed.KeyQ) game.useDrink();
      if (pressed.KeyH) game.useMedkit();
      if (pressed.KeyV) { firstPerson = !firstPerson; menu.setView(firstPerson); ui.toast(firstPerson ? TR('Вид от первого лица') : TR('Вид от третьего лица')); }
      if (pressed.KeyM) ui.toast(audio.toggleMute() ? TR('Звук выключен') : TR('Звук включён'));
    }
    for (const k in pressed) delete pressed[k];

    const carrier = game.mode === 'hang' || game.mode === 'climb' ? game.attach.train : game.carrier;
    if (running) {
      for (const t of trains.trains) t.ridden = t === carrier;
      trains.update(dt, game.p.x, carrier);
      net.update(dt, carrier);
      if (state === 'play') {
        aimV.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
        aimRay.origin.copy(camera.position); aimRay.dir.copy(aimV);
        if (!firstPerson) {
          // рука идёт в точку под прицелом на глубине плеча (камера за плечом)
          const shY = game.crouch ? 0.95 : 1.42;
          const tD = (game.p.x - camera.position.x) * aimV.x + (game.p.y + shY - camera.position.y) * aimV.y + (game.p.z - camera.position.z) * aimV.z;
          aimP.copy(camera.position).addScaledVector(aimV, Math.max(1, tD + 0.7));
          aimV.set(aimP.x - game.p.x, aimP.y - game.p.y - shY, aimP.z - game.p.z).normalize();
        }
        game.update(dt, input, yaw, aimV, aimRay);
        story.update(dt);
        surv.update(dt, { weather, story });
        if (crusherReady() && !game.prompt) game.prompt = TOUCH ? TR('Кнопка «Создать» — Реалити-крашер') : TR('E — Реалити-крашер: «Создать»');
        if (talk) { talk.lt += rdt; if (talk.lt > talk.dur) nextLine(); }
        if (nearLexa) game.prompt = TOUCH ? TR`Кнопка «Говорить» — поговорить с ${NPC_WITH[story.npc]}` : TR`E — поговорить с ${NPC_WITH[story.npc]}`;
        if (game.dropHand) {
          game.dropHand = false;
          if (TOUCH) { keys.HandL = keys.HandR = false; for (const b of handBtns) b.classList.remove('active'); }
        }
      }
    }
    for (const t of trains.trains) t.flags.arrived = false;
    world.update(game.p.x);
    world.setWet(weather.wet); setTrainWet(weather.wet);
    life.quiet = state === 'intro';
    updLexa(dt);
    talkSel += ((talk ? 0.85 : 0) - talkSel) * Math.min(1, rdt * 3);
    if (talkSel < 0.01) talkSel = 0;
    life.update(dt, { world, trains: trains.trains, player: game.p, weather, clock: game.clock });
    // брызги из-под колёс и с крыш мчащихся поездов на мокрых путях
    if (weather.wet > 0.25 && dt > 0) {
      let budget = 4;
      for (const t of trains.trains) {
        if (t.v < 8 || budget <= 0) continue;
        const lo = Math.min(t.x, t.tailX()), hi = Math.max(t.x, t.tailX());
        const cxp = Math.max(lo, Math.min(hi, camera.position.x));
        if (Math.abs(cxp - camera.position.x) > 90 || Math.abs(t.z - camera.position.z) > 60) continue;
        const rate = Math.min(1, t.v / 30) * weather.wet * 26 * dt;
        for (let n = 0; n < 2 && Math.random() < rate; n++) {
          budget--;
          const x = cxp + (Math.random() - 0.5) * 70, sd = Math.random() < 0.5 ? -1 : 1;
          if (x < lo || x > hi) continue;
          const roof = Math.random() < 0.25;
          sprayV.set(t.velX() * 0.6, 0, sd * 1.4);
          sprayP.set(x, roof ? 4.2 : 0.45, t.z + sd * (roof ? 1.5 : 1.45));
          fx.spray(sprayP, sprayV, roof ? 3 : 6);
        }
      }
    }
    // прожектор ближайшего поезда: свет фар ложится на рельсы и мокрую землю (источник всегда в сцене)
    {
      let best = null, bd = 260;
      for (const t of trains.trains) { if (t.v < 2) continue; const d = Math.abs(t.x - camera.position.x); if (d < bd) { bd = d; best = t; } }
      const want = best ? Math.min(1, game.clock.dark * 1.2 + weather.rain * 0.35) * 70 : 0;
      headSpot.intensity += (want - headSpot.intensity) * Math.min(1, rdt * 3);
      if (best) {
        headSpot.position.set(best.x + best.dir * 1.2, 2.4, best.z);
        headSpot.target.position.set(best.x + best.dir * 45, 0, best.z);
      }
    }
    const C = game.clock;
    weather.setTime(C.dark, C.dusk);
    world.setNight(C.dark, game.p.x);
    trains.noCommuter = C.noCommuter;
    phone.update(rdt);

    // анонсы, гудки, пролёты
    for (const t of trains.trains) {
      const d = Math.abs(t.x - game.p.x);
      if (t.flags.departed) { t.flags.departed = false; t.flags.doors = false; if (d < 900) audio.horn(t.typeKey, 0.6 / (1 + d / 150)); }
      if (t.state === 'dwell' && t.dwell < 4 && !t.flags.doors) {
        t.flags.doors = true;
        const near = Math.min(Math.abs(t.x - game.p.x), Math.abs(t.tailX() - game.p.x)) < 120 || t === carrier;
        if (near && state === 'play') { audio.chime(); ui.toast(TR`«${t.type.name}»: осторожно, двери закрываются!`, 'warn'); }
      }
      const s = (t.x - game.p.x) * t.dir;
      if (t.state === 'run' && t.v > 22 && s > 250 && s < 600 && Math.abs(t.z - game.p.z) < 30 && !ped[t.id]) {
        ped[t.id] = true; audio.horn(t.typeKey, 0.7);
      }
      if (s < 0 && ped[t.id] && s < -t.length) delete ped[t.id];
      const ps = t.userData_prevS;
      if (ps != null && ps > 0 && s <= 0 && Math.abs(t.z - game.p.z) < 9 && t.v > 15 && t !== carrier) { audio.whoosh(Math.min(1, t.v / 40)); shake = Math.max(shake, t.v / 70); }
      t.userData_prevS = s;
    }

    // модель игрока
    let windLean = 0;
    if (game.carrier && !game.crouch) windLean = Math.min(0.4, game.carrier.v / 120) * 1;
    const relSpeed = Math.hypot(game.vel.x, game.vel.z);
    model.update(dt, {
      pos: game.p, yaw: game.yaw, speed: game.mode === 'walk' ? relSpeed : 0, crouch: game.crouch,
      mode: game.mode, air: !game.onGround && game.mode === 'walk', side: game.attach ? game.attach.pt.side : 0,
      climbT: game.climbT || 0, windLean, wind: carrier ? carrier.v : (game.mode === 'walk' ? relSpeed : 0),
      hands: game.handTargets, look: phone.open && !firstPerson ? -0.6 : pitch,
    });
    phoneModel.update(dt, model, phone.open && state === 'play' && !firstPerson && game.mode !== 'dead', game.handTargets || [], game.clock, phone.unreadTotal, game.clock.dark);
    // подсветка ближайшего поручня
    const rm = game.reachMark;
    if (rm && state === 'play' && game.mode === 'walk') {
      reachMark.visible = true;
      reachMark.position.copy(rm.mark);
      const close = rm.d < game.catchR * 2.5;
      reachMark.material.color.set(close ? 0xffd400 : 0xffffff);
      reachMark.material.opacity = close ? 1 : clamp(1 - rm.d / 4, 0.15, 0.6);
      const sc = close ? 0.22 + Math.sin(performance.now() / 90) * 0.03 : 0.16;
      reachMark.scale.setScalar(sc);
    } else reachMark.visible = false;
    const showRet = state === 'play' && game.mode === 'walk';
    reticle.classList.toggle('hidden', !showRet);
    if (showRet) {
      reticle.classList.toggle('out', game.hand);
      reticle.classList.toggle('near', !!rm && rm.d < game.catchR * 2.5);
    }
    if (game.mode === 'dead') { model.hips.rotation.x += (1.45 - model.hips.rotation.x) * Math.min(1, dt * 4); model.hips.position.y += (0.18 - model.hips.position.y) * Math.min(1, dt * 4); }

    fx.update(dt);
    ragdoll.update(dt);
    if (death) {
      model.root.visible = false;
      const ch = ragdoll.center(new THREE.Vector3());
      if (death.shock) {
        death.smoke -= dt;
        if (death.smoke <= 0 && death.t < 12) { death.smoke = 0.06; fx.smoke(ch, 0.12); if (Math.random() < 0.5) fx.embers(ch, 2); }
        if (ragdoll.convulse > 0 && Math.random() < 0.25) fx.sparks(ragdoll.p[Math.floor(Math.random() * 16)], 6, 3, 1);
      }
      if (!death.pool && death.gore > 0.3 && death.t > 2.2) { death.pool = true; const d = fx.decal(ch.x, ch.z, 0.05); d.target = 0.5 + death.gore * 0.6; }
    }
    deathArc = Math.max(0, deathArc - dt);
    // камера
    const crouchH = game.mode === 'hang' ? 1.5 : game.crouch ? 1.05 : 1.6;
    const target = new THREE.Vector3(game.p.x, game.p.y + crouchH, game.p.z);
    game.worldVel(wv);
    const speedKmh = game.mode === 'dead' ? 0 : wv.length() * 3.6;
    if (!Number.isFinite(yaw) || !Number.isFinite(pitch)) { yaw = 0; pitch = -0.18; }
    const fwd = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
    if (death && ragdoll.active) {
      const ch = ragdoll.center(new THREE.Vector3());
      death.ang += rdt * 0.22;
      const dist = 3.2 + Math.min(3.5, death.t * 1.1);
      const want = new THREE.Vector3(ch.x + Math.sin(death.ang) * dist, ch.y + 1.2 + Math.min(1.5, death.t * 0.4), ch.z + Math.cos(death.ang) * dist);
      const gh = world.heightAt(want.x, want.z) + 0.4;
      if (want.y < gh) want.y = gh;
      camera.position.lerp(want, Math.min(1, rdt * (death.t < 0.1 ? 60 : 4)));
      camera.lookAt(ch);
    } else if (state === 'intro') {
      intro.update(rdt);
      model.root.visible = false;
    } else if (state === 'menu') {
      menuT += dt * 0.05;
      const cx = game.p.x + Math.sin(menuT) * 30; // вокруг игрока: мир подгружается только рядом с ним
      camera.position.set(cx, 3.2 + Math.sin(menuT * 0.7) * 0.6, 9 + Math.cos(menuT) * 2);
      camera.lookAt(cx - 25, 2.2, -4);
      model.root.visible = true; model.neck.visible = true;
    } else if (talk && state === 'play') {
      // разговор: общий план, потом «восьмёрка» через плечо — кто говорит, того и видно
      model.root.visible = true; model.neck.visible = true;
      const A = talk.m, P = game.p;
      tA.set(P.x - A.x, 0, P.z - A.z); const len = tA.length() || 1; tA.divideScalar(len);
      tB.set(-tA.z, 0, tA.x);
      game.yaw = Math.atan2(-tA.x, -tA.z);
      const ln = talk.lines[Math.max(0, talk.i)], drift = Math.min(1, talk.lt / 6);
      if (talk.i <= 0) {
        tC.set((A.x + P.x) / 2, (A.y + P.y) / 2, (A.z + P.z) / 2);
        camera.position.copy(tC).addScaledVector(tB, 3.4 - drift * 0.6); camera.position.y += 1.5;
        camera.lookAt(tC.x, tC.y + 1.3, tC.z); talkFov = 42;
      } else if (ln[0] !== TR('Ты')) {
        camera.position.set(P.x, P.y + 1.62, P.z).addScaledVector(tA, 0.6 - drift * 0.15).addScaledVector(tB, 0.5);
        camera.lookAt(A.x - tB.x * 0.15, A.y + 1.45, A.z - tB.z * 0.15); talkFov = 34;
      } else {
        camera.position.set(A.x, A.y + 1.62, A.z).addScaledVector(tA, -0.6 + drift * 0.15).addScaledVector(tB, -0.5);
        camera.lookAt(P.x + tB.x * 0.15, P.y + 1.45, P.z + tB.z * 0.15); talkFov = 34;
      }
    } else if (firstPerson && game.mode !== 'dead') {
      // глаза — в голове модели: видно свои руки, ноги и покачивание при ходьбе
      model.root.visible = true; model.neck.visible = false;
      model.root.updateMatrixWorld(true);
      model.head.getWorldPosition(camera.position);
      camera.position.y += 0.04;
      camera.position.addScaledVector(fwd, 0.14);
      if (game.mode === 'walk') { game.yaw = yaw + Math.PI; model.body.rotation.y = game.yaw; }
      camera.lookAt(camera.position.clone().add(fwd));
    } else {
      model.root.visible = true; model.neck.visible = true;
      const want = game.mode === 'dead' ? 7 : 4.2 + Math.min(2, speedKmh / 120);
      camDist += (want - camDist) * Math.min(1, dt * 3);
      // камера за правым плечом, чтобы персонаж не закрывал поручень
      shoulder += ((game.mode === 'walk' ? 0.6 : 0.2) - shoulder) * Math.min(1, rdt * 4);
      target.x += Math.cos(yaw) * shoulder; target.z -= Math.sin(yaw) * shoulder;
      // камера не проходит сквозь навес, здания и вагоны — иначе вместо картинки видна их крыша или темнота
      let dist = camDist;
      if ((camColT -= rdt) <= 0) {
        camColT = 0.5; camCols.length = 0;
        for (const st of world.stations.values()) camCols.push(st.group);
        for (const t of trains.trains) if (Math.abs(t.x - game.p.x) < t.length + 40 && Math.abs(t.z - game.p.z) < 30) camCols.push(t.group);
      }
      camRay.set(target, camDir.copy(fwd).negate()); camRay.camera = camera;
      camRay.far = camDist + 0.3;
      const hit = camRay.intersectObjects(camCols, true).find((h) => h.object.isMesh && h.object.visible && !(h.object.material && h.object.material.transparent));
      if (hit) dist = Math.max(0.45, hit.distance - 0.3);
      camera.position.copy(target).addScaledVector(fwd, -dist);
      const gh = world.heightAt(camera.position.x, camera.position.z) + 0.25;
      if (camera.position.y < gh) camera.position.y = gh;
      camera.lookAt(target);
    }
    if (window.__camOv) window.__camOv(camera, game.p);
    // тряска
    shake = Math.max(0, shake - rdt * 1.5);
    if (ui.shake) { shake = Math.max(shake, ui.shake); ui.shake = 0; }
    const ride = carrier && state === 'play' ? carrier.v / 70 : 0;
    const sh = shake * 0.08 + ride * 0.025;
    if (sh > 0) { camera.position.x += (Math.random() - 0.5) * sh; camera.position.y += (Math.random() - 0.5) * sh; }
    const fovWant = state === 'intro' && intro.fov ? intro.fov : talkFov || (70 + Math.min(1, speedKmh / 250) * 14);
    camera.fov += (fovWant - camera.fov) * ((state === 'intro' && intro.fov) || talkFov ? 1 : Math.min(1, dt * 2));
    camera.updateProjectionMatrix();
    camVel.subVectors(camera.position, camPrev).divideScalar(Math.max(dt, 1e-3));
    if (camVel.length() > 120) camVel.set(0, 0, 0);
    camPrev.copy(camera.position);

    weather.update(dt, camera.position, camVel);

    // дуга
    if (game.arcFx > 0 || deathArc > 0) {
      const p = arcGeo.attributes.position;
      const tz = death && death.cause.obj ? death.cause.obj.z : game.carrier ? game.carrier.z : game.p.z;
      const b = deathArc > 0 ? ragdoll.p[Math.random() < 0.5 ? 0 : 2 + Math.floor(Math.random() * 14)].clone() : new THREE.Vector3(game.p.x, game.p.y + 1.0, game.p.z);
      const a = new THREE.Vector3(b.x + (Math.random() - 0.5) * 0.6, WIRE_Y, tz);
      for (let i = 0; i < 16; i++) {
        const t = i / 15;
        const q = a.clone().lerp(b, t);
        if (i > 0 && i < 15) q.add(new THREE.Vector3((Math.random() - 0.5) * 0.35, (Math.random() - 0.5) * 0.2, (Math.random() - 0.5) * 0.35));
        p.setXYZ(i, q.x, q.y, q.z);
      }
      p.needsUpdate = true;
      arcLine.visible = Math.random() < 0.8;
      arcLight.position.copy(a).lerp(b, 0.5);
      arcLight.intensity = 22 * Math.random();
    } else { arcLine.visible = false; arcLight.intensity = 0; }
    // искры токоприёмников в дождь
    for (const s of sparks) { if (s.visible) { s.userData.t -= dt; if (s.userData.t <= 0) s.visible = false; } }
    if (weather.rain > 0.2) {
      for (const t of trains.trains) {
        if (t.v < 3 || Math.abs(t.x - camera.position.x) > 260) continue;
        for (let i = 0; i < t.cars.length; i++) for (const px of t.cars[i].panto) {
          if (Math.random() < weather.rain * 0.9 * dt * 2) {
            const s = sparks.find((q) => !q.visible);
            if (!s) break;
            s.visible = true; s.userData.t = 0.05 + Math.random() * 0.08;
            s.position.set(t.carCenterX(i) + t.dir * px - t.dir * 0.1, WIRE_Y, t.z);
            s.scale.setScalar(0.6 + Math.random() * 1.4);
          }
        }
      }
    }

    // звук
    let rumble = 0;
    for (const t of trains.trains) {
      const lo = Math.min(t.x, t.tailX()), hi = Math.max(t.x, t.tailX());
      const dx = game.p.x < lo ? lo - game.p.x : game.p.x > hi ? game.p.x - hi : 0;
      const d = Math.hypot(dx, t.z - game.p.z);
      rumble += (t.v / 30) * (1 / (1 + d / 18)) * 0.5;
    }
    if (carrier) rumble = Math.max(rumble, 0.2 + carrier.v / 90);
    audio.update({
      rain: weather.rain, wind: state === 'play' ? speedKmh / 150 : 0, rumble: state === 'menu' ? rumble * 0.3 : rumble,
      hum: game.carrier && game.wireDist != null ? clamp((1.8 - game.wireDist) / 1.4, 0, 1) : 0,
    });

    // HUD
    if (TOUCH) {
      btnUp.classList.toggle('hidden', !(game.mode === 'hang' && game.attach && game.attach.pt.side !== 0));
      btnChat.classList.toggle('hidden', !net.active);
      const kiosk = game.mode === 'walk' && !game.carrier && world.kioskNear(game.p), cr = crusherReady();
      btnE.classList.toggle('hidden', !(nearLexa || kiosk || surv.near || cr));
      btnE.textContent = nearLexa ? TR('Говорить') : cr ? TR('Создать') : surv.near ? (surv.near.type === 'sleep' ? TR('Спать') : surv.near.type === 'fire' ? TR('Огонь') : surv.near.type === 'pole' ? TR('Смотреть') : TR('Взять')) : TR('Ларёк');

    }
    if (state === 'play' || state === 'dead') {
      clockT.textContent = C.time;
      clockD.textContent = `${C.weekdayShort} · ${C.short}`;
      const k = stationIndexAt(game.p.x);
      const dS = Math.round(Math.abs(game.p.x - k * STATION_SPACING));
      let trainLabel = '';
      if (carrier && game.mode !== 'dead' && (game.mode === 'walk' || game.attach)) {
        const pos = game.mode === 'walk' ? TR('на крыше ×2') : { side: TR('на поручне ×1'), coupler: TR('на сцепке ×0.8'), tail: TR('на хвосте ×1.3') }[game.attach.pt.kind];
        trainLabel = `«${carrier.type.name}» · ${pos}`;
      }
      ui.update(rdt, {
        speedKmh, trainLabel, weather: weather.label(),
        station: dS < 200 ? TR`Станция «${stationName(k)}»` : TR`До «${stationName(k + (game.p.x > k * STATION_SPACING ? 1 : -1) * (dS > STATION_SPACING / 2 ? 0 : 0))}» ${dS} м`,
        trains: trains.trains,
        wireDist: game.carrier && game.mode === 'walk' ? game.wireDist : null,
        wireDanger: game.carrier && game.wireDist < 0.92 + weather.wet * 0.38,
      });
    }

    grade.uniforms.uTime.value += dt;
    simOn += (simWant - simOn) * Math.min(1, rdt * 1.5);
    grade.uniforms.uSim.value = simOn;
    grade.uniforms.uDrops.value += ((state === 'menu' ? 0.4 : 1) * weather.rain - grade.uniforms.uDrops.value) * Math.min(1, rdt * 0.5);
    grade.uniforms.uBlur.value += (clamp((speedKmh - 70) / 180, 0, 1) - grade.uniforms.uBlur.value) * Math.min(1, rdt * 3);
    CONE_AMT.value = 0.09 + weather.rain * 0.12 + C.dark * 0.12;
    fx.setScale(renderer.domElement.height, camera.fov);
    grade.uniforms.uAb.value = Math.min(1.5, speedKmh / 140) + (game.arcFx > 0 ? 2 : 0);
    grade.uniforms.uHurt.value = ui.hurtV * 0.7;
    grade.uniforms.uWet.value = weather.rain;
    grade.uniforms.uFlash.value = weather.flash * 0.35 + ui.flashV * 0.6;
    grade.uniforms.uDead.value += ((state === 'dead' ? 1 : death ? 0.45 : 0) - grade.uniforms.uDead.value) * Math.min(1, rdt * 2);
    if (shaderFail && usePost) { usePost = false; shaderFail = false; console.warn(TR('Постобработка отключена из-за ошибки шейдера')); }
    const sel = state === 'intro' ? intro.sel : talkSel;
    grade.uniforms.uSel.value = usePost ? sel : 0;
    if (usePost && sel > 0.001) renderMask();
    if (usePost) composer.render(dt); else renderer.render(scene, camera);
    // в игре тоже следим: если кадр стал чёрным несколько раз подряд — выключаем эффекты
    if ((state === 'play' || state === 'pause') && usePost && (playCheck -= rdt) <= 0) {
      playCheck = 6; // редко: чтение пикселей тормозит видеочип
      if (looksBlack()) { if (++playBlack >= 3) { usePost = false; playBlack = 0; ui.toast(TR('Экран темнел — эффекты постобработки выключены')); } } else playBlack = 0;
    }
    // через ~1.5 с в меню убеждаемся, что картинка не чёрная
    if (state === 'menu' && blackChecks < 2 && ++checkFrames === 45) {
      checkFrames = 0;
      if (looksBlack()) {
        blackChecks++;
        if (usePost) { usePost = false; console.warn(TR('Чёрный кадр: выключаю постобработку')); }
        else if (renderer.shadowMap.enabled) { renderer.shadowMap.enabled = false; scene.traverse((o) => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; }); }
        else showNoGL(TR('Картинка не выводится'), TR('Видеокарта отрисовывает пустой кадр. Попробуй низкую графику или другой браузер.'));
      } else blackChecks = 2;
    }
    if ((state === 'menu' || state === 'pause') && (menuTick -= rdt) <= 0) {
      menuTick = 0.5;
      const k = stationIndexAt(game.p.x);
      menu.refresh(TR`о.п. ${stationName(k)} · ${weather.label()} · ${game.clock.time}`);
      btnStory.textContent = story.finished ? TR('Сюжет пройден') : story.idx >= story.missions.length ? TR('Сюжет · финал') : story.idx ? TR`Сюжет · миссия ${story.idx + 1}/${story.missions.length}` : TR('Сюжет');
    }
  }
  frame();
}

boot().catch((e) => {
  console.error(e);
  showNoGL(TR('Игра не запустилась'), TR('Ошибка: ') + e.message + TR('. Чаще всего помогает включить аппаратное ускорение в браузере или открыть игру в Chrome.'));
});
