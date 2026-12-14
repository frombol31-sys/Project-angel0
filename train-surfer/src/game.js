import * as THREE from 'three';
import {
  STATION_SPACING, PLATFORM_H, PLATFORM_HALF_W, WIRE_Y, GRAVITY, stationIndexAt, stationName, clamp,
} from './config.js';

export const CATS = [
  { id: 'hands', name: 'Руки' },
  { id: 'wear', name: 'Одежда' },
  { id: 'safe', name: 'Защита' },
  { id: 'tech', name: 'Техника' },
  { id: 'use', name: 'Расходники' },
];
export const ITEMS = [
  { id: 'chalk', cat: 'hands', icon: 'chalk', name: 'Магнезия', fx: 'Зона хвата ×1.5', desc: 'Мешочек с магнезией на поясе. Пальцы не скользят по мокрому поручню, поймать его проще: рука цепляется, даже если чуть промахнулась.', price: 120 },
  { id: 'gloves', cat: 'hands', icon: 'glove', name: 'Перчатки с грипом', fx: 'Хват −35% расхода', desc: 'Строительные перчатки с резиновым напылением. Висеть на поручне можно заметно дольше.', price: 150 },
  { id: 'gloves2', cat: 'hands', icon: 'glove2', name: 'Тактические перчатки', fx: 'Хват −60% расхода', desc: 'Кевлар и вставки на костяшках. Рывок при зацепе на ходу почти не отнимает хват.', price: 1400, req: 'gloves' },
  { id: 'hook', cat: 'hands', icon: 'hook', name: 'Крюк-карабин', fx: 'Рука длиннее на 0.6 м', desc: 'Альпинистский карабин на коротком стропе. Достаёшь до поручня, до которого рукой не дотянуться.', price: 700 },
  { id: 'sneakers', cat: 'wear', icon: 'shoe', name: 'Беговые кроссовки', fx: 'Бег 22 → 27 км/ч', desc: 'Лёгкие кроссовки с цепкой подошвой. Легче догнать трогающийся поезд и выровнять скорость перед зацепом.', price: 350 },
  { id: 'raincoat', cat: 'wear', icon: 'coat', name: 'Дождевик', fx: 'Дождь не снижает хват', desc: 'Жёлтый дождевик с капюшоном. Руки и рукава остаются сухими.', price: 300 },
  { id: 'pads', cat: 'wear', icon: 'pads', name: 'Наколенники и налокотники', fx: 'Урон от падения −40%', desc: 'Пластиковые щитки. Неудачный прыжок с поезда не ломает кости.', price: 400 },
  { id: 'boots', cat: 'safe', icon: 'boot', name: 'Диэлектрические боты', fx: 'Защита от дуги 45%', desc: 'Резиновые боты на 20 кВ. Если дуга пробьёт, ток пойдёт не через тебя целиком.', price: 450 },
  { id: 'suit', cat: 'safe', icon: 'suit', name: 'Диэлектрический комплект', fx: 'Защита от дуги 80%', desc: 'Перчатки, боты и коврик-накидка. Касание провода всё равно смертельно.', price: 2200, req: 'boots' },
  { id: 'helmet', cat: 'safe', icon: 'helmet', name: 'Каска', fx: 'Безопасный прыжок до 38 км/ч', desc: 'Строительная каска с подбородочным ремнём. Без неё прыгать можно максимум на 22 км/ч.', price: 550 },
  { id: 'camera', cat: 'tech', icon: 'cam', name: 'Экшн-камера', fx: 'Доход ×1.5', desc: 'Камера на шлем. Записи продаются — платят больше за каждый метр.', price: 900 },
  { id: 'camera2', cat: 'tech', icon: 'cam360', name: 'Камера 360° и стрим', fx: 'Доход ×2.2', desc: 'Прямой эфир с крыши. Зрители донатят, особенно за трюки.', price: 4000, req: 'camera' },
  { id: 'drink', cat: 'use', icon: 'can', name: 'Энергетик', fx: '+60 хвата', desc: 'Выпить прямо на ходу. Клавиша Q.', price: 40, consumable: true },
  { id: 'medkit', cat: 'use', icon: 'med', name: 'Аптечка', fx: '+50 здоровья', desc: 'Бинт, жгут и обезболивающее. Клавиша H.', price: 90, consumable: true },
];

const POS_MULT = { side: 1.0, coupler: 0.8, tail: 1.3, roof: 2.0 };
const GRIP_MULT = { side: 1.0, coupler: 0.55, tail: 0.85, roof: 0.35 };
const POS_NAME = { side: 'на поручне', coupler: 'на сцепке', tail: 'на хвосте', roof: 'на крыше' };

const tmp = { x: 0, y: 0, z: 0 };
const ga = new THREE.Vector3(), gb = new THREE.Vector3(), sh = new THREE.Vector3(), hp = new THREE.Vector3(), q = new THREE.Vector3(), cp = new THREE.Vector3();

