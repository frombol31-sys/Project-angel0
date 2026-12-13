// Ядро: рендер, небо, свет, частицы, трассеры, звук, ввод.
import * as THREE from 'three';
import { EffectComposer } from '../vendor/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from '../vendor/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from '../vendor/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from '../vendor/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from '../vendor/jsm/postprocessing/ShaderPass.js';
import { GTAOPass } from '../vendor/jsm/postprocessing/GTAOPass.js';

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
export const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

export const scene = new THREE.Scene();
scene.fog = new THREE.Fog(new THREE.Color('#ee9a8e'), 150, 620);
export const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, 0.1, 1600);

const rtMain = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, samples: 4 });
export const composer = new EffectComposer(renderer, rtMain);
const renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);
const gtao = new GTAOPass(scene, camera, innerWidth, innerHeight);
gtao.updateGtaoMaterial({ radius: 1.6, distanceExponent: 1.5, thickness: 2.5, scale: 1.4, samples: 12 });
gtao.blendIntensity = 0.85;
gtao.enabled = false;
composer.addPass(gtao);
export const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth / 2, innerHeight / 2), 0.55, 0.55, 0.9);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// финальный проход: цветокоррекция, хроматическая аберрация, блик солнца, размытие на скорости, виньетка, зерно
export const post = new ShaderPass({
  uniforms: {
    tDiffuse: { value: null }, uTime: { value: 0 }, uSpeed: { value: 0 }, uAspect: { value: 1 },
    uSunPos: { value: new THREE.Vector2(0.5, 0.5) }, uSunVis: { value: 0 }, uSunCol: { value: new THREE.Color(1, 0.8, 0.6) },
    uSat: { value: 1.12 }, uContrast: { value: 1.06 }, uGrain: { value: 0.035 }, uVig: { value: 0.55 }, uCA: { value: 0.0025 },
    uFlash: { value: 0 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime,uSpeed,uAspect,uSunVis,uSat,uContrast,uGrain,uVig,uCA,uFlash;
    uniform vec2 uSunPos; uniform vec3 uSunCol; varying vec2 vUv;
    void main(){
      vec2 uv=vUv, dc=uv-.5; float r2=dot(dc,dc);
      float ca=uCA*(r2*3.+.15)+uSpeed*.003;
      vec3 col=vec3(0.);
      if(uSpeed>.02){
        for(int i=0;i<6;i++){ float k=float(i)/6.*uSpeed*.04; vec2 o=uv-dc*k;
          col.r+=texture2D(tDiffuse,o-dc*ca).r; col.g+=texture2D(tDiffuse,o).g; col.b+=texture2D(tDiffuse,o+dc*ca).b; }
        col/=6.;
      } else { col.r=texture2D(tDiffuse,uv-dc*ca).r; col.g=texture2D(tDiffuse,uv).g; col.b=texture2D(tDiffuse,uv+dc*ca).b; }
      if(uSunVis>.001){
        vec2 a=vec2(uAspect,1.); vec2 sp=uSunPos; float d=length((uv-sp)*a);
        col+=uSunCol*uSunVis*(.22*exp(-d*7.)+.05*exp(-d*1.6));
        col+=uSunCol*uSunVis*.12*exp(-abs(uv.y-sp.y)*140.)*exp(-abs(uv.x-sp.x)*2.5);
        vec2 ax=vec2(.5)-sp;
        for(int i=1;i<6;i++){ float fi=float(i); vec2 gp=sp+ax*fi*.48; float gd=length((uv-gp)*a); float rr=.015+.022*mod(fi*1.7,3.);
          col+=uSunCol*uSunVis*.05*smoothstep(rr,rr*.6,gd)*vec3(.6+.1*fi,.8,1.-.1*fi); }
      }
      float l=dot(col,vec3(.299,.587,.114)); col=mix(vec3(l),col,uSat); col=(col-.5)*uContrast+.5;
      col=mix(col,col*vec3(1.04,1.,.96),.5);
      float v=smoothstep(.95,.3,length(dc*vec2(uAspect*.75,1.))); col*=mix(1.,v,uVig);
      col+=uFlash*vec3(.85,.9,1.);
      float n=fract(sin(dot(uv*vec2(12.9898,78.233)+fract(uTime)*7.,vec2(12.9898,78.233)))*43758.5453);
      col+=(n-.5)*uGrain;
      gl_FragColor=vec4(max(col,0.),1.);
    }`,
});
composer.addPass(post);

// ---------- качество графики ----------
export const QUALITY = {
  low: { name: 'Низкое', pr: 0.8, shadow: 0, bloom: false, msaa: 0, ao: false, rain: 700, far: 420, peds: 28, cars: 16 },
  medium: { name: 'Среднее', pr: 1, shadow: 1024, bloom: true, msaa: 0, ao: false, rain: 1500, far: 560, peds: 36, cars: 22 },
  high: { name: 'Высокое', pr: 1.5, shadow: 2048, bloom: true, msaa: 4, ao: false, rain: 2800, far: 650, peds: 44, cars: 26 },
  ultra: { name: 'Ультра', pr: 2, shadow: 4096, bloom: true, msaa: 4, ao: true, rain: 4000, far: 720, peds: 52, cars: 30 },
};
export let Q = QUALITY.high;
export function applyQuality(key) {
  Q = QUALITY[key] || QUALITY.high;
  Q.key = key;
  renderer.setPixelRatio(Math.min(devicePixelRatio, Q.pr));
  const hadShadow = renderer.shadowMap.enabled;
  renderer.shadowMap.enabled = Q.shadow > 0;
  sunLight.castShadow = Q.shadow > 0;
  if (Q.shadow) {
    if (sunLight.shadow.map) { sunLight.shadow.map.dispose(); sunLight.shadow.map = null; }
    sunLight.shadow.mapSize.setScalar(Q.shadow);
  }
  if (hadShadow !== renderer.shadowMap.enabled) scene.traverse((o) => { if (o.material) [].concat(o.material).forEach((m) => (m.needsUpdate = true)); });
  bloom.enabled = Q.bloom;
  gtao.enabled = Q.ao;
  for (const rt of [composer.renderTarget1, composer.renderTarget2]) { if (rt.samples !== Q.msaa) { rt.samples = Q.msaa; rt.dispose(); } }
  setRainCount(Q.rain);
  onResize();
}

// ---------- небо, время суток, погода ----------
export const env = { hour: 18, auto: true, fixed: null, night: 0, day: 1, rain: 0, rainTarget: 0, wet: 0, weather: 'auto', weatherT: 200, flash: 0, sunDir: new THREE.Vector3(), sunUp: 0 };
export const nightHooks = []; // (night, wet, day) => void, регистрируются мирами

const K = [ // час, верх, середина, горизонт, туман, солнце(цвет), яркость солнца, небесный свет, экспозиция
  [0, '#03060f', '#0a1330', '#1a2350', '#121833', '#7f9bff', 0.35, 0.38, 1.05],
  [4.8, '#070c24', '#2a2a64', '#7a4f80', '#2a2448', '#9fb0ff', 0.3, 0.45, 1.05],
  [6.2, '#2d3f8f', '#e5809e', '#ffbd7a', '#e3a08e', '#ffb27a', 1.6, 0.8, 1.0],
  [8.5, '#2b78dc', '#7fbdf5', '#d6ecff', '#bcd6ec', '#fff1dc', 3.0, 1.15, 0.95],
  [15.5, '#2672d8', '#7cb9f2', '#d8eaff', '#bdd6eb', '#fff0d8', 3.0, 1.15, 0.95],
  [17.6, '#3a2a78', '#e2508e', '#ffae66', '#ee9a8e', '#ffb07a', 2.6, 1.0, 1.0],
  [19.0, '#160f3c', '#6a2a72', '#e0607a', '#6b3a62', '#ff8060', 0.9, 0.7, 1.05],
  [20.6, '#050818', '#0c1436', '#1e2754', '#141a36', '#7f9bff', 0.35, 0.4, 1.05],
  [24, '#03060f', '#0a1330', '#1a2350', '#121833', '#7f9bff', 0.35, 0.38, 1.05],
].map((k) => [k[0], ...k.slice(1, 6).map((c) => new THREE.Color(c)), k[6], k[7], k[8]]);

const skyUniforms = {
  top: { value: new THREE.Color() }, mid: { value: new THREE.Color() }, hor: { value: new THREE.Color() },
  sunDir: { value: new THREE.Vector3() }, moonDir: { value: new THREE.Vector3() }, sunCol: { value: new THREE.Color() },
  night: { value: 0 }, time: { value: 0 }, cloudAmt: { value: 0 }, cloudCol: { value: new THREE.Color() }, flash: { value: 0 },
};
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyUniforms,
  vertexShader: `varying vec3 vP; void main(){ vP=position; vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position=p.xyww; }`,
  fragmentShader: `uniform vec3 top,mid,hor,sunDir,moonDir,sunCol,cloudCol; uniform float night,time,cloudAmt,flash; varying vec3 vP;
    float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
    float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
    float fbm(vec2 p){ float v=0.,a=.5; for(int i=0;i<5;i++){ v+=a*n2(p); p=p*2.03+vec2(1.7,9.2); a*=.5; } return v; }
    float h3(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
    void main(){
      vec3 d=normalize(vP); float h=d.y;
      vec3 c = h>0. ? mix(mix(hor,mid,smoothstep(0.,.22,h)),top,smoothstep(.15,.7,h)) : mix(hor,mid*.45,smoothstep(0.,-.25,h));
      float s=max(dot(d,sunDir),0.);
      float sunUp=smoothstep(-.08,.02,sunDir.y);
      c+=sunCol*(pow(s,1400.)*14.+pow(s,14.)*.35+pow(s,3.)*.08)*sunUp*(1.-cloudAmt*.8);
      if(h>0.){
        vec3 q=floor(d*320.); float st=step(.9978,h3(q))*(.5+.5*sin(time*3.+h3(q+1.)*40.));
        c+=vec3(st)*night*1.6*smoothstep(0.,.25,h)*(1.-cloudAmt);
      }
      float m=dot(d,moonDir);
      c+=vec3(1.,1.,1.08)*smoothstep(.99955,.9997,m)*night*3.+vec3(.25,.3,.5)*pow(max(m,0.),80.)*night*.6;
      if(h>-.02){
        vec2 uv=d.xz/(h+.1)*.8+vec2(time*.003,time*.0012);
        float n=fbm(uv*1.3);
        float cov=mix(.58,.12,cloudAmt);
        float cl=smoothstep(cov,cov+.28,n)*smoothstep(-.02,.14,h);
        vec3 cc=mix(cloudCol,cloudCol*.55,smoothstep(cov+.1,cov+.55,n));
        cc+=sunCol*pow(s,5.)*.7*sunUp*(1.-cloudAmt);
        c=mix(c,cc,cl*.92);
      }
      c+=flash*vec3(.8,.85,1.)*smoothstep(-.1,.3,h);
      gl_FragColor=vec4(c,1.);
    }`,
});
const sky = new THREE.Mesh(new THREE.SphereGeometry(1200, 48, 24), skyMat);
sky.frustumCulled = false; sky.renderOrder = -1;
scene.add(sky);
export function skyFollow() { sky.position.copy(camera.position); }

// отражения окружения (PMREM из неба)
const pmrem = new THREE.PMREMGenerator(renderer);
const envScene = new THREE.Scene();
envScene.add(new THREE.Mesh(new THREE.SphereGeometry(500, 32, 16), skyMat));
let envRT = null, envHour = -99, envRain = -1;
function refreshEnv() {
  const old = envRT;
  envRT = pmrem.fromScene(envScene, 0, 0.1, 1000);
  scene.environment = envRT.texture;
  if (old) old.dispose();
  envHour = env.hour; envRain = env.rain;
}

// ---------- свет ----------
const hemi = new THREE.HemisphereLight('#ffd2ea', '#5b3f70', 1.1);
scene.add(hemi);
export const sunLight = new THREE.DirectionalLight('#ffc596', 2.7);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
{
  const c = sunLight.shadow.camera;
  c.left = -80; c.right = 80; c.top = 80; c.bottom = -80; c.near = 1; c.far = 520;
}
sunLight.shadow.bias = -0.0004;
sunLight.shadow.normalBias = 0.06;
scene.add(sunLight, sunLight.target);
const lightDir = new THREE.Vector3();
export function sunFollow(x, z) {
  const sx = Math.round(x / 2) * 2, sz = Math.round(z / 2) * 2;
  sunLight.position.set(sx + lightDir.x * 240, lightDir.y * 240, sz + lightDir.z * 240);
  sunLight.target.position.set(sx, 0, sz);
}

export const muzzleLight = new THREE.PointLight('#ffcf7a', 0, 14, 2);
export const boomLight = new THREE.PointLight('#ff8a3a', 0, 60, 1.6);
scene.add(muzzleLight, boomLight);

// ---------- вода ----------
const waterU = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
  time: { value: 0 }, sunDir: { value: new THREE.Vector3() }, sunCol: { value: new THREE.Color() },
  skyCol: { value: new THREE.Color() }, horCol: { value: new THREE.Color() }, night: { value: 0 }, rain: { value: 0 },
}]);
export const waterMat = new THREE.ShaderMaterial({
  uniforms: waterU, fog: true,
  vertexShader: `varying vec3 vW;
    #include <fog_pars_vertex>
    void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vec4 mvPosition=viewMatrix*w; gl_Position=projectionMatrix*mvPosition;
    #include <fog_vertex>
    }`,
  fragmentShader: `uniform float time,night,rain; uniform vec3 sunDir,sunCol,skyCol,horCol; varying vec3 vW;
    #include <fog_pars_fragment>
    vec2 wv(vec2 p,vec2 d,float f,float s,float a){ return d*f*a*cos(dot(d,p)*f+time*s); }
    float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
    float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
    void main(){
      vec2 p=vW.xz; vec2 g=vec2(0.);
      g+=wv(p,normalize(vec2(1.,.35)),.11,1.0,.45);
      g+=wv(p,normalize(vec2(-.4,1.)),.17,1.3,.3);
      g+=wv(p,normalize(vec2(.8,-.6)),.31,1.9,.16);
      g+=wv(p,normalize(vec2(-.9,-.3)),.53,2.6,.09);
      g+=wv(p,normalize(vec2(.2,.98)),.97,3.4,.05);
      vec2 q=p*.9+time*.4; g+=(vec2(n2(q),n2(q+5.2))-.5)*.25;
      g+=(vec2(n2(p*3.+time*2.),n2(p*3.-time*2.))-.5)*rain*.5;
      vec3 n=normalize(vec3(-g.x,1.,-g.y));
      vec3 V=normalize(cameraPosition-vW);
      float fres=.03+.97*pow(1.-max(dot(n,V),0.),5.);
      vec3 R=reflect(-V,n); R.y=abs(R.y);
      vec3 skyc=mix(horCol,skyCol,smoothstep(0.,.45,R.y));
      vec3 deep=mix(vec3(.01,.16,.22),vec3(.005,.02,.05),night);
      vec3 shallow=mix(vec3(.03,.45,.5),vec3(.01,.05,.09),night);
      vec3 base=mix(shallow,deep,smoothstep(0.,1.,pow(1.-abs(V.y),2.)));
      vec3 c=mix(base,skyc,fres);
      float sp=pow(max(dot(R,sunDir),0.),350.)*9.+pow(max(dot(R,sunDir),0.),40.)*.25;
      c+=sunCol*sp*smoothstep(-.05,.05,sunDir.y);
      float foam=smoothstep(.62,.9,n2(p*.35+time*.2)*n2(p*.8-time*.1)*2.2)*.08;
      c+=foam;
      gl_FragColor=vec4(c,1.);
      #include <fog_fragment>
    }`,
});

// ---------- дождь ----------
const RAIN_MAX = 4000;
const rainPos = new Float32Array(RAIN_MAX * 6), rainSeed = new Float32Array(RAIN_MAX * 3);
for (let i = 0; i < RAIN_MAX; i++) { rainSeed[i * 3] = Math.random() * 70 - 35; rainSeed[i * 3 + 1] = Math.random() * 40; rainSeed[i * 3 + 2] = Math.random() * 70 - 35; }
const rainGeo = new THREE.BufferGeometry();
rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3).setUsage(THREE.DynamicDrawUsage));
const rainMat = new THREE.LineBasicMaterial({ color: '#b8c8e8', transparent: true, opacity: 0, depthWrite: false });
const rainLines = new THREE.LineSegments(rainGeo, rainMat);
rainLines.frustumCulled = false;
scene.add(rainLines);
let rainCount = 2800;
function setRainCount(n) { rainCount = n; rainGeo.setDrawRange(0, n * 2); }
function updateRain(dt) {
  rainLines.visible = env.rain > 0.02;
  if (!rainLines.visible) return;
  rainMat.opacity = env.rain * 0.38;
  const cx = camera.position.x, cy = camera.position.y, cz = camera.position.z, t = performance.now() / 1000;
  for (let i = 0; i < rainCount; i++) {
    const sx = rainSeed[i * 3], sz = rainSeed[i * 3 + 2];
    const y = 40 - ((rainSeed[i * 3 + 1] + t * 26) % 40);
    const x = cx + sx, z = cz + sz;
    const wx = x + (40 - y) * 0.08;
    const o = i * 6;
    rainPos[o] = wx; rainPos[o + 1] = cy - 12 + y; rainPos[o + 2] = z;
    rainPos[o + 3] = wx - 0.05; rainPos[o + 4] = cy - 12 + y - 0.9; rainPos[o + 5] = z;
  }
  rainGeo.attributes.position.needsUpdate = true;
}

// ---------- обновление окружения ----------
const tmpC = new THREE.Color();
function keyAt(h) {
  let i = 0; while (i < K.length - 2 && K[i + 1][0] <= h) i++;
  const a = K[i], b = K[i + 1], t = clamp((h - a[0]) / (b[0] - a[0]), 0, 1);
  return { a, b, t };
}
const lc = (i, { a, b, t }, out) => out.copy(a[i]).lerp(b[i], t);
const ln = (i, { a, b, t }) => lerp(a[i], b[i], t);
const sunScreen = new THREE.Vector3();
let lightningT = 5;
export function setHour(h) { env.hour = ((h % 24) + 24) % 24; }
export function updateEnvironment(dt, gameDt, occluded) {
  // часы: сутки за 24 минуты
  if (env.fixed == null) env.hour = (env.hour + gameDt / 60) % 24; else env.hour = env.fixed;
  // погода
  if (env.weather === 'auto') {
    env.weatherT -= gameDt;
    if (env.weatherT <= 0) { env.rainTarget = env.rainTarget > 0 ? 0 : 1; env.weatherT = env.rainTarget ? rand(70, 140) : rand(160, 320); }
  } else env.rainTarget = env.weather === 'rain' ? 1 : 0;
  env.rain = lerp(env.rain, env.rainTarget, Math.min(1, dt * 0.25));
  if (Math.abs(env.rain - env.rainTarget) < 0.01) env.rain = env.rainTarget;
  env.wet = clamp(env.wet + (env.rain > 0.3 ? dt * 0.08 : -dt * 0.02), 0, 1);

  const h = env.hour, k = keyAt(h);
  const el = Math.sin(((h - 6) / 12) * Math.PI);
  const az = ((h - 6) / 12) * Math.PI;
  env.sunDir.set(Math.cos(az) * 0.85, el * 0.75 + 0.02, -0.35 - Math.sin(az) * 0.2).normalize();
  env.sunUp = clamp((env.sunDir.y + 0.05) / 0.25, 0, 1);
  const moonDir = new THREE.Vector3(-env.sunDir.x, Math.max(0.25, -env.sunDir.y), -env.sunDir.z * 0.5).normalize();
  env.night = clamp(1 - (el + 0.12) / 0.32, 0, 1);
  env.day = 1 - env.night;
  const rain = env.rain;

  lc(1, k, skyUniforms.top.value); lc(2, k, skyUniforms.mid.value); lc(3, k, skyUniforms.hor.value);
  const grey = tmpC.set(env.night > 0.5 ? '#151a26' : '#7c8494');
  for (const u of [skyUniforms.top.value, skyUniforms.mid.value, skyUniforms.hor.value]) u.lerp(grey, rain * 0.75);
  lc(5, k, skyUniforms.sunCol.value);
  skyUniforms.sunDir.value.copy(env.sunDir);
  skyUniforms.moonDir.value.copy(moonDir);
  skyUniforms.night.value = env.night;
  skyUniforms.time.value += gameDt;
  skyUniforms.cloudAmt.value = rain;
  skyUniforms.cloudCol.value.copy(skyUniforms.hor.value).lerp(tmpC.set('#ffffff'), 0.35 * env.day).multiplyScalar(lerp(1, 0.55, rain));
  skyUniforms.flash.value = env.flash;

  lc(4, k, scene.fog.color); scene.fog.color.lerp(grey, rain * 0.6);
  scene.fog.near = lerp(150, 40, rain); scene.fog.far = lerp(Q.far, Q.far * 0.55, rain);
  const sunI = ln(6, k) * (1 - rain * 0.7);
  if (env.sunDir.y > -0.02) lightDir.copy(env.sunDir); else lightDir.copy(moonDir);
  if (lightDir.y < 0.2) lightDir.y = 0.2;
  lightDir.normalize();
  lc(5, k, sunLight.color); sunLight.intensity = sunI;
  hemi.intensity = ln(7, k) * (1 - rain * 0.3) + env.flash * 3;
  hemi.color.copy(skyUniforms.mid.value).lerp(tmpC.set('#ffffff'), 0.4);
  hemi.groundColor.copy(skyUniforms.hor.value).multiplyScalar(0.35);
  renderer.toneMappingExposure = ln(8, k);
  scene.environmentIntensity = lerp(1, 0.45, env.night) * (1 - rain * 0.2) + env.wet * 0.2;
  bloom.strength = lerp(0.45, 0.6, env.night) + rain * 0.05;
  bloom.threshold = lerp(0.95, 0.88, env.night);

  // вода
  waterU.time.value += gameDt; waterU.sunDir.value.copy(env.sunDir); waterU.sunCol.value.copy(skyUniforms.sunCol.value).multiplyScalar(env.sunUp * (1 - rain));
  waterU.skyCol.value.copy(skyUniforms.top.value); waterU.horCol.value.copy(skyUniforms.hor.value);
  waterU.night.value = env.night; waterU.rain.value = rain;

  // молнии
  if (rain > 0.7) {
    lightningT -= dt;
    if (lightningT <= 0) { lightningT = rand(6, 16); env.flash = 1; setTimeout(() => thunder(), rand(400, 1600)); }
  }
  env.flash = Math.max(0, env.flash - dt * 4);
  post.uniforms.uFlash.value = env.flash * 0.25;

  for (const f of nightHooks) f(env.night, env.wet, env.day);

  if (Math.abs(env.hour - envHour) > 0.12 || Math.abs(env.rain - envRain) > 0.08) refreshEnv();

  // блик солнца на экране
  sunScreen.copy(camera.position).addScaledVector(env.sunDir, 500).project(camera);
  const onScreen = sunScreen.z < 1 && Math.abs(sunScreen.x) < 1.2 && Math.abs(sunScreen.y) < 1.2;
  const vis = onScreen && !occluded ? env.sunUp * (1 - rain) * clamp(1.3 - Math.hypot(sunScreen.x, sunScreen.y) * 0.5, 0, 1) : 0;
  post.uniforms.uSunVis.value = lerp(post.uniforms.uSunVis.value, vis, Math.min(1, dt * 10));
  post.uniforms.uSunPos.value.set(sunScreen.x * 0.5 + 0.5, sunScreen.y * 0.5 + 0.5);
  post.uniforms.uSunCol.value.copy(skyUniforms.sunCol.value);
  post.uniforms.uTime.value += dt;

  updateRain(dt);
  rainAmbience(rain);
}

export function renderFrame() {
  composer.render();
}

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
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.setSize(innerWidth, innerHeight);
  post.uniforms.uAspect.value = innerWidth / innerHeight;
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
  nitro: (v) => { noiseHit(0.8 * v, 0.6, 1800, 'bandpass', 0.6); tone(90, 0.5, 'sawtooth', 0.15 * v, 0, 220); },
  stunt: () => [392, 523, 659, 784, 1047].forEach((f, i) => tone(f, 0.18, 'square', 0.12, i * 0.07)),
  win: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.25, 'triangle', 0.25, i * 0.11)),
  fail: () => [392, 330, 262, 196].forEach((f, i) => tone(f, 0.3, 'sawtooth', 0.12, i * 0.14)),
};
let rainSrc = null, rainGain = null;
function rainAmbience(v) {
  if (!AU.ctx) return;
  if (!rainSrc) {
    rainSrc = AU.ctx.createBufferSource(); rainSrc.buffer = AU.noise; rainSrc.loop = true;
    const f = AU.ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 900;
    rainGain = AU.ctx.createGain(); rainGain.gain.value = 0;
    rainSrc.connect(f).connect(rainGain).connect(AU.sfx); rainSrc.start();
  }
  rainGain.gain.setTargetAtTime(v * 0.13, AU.ctx.currentTime, 0.5);
}
function thunder() { if (AU.ctx) { noiseHit(1.4, 2.6, 160); tone(45, 2, 'sine', 0.6, 0.05, 30); } }
let heliSrc = null, heliGain = null, heliLfo = null;
export function heliSound(v) {
  if (!AU.ctx) return;
  if (!heliSrc) {
    const C = AU.ctx;
    heliSrc = C.createBufferSource(); heliSrc.buffer = AU.noise; heliSrc.loop = true;
    const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 380;
    heliGain = C.createGain(); heliGain.gain.value = 0;
    const am = C.createGain(); am.gain.value = 0.5;
    heliLfo = C.createOscillator(); heliLfo.frequency.value = 13; const lg = C.createGain(); lg.gain.value = 0.5;
    heliLfo.connect(lg).connect(am.gain); heliLfo.start();
    heliSrc.connect(f).connect(am).connect(heliGain).connect(AU.sfx); heliSrc.start();
  }
  heliGain.gain.setTargetAtTime(v * 0.9, AU.ctx.currentTime, 0.2);
}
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
