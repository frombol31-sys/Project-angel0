// Выживание на Конечной: тепло, сытость, лагерь в старом вагоне, костёр в бочке,
// дрова и металлолом, которые можно подобрать, и находки по сюжету.
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { STATION_SPACING, PLATFORM_H, PROTO_I, clamp } from './config.js';

const KEY = 'konechnaya.surv.v1';
const CAMP = { x: 40, z: -15 };           // старый вагон на запасном пути
const BARREL = { x: 40, z: -11.3 };       // бочка-костёр у двери вагона
const POLE = { x: 141, z: -1.9 };         // столб в конце платформы
const PX = PROTO_I * STATION_SPACING;     // платформа центра AI PROTOCOL

// что лежит на станции: дрова у лесополосы, лом вдоль путей, находки по сюжету
const SPOTS = [
  ...[[-70, -24], [-38, -27], [-6, -22], [18, -29], [66, -25], [96, -21], [122, -28]].map(([x, z], i) => ({ id: 'w' + i, kind: 'wood', x, z, daily: true })),
  ...[[-120, -7.4], [-84, 7.6], [-52, -7.2], [-18, 7.8], [12, -7.6], [58, 7.2], [88, -7.8], [118, 7.4]].map(([x, z], i) => ({ id: 's' + i, kind: 'scrap', x, z, daily: true })),
  { id: 'camera', kind: 'camera', x: 46, z: -12.8, story: 'camera' },
  { id: 'bag', kind: 'bag', x: PX + 18, z: 1.2, y: PLATFORM_H, story: 'bag' },
  { id: 'note', kind: 'note', x: PX + 2, z: 12.5, story: 'note' },
];
const NAMES = { wood: TR('дрова'), scrap: TR('металлолом'), camera: TR('старую экшн-камеру'), bag: TR('сумку'), note: TR('записку') };