// расстояние от точки до отрезка; ближайшая точка — в out
function segDist(p, a, b, out) {
  const abx = b.x - a.x, aby = b.y - a.y, abz = b.z - a.z;
  const l2 = abx * abx + aby * aby + abz * abz;
  const t = l2 > 0 ? clamp(((p.x - a.x) * abx + (p.y - a.y) * aby + (p.z - a.z) * abz) / l2, 0, 1) : 0;
  out.set(a.x + abx * t, a.y + aby * t, a.z + abz * t);
  return out.distanceTo(p);
}

export class Game {
  constructor({ world, trains, audio, weather, ui, model }) {
    Object.assign(this, { world, trains, audio, weather, ui, model });
    this.p = new THREE.Vector3(10, PLATFORM_H, 0);
    this.vel = new THREE.Vector3();     // скорость относительно «носителя»
    this.carrier = null;                // поезд, на крыше которого стоим
    this.mode = 'walk';                 // walk | hang | climb | dead
    this.onGround = true;
    this.crouch = false;
    this.yaw = 0;
    this.hp = 100;
    this.grip = 100;
    this.money = 0;
    this.owned = new Set();
    this.drinks = 1;
    this.medkits = 0;
    this.rideDist = 0;
    this.ridingTrain = null;
    this.best = { speed: 0, earned: 0 };
    this.clackDist = 0;
    this.arcT = 0;
    this.arcFx = 0;
    this.prompt = '';
    this.warning = '';
    this.rate = 0;
    this.hand = false; this.regrabT = 0; this.dropHand = false; this.reachMark = null;
    this.combo = 1; this.comboT = 0; this.selfieT = 0; this.selfieCd = 0; this.surfT = 0; this.passS = new Map();
    this.load();
    this.model.equip(this.owned);
  }

  // --- сохранение ---
  save() {
    try {
      localStorage.setItem('zaceper.save.v1', JSON.stringify({ money: Math.floor(this.money), owned: [...this.owned], drinks: this.drinks, medkits: this.medkits, best: this.best }));
    } catch (e) { /* нет хранилища */ }
  }
  load() {
    try {
      const s = JSON.parse(localStorage.getItem('zaceper.save.v1') || 'null');
      if (!s) return;
      this.money = s.money || 0; this.owned = new Set(s.owned || []);
      this.drinks = s.drinks ?? 1; this.medkits = s.medkits ?? 0; this.best = s.best || this.best;
    } catch (e) { /* ignore */ }
  }
  reset() {
    this.money = 0; this.owned = new Set(); this.drinks = 1; this.medkits = 0; this.best = { speed: 0, earned: 0 };
    this.model.equip(this.owned); this.save();
  }

  // --- характеристики от снаряжения ---
  get gripMul() { return this.owned.has('gloves2') ? 0.4 : this.owned.has('gloves') ? 0.65 : 1; }
  get arcProtect() { return this.owned.has('suit') ? 0.8 : this.owned.has('boots') ? 0.45 : 0; }
  get safeKmh() { return this.owned.has('helmet') ? 38 : 22; }
  get fallMul() { return this.owned.has('pads') ? 0.6 : 1; }
  get moneyMul() { return this.owned.has('camera2') ? 2.2 : this.owned.has('camera') ? 1.5 : 1; }
  get reach() { return this.owned.has('hook') ? 1.5 : 0.9; }
  get catchR() { return this.owned.has('chalk') ? 0.36 : 0.24; }
  get runSpeed() { return this.owned.has('sneakers') ? 7.5 : 6.2; }
  get rainGrip() { return this.owned.has('raincoat') ? 1 : 1 + 0.6 * this.weather.rain; }

  buy(id) {
    const it = ITEMS.find((i) => i.id === id);
    if (!it) return false;
    if (!it.consumable && this.owned.has(id)) return false;
    if (it.req && !this.owned.has(it.req)) { this.audio.denied(); this.ui.toast(`Сначала купи: ${ITEMS.find((i) => i.id === it.req).name}`, 'bad'); return false; }
    if (this.money < it.price) { this.audio.denied(); this.ui.toast('Не хватает денег', 'bad'); return false; }
    this.money -= it.price;
    if (it.id === 'drink') this.drinks++;
    else if (it.id === 'medkit') this.medkits++;
    else this.owned.add(id);
    this.model.equip(this.owned);
    this.audio.buy();
    this.ui.toast(`Куплено: ${it.name}`, 'good');
    this.save();
    return true;
  }

  useDrink() {
    if (this.drinks <= 0 || this.mode === 'dead') return;
    this.drinks--; this.grip = Math.min(100, this.grip + 60);
    this.audio.tone(500, 0.15, 0.12, 'triangle'); this.ui.toast('Энергетик: +60 хвата', 'good'); this.save();
  }
  useMedkit() {
    if (this.medkits <= 0 || this.mode === 'dead' || this.hp >= 100) return;
    this.medkits--; this.hp = Math.min(100, this.hp + 50);
    this.audio.tone(700, 0.2, 0.12, 'triangle'); this.ui.toast('Аптечка: +50 здоровья', 'good'); this.save();
  }

