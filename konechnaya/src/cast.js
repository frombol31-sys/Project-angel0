// Персонажи для интро и встреч: перекрашенная модель героя + аксессуары (кепка, фуражка, жилет, хвост...)
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { PlayerModel } from './player.js';

const M = (c, r = 0.7, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });

export const CAST = {
  hero: { name: TR('ТЫ'), role: TR('живёшь на Конечной, без документов'), keep: true, acc: [], prop: null },
  lexa: { name: TR('ЛЁХА'), role: TR('только на старых записях · 2015'), top: 0xb3202a, top2: 0x7e141b, pants: 0x1d1f24, skin: 0xd9a888, shoe: 0xf0f0f0, acc: ['cap', 'stripes'], prop: 'phone' },
  driver: { name: TR('ПЕТРОВИЧ'), role: TR('машинист электрички'), top: 0x1f2c48, top2: 0x16203a, pants: 0x1a2236, skin: 0xc48d6c, shoe: 0x111111, acc: ['peak', 'mustache'], prop: 'lamp' },
  duty: { name: TR('ГАЛИНА'), role: TR('дежурная по станции'), top: 0x2a2e36, top2: 0x22252c, pants: 0x20232a, skin: 0xe2b49a, shoe: 0x222222, acc: ['vest', 'bun'], prop: 'flag' },
  guard: { name: TR('СЕРЁГА'), role: TR('охрана вокзала'), top: 0x111214, top2: 0x0b0b0c, pants: 0x131416, skin: 0xb98463, shoe: 0x0a0a0a, acc: ['beanie', 'badge'], prop: null },
  valera: { name: TR('ДЕД ВАЛЕРА'), role: TR('живёт в будке за вокзалом'), top: 0x4a3b2a, top2: 0x3a2e21, pants: 0x2b2a26, skin: 0xc28f72, shoe: 0x1a1612, acc: ['beanie', 'mustache'], prop: null },
  sci: { name: TR('МАРИНА'), role: TR('ведущий инженер AI PROTOCOL'), top: 0xeef1f4, top2: 0xd9dde1, pants: 0x2a3040, skin: 0xe6bca2, shoe: 0x202020, acc: ['bun', 'glasses'], prop: null },
  dir: { name: TR('ДИРЕКТОР'), role: TR('программа AI PROTOCOL'), top: 0x15171b, top2: 0x0f1013, pants: 0x15171b, skin: 0xd2a48a, shoe: 0x0a0a0a, acc: ['badge'], prop: null },
  vika: { name: TR('ВИКА'), role: TR('монтажёр, снимает всё'), top: 0xe6c21a, top2: 0xc9a612, pants: 0x2b3450, skin: 0xe8bfa4, shoe: 0xd8d8d8, acc: ['ponytail', 'glasses'], prop: 'camera' },
};