function scratchTexture() {
  const c = document.createElement('canvas'); c.width = 256; c.height = 512;
  const x = c.getContext('2d');
  x.fillStyle = '#8d9196'; x.fillRect(0, 0, 256, 512);
  for (let i = 0; i < 900; i++) { x.fillStyle = `rgba(${Math.random() < 0.5 ? '40,42,45' : '200,204,208'},${Math.random() * 0.18})`; x.fillRect(Math.random() * 256, Math.random() * 512, 2 + Math.random() * 6, 2 + Math.random() * 6); }
  x.save(); x.translate(128, 250); x.rotate(-0.06);
  x.strokeStyle = 'rgba(235,238,240,0.9)'; x.lineWidth = 3; x.font = '700 52px Arial'; x.textAlign = 'center';
  x.strokeText(TR('ЛЁХА'), 0, -10); x.font = '700 46px Arial'; x.strokeText('2006', 0, 48);
  x.restore();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export class Survival {
  constructor(scene, game, world, ui, audio) {
    Object.assign(this, { scene, game, world, ui, audio });
    this.reset(false);
    this.load();
    this.build();
    world.extraBoxes = this.boxes;
    game.surv = this;
  }

  reset(save = true) {
    this.warmth = 80; this.food = 70; this.wood = 0; this.scrap = 0;
    this.fuel = 0; this.taken = {}; this.day = 0;
    this.flags = {}; // camera, bag, note, fire, slept, ate, burned, pole, created, woodTotal, scrapTotal
    this.flags.woodTotal = 0; this.flags.scrapTotal = 0;
    if (save) { this.save(); if (this.group) this.refresh(); }
  }
  save() { try { localStorage.setItem(KEY, JSON.stringify({ warmth: this.warmth, food: this.food, wood: this.wood, scrap: this.scrap, fuel: this.fuel, taken: this.taken, day: this.day, flags: this.flags })); } catch (e) { /* */ } }
  load() { try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); if (s) Object.assign(this, s); } catch (e) { /* */ } }

  // --- лагерь и предметы ---
  build() {
    const g = this.group = new THREE.Group();
    this.scene.add(g);
    const M = (c, r = 0.85, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
    this.mRust = M(0x6b3b24, 0.95, 0.3); this.mBurnt = M(0x1b1716, 1);
    const add = (geo, mat, x, y, z, par = g) => { const o = new THREE.Mesh(geo, mat); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; par.add(o); return o; };
    // вагон: ржавый кузов без колёс на шпалах, дверь к путям
    const wagon = this.wagon = new THREE.Group(); g.add(wagon); wagon.position.set(CAMP.x, 0, CAMP.z);
    this.wagonBody = add(new THREE.BoxGeometry(16, 3.1, 3.2), this.mRust, 0, 1.85, 0, wagon);
    add(new THREE.BoxGeometry(16.4, 0.25, 3.5), M(0xe6ebef, 0.95), 0, 3.5, 0, wagon); // снег на крыше
    for (const x of [-5.5, 5.5]) add(new THREE.BoxGeometry(3, 0.3, 2.6), M(0x2a2826), x, 0.15, 0, wagon);
    for (let x = -6.6; x <= 6.6; x += 2.2) add(new THREE.BoxGeometry(1.2, 0.8, 0.05), M(0x15181b, 0.2, 0.6), x, 2.4, 1.62, wagon);
    const doorM = M(0x0b0a09, 1); this.door = add(new THREE.BoxGeometry(1.4, 2.3, 0.06), doorM, 3, 1.45, 1.63, wagon);
    // внутри горит свечка: видно, что тут живут
    this.candle = new THREE.PointLight(0xffb060, 0, 6, 2); this.candle.position.set(CAMP.x + 3, 1.6, CAMP.z); g.add(this.candle);
    this.boxes = [{ minX: CAMP.x - 8, maxX: CAMP.x + 8, minY: 0, maxY: 3.6, minZ: CAMP.z - 1.6, maxZ: CAMP.z + 1.6 }];
    // бочка
    add(new THREE.CylinderGeometry(0.36, 0.33, 0.9, 14, 1, true), this.mRust, BARREL.x, 0.45, BARREL.z);
    add(new THREE.CircleGeometry(0.34, 14).rotateX(-Math.PI / 2), M(0x1a1410, 1), BARREL.x, 0.7, BARREL.z);
    this.boxes.push({ minX: BARREL.x - 0.38, maxX: BARREL.x + 0.38, minY: 0, maxY: 0.9, minZ: BARREL.z - 0.38, maxZ: BARREL.z + 0.38 });
    const fc = document.createElement('canvas'); fc.width = fc.height = 64; const fx = fc.getContext('2d');
    const gr = fx.createRadialGradient(32, 40, 2, 32, 36, 30); gr.addColorStop(0, '#fff6c8'); gr.addColorStop(0.35, '#ffb02e'); gr.addColorStop(0.7, 'rgba(255,80,10,0.6)'); gr.addColorStop(1, 'rgba(255,40,0,0)');
    fx.fillStyle = gr; fx.fillRect(0, 0, 64, 64);
    const fTex = new THREE.CanvasTexture(fc);
    this.flames = [];
    for (let i = 0; i < 5; i++) {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: fTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      s.position.set(BARREL.x + (Math.random() - 0.5) * 0.3, 1.0, BARREL.z + (Math.random() - 0.5) * 0.3); s.userData.ph = Math.random() * 7; g.add(s); this.flames.push(s);
    }
    this.fireLight = new THREE.PointLight(0xff8a3a, 0, 16, 1.6); this.fireLight.position.set(BARREL.x, 1.5, BARREL.z); this.fireLight.castShadow = false; g.add(this.fireLight);
    // столб с надписью «ЛЁХА, 2006»
    const pt = scratchTexture();
    const poleM = new THREE.MeshStandardMaterial({ map: pt, roughness: 0.95 });
    add(new THREE.BoxGeometry(0.42, 4.2, 0.42), [poleM, poleM, M(0x8d9196), M(0x8d9196), poleM, poleM], POLE.x, PLATFORM_H + 2.1, POLE.z);
    // предметы
    const geo = {
      wood: new THREE.CylinderGeometry(0.09, 0.09, 0.9, 7).rotateZ(Math.PI / 2),
      scrap: new THREE.CylinderGeometry(0.06, 0.06, 1.1, 8).rotateX(Math.PI / 2).rotateY(0.6),
      camera: new THREE.BoxGeometry(0.14, 0.1, 0.12), bag: new THREE.BoxGeometry(0.6, 0.35, 0.28), note: new THREE.PlaneGeometry(0.3, 0.42).rotateX(-Math.PI / 2),
    };
    const mat = { wood: M(0x5a3c22), scrap: M(0x6e4a34, 0.7, 0.6), camera: M(0x111111, 0.3, 0.5), bag: M(0x23282e, 0.8), note: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 0.4 }) };
    const mc = document.createElement('canvas'); mc.width = mc.height = 64; const mx = mc.getContext('2d');
    const mg = mx.createRadialGradient(32, 32, 0, 32, 32, 32); mg.addColorStop(0, 'rgba(255,255,255,0.9)'); mg.addColorStop(1, 'rgba(255,255,255,0)'); mx.fillStyle = mg; mx.fillRect(0, 0, 64, 64);
    const markTex = new THREE.CanvasTexture(mc);
    this.items = SPOTS.map((sp) => {
      const o = new THREE.Group(); o.position.set(sp.x, sp.y ?? 0, sp.z);
      const m = new THREE.Mesh(geo[sp.kind], mat[sp.kind]); m.position.y = sp.kind === 'wood' ? 0.1 : 0.08; m.castShadow = true; o.add(m);
      if (sp.kind === 'wood') { const m2 = m.clone(); m2.position.set(0.05, 0.27, 0.12); m2.rotation.y = 0.3; o.add(m2); }
      const mk = new THREE.Sprite(new THREE.SpriteMaterial({ map: markTex, color: sp.story ? 0xffd400 : 0xbfe3ff, depthWrite: false, transparent: true, opacity: 0.8 }));
      mk.scale.setScalar(0.7); mk.position.y = 0.9; o.add(mk); o.userData.mark = mk;
      g.add(o);
      return { ...sp, obj: o };
    });
    this.refresh();
  }

  available(it) {
    if (this.taken[it.id]) return false;
    if (it.story === 'camera') return !!this.flags.wantCamera;
    if (it.story === 'bag') return !!this.flags.wantBag;
    if (it.story === 'note') return !!this.flags.wantNote;
    return true;
  }
  refresh() {
    for (const it of this.items) it.obj.visible = this.available(it);
    const b = !!this.flags.burned;
    this.wagonBody.material = b ? this.mBurnt : this.mRust;
  }

  // новый игровой день: дрова и лом снова лежат
  newDay(d) {
    if (this.day === d) return;
    this.day = d;
    for (const it of this.items) if (it.daily) delete this.taken[it.id];
    this.refresh(); this.save();
  }

  // --- что рядом и что можно сделать ---
  nearest() {
    const p = this.game.p;
    if (this.game.mode !== 'walk' || this.game.carrier) return null;
    let best = null, bd = 1.9;
    for (const it of this.items) {
      if (!this.available(it)) continue;
      const d = Math.hypot(p.x - it.x, p.z - it.z);
      if (d < bd && Math.abs(p.y - (it.y ?? 0)) < 1.6) { bd = d; best = { type: 'item', it }; }
    }
    if (best) return best;
    const dB = Math.hypot(p.x - BARREL.x, p.z - BARREL.z);
    if (dB < 2 && p.y < 1) return { type: 'fire' };
    const dD = Math.hypot(p.x - (CAMP.x + 3), p.z - (CAMP.z + 2.2));
    if (dD < 2.2 && p.y < 1 && !this.flags.burned) return { type: 'sleep' };
    const dP = Math.hypot(p.x - POLE.x, p.z - POLE.z);
    if (dP < 2.4) return { type: 'pole' };
    return null;
  }
  prompt(n) {
    const T = this.game.touch, E = T ? TR('Кнопка «Взять»') : 'E';
    if (!n) return '';
    if (n.type === 'item') return TR`${E} — подобрать ${NAMES[n.it.kind]}`;
    if (n.type === 'fire') return this.wood > 0 ? TR`${E} — ${this.fuel > 0 ? TR('подбросить дров') : TR('разжечь огонь')} (дров: ${this.wood})` : this.fuel > 0 ? TR('Огонь горит. Дрова — у лесополосы за вагоном') : TR('Чтобы разжечь огонь, нужны дрова — они у лесополосы');
    if (n.type === 'sleep') return TR`${E} — лечь спать в вагоне до утра`;
    if (n.type === 'pole') return TR`${E} — рассмотреть надпись на столбе`;
    return '';
  }
  interact() {
    const n = this.nearest();
    if (!n) return false;
    const F = this.flags;
    if (n.type === 'item') {
      const it = n.it;
      this.taken[it.id] = true;
      if (it.kind === 'wood') { this.wood++; F.woodTotal = (F.woodTotal || 0) + 1; this.ui.toast(TR`Дрова: ${this.wood}`, 'good'); }
      else if (it.kind === 'scrap') { this.scrap++; F.scrapTotal = (F.scrapTotal || 0) + 1; this.ui.toast(TR`Металлолом: ${this.scrap}. Сдать можно в любом ларьке`, 'good'); }
      else { F[it.kind] = true; this.ui.toast(TR`Подобрал ${NAMES[it.kind]}`, 'good'); }
      this.audio.tone && this.audio.tone(620, 0.1, 0.08, 'triangle');
      this.refresh(); this.save();
      return true;
    }
    if (n.type === 'fire') {
      if (this.wood <= 0) { this.audio.denied && this.audio.denied(); this.ui.toast(TR('Нет дров'), 'bad'); return true; }
      this.wood--; this.fuel = Math.min(600, this.fuel + 180);
      if (!F.fire) F.fire = true;
      this.ui.toast(this.fuel > 180 ? TR('Подбросил дров') : TR('Огонь разгорается'), 'good');
      this.audio.tone && this.audio.tone(180, 0.4, 0.06, 'sawtooth');
      this.save(); return true;
    }
    if (n.type === 'sleep') { this.sleep(); return true; }
    if (n.type === 'pole') {
      F.pole = true; this.save();
      this.ui.toast(TR('На бетоне выцарапано: «ЛЁХА, 2006»'), 'warn');
      return true;
    }
    return false;
  }

  sleep() {
    const c = this.game.clock, h = c.hour;
    if (h > 6 && h < 17) { this.ui.toast(TR('Днём не уснуть: холодно и светло. Ложись вечером'), 'warn'); return; }
    if (this.fuel <= 0 && this.warmth < 40) { this.ui.toast(TR('Без огня ночью замёрзнешь. Сначала разожги бочку'), 'bad'); return; }
    this.fade(() => {
      if (h >= 12) { c.day++; if (this.game.newDay) this.game.newDay(c.day); }
      c.min = 6 * 60 + 40;
      this.fuel = 0; this.warmth = Math.max(45, this.warmth); this.food = Math.max(5, this.food - 20);
      this.flags.slept = true; this.save();
      this.ui.toast(TR('Утро. Бочка прогорела, в вагоне иней'), 'warn');
    });
  }
  // затемнение экрана: на время сна и сюжетных переездов
  fade(mid, hold = 1200) {
    let el = document.getElementById('kFade');
    if (!el) { el = document.createElement('div'); el.id = 'kFade'; el.style.cssText = 'position:fixed;inset:0;background:#000;opacity:0;pointer-events:none;transition:opacity .9s;z-index:30'; document.body.appendChild(el); }
    el.style.opacity = '1';
    setTimeout(() => { mid(); setTimeout(() => { el.style.opacity = '0'; }, hold); }, 950);
  }

  warm(n) { this.warmth = clamp(this.warmth + n, 0, 100); }
  eat(n) { this.food = clamp(this.food + n, 0, 100); this.flags.ate = true; this.save(); }
  sellScrap() {
    if (this.scrap <= 0) return 0;
    const n = this.scrap, sum = n * 35;
    this.scrap = 0; this.game.money += sum; this.game.addLog(TR`Сдал металлолом: ${n} шт.`, sum);
    this.flags.sold = true; this.save();
    return sum;
  }

  // где тепло: у горящей бочки и в вагоне
  update(dt, { weather, story }) {
    const g = this.game, c = g.clock, p = g.p;
    this.newDay(c.day);
    // огонь
    if (this.fuel > 0) this.fuel = Math.max(0, this.fuel - dt);
    const lit = this.fuel > 0 && !this.flags.burned;
    const t = performance.now() / 1000;
    for (const s of this.flames) {
      s.visible = lit;
      if (lit) { const k = 0.8 + Math.sin(t * 9 + s.userData.ph) * 0.2 + Math.random() * 0.15; s.scale.set(0.55 * k, 0.9 * k, 1); s.position.y = 1.0 + Math.sin(t * 5 + s.userData.ph) * 0.08; }
    }
    this.fireLight.intensity = lit ? 9 + Math.sin(t * 13) * 1.5 + Math.random() * 1.5 : 0;
    this.candle.intensity = !this.flags.burned && c.dark > 0.5 ? 1.2 : 0;
    for (const it of this.items) if (it.obj.visible) it.obj.userData.mark.position.y = 0.9 + Math.sin(t * 2.4 + it.x) * 0.08;
    if (g.mode === 'dead') return;
    // тепло
    const riding = g.mode === 'hang' || g.mode === 'climb' ? g.attach && g.attach.train : g.carrier;
    let loss = 0.3 + (weather.snow || 0) * 0.35 + c.dark * 0.25 + (riding ? riding.v / 45 : 0);
    const inCamp = Math.abs(p.x - CAMP.x) < 9 && p.z > CAMP.z - 3 && p.z < CAMP.z + 4 && !this.flags.burned;
    const indoorProto = Math.abs(p.x - PX) < 60 && p.z > 9 && !!this.flags.bag; // центр: тепло и светло
    if (inCamp) loss *= 0.45;
    if (g.owned.has('jacket')) loss *= 0.55;
    if (g.owned.has('gloves') || g.owned.has('gloves2')) loss *= 0.9;
    const dF = Math.hypot(p.x - BARREL.x, p.z - BARREL.z);
    let gain = lit && dF < 5 ? 4.5 * (1 - dF / 6) + 1 : 0;
    if (indoorProto || (story && story.warmZone)) gain += 3;
    this.warmth = clamp(this.warmth + (gain - loss) * dt, 0, 100);
    this.food = clamp(this.food - 0.04 * dt, 0, 100);
    g.noRegen = this.warmth <= 0 || this.food <= 0;
    if (this.warmth <= 0) { g.damage(1.4 * dt, { cause: 'cold' }); g.warning = TR('Ты замерзаешь! Беги к огню или в тепло'); }
    else if (this.warmth < 18 && !g.warning) g.warning = TR('Холодно. Пальцы не слушаются — нужен огонь');
    if (this.food <= 0) { g.damage(0.5 * dt, { cause: 'hunger' }); if (!g.warning) g.warning = TR('Голод. Купи еды в ларьке на соседней станции'); }
    // холод и голод забирают хват
    if (this.warmth < 25) g.grip = Math.max(0, g.grip - (25 - this.warmth) * 0.03 * dt * 10);
    // подсказка у предмета
    const n = this.nearest();
    this.near = n;
    if (n && !g.prompt) g.prompt = this.prompt(n);
    if ((this.saveT = (this.saveT || 0) - dt) <= 0) { this.saveT = 5; this.save(); }
  }

  respawned() { this.warmth = Math.max(this.warmth, 60); this.food = Math.max(this.food, 35); this.save(); }
}

export const CAMP_POS = CAMP, BARREL_POS = BARREL, POLE_POS = POLE;