  worldVel(out) {
    out.copy(this.vel);
    if (this.mode === 'hang' || this.mode === 'climb') { out.set(this.attach.train.velX(), 0, 0); return out; }
    if (this.carrier) out.x += this.carrier.velX();
    return out;
  }

  damage(n, cause) {
    if (this.mode === 'dead') return;
    this.hp -= n;
    this.ui.hurt(Math.min(1, n / 50));
    if (this.hp <= 0) this.die(cause);
  }

  die(cause) {
    if (this.mode === 'dead') return;
    const vel = this.worldVel(new THREE.Vector3());
    const on = this.mode === 'hang' || this.mode === 'climb' ? this.attach.train : this.carrier;
    this.mode = 'dead';
    this.hp = 0;
    const lost = Math.floor(this.money * 0.3);
    this.money -= lost;
    this.carrier = null; this.attach = null; this.ridingTrain = null;
    this.combo = 1; this.comboT = 0;
    this.save();
    if (this.onDie) this.onDie(cause, lost, { vel, on });
    else this.ui.showDeath(cause, lost);
  }

  respawn() {
    const k = stationIndexAt(this.p.x);
    this.p.set(k * STATION_SPACING + 12, PLATFORM_H, 0);
    this.vel.set(0, 0, 0);
    this.hp = 100; this.grip = 100; this.mode = 'walk'; this.carrier = null; this.attach = null; this.crouch = false;
    this.ui.toast(`Ты на станции «${stationName(k)}»`);
  }

  trick(name, base) {
    const bonus = Math.round(base * this.combo * this.moneyMul);
    this.money += bonus;
    this.combo = Math.min(5, this.combo + 0.5);
    this.comboT = 20;
    this.audio.coin();
    this.ui.trick(name, bonus, this.combo);
    this.best.tricks = (this.best.tricks || 0) + 1;
  }

  updateTricks(dt, input, t, kind) {
    if (this.comboT > 0) { this.comboT -= dt; if (this.comboT <= 0) { this.combo = 1; } }
    this.selfieCd = Math.max(0, this.selfieCd - dt);
    if (!t) { this.selfieT = 0; this.surfT = 0; return; }
    const v = t.v * 3.6;
    // На волоске: встречный поезд проносится рядом
    for (const o of this.trains.trains) {
      if (o === t || o.track === t.track) continue;
      const s = (o.x - this.p.x) * o.dir, ps = this.passS.get(o.id);
      this.passS.set(o.id, s);
      if (ps != null && ps > 0 && s <= 0) {
        const lat = Math.abs(this.p.z - o.z);
        const rel = Math.abs(o.velX() - t.velX()) * 3.6;
        if (lat < 4.2 && rel > 60) { this.trick(lat < 2.6 ? 'На волоске!' : 'Встречный рядом', rel * (lat < 2.6 ? 2.2 : 1.2)); this.ui.shake = 1; }
      }
    }
    // Селфи на ходу (держи R)
    if (input.selfie && v > 30 && this.selfieCd <= 0) {
      this.selfieT += dt;
      this.warning = this.warning || `Селфи… держи руку (${Math.max(0, 1.6 - this.selfieT).toFixed(1)} с)`;
      if (this.selfieT >= 1.6) {
        this.selfieT = 0; this.selfieCd = 12;
        const danger = (kind === 'roof' ? 1.6 : kind === 'tail' ? 1.3 : 1) * (this.owned.has('camera2') ? 1.5 : 1);
        this.ui.photo();
        this.audio.tone(2400, 0.05, 0.15, 'square'); this.audio.burst({ dur: 0.08, f: 4000, vol: 0.2 });
        this.trick('Селфи на ' + Math.round(v) + ' км/ч', v * 1.2 * danger);
      }
    } else this.selfieT = 0;
    // Сёрфинг: стоять на крыше в полный рост
    if (kind === 'roof' && !this.crouch && v > 50) {
      this.surfT += dt;
      if (this.surfT > 3) { this.surfT = -2; this.trick('Сёрфинг на крыше', v * 2); }
    } else if (this.surfT > 0) this.surfT = 0; else this.surfT = Math.min(0, this.surfT + dt);
  }

