import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { clamp, lerp } from './config.js';

const NOISE_GLSL = /* glsl */`
float h21(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float s=0., a=.5; for(int i=0;i<6;i++){ s+=a*vn(p); p*=2.03; a*=.5; } return s; }
`;

export class Weather {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    // зима: дождя нет, вместо него снег (0 — ясно и морозно, 1 — метель)
    this.rain = 0;
    this.target = 0;
    this.snow = 0.45; this.snowTarget = 0.45; this.force = null;
    this.timer = 100 + Math.random() * 120;
    this.flash = 0;
    this.nextLightning = 12;
    this.onThunder = null;
    this.time = 0;
    this.wet = this.rain;

    // --- небо ---
    this.skyUniforms = {
      uTime: { value: 0 }, uRain: { value: this.rain }, uFlash: { value: 0 },
      uTop: { value: new THREE.Color(0x6b737c) }, uHor: { value: new THREE.Color(0xa8adb1) },
    };
    const skyMat = new THREE.ShaderMaterial({
      uniforms: this.skyUniforms, side: THREE.BackSide, depthWrite: false, fog: false,
      vertexShader: `varying vec3 vDir; void main(){ vDir = position; vec4 p = modelViewMatrix*vec4(position,1.); gl_Position = projectionMatrix*p; gl_Position.z = gl_Position.w; }`,
      fragmentShader: NOISE_GLSL + `
        varying vec3 vDir; uniform float uTime,uRain,uFlash; uniform vec3 uTop,uHor;
        void main(){
          vec3 d = normalize(vDir); float h = d.y;
          vec2 uv = d.xz/(max(h,0.)+0.12)*0.35;
          float t = uTime;
          float n = fbm(uv*1.3 + vec2(t*0.006, t*0.003));
          float n2 = fbm(uv*3.1 - vec2(t*0.01, 0.));
          vec3 base = mix(uHor, uTop, smoothstep(-0.02, 0.55, h));
          float cl = smoothstep(0.38, 0.78, n*0.75 + n2*0.35);
          vec3 dark = base*mix(0.72, 0.5, uRain);
          vec3 light = base*1.12;
          vec3 col = mix(light, dark, cl);
          // рассеянное солнце за облаками
          vec3 sd = normalize(vec3(0.35,0.35,-0.6));
          col += vec3(0.08,0.075,0.06)*pow(max(dot(d,sd),0.),6.)*(1.-uRain);
          col = mix(col, uHor, 1.-smoothstep(-0.05, 0.12, h));
          col += vec3(0.75,0.8,1.0)*uFlash*(0.5+cl);
          gl_FragColor = vec4(col,1.);
          #include <colorspace_fragment>
        }`,
    });
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(4000, 48, 24), skyMat);
    this.sky.frustumCulled = false;
    this.sky.renderOrder = -10;
    scene.add(this.sky);

    scene.fog = new THREE.FogExp2(0xa0a5a9, 0.0025);

    // --- свет ---
    this.hemi = new THREE.HemisphereLight(0xc4ccd4, 0xb8c0c8, 1.3); // снизу — отсвет снега
    scene.add(this.hemi);
    this.sun = new THREE.DirectionalLight(0xe8edf2, 1.3);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const sc = this.sun.shadow.camera;
    sc.left = -34; sc.right = 34; sc.top = 34; sc.bottom = -34; sc.near = 1; sc.far = 260;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.03;
    this.sun.shadow.radius = 4;
    scene.add(this.sun, this.sun.target);
    this.sunOffset = new THREE.Vector3(50, 110, -70);

    // --- дождь (шейдерные линии) ---
    const N = 16000, B = 46;
    this.rainBox = B;
    const pos = new Float32Array(N * 2 * 3), end = new Float32Array(N * 2);
    for (let i = 0; i < N; i++) {
      const x = Math.random() * B, y = Math.random() * B, z = Math.random() * B;
      for (let k = 0; k < 2; k++) {
        pos.set([x, y, z], (i * 2 + k) * 3);
        end[i * 2 + k] = k;
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aEnd', new THREE.BufferAttribute(end, 1));
    this.rainUniforms = {
      uCam: { value: new THREE.Vector3() }, uOff: { value: new THREE.Vector3() },
      uRel: { value: new THREE.Vector3(0, -20, 0) }, uBox: { value: B }, uAmt: { value: 0 },
      uColor: { value: new THREE.Color(0xb8c4cf) },
    };
    const rm = new THREE.ShaderMaterial({
      uniforms: this.rainUniforms, transparent: true, depthWrite: false,
      vertexShader: `
        attribute float aEnd; uniform vec3 uCam,uOff,uRel; uniform float uBox,uAmt; varying float vA;
        void main(){
          vec3 p = position + uOff;
          vec3 rel = mod(p - uCam, uBox) - uBox*0.5;
          vec3 rv = uRel * min(1.0, 22.0/max(length(uRel), 0.001));
          vec3 wp = uCam + rel - rv*0.022*aEnd;
          float keep = step(fract(position.x*13.37 + position.z*7.31 + position.y*3.1), uAmt);
          vA = keep * (1. - smoothstep(uBox*0.22, uBox*0.5, length(rel))) * smoothstep(0.8, 3.0, length(rel)) * (0.35 + 0.65*aEnd);
          gl_Position = projectionMatrix*viewMatrix*vec4(wp,1.);
        }`,
      fragmentShader: `uniform vec3 uColor; varying float vA; void main(){ if(vA<0.01) discard; gl_FragColor = vec4(uColor, vA*0.42); }`,
    });
    this.rainMesh = new THREE.LineSegments(g, rm);
    this.rainMesh.frustumCulled = false;
    scene.add(this.rainMesh);
    this.fallOffset = new THREE.Vector3();
    this.wind = new THREE.Vector3(2.5, 0, 1.2);

    // --- снег: точки, которые медленно падают и крутятся на ветру ---
    const SN = 9000, SB = 40;
    this.snowBox = SB;
    const sp = new Float32Array(SN * 3), sr = new Float32Array(SN);
    for (let i = 0; i < SN; i++) { sp[i * 3] = Math.random() * SB; sp[i * 3 + 1] = Math.random() * SB; sp[i * 3 + 2] = Math.random() * SB; sr[i] = Math.random(); }
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
    sg.setAttribute('aR', new THREE.BufferAttribute(sr, 1));
    this.snowUniforms = { uCam: { value: new THREE.Vector3() }, uOff: { value: new THREE.Vector3() }, uBox: { value: SB }, uAmt: { value: 0 }, uTime: { value: 0 }, uPx: { value: 1 } };
    this.snowMesh = new THREE.Points(sg, new THREE.ShaderMaterial({
      uniforms: this.snowUniforms, transparent: true, depthWrite: false,
      vertexShader: `
        attribute float aR; uniform vec3 uCam,uOff; uniform float uBox,uAmt,uTime,uPx; varying float vA;
        void main(){
          vec3 p = position + uOff;
          p.x += sin(uTime*(0.6+aR) + aR*40.)*0.6; p.z += cos(uTime*(0.5+aR*0.7) + aR*17.)*0.6;
          vec3 rel = mod(p - uCam, uBox) - uBox*0.5;
          vec4 mv = viewMatrix*vec4(uCam + rel, 1.);
          float keep = step(aR, uAmt);
          float d = length(rel);
          vA = keep * (1. - smoothstep(uBox*0.3, uBox*0.5, d)) * smoothstep(0.3, 1.2, d);
          gl_PointSize = uPx * (1.2 + aR*2.2) * 14. / max(1., -mv.z);
          gl_Position = projectionMatrix*mv;
        }`,
      fragmentShader: `varying float vA; void main(){ vec2 c = gl_PointCoord-0.5; float r = length(c); if (r>0.5 || vA<0.01) discard; gl_FragColor = vec4(1.,1.,1., vA*0.85*smoothstep(0.5,0.15,r)); }`,
    }));
    this.snowMesh.frustumCulled = false;
    scene.add(this.snowMesh);
    this.snowFall = new THREE.Vector3();

    // --- карта окружения ---
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.envScene = new THREE.Scene();
    this.envSky = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), skyMat);
    this.envScene.add(this.envSky);
    const groundEnv = new THREE.Mesh(new THREE.CircleGeometry(90, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x3c3d36 }));
    groundEnv.position.y = -5;
    this.envScene.add(groundEnv);
    this.envRT = null;
    this.envTimer = 0;
    this.applyLook(true);
  }

  label() {
    const t = Math.round(-6 - this.snow * 10 - (this.dark || 0) * 8);
    if (this.snow > 0.8) return TR`Метель · ${t}°`;
    if (this.snow > 0.35) return TR`Снег · ${t}°`;
    return TR`Мороз · ${t}°`;
  }

  // время суток: dark 0 — день, 1 — ночь; dusk — тёплый оттенок на рассвете и закате
  setTime(dark, dusk) { this.dark = dark; this.dusk = dusk; }

  applyLook(forceEnv = false) {
    const r = this.snow || 0, n = this.dark || 0, du = (this.dusk || 0) * (1 - r * 0.6);
    const top = new THREE.Color(0x8a96a2).lerp(new THREE.Color(0x6d7680), r);
    const hor = new THREE.Color(0xd2d8de).lerp(new THREE.Color(0xb7bec5), r);
    // закат за облаками — едва тёплый горизонт
    hor.lerp(new THREE.Color(0xc08f6e), du * 0.45); top.lerp(new THREE.Color(0x5d5a66), du * 0.3);
    // ночь: тёмно-синее небо, снизу рыжее зарево города
    top.lerp(new THREE.Color(0x070a10), n);
    hor.lerp(new THREE.Color(0x1d2330), n * 0.96);
    this.skyUniforms.uTop.value.copy(top);
    this.skyUniforms.uHor.value.copy(hor);
    this.skyUniforms.uRain.value = r * 0.7;
    this.scene.fog.color.copy(hor).multiplyScalar(0.97);
    this.scene.fog.density = lerp(0.0028, 0.011, r * r);
    this.hemi.intensity = lerp(lerp(1.35, 0.95, r), 0.16, n) + this.flash * 3;
    this.hemi.color.setHex(0xc4ccd4).lerp(new THREE.Color(0x8fa2c8), n);
    this.sun.intensity = lerp(1.25, 0.45, r) * (1 - n * 0.97) + this.flash * 2;
    this.sun.color.setHex(0xffffff).lerp(new THREE.Color(0xffc49a), du * 0.6);
    this.renderer.toneMappingExposure = lerp(1.0, 0.92, r) * lerp(1, 1.12, n);
    if (forceEnv) this.updateEnv();
  }

  updateEnv() {
    const prev = this.envRT;
    this.envRT = this.pmrem.fromScene(this.envScene, 0.02);
    this.scene.environment = this.envRT.texture;
    if (prev) prev.dispose();
  }

  update(dt, camPos, camVel) {
    this.time += dt;
    this.skyUniforms.uTime.value = this.time;
    this.timer -= dt;
    if (this.timer <= 0) {
      this.snowTarget = [0.15, 0.45, 0.6, 0.95][Math.floor(Math.random() * 4)];
      this.timer = 110 + Math.random() * 150;
    }
    const st = this.force != null ? this.force : this.snowTarget;
    this.snow += clamp(st - this.snow, -dt * 0.05, dt * 0.05);
    this.rain += clamp(this.target - this.rain, -dt * 0.03, dt * 0.03);
    // мокрота отстаёт от дождя
    this.wet += clamp((this.rain > 0.15 ? 1 : 0) - this.wet, -dt * 0.006, dt * 0.05);

    // молнии
    if (this.rain > 0.7) {
      this.nextLightning -= dt;
      if (this.nextLightning <= 0) {
        this.nextLightning = 14 + Math.random() * 30;
        this.flashSeq = [0, 0.09, 0.22, 0.35].map((t) => t + Math.random() * 0.05);
        this.flashT = 0;
        if (this.onStrike) this.onStrike();
        if (this.onThunder) setTimeout(() => this.onThunder(), 600 + Math.random() * 2500);
      }
    }
    if (this.flashSeq) {
      this.flashT += dt;
      let f = 0;
      for (const t of this.flashSeq) { const d = this.flashT - t; if (d > 0 && d < 0.12) f = Math.max(f, 1 - d / 0.12); }
      this.flash = f;
      if (this.flashT > 0.6) { this.flashSeq = null; this.flash = 0; }
    }
    this.skyUniforms.uFlash.value = this.flash;

    this.sky.position.copy(camPos);
    this.sun.position.copy(camPos).add(this.sunOffset);
    this.sun.target.position.copy(camPos);
    // стабилизация теней (привязка к текселям)
    const step = 90 / 2048;
    this.sun.target.position.x = Math.round(this.sun.target.position.x / step) * step;
    this.sun.target.position.z = Math.round(this.sun.target.position.z / step) * step;
    this.sun.position.x = this.sun.target.position.x + this.sunOffset.x;
    this.sun.position.z = this.sun.target.position.z + this.sunOffset.z;

    // дождь
    const fall = new THREE.Vector3(this.wind.x, -11 - this.rain * 4, this.wind.z);
    this.fallOffset.addScaledVector(fall, dt);
    const B = this.rainBox;
    this.fallOffset.set(((this.fallOffset.x % B) + B) % B, ((this.fallOffset.y % B) + B) % B, ((this.fallOffset.z % B) + B) % B);
    this.rainUniforms.uOff.value.copy(this.fallOffset);
    this.rainUniforms.uCam.value.copy(camPos);
    this.rainUniforms.uRel.value.copy(fall).sub(camVel);
    this.rainUniforms.uAmt.value = clamp(this.rain * 1.1, 0, 1);
    this.rainMesh.visible = this.rain > 0.02;
    // снег
    const sfall = new THREE.Vector3(this.wind.x * (0.6 + this.snow * 2), -1.3 - this.snow * 1.2, this.wind.z * (0.6 + this.snow * 2));
    this.snowFall.addScaledVector(sfall, dt).sub(camVel.clone().multiplyScalar(0));
    const SB = this.snowBox;
    this.snowFall.set(((this.snowFall.x % SB) + SB) % SB, ((this.snowFall.y % SB) + SB) % SB, ((this.snowFall.z % SB) + SB) % SB);
    this.snowUniforms.uOff.value.copy(this.snowFall);
    this.snowUniforms.uCam.value.copy(camPos);
    this.snowUniforms.uTime.value = this.time;
    this.snowUniforms.uAmt.value = clamp(0.15 + this.snow * 0.9, 0, 1);
    this.snowUniforms.uPx.value = this.renderer.getPixelRatio() * (this.renderer.domElement.height / this.renderer.getPixelRatio() / 720);

    this.applyLook(false);
    this.envTimer -= dt;
    if (this.envTimer <= 0) { this.envTimer = 4; this.updateEnv(); }
  }
}
