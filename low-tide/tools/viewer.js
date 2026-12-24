// dev-only asset viewer: viewer.html?kit=vehicles&items=sedan,hatch&cols=3&dist=8&yaw=0.7
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { loadKit, kitMaterial, kitInstanced } from '../src/render/kit.js';
const q = new URLSearchParams(location.search), num = (k, d) => +(q.get(k) ?? d);
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(innerWidth, innerHeight); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = .8; r.shadowMap.enabled = true;
document.body.append(r.domElement); const s = new THREE.Scene(), cam = new THREE.PerspectiveCamera(num('fov', 28), innerWidth / innerHeight, .1, 500);
s.background = new THREE.Color(0x9fb4c4); const pm = new THREE.PMREMGenerator(r);
{ const es = new THREE.Scene(), sky = new Sky(); sky.scale.setScalar(1000); sky.material.uniforms.sunPosition.value.set(.5, .45, .6); es.add(sky); const g = new THREE.Mesh(new THREE.CircleGeometry(900, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x55524c })); g.position.y = -2; es.add(g); for (let i = 0; i < 14; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(14, 10 + i * 7 % 26, 14), new THREE.MeshBasicMaterial({ color: [0x4a4a50, 0x7c6a58, 0x94938c][i % 3] })); b.position.set(Math.cos(i * .45) * 40, 6, Math.sin(i * .45) * 40); es.add(b); } s.environment = pm.fromScene(es, 0, .1, 2000).texture; s.environmentIntensity = .35; }
const sun = new THREE.DirectionalLight(0xfff0dd, 3); sun.position.set(8, 12, 10); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20 }); s.add(sun);
const fl = new THREE.Mesh(new THREE.PlaneGeometry(200, 200).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x6d6c69, roughness: .9 })); fl.receiveShadow = true; s.add(fl);
const kit = await loadKit('/assets/' + q.get('kit')); const mat = kitMaterial({ clearcoat: num('cc', 1) });
const items = q.get('items')?.split(',') ?? Object.keys(kit), cols = num('cols', Math.ceil(Math.sqrt(items.length))), gap = num('gap', 5.6), pal = [0xb01818, 0x1d3f6e, 0xd8d8d4, 0x23262a, 0xc98a1a, 0x3c5a44, 0x8b8f94, 0xf2f2f0];
items.forEach((n, i) => { const k = kit[n]; if (!k) return; const x = (i % cols - (cols - 1) / 2) * gap, z = -(Math.floor(i / cols)) * gap * num('dz', 1); const rot = new THREE.Matrix4().makeRotationY(num('yaw', .7)).setPosition(x, 0, z);
  const add = (g, M, c) => { const im = kitInstanced(g, mat, 1); im.setMatrixAt(0, M); const col = new THREE.Color(c); im.geometry.attributes.aPaint.setXYZ(0, col.r, col.g, col.b); im.geometry.attributes.aState.setXYZW(0, num('lit', 0), 0, 0, num('dmg', 0)); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; s.add(im); };
  const paint = n === 'taxi' ? 0xe0a010 : n === 'police' ? 0x0b0d12 : k.meta.wheels ? pal[i % pal.length] : 0xffffff; add(k.geometry, rot, paint);
  for (const w of k.meta.wheels || []) for (const sx of [-1, 1]) { const wk = kit[k.meta.rim === 'apex' ? 'wheel_apex' : 'wheel' + k.meta.rim], sc = k.meta.wr / wk.meta.r; add(wk.geometry, rot.clone().multiply(new THREE.Matrix4().makeTranslation(sx * w[0], w[1], w[2])).multiply(new THREE.Matrix4().makeRotationY(sx < 0 ? Math.PI : 0)).multiply(new THREE.Matrix4().makeScale(k.meta.tw / .22 * (k.meta.rim === 'apex' ? .79 : 1), sc, sc)), 0xffffff); } });
const d = num('dist', 9), h = num('h', 2); cam.position.set(num('cx', 0), h, d); cam.lookAt(num('cx', 0), num('ty', .6), num('tz', 0)); r.render(s, cam); document.title = 'ready';