  // --- поиск ближайшей точки зацепа ---
  findAttach() {
    let best = null, bd = 1e9;
    const bodyY = this.p.y + 1.0;
    const maxD = this.carrier ? 1.6 : 1.9;
    for (const t of this.trains.trains) {
      const head = t.x, tail = t.tailX();
      if (this.p.x < Math.min(head, tail) - 4 || this.p.x > Math.max(head, tail) + 4) continue;
      if (this.carrier && t !== this.carrier) continue;
      for (const pt of t.attachPoints()) {
        t.attachWorld(pt, tmp);
        const d = this.carrier
          ? Math.hypot(tmp.x - this.p.x, (tmp.z - this.p.z) * 0.6)
          : Math.hypot(tmp.x - this.p.x, tmp.y + 1.0 - bodyY, tmp.z - this.p.z);
        if (d < maxD && d < bd) { bd = d; best = { train: t, pt }; }
      }
    }
    return best;
  }

  interact() {
    if (this.mode === 'dead' || this.mode === 'hang') return;
    if (this.mode === 'walk' && !this.carrier && this.world.kioskNear(this.p)) this.ui.openShop();
  }

  // Ручной зацеп: кисть идёт от плеча по направлению взгляда. Поймал поручень — висишь.
  // Возвращает ближайший поручень для подсветки.
  reachFor(aim, input) {
    const shY = this.crouch ? 0.95 : 1.42;
    sh.set(this.p.x, this.p.y + shY, this.p.z);
    const reach = this.hand ? this.reach : this.reach * 0.35;
    hp.copy(sh).addScaledVector(aim, reach);
    let best = null, bd = 1e9;
    for (const t of this.trains.trains) {
      const lo = Math.min(t.x, t.tailX()) - 3, hi = Math.max(t.x, t.tailX()) + 3;
      if (this.p.x < lo || this.p.x > hi || Math.abs(this.p.z - t.z) > 6) continue;
      if (this.carrier && t !== this.carrier) continue;
      for (const pt of t.attachPoints()) {
        t.grabSeg(pt, ga, gb);
        if (Math.abs(ga.x - this.p.x) > 6) continue;
        // проверяем всю руку от плеча до кисти, а не только кончик
        let d = 1e9;
        for (let i = 2; i <= 6; i++) {
          q.copy(sh).lerp(hp, i / 6);
          const di = segDist(q, ga, gb, cp);
          if (di < d) { d = di; }
        }
        let mark = null;
        // прицел наведён на поручень, и он в пределах руки — тоже хватаем
        if (this.ray && this.hand) {
          const o = this.ray.origin, r = this.ray.dir;
          for (let i = 0; i <= 8; i++) {
            q.copy(ga).lerp(gb, i / 8);
            const tt = (q.x - o.x) * r.x + (q.y - o.y) * r.y + (q.z - o.z) * r.z;
            if (tt < 0) continue;
            const off = Math.hypot(o.x + r.x * tt - q.x, o.y + r.y * tt - q.y, o.z + r.z * tt - q.z);
            const far = q.distanceTo(sh) - this.reach - 0.1;
            const dr = Math.max(off, far);
            if (dr < d) { d = dr; mark = q.clone(); }
          }
        }
        if (d < bd) { bd = d; if (!mark) { segDist(hp, ga, gb, cp); mark = cp.clone(); } best = { train: t, pt, d, mark }; }
      }
    }
    this.reachMark = best && bd < 4 ? best : null;
    if (!best || !this.hand || this.regrabT > 0) return best;
    // с крыши можно спуститься к поручню: тянешься вниз, к краю вагона
    if (this.carrier) {
      const a = this.findAttach();
      if (a && aim.y < -0.35) this.catchHold(a.train, a.pt, 0);
      return best;
    }
    if (best.d < this.catchR) this.catchHold(best.train, best.pt, best.d);
    return best;
  }

  catchHold(train, pt) {
    const wv = this.worldVel(new THREE.Vector3());
    const rel = Math.abs(train.velX() - wv.x) * 3.6;
    const air = !this.onGround;
    if (rel > 60) { this.die({ cause: 'hit', train: train.type.name, speed: rel, obj: train }); return; }
    const gm = this.owned.has('gloves2') ? 0.35 : this.owned.has('gloves') ? 0.7 : 1;
    if (rel > 34) {
      // на такой разнице скоростей рука удерживает поручень не всегда
      if (Math.random() < (rel - 34) / 26 + 0.2) {
        this.damage(30, { cause: 'hit', train: train.type.name, speed: rel });
        if (this.mode === 'dead') return;
        this.ui.toast(`Руку вырвало на ${Math.round(rel)} км/ч!`, 'bad');
        this.audio.thud(0.6);
        this.vel.x += (train.velX() - wv.x) * 0.3;
        this.regrabT = 0.8; this.dropHand = true;
        return;
      }
    }
    if (rel > 12) {
      this.damage((rel - 12) * 0.7, { cause: 'hit', train: train.type.name, speed: rel });
      if (this.mode === 'dead') return;
      this.grip = Math.max(5, this.grip - (rel - 12) * 1.3 * gm);
      this.ui.shake = Math.min(1, rel / 40);
      this.audio.thud(Math.min(0.7, rel / 60));
    }
    this.attachTo(train, pt);
    if (rel > 8) this.trick((air ? 'Зацеп в прыжке' : 'Зацеп на ходу') + ` · ${Math.round(rel)} км/ч`, 20 + rel * (air ? 4.5 : 3));
    else if (air) this.trick('Зацеп в прыжке', 25);
  }

