// Sky dome, sun/moon, clouds, stars, fog and all time-of-day light levels.
import * as THREE from 'three';
import { U } from './shared.js';
const C = (h) => new THREE.Color(h);
const K = [ // hour, zenith, horizon, sun colour, sun power, ambient, exposure
  [0, 0x05080f, 0x101a28, 0x7f9cd6, .22, .20, 1.25], [4.6, 0x070c18, 0x1a2536, 0x7f9cd6, .20, .22, 1.2], [5.8, 0x20365e, 0xc07a5c, 0xff8a4a, .7, .5, 1.08], [6.8, 0x3a69a4, 0xf0b98a, 0xffb070, 2.4, .85, 1.0], [9, 0x2f6fb8, 0xb9d3e4, 0xffe6c4, 4.0, 1.05, .92], [13, 0x2466b4, 0xaccbe2, 0xfff2df, 4.6, 1.1, .88], [16.5, 0x2e69ae, 0xc9d2d4, 0xffe0b4, 4.0, 1.05, .92], [18.3, 0x35588e, 0xf2a568, 0xff9a4c, 2.7, .85, 1.0], [19.3, 0x222f58, 0xc4604a, 0xff6a3a, .8, .5, 1.1], [20.4, 0x0b1328, 0x2b2f48, 0x7f9cd6, .22, .26, 1.2], [24, 0x05080f, 0x101a28, 0x7f9cd6, .22, .20, 1.25]].map(([h, z, o, s, p, a, e]) => ({ h, z: C(z), o: C(o), s: C(s), p, a, e }));
