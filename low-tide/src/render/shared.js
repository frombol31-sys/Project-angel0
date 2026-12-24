// Uniforms and shader chunks shared by every world material: city light map (hundreds of
// street lamps for the price of one texture fetch), wetness and night factor.
import * as THREE from 'three';

export const U = {
  uRain: { value: 0 }, uHour: { value: 12 }, uNight: { value: 0 }, uWet: { value: 0 }, uTime: { value: 0 },
  uLightMap: { value: null }, uLightRect: { value: new THREE.Vector4(0, 0, 1, 1) }, uLightGain: { value: 1 },
};
const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); black.needsUpdate = true;
U.uLightMap.value = black;

const VERT_DECL = `varying vec3 vWPos; varying vec3 vWN;\n`;
const VERT_MAIN = `
{ vec4 wp_ = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
  wp_ = instanceMatrix * wp_;
#endif
  vWPos = (modelMatrix * wp_).xyz;
  vec3 wn_ = objectNormal;
#ifdef USE_INSTANCING
  wn_ = mat3(instanceMatrix) * wn_;
#endif
  vWN = normalize(mat3(modelMatrix) * wn_); }
`;
export const FRAG_DECL = `
varying vec3 vWPos; varying vec3 vWN;
uniform float uNight, uWet, uTime, uLightGain; uniform sampler2D uLightMap; uniform vec4 uLightRect;
float hash21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(hash21(i), hash21(i+vec2(1,0)), f.x), mix(hash21(i+vec2(0,1)), hash21(i+vec2(1,1)), f.x), f.y); }
vec3 cityLight(vec3 p, vec3 n){
  vec2 uv = (p.xz + n.xz * 1.2 - uLightRect.xy) / uLightRect.zw;
  vec3 l = texture2D(uLightMap, uv).rgb; l *= l;
  float h = exp(-max(p.y - 4.0, 0.0) * 0.16);
  return l * h * (0.62 + 0.38 * n.y) * uNight * uLightGain;
}
`;
/** Patch a built-in material. opts: {vertDecl, vert, fragDecl, color, rough, emissive, normal} GLSL snippets. */
export function patch(mat, opts = {}, key = '') {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, opts.uniforms || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_DECL + (opts.vertDecl || ''))
      .replace('#include <project_vertex>', (opts.vert || '') + VERT_MAIN + '\n#include <project_vertex>');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_DECL + (opts.fragDecl || ''))
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + (opts.color || ''))
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (opts.rough || ''))
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + (opts.metal || ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (opts.normal || ''))
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (opts.emissive || '') +
        '\ntotalEmissiveRadiance += diffuseColor.rgb * cityLight(vWPos, normalize(vWN));\n')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\n' + (opts.ao || ''));
  };
  mat.customProgramCacheKey = () => 'lt-' + key;
  return mat;
}