  attachTo(train, pt) {
    this.mode = 'hang';
    this.attach = { train, pt };
    this.carrier = null;
    this.vel.set(0, 0, 0);
    this.crouch = false;
    if (this.ridingTrain !== train) { this.ridingTrain = train; this.rideDist = 0; }
    this.audio.burst({ dur: 0.1, f: 1500, vol: 0.25 });
    if (!this.best.firstRide) { this.best.firstRide = true; this.ui.toast('Первый зацеп! Держись крепче.', 'good'); }
  }

  release() {
    if (this.mode !== 'hang') return;
    const t = this.attach.train, pt = this.attach.pt;
    this.mode = 'walk';
    const side = pt.side || (Math.random() < 0.5 ? -1 : 1);
    this.vel.set(t.velX(), 3.2, side * 2.6);
    this.carrier = null; this.attach = null; this.onGround = false;
    this.regrabT = 0.6; this.dropHand = true;
  }

  climb() {
    if (this.mode !== 'hang') return;
    this.mode = 'climb';
    this.climbT = 0;
    this.audio.burst({ dur: 0.2, f: 700, vol: 0.2 });
  }

  finishClimb() {
    const { train, pt } = this.attach;
    const c = train.cars[pt.car];
    const inward = pt.kind === 'side' ? Math.sign(c.off - pt.off) : -1;
    const off = pt.kind === 'side' ? pt.off + inward * 1.2 : c.off + c.len / 2 - 1.3;
    this.p.set(train.worldXFromOff(off), c.roofY, train.z + pt.side * 0.9);
    this.vel.set(0, 0, 0);
    this.carrier = train; this.onGround = true; this.mode = 'walk'; this.crouch = true; this.attach = null;
    this.ui.toast('Ты на крыше. Не вставай — над тобой 3000 вольт!', 'warn');
  }

  // Машина на крыше которой мы стоим/можем стоять
  roofUnder(x, z, y, prevY) {
    for (const t of this.trains.trains) {
      const lo = Math.min(t.x, t.tailX()) - 2, hi = Math.max(t.x, t.tailX()) + 2;
      if (x < lo || x > hi || Math.abs(z - t.z) > 1.8) continue;
      for (let i = 0; i < t.cars.length; i++) {
        const c = t.cars[i], cx = t.carCenterX(i);
        if (Math.abs(x - cx) > c.len / 2 - 0.15 || Math.abs(z - t.z) > c.halfW - 0.1) continue;
        if (prevY >= c.roofY - 0.3 && y <= c.roofY + 0.05) return { t, c, i };
      }
    }
    return null;
  }

  update(dt, input, camYaw, aim, ray) {
    this.prompt = ''; this.warning = ''; this.rate = 0;
    if (this.mode === 'dead') { this.reachMark = null; return; }
    this.hand = !!input.hand;
    this.regrabT = Math.max(0, this.regrabT - dt);
    this.aim = aim; this.ray = ray;
    const W = this.weather;

    if (this.mode === 'hang' || this.mode === 'climb') this.updateHang(dt, input);
    else this.updateWalk(dt, input, camYaw);
    if (this.mode === 'walk') this.reachFor(aim, input); else this.reachMark = null;
    if (this.mode === 'walk' && !this.prompt && this.reachMark && this.reachMark.d < 2.5) {
      this.prompt = this.hand
        ? (this.reachMark.d < this.catchR * 2.5 ? 'Ещё чуть-чуть — дотянись до поручня!' : 'Наведи руку на поручень')
        : (this.touch ? 'Нажми «Рука» и дотянись до поручня' : 'Держи ЛКМ и дотянись рукой до поручня');
    }

    // заработок
    const t = this.mode === 'hang' || this.mode === 'climb' ? this.attach?.train : this.carrier;
    if (t && this.mode !== 'dead') {
      const kind = this.mode === 'walk' ? 'roof' : this.attach.pt.kind;
      const v = t.v * 3.6;
      this.rideDist += t.v * dt;
      this.updateTricks(dt, input, t, kind);
      if (this.mode === 'dead') return;
      if (v > 10) {
        this.rate = v * 0.06 * t.type.mult * POS_MULT[kind] * this.moneyMul * this.combo;
        this.money += this.rate * dt;
        this.best.earned = (this.best.earned || 0) + this.rate * dt;
        if (v > this.best.speed) this.best.speed = v;
      }
      // звук стыков
      this.clackDist += t.v * dt;
      if (this.clackDist > 25) { this.clackDist -= 25; this.audio.clack(t.v, 0.45); }
      if (t.flags.arrived) {
        if (this.rideDist > 400) {
          const bonus = Math.round((50 + this.rideDist * 0.04) * t.type.mult * POS_MULT[kind] * this.moneyMul);
          this.money += bonus;
          this.audio.coin();
          this.ui.toast(`Доехал до «${stationName(stationIndexAt(t.x))}» ${POS_NAME[kind]}: +${bonus} ₽`, 'money');
          this.rideDist = 0;
          this.save();
        }
      }
      this.ridingTrain = t;
    } else {
      this.updateTricks(dt, input, null, null);
    }
    if (!t && this.mode === 'walk' && !this.carrier && this.onGround) {
      this.hp = Math.min(100, this.hp + 1.5 * dt);
    }
    if (!(this.mode === 'hang' || this.mode === 'climb') && !(this.carrier && this.carrier.v > 8 && this.crouch)) {
      this.grip = Math.min(100, this.grip + 12 * dt);
    }
    if (this.arcFx > 0) this.arcFx -= dt;
    if (Math.floor(performance.now() / 5000) !== this._saveTick) { this._saveTick = Math.floor(performance.now() / 5000); this.save(); }
  }

