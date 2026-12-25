// Glues every renderer together and draws one frame of a World.
import * as THREE from 'three';
import { ExtrasView, grenadeGeometry } from './extras.js';
import { loadKit, kitMaterial } from './kit.js';
import { loadSurfaces } from './surfaces.js';
import { CityView } from './cityview.js';
import { Sky, Probe } from './sky.js';
import { Post } from './post.js';
import { CharacterSystem } from './characters.js';
import { VehicleView } from './vehicles.js';
import { FX } from './fx.js';
import { U } from './shared.js';
export const QUALITY = {
  low: { shadow: 1024, shadowR: 55, msaa: 0, ao: 0, ssr: 0, bloom: 4, dist: .6, scale: .7, probe: 64, rain: 900, clearcoat: 0 },
  medium: { shadow: 2048, shadowR: 70, msaa: 2, ao: 0, ssr: 1, bloom: 5, dist: .8, scale: .85, probe: 128, rain: 1800, clearcoat: 0 },
  high: { shadow: 4096, shadowR: 90, msaa: 4, ao: 1, ssr: 1, bloom: 6, dist: 1, scale: 1, probe: 128, rain: 3000, clearcoat: 1 },
  ultra: { shadow: 4096, shadowR: 90, msaa: 4, ao: 1, ssr: 1, bloom: 6, dist: 1.6, scale: 1.35, probe: 256, rain: 4200, clearcoat: 1 },
};
export class View {
  constructor(canvas, quality) { this.q = { ...QUALITY[quality] }; this.quality = quality; const r = this.r = new THREE.WebGLRenderer({ canvas, powerPreference: 'high-performance', antialias: false, stencil: false }); r.shadowMap.enabled = true; r.shadowMap.type = quality === 'low' ? THREE.BasicShadowMap : THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; r.info.autoReset = false; this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(60, 1, .15, 2600); this.dyn = 1; this.frustum = new THREE.Frustum(); this.info = { calls: 0, tris: 0 }; this.look = new THREE.Vector3(); this.fx = null; }
  async load(base, world, onStep) {
    const { r, q } = this; let done = 0; const total = 32, step = (label) => onStep?.(Math.min(1, ++done / total), label), tl = new THREE.TextureLoader(), tex = async (f) => { const t = await tl.loadAsync(base + 'tex/' + f); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; step('Planting palms'); return t; };
    this.chars = new CharacterSystem(base, null, null, q); const need = ['player'];
    const [props, cars, surf, leaf, palm] = await Promise.all([loadKit(base + 'props').then(k => (step('Bolting down street furniture'), k)), loadKit(base + 'vehicles').then(k => (step('Filling tanks'), k)), loadSurfaces(base + 'tex', r, () => step('Laying asphalt')), tex('leaf.webp'), tex('palm.webp'), this.chars.loadAnims().then(() => step('Teaching people to walk'))]); await Promise.all(need.map(n => this.chars.load(n))); step('Meeting Dex');
    this.world = world; const kitMat = this.kitMat = kitMaterial(); props.w_grenade = { geometry: grenadeGeometry(props.w_pistol.geometry), meta: props.w_pistol.meta }; this.chars.kit = props; this.chars.kitMat = kitMat; this.city = new CityView(world.city, props, surf, { leaf, palm }, q); this.cars = new VehicleView(cars, q); this.fx = new FX(world, this, props, kitMat, q); this.sky = new Sky(this.scene, q); this.post = new Post(r, q); this.probe = new Probe(r, this.scene, q.probe); this.extras = new ExtrasView(world, this.fx, q); this.fx.root.add(this.extras.root); this.scene.add(this.city.root, this.cars.root, this.chars.root, this.fx.root); this.size(); step('Raising the tide');
    // the rest of the cast streams in while you play; nearest-needed first
    const rest = ['f1', 'm1', 'cop1', 'f2', 'm2', 'worker', 'f3', 'm3', 'f4', 'm4', 'fixer', 'cop2', 'f5', 'm5', 'f6', 'm6', 'thug', 'rival', 'swat', 'boss']; (async () => { for (let i = 0; i < rest.length; i += 3) await Promise.all(rest.slice(i, i + 3).map(n => this.chars.load(n).catch(() => {}))); this.streamed = true; })();
  }
  size(w = innerWidth, h = innerHeight) { const k = this.q.scale * this.dyn * Math.min(devicePixelRatio, this.quality === 'ultra' ? 2 : 1.5) / (devicePixelRatio > 1.5 ? 1.15 : 1); this.r.setPixelRatio(1); this.r.setSize(Math.max(320, w * k | 0), Math.max(180, h * k | 0), false); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); this.post?.size(this.r.domElement.width, this.r.domElement.height); this.fx && (this.fx.glow.m.uniforms.uH.value = this.r.domElement.height); }
  /** call after positioning this.cam */
  draw(dt, o = {}) {
    const { world: w, cam, scene, r } = this; U.uTime.value += dt; cam.updateMatrixWorld(); cam.getWorldDirection(this.look); this.look.y = 0; this.look.normalize(); this.frustum.setFromProjectionMatrix(M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); this.sky.update(w, cam.position, this.look);
    this.fx.glow.begin(); this.city.update(w.time, cam.position); this.cars.update(w, cam.position, this.frustum, this.fx.glow, U.uTime.value); this.chars.update(w, dt, cam.position, this.frustum); this.fx.update(dt, cam.position, this.sky); this.extras.update(dt, cam.position); this.fx.glow.end(); r.info.reset();
    this.probe.step(cam.position, [this.cars.root, this.chars.root, this.fx.root], dt, !this.probe.cur || o.fullProbe); r.info.reset(); this.info = this.post.render(scene, cam, { exposure: this.sky.exposure, hurt: o.hurt || 0, desat: o.desat || 0, speed: o.speed || 0 });
  }
  /** keep the frame rate up by trading resolution */
  adapt(ms) { this.avg = (this.avg ?? ms) * .95 + ms * .05; this.cool = (this.cool ?? 90) - 1; if (this.cool > 0) return; if (this.avg > 21 && this.dyn > .5) { this.dyn = Math.max(.5, this.dyn - .1); this.size(); this.cool = 90; } else if (this.avg < 14.5 && this.dyn < 1) { this.dyn = Math.min(1, this.dyn + .05); this.size(); this.cool = 240; } }
}
const M = new THREE.Matrix4();
