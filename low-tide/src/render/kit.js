// Loader + material for the baked vertex-colour mesh kits written by tools/kit.py
import * as THREE from 'three';
import { patch } from './shared.js';

export async function loadKit(base, onBytes) {
  const [man, buf] = await Promise.all([fetch(base + '.json').then(r => r.json()), fetch(base + '.bin').then(r => r.arrayBuffer())]);
  onBytes?.(buf.byteLength);
  const kit = {};
  for (const [name, e] of Object.entries(man)) {
    const g = new THREE.BufferGeometry();
    const P = new Int16Array(buf, e.p, e.n * 4), pos = new Float32Array(e.n * 3), k = e.s / 32767;
    for (let i = 0; i < e.n; i++) { pos[i * 3] = P[i * 4] * k; pos[i * 3 + 1] = P[i * 4 + 1] * k; pos[i * 3 + 2] = P[i * 4 + 2] * k; }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, e.nr, e.n * 4), 4, true));
    // drop the padding component so three sees a vec3 normal
    const N = new Float32Array(e.n * 3), src = new Int8Array(buf, e.nr, e.n * 4);
    for (let i = 0; i < e.n; i++) for (let j = 0; j < 3; j++) N[i * 3 + j] = src[i * 4 + j] / 127;
    g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
    g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(buf, e.c, e.n * 4), 4, true));
    g.setAttribute('aMat', new THREE.BufferAttribute(new Uint8Array(buf, e.m, e.n * 4), 4, false));
    if (e.uv !== undefined) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(buf, e.uv, e.n * 2), 2));
    const I = new Uint32Array(buf, e.i, e.ni);
    g.setIndex(new THREE.BufferAttribute(e.n < 65536 ? new Uint16Array(I) : I, 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    kit[name] = { geometry: g, meta: e };
  }
  return kit;
}

const VD = `attribute vec4 aCol; attribute vec4 aMat; varying vec3 vCol; varying vec4 vMat; flat varying float vKind;
#ifdef USE_INSTANCING
attribute vec4 aState; attribute vec3 aPaint;
#endif
flat varying vec4 vState;`;
const V = `vCol = pow(aCol.rgb, vec3(2.2)); vMat = aMat / 255.0; vKind = floor(aMat.z + 0.5);
#ifdef USE_INSTANCING
vState = aState; if (vKind == 1.0) vCol *= aPaint;
#else
vState = vec4(0.0);
#endif
`;
// aState: x head lamps, y brake 0..1, z indicator/siren phase (0 off), w damage 0..1
const FD = `varying vec3 vCol; varying vec4 vMat; flat varying float vKind; flat varying vec4 vState;`;
const COLOR = `
diffuseColor.rgb = vCol; float dirt_ = 0.0;
if (vKind == 1.0) { float d_ = vnoise(vWPos.xz * 0.0 + vMat.w * 9.0 + gl_FragCoord.xy * 0.0); dirt_ = vState.w * smoothstep(0.35, 0.8, vnoise(vCol.xy * 7.0 + vWN.xz * 3.0 + vWN.y * 5.0));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.035, 0.03, 0.026), dirt_ * 0.85); }
`;
const EMI = `
float ph_ = fract(uTime * 2.1);
if (vKind == 2.0) totalEmissiveRadiance += vec3(1.0, 0.93, 0.8) * vState.x * 9.0;
else if (vKind == 3.0) totalEmissiveRadiance += vec3(1.0, 0.03, 0.02) * (vState.x * 0.9 + vState.y * 6.0);
else if (vKind == 4.0) totalEmissiveRadiance += vec3(1.0, 0.42, 0.04) * step(0.5, vState.z) * step(vState.z, 1.5) * step(0.5, fract(uTime * 1.4)) * 5.0;
else if (vKind == 5.0) totalEmissiveRadiance += vec3(1.0, 0.03, 0.02) * step(1.5, vState.z) * step(ph_, 0.5) * step(0.4, fract(uTime * 9.0)) * 14.0;
else if (vKind == 6.0) totalEmissiveRadiance += vec3(0.05, 0.16, 1.0) * step(1.5, vState.z) * step(0.5, ph_) * step(0.4, fract(uTime * 9.0)) * 16.0;
else if (vKind == 8.0) totalEmissiveRadiance += vec3(1.0, 0.62, 0.08) * (0.25 + uNight * 1.6);
else if (vKind == 9.0) totalEmissiveRadiance += vec3(1.0, 0.78, 0.5) * uNight * 9.0;
`;
export function kitMaterial({ clearcoat = 0 } = {}) {
  const M = clearcoat ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial;
  const m = new M({ color: 0xffffff, roughness: 1, metalness: 1 });
  if (clearcoat) { m.clearcoat = clearcoat; m.clearcoatRoughness = 0.04; }
  return patch(m, {
    vertDecl: VD, vert: V, fragDecl: FD, color: COLOR, emissive: EMI,
    rough: 'roughnessFactor = clamp(vMat.x + dirt_ * 0.5 - uWet * 0.12, 0.04, 1.0);',
    metal: 'metalnessFactor = vMat.y * (1.0 - dirt_);' + (clearcoat ? '' : ''),
    ao: 'reflectedLight.indirectDiffuse *= vMat.w; reflectedLight.indirectSpecular *= smoothstep(0.0, 0.7, vMat.w);' + (clearcoat ? 'clearcoatSpecularIndirect *= (vKind == 1.0 || vKind == 7.0) ? smoothstep(0.0, 0.7, vMat.w) : 0.0; clearcoatSpecularDirect *= (vKind == 1.0 || vKind == 7.0) ? 1.0 : 0.0;' : ''),
  }, 'kit' + clearcoat);
}
/** Give a non-vehicle InstancedMesh the attributes the kit shader expects. */
export function kitInstanced(geometry, material, n) {
  const g = geometry.clone(), im = new THREE.InstancedMesh(g, material, n);
  g.setAttribute('aState', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4));
  g.setAttribute('aPaint', new THREE.InstancedBufferAttribute(new Float32Array(n * 3).fill(1), 3));
  return im;
}