  updateHang(dt, input) {
    const { train, pt } = this.attach;
    train.attachWorld(pt, tmp);
    if (this.mode === 'climb') {
      this.climbT += dt;
      const c = train.cars[pt.car];
      this.p.set(tmp.x, tmp.y + (c.roofY - tmp.y) * Math.min(1, this.climbT / 1.1), tmp.z);
      if (this.climbT >= 1.1) this.finishClimb();
      return;
    }
    this.p.set(tmp.x, tmp.y, tmp.z);
    this.yaw = pt.side === 0 ? (train.dir > 0 ? -Math.PI / 2 : Math.PI / 2) : (pt.side > 0 ? Math.PI : 0);
    const v = train.v * 3.6;
    // хват
    let drain;
    if (train.v < 1) drain = -6;
    else drain = 0.8 * (1 + v / 80) * train.type.grip * GRIP_MULT[pt.kind] * this.gripMul * this.rainGrip * (this.selfieT > 0 ? 2.5 : 1);
    this.grip = clamp(this.grip - drain * dt, 0, 100);
    if (this.grip <= 0) {
      this.ui.toast('Руки соскользнули!', 'bad');
      this.release();
      return;
    }
    if (this.grip < 25) this.warning = 'Хват на исходе! Q — энергетик, Пробел — спрыгнуть';
    // платформа
    if (pt.side !== 0 && Math.abs(tmp.z) < PLATFORM_HALF_W + 0.35) {
      const inPl = this.world.inPlatformX(tmp.x);
      if (inPl && train.v > 1.4) {
        if (v > 15) { this.die({ cause: 'platform', speed: v, obj: train }); return; }
        this.damage(30 * dt, { cause: 'platform', speed: v });
        this.warning = 'Тебя трёт о платформу! Лезь наверх (F) или прыгай!';
      } else if (!inPl) {
        const k = stationIndexAt(tmp.x);
        const d = Math.abs(tmp.x - k * STATION_SPACING) - 170;
        if (d < 300 && (k * STATION_SPACING - tmp.x) * train.dir > 0 && train.v > 4) this.warning = 'Впереди платформа — ты висишь с её стороны!';
      }
    }
    if (input.jump) this.release();
    else if (!input.hand) { this.release(); this.ui.toast('Отпустил поручень', ''); }
    else if (input.climb) this.climb();
    this.prompt = this.touch ? 'Отпусти «Рука» — спрыгнуть · Наверх — на крышу' : 'Отпусти ЛКМ или Пробел — спрыгнуть · F — залезть на крышу';
  }

