import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { STATION_SPACING, PLATFORM_H, WIRE_Y, stationIndexAt, stationName, clamp } from './config.js';
import { makeTextures } from './textures.js';
import { Weather } from './weather.js';
import { World } from './world.js';
import { TrainManager, TYPES } from './trains.js';
import { GameAudio } from './audio.js';
import { PlayerModel } from './player.js';
import { Game } from './game.js';
import { UI } from './ui.js';

const loadEl = document.getElementById('loadText');
const step = (t) => { if (loadEl) loadEl.textContent = t; return new Promise((r) => setTimeout(r, 16)); };

async function boot() {
  await step('Создаём рендерер…');
  const TOUCH = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
  if (TOUCH) document.body.classList.add('touch');
  const DPR = Math.min(devicePixelRatio, TOUCH ? 1.25 : 1.5);
  const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(DPR);
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.getElementById('app').appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.08, 4500);

  await step('Генерируем текстуры…');
  const T = makeTextures();
  await step('Небо и погода…');
  const weather = new Weather(scene, renderer);
  if (TOUCH) weather.sun.shadow.mapSize.set(1024, 1024);
  await step('Прокладываем пути…');
  const world = new World(scene, T);
  const trains = new TrainManager(scene);
  const audio = new GameAudio();
  const ui = new UI();
  const model = new PlayerModel(scene);
  const game = new Game({ world, trains, audio, weather, ui, model });
  ui.bind(game);
  window.__z = { game, trains, weather, world, renderer };
  ui.legend();
  weather.onThunder = () => audio.thunder(0.6 + Math.random() * 0.4);

  world.update(game.p.x);
  await step('Поезда выходят на линию…');
  trains.spawnAtStation('elektrichka', 0, 0, 40);
  const t2 = trains.spawnAtStation('lastochka', 1, 0, 70);
  t2.x += 0; // стоит на втором пути

  // --- постобработка ---
  const rt = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, samples: TOUCH ? 2 : 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(DPR);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.5, 0.55, 1.0);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uAb: { value: 0 }, uHurt: { value: 0 }, uWet: { value: 0 }, uFlash: { value: 0 }, uDead: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `
      uniform sampler2D tDiffuse; uniform float uTime,uAb,uHurt,uWet,uFlash,uDead; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      void main(){
        vec2 c = vUv-0.5; float r = length(c);
        vec2 off = c*uAb*0.012*r;
        vec3 col = vec3(texture2D(tDiffuse, vUv+off).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv-off).b);
        float l = dot(col, vec3(0.299,0.587,0.114));
        col = mix(col, vec3(l), 0.18 + uWet*0.08 + uDead*0.8);
        col = (col-0.5)*1.06+0.5;
        col *= vec3(0.98,1.0,1.03);
        col *= 1.0 - smoothstep(0.35, 0.85, r)*0.55;
        col += (h(vUv*vec2(1920.,1080.)+fract(uTime)*91.)-0.5)*0.035;
        col = mix(col, vec3(0.55,0.0,0.0), uHurt*smoothstep(0.2,0.75,r)*0.8);
        col += vec3(0.7,0.8,1.0)*uFlash;
        gl_FragColor = vec4(col,1.);
      }`,
  });
  composer.addPass(grade);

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
  const canvas = renderer.domElement;
  addEventListener('keydown', (e) => {
    if (e.code === 'Tab') e.preventDefault();
    if (!keys[e.code]) pressed[e.code] = true;
    keys[e.code] = true;
    if (e.code === 'Space') e.preventDefault();
    if (e.code === 'Escape' && state === 'shop') closeShop();
    else if (e.code === 'Escape' && state === 'play' && !document.pointerLockElement) setState('pause');
  });
  addEventListener('keyup', (e) => { keys[e.code] = false; });
  addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
  let dragging = false;
  canvas.addEventListener('mousedown', () => {
    if (state !== 'play') return;
    if (!document.pointerLockElement) {
      try { const p = canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* нет pointer lock */ }
    }
    dragging = true;
  });
  addEventListener('mouseup', () => { dragging = false; });
  addEventListener('mousemove', (e) => {
    if (state !== 'play' && state !== 'dead') return;
    if (document.pointerLockElement === canvas || dragging) {
      yaw -= e.movementX * 0.0024;
      pitch = clamp(pitch - e.movementY * 0.0022, -1.25, 0.75);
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
        yaw -= (t.clientX - look.x) * 0.0055;
        pitch = clamp(pitch - (t.clientY - look.y) * 0.0045, -1.25, 0.75);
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
  for (const b of document.querySelectorAll('#touch button')) {
    b.addEventListener('touchstart', (e) => {
      e.preventDefault(); e.stopPropagation(); audio.init();
      if (b.dataset.key === 'Pause') { setState('pause'); return; }
      if (b.dataset.hold) { keys[b.dataset.hold] = !keys[b.dataset.hold]; b.classList.toggle('active', keys[b.dataset.hold]); return; }
      pressed[b.dataset.key] = true; b.classList.add('active');
    }, { passive: false });
    b.addEventListener('touchend', (e) => { e.preventDefault(); if (!b.dataset.hold) b.classList.remove('active'); });
    b.addEventListener('click', () => {
      if (b.dataset.key === 'Pause') setState('pause');
      else if (b.dataset.hold) { keys[b.dataset.hold] = !keys[b.dataset.hold]; b.classList.toggle('active', keys[b.dataset.hold]); }
      else pressed[b.dataset.key] = true;
    });
  }
  document.getElementById('btnView').onclick = () => {
    firstPerson = !firstPerson;
    document.getElementById('btnView').textContent = firstPerson ? 'Вид: от первого лица' : 'Вид: от третьего лица';
  };
  const btnE = document.getElementById('btnE'), btnF = document.getElementById('btnF');

  let hadLock = false;
  document.addEventListener('pointerlockchange', () => {
    if (document.pointerLockElement) hadLock = true;
    else if (hadLock && state === 'play') setState('pause');
  });

  function setState(s) {
    state = s;
    ui.show('menu', s === 'menu');
    ui.show('pause', s === 'pause');
    ui.show('shop', s === 'shop');
    ui.show('death', s === 'dead');
    ui.show('hud', s === 'play' || s === 'dead');
    ui.show('touch', TOUCH && s === 'play');
    if (s !== 'play' && document.pointerLockElement && s !== 'dead') document.exitPointerLock();
  }
  const lockPointer = () => { if (TOUCH) return; try { const p = canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ } };
  ui.on('play', () => { audio.init(); setState('play'); lockPointer(); ui.toast('Подойди к поезду и нажми E, чтобы зацепиться'); });
  ui.on('resume', () => { audio.init(); setState('play'); lockPointer(); });
  ui.on('respawn', () => { game.respawn(); setState('play'); lockPointer(); });
  ui.on('dead', () => { setState('dead'); if (document.pointerLockElement) document.exitPointerLock(); });
  ui.on('closeShop', () => closeShop());
  ui.on('openShop', () => { });
  ui.openShop = () => { ui.renderShop(); setState('shop'); };
  function closeShop() { setState('play'); lockPointer(); }

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);
  });

  // --- цикл ---
  const clock = new THREE.Clock();
  const camPrev = new THREE.Vector3();
  const camVel = new THREE.Vector3();
  const wv = new THREE.Vector3();
  let camDist = 4.2, menuT = 0, shake = 0;
  const ped = {};

  await step('Готово');
  document.getElementById('loading').classList.add('hidden');
  setState('menu');

  function frame() {
    requestAnimationFrame(frame);
    const dt = Math.min(clock.getDelta(), 0.05);
    const running = state === 'play' || state === 'dead' || state === 'menu';
    const input = {
      f: keys.KeyW || keys.ArrowUp, b: keys.KeyS || keys.ArrowDown, l: keys.KeyA || keys.ArrowLeft, r: keys.KeyD || keys.ArrowRight,
      jx: stick.jx, jy: stick.jy,
      run: keys.ShiftLeft || keys.ShiftRight || Math.hypot(stick.jx, stick.jy) > 0.95, jump: pressed.Space, climb: pressed.KeyF,
      crouchToggle: pressed.KeyC || pressed.ControlLeft,
    };
    if (state === 'play') {
      if (pressed.KeyE) game.interact();
      if (pressed.KeyQ) game.useDrink();
      if (pressed.KeyH) game.useMedkit();
      if (pressed.KeyV) { firstPerson = !firstPerson; ui.toast(firstPerson ? 'Вид от первого лица' : 'Вид от третьего лица'); }
      if (pressed.KeyM) ui.toast(audio.toggleMute() ? 'Звук выключен' : 'Звук включён');
    }
    for (const k in pressed) delete pressed[k];

    const carrier = game.mode === 'hang' || game.mode === 'climb' ? game.attach.train : game.carrier;
    if (running) {
      trains.update(dt, game.p.x, carrier);
      if (state === 'play') game.update(dt, input, yaw);
    }
    for (const t of trains.trains) t.flags.arrived = false;
    world.update(game.p.x);
    world.setWet(weather.wet);

    // анонсы, гудки, пролёты
    for (const t of trains.trains) {
      const d = Math.abs(t.x - game.p.x);
      if (t.flags.departed) { t.flags.departed = false; t.flags.doors = false; if (d < 900) audio.horn(t.typeKey, 0.6 / (1 + d / 150)); }
      if (t.state === 'dwell' && t.dwell < 4 && !t.flags.doors) {
        t.flags.doors = true;
        const near = Math.min(Math.abs(t.x - game.p.x), Math.abs(t.tailX() - game.p.x)) < 120 || t === carrier;
        if (near && state === 'play') { audio.chime(); ui.toast(`«${t.type.name}»: осторожно, двери закрываются!`, 'warn'); }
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
      climbT: game.climbT || 0, windLean,
    });
    if (game.mode === 'dead') { model.hips.rotation.x += (1.45 - model.hips.rotation.x) * Math.min(1, dt * 4); model.hips.position.y += (0.18 - model.hips.position.y) * Math.min(1, dt * 4); }

    // камера
    const crouchH = game.mode === 'hang' ? 1.5 : game.crouch ? 1.05 : 1.6;
    const target = new THREE.Vector3(game.p.x, game.p.y + crouchH, game.p.z);
    game.worldVel(wv);
    const speedKmh = game.mode === 'dead' ? 0 : wv.length() * 3.6;
    const fwd = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
    if (state === 'menu') {
      menuT += dt * 0.05;
      const cx = 10 + Math.sin(menuT) * 30;
      camera.position.set(cx, 3.2 + Math.sin(menuT * 0.7) * 0.6, 9 + Math.cos(menuT) * 2);
      camera.lookAt(cx - 25, 2.2, -4);
      model.root.visible = true; model.neck.visible = true;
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
      camera.position.copy(target).addScaledVector(fwd, -camDist);
      const gh = world.heightAt(camera.position.x, camera.position.z) + 0.25;
      if (camera.position.y < gh) camera.position.y = gh;
      camera.lookAt(target);
    }
    // тряска
    shake = Math.max(0, shake - dt * 1.5);
    const ride = carrier && state === 'play' ? carrier.v / 70 : 0;
    const sh = shake * 0.08 + ride * 0.025;
    if (sh > 0) { camera.position.x += (Math.random() - 0.5) * sh; camera.position.y += (Math.random() - 0.5) * sh; }
    camera.fov += ((70 + Math.min(1, speedKmh / 250) * 14) - camera.fov) * Math.min(1, dt * 2);
    camera.updateProjectionMatrix();
    camVel.subVectors(camera.position, camPrev).divideScalar(Math.max(dt, 1e-3));
    if (camVel.length() > 120) camVel.set(0, 0, 0);
    camPrev.copy(camera.position);

    weather.update(dt, camera.position, camVel);

    // дуга
    if (game.arcFx > 0) {
      const p = arcGeo.attributes.position;
      const a = new THREE.Vector3(game.p.x + (Math.random() - 0.5) * 0.6, WIRE_Y, game.carrier ? game.carrier.z : game.p.z);
      const b = new THREE.Vector3(game.p.x, game.p.y + 1.0, game.p.z);
      for (let i = 0; i < 16; i++) {
        const t = i / 15;
        const q = a.clone().lerp(b, t);
        if (i > 0 && i < 15) q.add(new THREE.Vector3((Math.random() - 0.5) * 0.35, (Math.random() - 0.5) * 0.2, (Math.random() - 0.5) * 0.35));
        p.setXYZ(i, q.x, q.y, q.z);
      }
      p.needsUpdate = true;
      arcLine.visible = Math.random() < 0.8;
      arcLight.position.copy(a).lerp(b, 0.5);
      arcLight.intensity = 60 * Math.random();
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
      btnE.classList.toggle('hint', !!game.prompt && game.prompt.startsWith('E'));
      btnF.classList.toggle('hidden', game.mode !== 'hang');
    }
    if (state === 'play' || state === 'dead') {
      const k = stationIndexAt(game.p.x);
      const dS = Math.round(Math.abs(game.p.x - k * STATION_SPACING));
      let trainLabel = '';
      if (carrier) {
        const pos = game.mode === 'walk' ? 'на крыше ×2' : { side: 'на поручне ×1', coupler: 'на сцепке ×0.8', tail: 'на хвосте ×1.3' }[game.attach.pt.kind];
        trainLabel = `«${carrier.type.name}» · ${pos}`;
      }
      ui.update(dt, {
        speedKmh, trainLabel, weather: weather.label(),
        station: dS < 200 ? `Станция «${stationName(k)}»` : `До «${stationName(k + (game.p.x > k * STATION_SPACING ? 1 : -1) * (dS > STATION_SPACING / 2 ? 0 : 0))}» ${dS} м`,
        trains: trains.trains,
        wireDist: game.carrier && game.mode === 'walk' ? game.wireDist : null,
        wireDanger: game.carrier && game.wireDist < 0.92 + weather.wet * 0.38,
      });
    }

    grade.uniforms.uTime.value += dt;
    grade.uniforms.uAb.value = Math.min(1.5, speedKmh / 140) + (game.arcFx > 0 ? 2 : 0);
    grade.uniforms.uHurt.value = ui.hurtV;
    grade.uniforms.uWet.value = weather.rain;
    grade.uniforms.uFlash.value = weather.flash * 0.35 + ui.flashV * 0.6;
    grade.uniforms.uDead.value += ((state === 'dead' ? 1 : 0) - grade.uniforms.uDead.value) * Math.min(1, dt * 2);
    composer.render(dt);
  }
  frame();
}

boot().catch((e) => {
  console.error(e);
  const el = document.getElementById('loadText');
  if (el) el.textContent = 'Ошибка запуска: ' + e.message + ' (нужен браузер с WebGL2)';
});