export class Sky {
  constructor(scene, q) {
    this.scene = scene; this.u = { uZen: { value: C(0) }, uHor: { value: C(0) }, uSun: { value: new THREE.Vector3() }, uSunC: { value: C(0) }, uMoon: { value: new THREE.Vector3() }, uCloud: { value: 0 }, uTime: U.uTime, uStars: { value: 0 }, uGain: { value: 1 } };
    this.mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: this.u, vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
      fragmentShader: `varying vec3 vD; uniform vec3 uZen, uHor, uSun, uSunC, uMoon; uniform float uCloud, uTime, uStars, uGain;
float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h2(i), h2(i+vec2(1,0)), f.x), mix(h2(i+vec2(0,1)), h2(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a * n2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }
void main(){ vec3 d = normalize(vD); float y = max(d.y, 0.0), sd = max(dot(d, uSun), 0.0); vec3 c = mix(uHor, uZen, pow(smoothstep(0.0, 0.62, y), 0.62));
 float glow = pow(sd, 6.0) * 0.35 + pow(sd, 48.0) * 0.5; c += uSunC * glow * (1.0 - uCloud * 0.75) * (0.35 + 0.65 * (1.0 - y));
 if (d.y > 0.0) { vec2 g = d.xy / (abs(d.z) + 0.6) * 90.0; vec2 sc = vec2(atan(d.z, d.x) * 60.0, d.y * 90.0); float st = h2(floor(sc)); vec2 sf = fract(sc) - 0.5; c += vec3(0.9, 0.95, 1.0) * step(0.986, st) * smoothstep(0.22, 0.0, length(sf)) * uStars * (0.4 + 0.6 * sin(uTime * 2.0 + st * 900.0) * 0.5 + 0.3) * smoothstep(0.02, 0.3, y); }
 float disc = smoothstep(0.99985, 0.99993, dot(d, uSun)); c += uSunC * disc * 24.0 * (1.0 - uCloud);
 float md = dot(d, uMoon); float moon = smoothstep(0.99975, 0.99982, md); vec2 mu = d.xz * 90.0; c += vec3(0.85, 0.9, 1.0) * (moon * (1.5 + n2(mu) * 0.9) + pow(max(md, 0.0), 300.0) * 0.16) * uStars * (1.0 - uCloud * 0.8);
 if (d.y > 0.01) { vec2 p = d.xz / (d.y + 0.11) * 1.25 + uTime * vec2(0.006, 0.0025); float cv = 0.62 - uCloud * 0.46, f = fbm(p), k = smoothstep(cv, cv + 0.32, f); float f2 = fbm(p + uSun.xz * 0.16); float li = clamp((f - f2) * 2.6 + 0.62, 0.0, 1.0); vec3 lit = mix(uHor, uSunC, 0.45) * 1.05 + uZen * 0.25, dk = mix(uZen, uHor, 0.55) * mix(0.75, 0.34, uCloud); vec3 cc = mix(dk, lit, li * (1.0 - uCloud * 0.55)); cc += uSunC * pow(sd, 10.0) * (1.0 - k) * 0.7; c = mix(c, cc, k * smoothstep(0.01, 0.16, d.y) * 0.94); }
 c = mix(c, uHor * mix(1.0, 0.72, uCloud), smoothstep(0.10, -0.03, d.y)); gl_FragColor = vec4(c * uGain, 1.0); }` })); this.mesh.frustumCulled = false; this.mesh.renderOrder = -1000; this.mesh.scale.setScalar(1000); scene.add(this.mesh);
    const S = this.sun = new THREE.DirectionalLight(0xffffff, 3); S.castShadow = q.shadow > 0; S.shadow.mapSize.set(q.shadow || 512, q.shadow || 512); this.R = q.shadowR; const c = S.shadow.camera; c.left = c.bottom = -this.R; c.right = c.top = this.R; c.near = 1; c.far = 620; S.shadow.bias = -.00025; S.shadow.normalBias = .05; scene.add(S, S.target); this.hemi = new THREE.HemisphereLight(0xffffff, 0x444444, .3); scene.add(this.hemi); scene.fog = new THREE.FogExp2(0xffffff, .0016);
    this.dir = new THREE.Vector3(); this.exposure = 1; this.flash = 0;
  }
  update(w, cam, look) {
    const h = w.clock.hour, i = K.findIndex(k => k.h > h), a = K[i - 1], b = K[i], t = (h - a.h) / (b.h - a.h), u = this.u, cl = w.cloud;
    const m = (k) => a[k] + (b[k] - a[k]) * t; u.uZen.value.lerpColors(a.z, b.z, t); u.uHor.value.lerpColors(a.o, b.o, t); u.uSunC.value.lerpColors(a.s, b.s, t); const grey = C(0).setScalar(u.uHor.value.r * .35 + u.uHor.value.g * .4 + u.uHor.value.b * .25); u.uHor.value.lerp(grey, cl * .75).multiplyScalar(1 - cl * .22); u.uZen.value.lerp(grey.multiplyScalar(.75), cl * .82);
    const ang = (h - 6.1) / 12.8 * Math.PI, sy = Math.sin(ang), day = h > 5.6 && h < 19.6; u.uSun.value.set(Math.cos(ang) * .92, Math.max(sy, -.3) * .86, .42).normalize(); u.uMoon.value.set(-.45, .55, .55).normalize(); this.dir.copy(day ? u.uSun.value : u.uMoon.value); if (this.dir.y < .10) { this.dir.y = .10; this.dir.normalize(); }
    const night = THREE.MathUtils.clamp(h < 12 ? (6.7 - h) / 1.2 : (h - 18.4) / 1.3, 0, 1); U.uNight.value = Math.max(night, cl > .85 ? .18 : 0); u.uStars.value = night * (1 - cl); u.uCloud.value = cl; if (U.uHour) U.uHour.value = h; U.uWet.value = w.wet; if (U.uRain) U.uRain.value = w.rain; this.night = night; const gain = u.uGain.value = 1 + 1.3 * (1 - night);
    const horizonFade = day ? THREE.MathUtils.smoothstep(sy, -.04, .12) : 1; this.sun.color.copy(u.uSunC.value); this.sun.intensity = m('p') * (day ? 1.75 : 1.2) * (1 - cl * .82) * horizonFade; this.hemi.color.copy(u.uZen.value).lerp(u.uHor.value, .5); this.hemi.groundColor.copy(u.uHor.value).multiplyScalar(.55); this.hemi.intensity = m('a') * (1.15 + night * 1.6) + this.flash; this.scene.environmentIntensity = .85 + cl * .15; this.exposure = m('e') * (1 + cl * .14);
    this.scene.fog.color.copy(u.uHor.value).multiplyScalar((1 - cl * .28) * gain); this.scene.fog.density = .00115 + cl * .0009 + w.rain * .0022 + (h > 4.5 && h < 8 ? .0012 * (1 - Math.abs(h - 6.3) / 1.8) : 0);
    // shadow box centred ahead of the camera, snapped to texels so edges do not crawl
    const R = this.R, S = this.sun, tx = 2 * R / S.shadow.mapSize.x; const cx = cam.x + look.x * R * .62, cz = cam.z + look.z * R * .62; S.target.position.set(cx, 0, cz); const c = S.shadow.camera; const q = new THREE.Matrix4().lookAt(this.dir, new THREE.Vector3(), new THREE.Vector3(0, 1, 0)), inv = q.clone().invert(), p = S.target.position.clone().applyMatrix4(inv); p.x = Math.round(p.x / tx) * tx; p.y = Math.round(p.y / tx) * tx; S.target.position.copy(p.applyMatrix4(q)); S.position.copy(S.target.position).addScaledVector(this.dir, 320); S.target.updateMatrixWorld(); void c;
  }
}
/** Local reflection probe: re-renders static city + sky one cube face per frame, then prefilters. */
export class Probe {
  constructor(renderer, scene, size) { this.r = renderer; this.s = scene; this.rt = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: false }); this.cube = new THREE.CubeCamera(.3, 900, this.rt); this.pm = new THREE.PMREMGenerator(renderer); this.face = 0; this.wait = 0; this.cur = null; }
  /** redo all six faces on the next frame, after the light or place has jumped */
  refresh() { this.force = true; }
  step(pos, hide, dt, all) {
    // start from no ambient at all, or the old time of day lights the new capture; the second pass adds the bounce
    if (this.force) { this.force = false; this.s.environment = null; this.step(pos, hide, dt, true); all = true; } this.wait -= dt; if (this.wait > 0 && !all) return; if (all) this.face = 0; const n = all ? 6 : 1; if (this.face === 0) { this.cube.position.set(pos.x, Math.max(1.6, pos.y + 1.4), pos.z); this.cube.updateMatrixWorld(true); if (this.cube.coordinateSystem !== this.r.coordinateSystem) { this.cube.coordinateSystem = this.r.coordinateSystem; this.cube.updateCoordinateSystem(); } this.cube.updateMatrixWorld(true); }
    const vis = hide.map(o => o.visible); hide.forEach(o => o.visible = false); const tm = this.r.toneMapping, rt = this.r.getRenderTarget(), sm = this.r.shadowMap.autoUpdate; this.r.toneMapping = THREE.NoToneMapping; this.r.shadowMap.autoUpdate = false; for (let k = 0; k < n; k++) { this.r.setRenderTarget(this.rt, this.face); this.r.clear(); this.r.render(this.s, this.cube.children[this.face]); this.face++; }
    this.r.shadowMap.autoUpdate = sm; if (this.face >= 6) { this.face = 0; this.wait = 1.1; const old = this.cur; this.cur = this.pm.fromCubemap(this.rt.texture); this.s.environment = this.cur.texture; old?.dispose(); } this.r.setRenderTarget(rt); this.r.toneMapping = tm; hide.forEach((o, i) => o.visible = vis[i]);
  }
}