  updateWalk(dt, input, camYaw) {
    const W = this.weather;
    const prevY = this.p.y;
    // перенос носителем
    if (this.carrier) {
      this.p.x += this.carrier.velX() * dt;
      const sup = this.roofUnder(this.p.x, this.p.z, this.p.y, this.p.y + 0.01);
      if (!sup || sup.t !== this.carrier) {
        this.leftRoof = { t: this.carrier, i: this.roofCar };
        this.vel.x += this.carrier.velX();
        this.carrier = null; this.onGround = false;
      }
    }
    // ввод
    let fwd = (input.f ? 1 : 0) - (input.b ? 1 : 0) + (input.jy || 0), str = (input.r ? 1 : 0) - (input.l ? 1 : 0) + (input.jx || 0);
    const mag = Math.min(1, Math.hypot(fwd, str));
    if (mag < 0.15) { fwd = 0; str = 0; }
    let mx = 0, mz = 0;
    if (fwd || str) {
      const s = Math.sin(camYaw), c = Math.cos(camYaw);
      mx = -s * fwd + c * str; mz = -c * fwd - s * str;
      const l = Math.hypot(mx, mz); mx /= l; mz /= l;
      this.yaw = Math.atan2(mx, mz);
    }
    const speed = this.crouch ? 1.7 : input.run ? this.runSpeed : 3.3;
    if (this.hand && !this.carrier) this.yaw = camYaw + Math.PI;
    const acc = this.onGround ? 28 : 3;
    const tvx = mx * speed * mag, tvz = mz * speed * mag;
    // при управлении в воздухе меняем только относительную составляющую
    if (this.onGround || fwd || str) {
      const k = Math.min(1, acc * dt / Math.max(0.001, speed));
      if (this.onGround) { this.vel.x += (tvx - this.vel.x) * Math.min(1, acc * dt * 0.35); this.vel.z += (tvz - this.vel.z) * Math.min(1, acc * dt * 0.35); }
      else { this.vel.x += tvx * k * 0.5 * dt * 10; this.vel.z += tvz * k * 0.5 * dt * 10; }
    }
    // ветер на крыше
    if (this.carrier && this.carrier.v > 8) {
      const v = this.carrier.v * 3.6;
      if (!this.crouch || this.grip <= 0) {
        const a = Math.pow(Math.max(0, v - 30) / 50, 2) * (this.crouch ? 2.5 : 5.5);
        this.vel.x -= this.carrier.dir * a * dt;
        if (!this.crouch) { this.vel.z += (Math.random() - 0.5) * a * 0.6 * dt; }
        if (a > 2) this.warning = this.warning || 'Встречный ветер сносит! Пригнись (C)';
      } else {
        this.grip = clamp(this.grip - 0.8 * (1 + v / 80) * this.carrier.type.grip * GRIP_MULT.roof * this.gripMul * this.rainGrip * dt, 0, 100);
        if (this.grip <= 0) this.ui.toast('Хват кончился — тебя сдувает!', 'bad');
      }
    }
    if (input.jump && this.onGround) { this.vel.y = this.crouch ? 4.2 : 5.6; this.onGround = false; this.audio.burst({ dur: 0.08, f: 400, vol: 0.12 }); }
    this.vel.y -= GRAVITY * dt;
    this.p.x += this.vel.x * dt; this.p.y += this.vel.y * dt; this.p.z += this.vel.z * dt;
    this.p.z = clamp(this.p.z, -140, 140);

    // приземление на крышу
    if (!this.carrier) {
      const sup = this.roofUnder(this.p.x, this.p.z, this.p.y, prevY);
      if (sup && this.vel.y <= 0) {
        const rvx = this.vel.x - sup.t.velX();
        const impact = Math.hypot(rvx, this.vel.z) * 3.6;
        this.carrier = sup.t; this.p.y = sup.c.roofY; this.vel.x = rvx;
        this.landed(impact, -this.vel.y, { cause: 'fall', speed: impact });
        this.vel.y = 0; this.onGround = true;
        if (this.ridingTrain !== sup.t) { this.ridingTrain = sup.t; this.rideDist = 0; }
        if (this.mode !== 'dead' && this.leftRoof && this.leftRoof.t === sup.t && this.leftRoof.i !== sup.i && sup.t.v > 8) this.trick('Прыжок через вагон', 60 + sup.t.v * 3.6 * 1.5);
        this.leftRoof = null; this.roofCar = sup.i;
      }
    } else {
      const sup = this.roofUnder(this.p.x, this.p.z, this.p.y, prevY + 0.4);
      if (sup && sup.t === this.carrier) { this.roofCar = sup.i; this.p.y = sup.c.roofY; if (this.vel.y < 0) this.vel.y = 0; this.onGround = true; }
      else { this.leftRoof = { t: this.carrier, i: this.roofCar }; this.vel.x += this.carrier.velX(); this.carrier = null; this.onGround = false; }
    }
    // земля
    if (!this.carrier) {
      const h = this.world.heightAt(this.p.x, this.p.z);
      if (this.p.y <= h) {
        if (!this.onGround) this.landed(Math.hypot(this.vel.x, this.vel.z) * 3.6, -this.vel.y, { cause: 'fall', speed: Math.hypot(this.vel.x, this.vel.z) * 3.6 });
        if (this.mode === 'dead') return;
        if (h - prevY > 0.55 && this.onGround) {
          // слишком высокая ступень — упираемся
          this.p.x -= this.vel.x * dt; this.p.z -= this.vel.z * dt;
          const h2 = this.world.heightAt(this.p.x, this.p.z);
          this.p.y = Math.max(h2, prevY);
        } else this.p.y = h;
        this.vel.y = 0; this.onGround = true;
        // трение после жёсткой посадки
        this.vel.x *= Math.max(0, 1 - 6 * dt); this.vel.z *= Math.max(0, 1 - 6 * dt);
      } else if (this.p.y > h + 0.05 && this.onGround && !this.carrier) {
        if (this.p.y - h < 0.5 && this.vel.y <= 0) this.p.y = h; else this.onGround = false;
      }
    }
    // столкновения с вагонами
    for (const t of this.trains.trains) {
      if (Math.abs(this.p.z - t.z) > 2.2) continue;
      const lo = Math.min(t.x, t.tailX()) - 1, hi = Math.max(t.x, t.tailX()) + 1;
      if (this.p.x < lo || this.p.x > hi) continue;
      for (let i = 0; i < t.cars.length; i++) {
        const c = t.cars[i];
        if (this.carrier === t && this.p.y >= c.roofY - 0.35) continue;
        if (this.p.y >= c.roofY - 0.05) continue;
        const cx = t.carCenterX(i);
        const r = 0.32;
        const px = c.len / 2 + r - Math.abs(this.p.x - cx), pz = c.halfW + r - Math.abs(this.p.z - t.z);
        if (px <= 0 || pz <= 0) continue;
        const wv = this.worldVel(new THREE.Vector3());
        if (Math.abs(t.velX() - wv.x) > 2.2) { this.die({ cause: 'hit', train: t.type.name, speed: t.v * 3.6, obj: t }); return; }
        if (pz < px) this.p.z += Math.sign(this.p.z - t.z) * pz; else { this.p.x += Math.sign(this.p.x - cx) * px; this.vel.x = t.velX() - (this.carrier ? this.carrier.velX() : 0); }
      }
    }
    // статика (киоск, колонны, здание)
    for (const b of this.world.staticBoxes(this.p.x)) {
      if (this.p.y > b.maxY || this.p.y + 1.7 < b.minY) continue;
      const r = 0.3;
      const ox = Math.min(this.p.x + r - b.minX, b.maxX - (this.p.x - r));
      const oz = Math.min(this.p.z + r - b.minZ, b.maxZ - (this.p.z - r));
      if (ox <= 0 || oz <= 0) continue;
      if (ox < oz) this.p.x += (this.p.x < (b.minX + b.maxX) / 2 ? -ox : ox);
      else this.p.z += (this.p.z < (b.minZ + b.maxZ) / 2 ? -oz : oz);
    }

    // опасности на крыше
    if (this.carrier && this.onGround) this.roofHazards(dt);

    // подсказки
    if (this.world.kioskNear(this.p) && !this.carrier) this.prompt = this.touch ? 'Магазин — кнопка «Ларёк»' : 'E — магазин снаряжения «Снаряга»';
    if (input.crouchToggle) this.crouch = !this.crouch;
  }