// Собирает персонажа. Все меши получают слой 2 — для цветной маски в интро.
export function makeCast(scene, key) {
  const s = CAST[key];
  const m = new PlayerModel(scene);
  if (s.keep) {
    m.root.traverse((o) => { if (o.isMesh) o.layers.enable(2); });
    m.root.visible = false; m.spec = s; return m;
  }
  m.mHoodie.color.setHex(s.top); m.mHoodie2.color.setHex(s.top2); m.mPants.color.setHex(s.pants);
  m.mSkin.color.setHex(s.skin); m.mMask.color.setHex(s.skin); m.mMask.roughness = 0.62; m.mShoe.color.setHex(s.shoe);
  m.hood.visible = false; m.hoodBack.visible = key === 'lexa'; m.strings.forEach((x) => { x.visible = key === 'lexa'; });
  m.root.traverse((o) => { if (o.isMesh && (o.material === m.mPack || o.material === m.mStrap)) o.visible = false; });
  const add = (g, mat, par, x, y, z) => { const o = new THREE.Mesh(g, mat); o.position.set(x, y, z); o.castShadow = true; par.add(o); return o; };
  const hair = M(0x1c1612, 0.8);
  if (!s.acc.includes('cap') && !s.acc.includes('peak') && !s.acc.includes('beanie')) add(new THREE.SphereGeometry(0.116, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.5).scale(0.95, 1, 1.05), hair, m.head, 0, 0.01, -0.008);
  for (const a of s.acc) {
    if (a === 'cap') { const c = M(0x101010, 0.6); add(new THREE.SphereGeometry(0.12, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.5), c, m.head, 0, 0.03, 0); add(new THREE.BoxGeometry(0.17, 0.012, 0.11), c, m.head, 0, 0.035, 0.12).rotation.x = -0.12; }
    if (a === 'peak') {
      const c = M(0x1a2440, 0.5);
      add(new THREE.CylinderGeometry(0.135, 0.12, 0.07, 18), c, m.head, 0, 0.1, 0);
      add(new THREE.CylinderGeometry(0.145, 0.145, 0.015, 18), c, m.head, 0, 0.135, 0.01);
      add(new THREE.BoxGeometry(0.16, 0.012, 0.09), M(0x090909, 0.3), m.head, 0, 0.068, 0.12).rotation.x = -0.2;
      add(new THREE.BoxGeometry(0.04, 0.03, 0.01), M(0xd4a017, 0.3, 0.8), m.head, 0, 0.11, 0.135);
    }
    if (a === 'beanie') add(new THREE.SphereGeometry(0.121, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.55).scale(1, 1.08, 1.04), M(0x101010, 0.95), m.head, 0, 0.012, -0.005);
    if (a === 'mustache') add(new THREE.BoxGeometry(0.07, 0.014, 0.02), M(0x4a3426, 0.9), m.head, 0, -0.045, 0.104);
    if (a === 'glasses') { const g = M(0x0d0d0d, 0.2, 0.6); for (const x of [-1, 1]) add(new THREE.BoxGeometry(0.04, 0.025, 0.008), g, m.head, x * 0.038, 0.012, 0.108); add(new THREE.BoxGeometry(0.03, 0.005, 0.006), g, m.head, 0, 0.018, 0.108); }
    if (a === 'ponytail') { add(new THREE.CapsuleGeometry(0.03, 0.16, 4, 8), hair, m.head, 0, -0.05, -0.12).rotation.x = 0.35; }
    if (a === 'bun') add(new THREE.SphereGeometry(0.045, 10, 8), hair, m.head, 0, 0.06, -0.11);
    if (a === 'vest') {
      const v = M(0xff6a00, 0.55);
      add(new THREE.CylinderGeometry(0.215, 0.2, 0.42, 16).scale(1.12, 1, 0.7), v, m.chest, 0, 0.3, 0);
      for (const y of [0.2, 0.34]) add(new THREE.CylinderGeometry(0.218, 0.214, 0.035, 16).scale(1.12, 1, 0.71), new THREE.MeshStandardMaterial({ color: 0xdfe3e6, emissive: 0x666666, roughness: 0.3, metalness: 0.4 }), m.chest, 0, y, 0);
    }
    if (a === 'stripes') for (const sd of [-1, 1]) add(new THREE.BoxGeometry(0.012, 0.5, 0.03), M(0xf2f2f2, 0.8), m.chest, sd * 0.2, 0.3, 0.03);
    if (a === 'badge') add(new THREE.BoxGeometry(0.06, 0.04, 0.01), M(0xc9a227, 0.3, 0.8), m.chest, 0.09, 0.42, 0.135);
  }
  // предмет в правой руке
  const hand = m.arms[0].hand;
  if (s.prop === 'phone') { const p = add(new THREE.BoxGeometry(0.075, 0.15, 0.012), new THREE.MeshStandardMaterial({ color: 0x080808, emissive: 0x7fb4ff, emissiveIntensity: 0.9 }), hand, 0, -0.09, 0.03); p.rotation.x = 0.3; }
  if (s.prop === 'lamp') { add(new THREE.CylinderGeometry(0.03, 0.03, 0.2, 10), M(0x222222, 0.5, 0.5), hand, 0, -0.08, 0.03).rotation.x = Math.PI / 2; }
  if (s.prop === 'flag') { add(new THREE.CylinderGeometry(0.008, 0.008, 0.5, 6), M(0x333333), hand, 0, 0.1, 0.03); add(new THREE.BoxGeometry(0.004, 0.16, 0.22), M(0xffd400, 0.6), hand, 0, 0.27, 0.14); }
  if (s.prop === 'camera') add(new THREE.BoxGeometry(0.1, 0.07, 0.08), M(0x151515, 0.4, 0.4), hand, 0, -0.08, 0.04);
  m.root.traverse((o) => { if (o.isMesh) o.layers.enable(2); });
  m.root.visible = false;
  m.spec = s;
  return m;
}