  landed(hsKmh, vs, cause) {
    const dmg = (Math.max(0, hsKmh - this.safeKmh) * 3.2 + Math.max(0, vs - 8.5) * 12) * this.fallMul;
    if (dmg > 2) {
      this.audio.thud(Math.min(1, dmg / 60));
      this.damage(dmg, cause);
      if (this.mode !== 'dead' && dmg > 10) this.ui.toast(`Жёсткое падение на ${Math.round(hsKmh)} км/ч: −${Math.round(dmg)} HP`, 'bad');
    } else if (vs > 4) this.audio.thud(0.25);
  }

  roofHazards(dt) {
    const t = this.carrier;
    const headTop = this.p.y + (this.crouch ? 1.05 : 1.8);
    const dz = this.p.z - t.z;
    const d = Math.hypot(dz, WIRE_Y - headTop);
    this.wireDist = d;
    // токоприёмник
    for (let i = 0; i < t.cars.length; i++) {
      for (const px of t.cars[i].panto) {
        const wx = t.carCenterX(i) + t.dir * px;
        if (Math.abs(this.p.x - wx) < 1.3 && Math.abs(dz) < 1.15) { this.arc(); this.die({ cause: 'pantograph', obj: t }); return; }
        if (Math.abs(this.p.x - wx) < 6 && Math.abs(dz) < 1.6) this.warning = 'Токоприёмник! Не подходи — убьёт током';
      }
    }
    if (d < 0.35) { this.arc(); this.die({ cause: 'shock', direct: true, obj: t }); return; }
    const R = 0.92 + this.weather.wet * 0.38;
    if (d < R) {
      this.warning = this.weather.wet > 0.3 ? 'Мокро! Дуга может пробить — отползи к краю крыши' : 'Слишком близко к контактному проводу!';
      this.arcT += dt;
      const p = (0.55 + this.weather.rain * 0.6) * (1 - this.arcProtect);
      if (this.arcT > 0.25 && Math.random() < p * dt) {
        this.arcT = 0;
        this.arc();
        this.damage(65 * (1 - this.arcProtect * 0.6), { cause: 'shock', obj: t });
        if (this.mode !== 'dead') this.ui.toast('Тебя ударило дугой!', 'bad');
      }
    } else this.arcT = 0;
    if (!this.crouch && d < 1.2) this.warning = 'ВСТАНЕШЬ — СГОРИШЬ. Пригнись (C)!';
  }

  arc() {
    this.arcFx = 0.5;
    this.audio.zap();
    this.ui.flash();
  }
}
