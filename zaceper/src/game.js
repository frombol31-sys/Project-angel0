import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import {
  STATION_SPACING, PLATFORM_H, PLATFORM_HALF_W, WIRE_Y, GRAVITY, stationIndexAt, stationName, clamp,
} from './config.js';
import { GameClock, makeTasks, doneLine } from './clock.js';

export const CATS = [
  { id: 'hands', name: TR('Руки') },
  { id: 'wear', name: TR('Одежда') },
  { id: 'safe', name: TR('Защита') },
  { id: 'tech', name: TR('Техника') },
  { id: 'use', name: TR('Расходники') },
];
export const ITEMS = [
  { id: 'chalk', cat: 'hands', icon: 'chalk', name: TR('Магнезия'), fx: TR('Зона хвата ×1.5'), desc: TR('Мешочек с магнезией на поясе. Пальцы не скользят по мокрому поручню, поймать его проще: рука цепляется, даже если чуть промахнулась.'), price: 120 },
  { id: 'gloves', cat: 'hands', icon: 'glove', name: TR('Перчатки с грипом'), fx: TR('Хват −35% расхода'), desc: TR('Строительные перчатки с резиновым напылением. Висеть на поручне можно заметно дольше.'), price: 150 },
  { id: 'gloves2', cat: 'hands', icon: 'glove2', name: TR('Тактические перчатки'), fx: TR('Хват −60% расхода'), desc: TR('Кевлар и вставки на костяшках. Рывок при зацепе на ходу почти не отнимает хват.'), price: 1400, req: 'gloves' },
  { id: 'hook', cat: 'hands', icon: 'hook', name: TR('Крюк-карабин'), fx: TR('Рука длиннее на 0.6 м'), desc: TR('Альпинистский карабин на коротком стропе. Достаёшь до поручня, до которого рукой не дотянуться.'), price: 700 },
  { id: 'sneakers', cat: 'wear', icon: 'shoe', name: TR('Беговые кроссовки'), fx: TR('Бег 22 → 27 км/ч'), desc: TR('Лёгкие кроссовки с цепкой подошвой. Легче догнать трогающийся поезд и выровнять скорость перед зацепом.'), price: 350 },
  { id: 'raincoat', cat: 'wear', icon: 'coat', name: TR('Дождевик'), fx: TR('Дождь не снижает хват'), desc: TR('Жёлтый дождевик с капюшоном. Руки и рукава остаются сухими.'), price: 300 },
  { id: 'pads', cat: 'wear', icon: 'pads', name: TR('Наколенники и налокотники'), fx: TR('Урон от падения −40%'), desc: TR('Пластиковые щитки. Неудачный прыжок с поезда не ломает кости.'), price: 400 },
  { id: 'boots', cat: 'safe', icon: 'boot', name: TR('Диэлектрические боты'), fx: TR('Защита от дуги 45%'), desc: TR('Резиновые боты на 20 кВ. Если дуга пробьёт, ток пойдёт не через тебя целиком.'), price: 450 },
  { id: 'suit', cat: 'safe', icon: 'suit', name: TR('Диэлектрический комплект'), fx: TR('Защита от дуги 80%'), desc: TR('Перчатки, боты и коврик-накидка. Касание провода всё равно смертельно.'), price: 2200, req: 'boots' },
  { id: 'helmet', cat: 'safe', icon: 'helmet', name: TR('Каска'), fx: TR('Безопасный прыжок до 38 км/ч'), desc: TR('Строительная каска с подбородочным ремнём. Без неё прыгать можно максимум на 22 км/ч.'), price: 550 },
  { id: 'camera', cat: 'tech', icon: 'cam', name: TR('Экшн-камера'), fx: TR('Доход ×1.5'), desc: TR('Камера на шлем. Записи продаются — платят больше за каждый метр.'), price: 900 },
  { id: 'camera2', cat: 'tech', icon: 'cam360', name: TR('Камера 360° и стрим'), fx: TR('Доход ×2.2'), desc: TR('Прямой эфир с крыши. Зрители донатят, особенно за трюки.'), price: 4000, req: 'camera' },
  { id: 'drink', cat: 'use', icon: 'can', name: TR('Энергетик'), fx: TR('+60 хвата'), desc: TR('Выпить прямо на ходу. Клавиша Q.'), price: 40, consumable: true },
  { id: 'medkit', cat: 'use', icon: 'med', name: TR('Аптечка'), fx: TR('+50 здоровья'), desc: TR('Бинт, жгут и обезболивающее. Клавиша H.'), price: 90, consumable: true },
];

const POS_MULT = { side: 1.0, coupler: 0.8, tail: 1.3, roof: 2.0 };
const GRIP_MULT = { side: 1.0, coupler: 0.55, tail: 0.85, roof: 0.35 };
const POS_NAME = { side: TR('на поручне'), coupler: TR('на сцепке'), tail: TR('на хвосте'), roof: TR('на крыше') };

const tmp = { x: 0, y: 0, z: 0 };
const ga = new THREE.Vector3(), gb = new THREE.Vector3(), sh = new THREE.Vector3(), hp = new THREE.Vector3(), q = new THREE.Vector3(), cp = new THREE.Vector3();
const cv = new THREE.Vector3();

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
    this.hand = false; this.hands = [null, null]; this.hangY = 1; this.handTargets = [null, null]; this.regrabT = 0; this.dropHand = false; this.reachMark = null;
    this.combo = 1; this.comboT = 0; this.selfieT = 0; this.selfieCd = 0; this.surfT = 0; this.passS = new Map();
    this.clock = new GameClock();
    this.clock.onNewDay = (d) => this.newDay(d);
    this.log = [];
    this.today = this.freshDay();
    this.tasks = null;
    this.rideEarn = 0; this.rideName = '';
    this.battery = 100;
    this.phoneOpen = false;
    this.load();
    if (!this.tasks || this.tasks.day !== this.clock.day) this.tasks = makeTasks(this.clock.day);
    this.model.equip(this.owned);
  }

  // --- день, журнал, задания ---
  freshDay() { return { earned: 0, tricks: 0, roof: 0, speed: 0, ride: {}, stations: [], night: 0, climb: 0 }; }
  addLog(text, amount) {
    this.log.unshift({ t: `${this.clock.weekdayShort} ${this.clock.time}`, text, amount: Math.round(amount) });
    if (this.log.length > 40) this.log.length = 40;
    if (amount > 0) this.today.earned += 0; // доход за день считается отдельно
  }
  earn(amount, text) {
    this.money += amount;
    this.today.earned += amount;
    if (text) this.addLog(text, amount);
  }
  flushRide() {
    if (this.rideEarn >= 1) this.addLog(TR`Поездка: «${this.rideName}»`, this.rideEarn);
    this.rideEarn = 0;
  }
  newDay(d) {
    this.flushRide();
    this.today = this.freshDay();
    this.tasks = makeTasks(d);
    this.ui.toast(TR`День ${d} · ${this.clock.weekday}. Лёха прислал задания — открой телефон (Tab)`, 'warn');
    if (this.onMessage) this.onMessage();
    this.save();
  }
  taskProgress(task) {
    const T = this.today;
    switch (task.id) {
      case 'earn': return T.earned;
      case 'tricks': return T.tricks;
      case 'roof': return T.roof;
      case 'speed': return T.speed;
      case 'sapsan': return T.ride.sapsan || 0;
      case 'lastochka': return T.ride.lastochka || 0;
      case 'freight': return T.ride.freight || 0;
      case 'stations': return T.stations.length;
      case 'night': return T.night;
      case 'climb': return T.climb;
      default: return 0;
    }
  }
  checkTasks() {
    if (!this.tasks) return;
    for (const task of this.tasks.list) {
      if (task.done) continue;
      task.prog = Math.min(task.goal, this.taskProgress(task));
      if (task.prog >= task.goal) {
        task.done = true; task.doneLine = doneLine();
        this.money += task.reward;
        this.addLog(TR`Задание: ${task.text}`, task.reward);
        this.audio.coin();
        this.ui.toast(TR`Задание выполнено: ${task.text} · +${task.reward} ₽`, 'money');
        if (this.onMessage) this.onMessage();
        this.save();
      }
    }
  }

  // --- сохранение ---
  save() {
    try {
      localStorage.setItem('zaceper.save.v1', JSON.stringify({
        money: Math.floor(this.money), owned: [...this.owned], drinks: this.drinks, medkits: this.medkits, best: this.best,
        clock: this.clock.dump(), today: this.today, tasks: this.tasks, log: this.log, battery: Math.round(this.battery),
      }));
    } catch (e) { /* нет хранилища */ }
  }
  load() {
    try {
      const s = JSON.parse(localStorage.getItem('zaceper.save.v1') || 'null');
      if (!s) return;
      this.money = s.money || 0; this.owned = new Set(s.owned || []);
      this.drinks = s.drinks ?? 1; this.medkits = s.medkits ?? 0; this.best = s.best || this.best;
      this.clock.load(s.clock);
      if (s.today) this.today = Object.assign(this.freshDay(), s.today);
      if (s.tasks) this.tasks = s.tasks;
      if (s.log) this.log = s.log;
      if (s.battery != null) this.battery = s.battery;
    } catch (e) { /* ignore */ }
  }
  reset() {
    this.money = 0; this.owned = new Set(); this.drinks = 1; this.medkits = 0; this.best = { speed: 0, earned: 0 };
    this.clock = Object.assign(new GameClock(), { onNewDay: (d) => this.newDay(d) });
    this.today = this.freshDay(); this.tasks = makeTasks(1); this.log = []; this.battery = 100;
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
    if (it.req && !this.owned.has(it.req)) { this.audio.denied(); this.ui.toast(TR`Сначала купи: ${ITEMS.find((i) => i.id === it.req).name}`, 'bad'); return false; }
    if (this.money < it.price) { this.audio.denied(); this.ui.toast(TR('Не хватает денег'), 'bad'); return false; }
    this.money -= it.price;
    this.addLog(TR`Покупка: ${it.name}`, -it.price);
    if (it.id === 'drink') this.drinks++;
    else if (it.id === 'medkit') this.medkits++;
    else this.owned.add(id);
    this.model.equip(this.owned);
    this.audio.buy();
    this.ui.toast(TR`Куплено: ${it.name}`, 'good');
    this.save();
    return true;
  }

  useDrink() {
    if (this.drinks <= 0 || this.mode === 'dead') return;
    this.drinks--; this.grip = Math.min(100, this.grip + 60);
    this.audio.tone(500, 0.15, 0.12, 'triangle'); this.ui.toast(TR('Энергетик: +60 хвата'), 'good'); this.save();
  }
  useMedkit() {
    if (this.medkits <= 0 || this.mode === 'dead' || this.hp >= 100) return;
    this.medkits--; this.hp = Math.min(100, this.hp + 50);
    this.audio.tone(700, 0.2, 0.12, 'triangle'); this.ui.toast(TR('Аптечка: +50 здоровья'), 'good'); this.save();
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
    const lost = Math.floor(this.money * 0.1);
    this.money -= lost;
    this.flushRide();
    if (lost > 0) this.addLog(TR('Лечение и штраф'), -lost);
    this.carrier = null; this.attach = null; this.ridingTrain = null; this.hands = [null, null];
    this.combo = 1; this.comboT = 0;
    this.save();
    if (this.onDie) this.onDie(cause, lost, { vel, on });
    else this.ui.showDeath(cause, lost);
  }

  respawn() {
    const k = stationIndexAt(this.p.x);
    this.p.set(k * STATION_SPACING + 12, PLATFORM_H, 0);
    this.vel.set(0, 0, 0);
    this.hp = 100; this.grip = 100; this.mode = 'walk'; this.carrier = null; this.attach = null; this.crouch = false; this.hands = [null, null];
    this.ui.toast(TR`Ты на станции «${stationName(k)}»`);
  }

  trick(name, base) {
    const bonus = Math.round(base * this.combo * this.moneyMul);
    this.earn(bonus, TR`Трюк: ${name}`);
    this.today.tricks++;
    if (name === TR('Залез на крышу') && this.attach && this.attach.train.v > 3) this.today.climb = 1;
    this.combo = Math.min(5, this.combo + 0.5);
    this.comboT = 20;
    this.audio.coin();
    this.ui.trick(name, bonus, this.combo);
    this.best.tricks = (this.best.tricks || 0) + 1;
    if (this.onTrick) this.onTrick(name);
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
        if (lat < 4.2 && rel > 60) { this.trick(lat < 2.6 ? TR('На волоске!') : TR('Встречный рядом'), rel * (lat < 2.6 ? 2.2 : 1.2)); this.ui.shake = 1; }
      }
    }
    // Селфи на ходу (держи R)
    if (input.selfie && v > 30 && this.selfieCd <= 0) {
      this.selfieT += dt;
      this.warning = this.warning || TR`Селфи… держи руку (${Math.max(0, 1.6 - this.selfieT).toFixed(1)} с)`;
      if (this.selfieT >= 1.6) {
        this.selfieT = 0; this.selfieCd = 12;
        const danger = (kind === 'roof' ? 1.6 : kind === 'tail' ? 1.3 : 1) * (this.owned.has('camera2') ? 1.5 : 1);
        this.ui.photo();
        this.audio.tone(2400, 0.05, 0.15, 'square'); this.audio.burst({ dur: 0.08, f: 4000, vol: 0.2 });
        this.trick(TR('Селфи на ') + Math.round(v) + TR(' км/ч'), v * 1.2 * danger);
      }
    } else this.selfieT = 0;
    // Сёрфинг: стоять на крыше в полный рост
    if (kind === 'roof' && !this.crouch && v > 50) {
      this.surfT += dt;
      if (this.surfT > 3) { this.surfT = -2; this.trick(TR('Сёрфинг на крыше'), v * 2); }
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

  // --- руки ---
  // Хват хранится в координатах поезда: смещение вдоль состава, высота, сдвиг поперёк
  makeHold(train, pt, kind, point) {
    const h = { train, pt, kind, off: train.offFromWorldX(point.x), y: point.y, dz: point.z - train.z };
    if (kind === 'rail') { h.off = pt.off; train.grabSeg(pt, ga, gb); h.dz = ga.z - train.z; h.y = clamp(point.y, ga.y, gb.y); }
    if (kind === 'bar') { h.off = pt.off; h.y = 1.35; h.dz = clamp(point.z - train.z, -0.5, 0.5); }
    return h;
  }
  holdWorld(h, out) { return out.set(h.train.worldXFromOff(h.off), h.y, h.train.z + h.dz); }
  get holdCount() { return (this.hands[0] ? 1 : 0) + (this.hands[1] ? 1 : 0); }

  // Перебор того, до чего может дотянуться рука: поручни, ручки на торцах, края крыши (только вися)
  probe(shoulder, aim, reach, trainsList, withRoof, carFilter) {
    hp.copy(shoulder).addScaledVector(aim, reach);
    let best = null;
    const test = (t, pt, kind) => {
      if (Math.abs((ga.x + gb.x) / 2 - shoulder.x) > (kind === 'roof' ? 14 : 6)) return;
      let d = 1e9, mark = null;
      for (let i = 2; i <= 6; i++) { q.copy(shoulder).lerp(hp, i / 6); const di = segDist(q, ga, gb, cp); if (di < d) d = di; }
      if (this.ray && this.hand) {
        const o = this.ray.origin, r = this.ray.dir;
        for (let i = 0; i <= 10; i++) {
          q.copy(ga).lerp(gb, i / 10);
          const tt = (q.x - o.x) * r.x + (q.y - o.y) * r.y + (q.z - o.z) * r.z;
          if (tt < 0) continue;
          const off = Math.hypot(o.x + r.x * tt - q.x, o.y + r.y * tt - q.y, o.z + r.z * tt - q.z);
          const dr = Math.max(off, q.distanceTo(shoulder) - reach - 0.1);
          if (dr < d) { d = dr; mark = q.clone(); }
        }
      }
      // край крыши важнее поручня: если до него достаём, хватаем именно его
      const dd = kind === 'roof' && d < this.catchR * 1.2 ? d - 1 : d;
      if (!best || dd < best.dd) {
        if (!mark) { segDist(hp, ga, gb, cp); mark = cp.clone(); }
        if (kind === 'roof' && mark.distanceTo(shoulder) > reach + 0.15) { segDist(shoulder, ga, gb, cp); mark = cp.clone(); }
        best = { train: t, pt, kind, d, dd, mark };
      }
    };
    for (const t of trainsList) {
      const lo = Math.min(t.x, t.tailX()) - 3, hi = Math.max(t.x, t.tailX()) + 3;
      if (shoulder.x < lo || shoulder.x > hi || Math.abs(shoulder.z - t.z) > 6) continue;
      for (const pt of t.attachPoints()) {
        if (carFilter != null && pt.car !== carFilter.car && pt.kind === 'side') continue;
        t.grabSeg(pt, ga, gb);
        test(t, pt, pt.side === 0 ? 'bar' : 'rail');
      }
      if (withRoof && carFilter) { t.roofEdge(carFilter.car, carFilter.side, ga, gb); test(t, carFilter, 'roof'); }
    }
    return best;
  }

  shoulderOf(i, out) {
    const y = this.mode === 'walk' ? (this.crouch ? 0.95 : 1.42) : 1.45;
    const s = i === 1 ? 1 : -1; // 0 — левая, 1 — правая
    return out.set(this.p.x - Math.cos(this.yaw) * 0.2 * s, this.p.y + y, this.p.z + Math.sin(this.yaw) * 0.2 * s);
  }

  // Пешком: тянемся к поезду. Кисть коснулась поручня — висим на этой руке.
  reachFor(aim, input) {
    sh.set(this.p.x, this.p.y + (this.crouch ? 0.95 : 1.42), this.p.z);
    const reach = this.hand ? this.reach : this.reach * 0.35;
    const best = this.probe(sh, aim, reach, this.carrier ? [this.carrier] : this.trains.trains, false, null);
    this.reachMark = best && best.d < 4 ? best : null;
    if (!best || !this.hand || this.regrabT > 0) return;
    const i = input.hands[1] ? 1 : 0;
    // с крыши можно спуститься к поручню: тянешься вниз, к краю вагона
    if (this.carrier) {
      const a = this.findAttach();
      if (a && aim.y < -0.35) {
        a.train.grabSeg(a.pt, ga, gb);
        this.attachTo(a.train, a.pt);
        this.hands[i] = this.makeHold(a.train, a.pt, a.pt.side === 0 ? 'bar' : 'rail', gb);
        this.hangY = a.pt.side === 0 ? 1.12 : gb.y - 1.72;
      }
      return;
    }
    if (best.d < this.catchR) this.catchHold(best, i);
  }

  catchHold(b, i) {
    const { train, pt } = b;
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
        this.ui.toast(TR`Руку вырвало на ${Math.round(rel)} км/ч!`, 'bad');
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
    const footY = this.p.y;
    this.attachTo(train, pt);
    this.hands[i] = this.makeHold(train, pt, b.kind, b.mark);
    this.hangY = b.kind === 'rail' ? clamp(Math.max(footY, this.hands[i].y - 1.72), 1.0, 2.2) : 1.12;
    if (rel > 8) this.trick((air ? TR('Зацеп в прыжке') : TR('Зацеп на ходу')) + TR` · ${Math.round(rel)} км/ч`, 20 + rel * (air ? 4.5 : 3));
    else if (air) this.trick(TR('Зацеп в прыжке'), 25);
  }

  attachTo(train, pt) {
    this.mode = 'hang';
    this.attach = { train, pt };
    this.prevHands = null; this.autoClimb = false; this.climbStepT = 0.2;
    this.carrier = null;
    this.vel.set(0, 0, 0);
    this.crouch = false;
    if (this.ridingTrain !== train) { this.ridingTrain = train; this.rideDist = 0; }
    this.audio.burst({ dur: 0.1, f: 1500, vol: 0.25 });
    if (!this.best.firstRide) { this.best.firstRide = true; this.ui.toast(TR('Первый зацеп! Держись крепче.'), 'good'); }
  }

  release() {
    if (this.mode !== 'hang') return;
    const t = this.attach.train, pt = this.attach.pt;
    this.mode = 'walk';
    const side = pt.side || (Math.random() < 0.5 ? -1 : 1);
    this.vel.set(t.velX(), 3.2, side * 2.6);
    this.p.z = t.z + side * (t.cars[pt.car].halfW + 0.45);
    this.carrier = null; this.attach = null; this.onGround = false;
    this.hands = [null, null];
    this.regrabT = 0.6; this.dropHand = true;
  }

  finishClimb() {
    const { train, pt } = this.attach;
    const c = train.cars[pt.car];
    const h = this.hands[0] || this.hands[1];
    const off = clamp(h ? h.off : pt.off, c.off - c.len / 2 + 1.2, c.off + c.len / 2 - 1.2);
    this.p.set(train.worldXFromOff(off), c.roofY, train.z + pt.side * 0.9);
    this.vel.set(0, 0, 0);
    this.carrier = train; this.onGround = true; this.mode = 'walk'; this.crouch = true; this.attach = null;
    this.hands = [null, null]; this.roofCar = pt.car;
    this.holdStill = true; // W ещё зажата после подъёма — не уходим с крыши, пока не отпустишь
    this.ui.toast(TR('Ты на крыше. Не вставай — над тобой 3000 вольт!'), 'warn');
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
    this.hand = !!(input.hands[0] || input.hands[1]);
    this.regrabT = Math.max(0, this.regrabT - dt);
    this.aim = aim; this.ray = ray;
    this.clock.update(dt);
    // телефон: садится за ~16 игровых часов, с открытым экраном — втрое быстрее; у ларька заряжается
    const nearK = this.mode === 'walk' && !this.carrier && this.world.kioskNear(this.p);
    this.battery = clamp(this.battery + (nearK ? 4 : -(this.phoneOpen ? 0.3 : 0.1)) * dt, 0, 100);
    this.taskT = (this.taskT || 0) - dt;
    if (this.taskT <= 0) {
      this.taskT = 0.5;
      if (this.mode === 'walk' && this.onGround && !this.carrier && this.world.inPlatformX(this.p.x) && Math.abs(this.p.z) < PLATFORM_HALF_W && this.p.y > PLATFORM_H - 0.2) {
        const k = stationIndexAt(this.p.x);
        if (!this.today.stations.includes(k)) this.today.stations.push(k);
      }
      if (this.mode === 'walk' && this.onGround && !this.carrier) this.flushRide();
      this.checkTasks();
    }
    const W = this.weather;

    if (this.mode === 'hang' || this.mode === 'climb') this.updateHang(dt, input);
    else this.updateWalk(dt, input, camYaw);
    if (this.mode === 'walk') this.reachFor(aim, input); else if (this.mode !== 'hang') this.reachMark = null;
    if (this.mode === 'walk' && !this.prompt && this.reachMark && this.reachMark.d < 2.5) {
      this.prompt = this.hand
        ? (this.reachMark.d < this.catchR * 2.5 ? TR('Ещё чуть-чуть — дотянись до поручня!') : TR('Наведи руку на поручень'))
        : (this.touch ? TR('Жми «Л» или «П» и дотянись рукой до поручня') : TR('Зажми ЛКМ (правая рука) или ПКМ (левая) и дотянись до поручня'));
    }
    this.updateHandTargets(aim, input);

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
        this.today.earned += this.rate * dt;
        this.rideEarn += this.rate * dt; this.rideName = t.type.name;
        this.best.earned = (this.best.earned || 0) + this.rate * dt;
        if (v > this.best.speed) this.best.speed = v;
        if (v > this.today.speed) this.today.speed = v;
      }
      const dd = t.v * dt;
      if (kind === 'roof') this.today.roof += dd;
      this.today.ride[t.typeKey] = (this.today.ride[t.typeKey] || 0) + dd;
      if (this.clock.dark > 0.7) this.today.night += dd;
      // звук стыков
      this.clackDist += t.v * dt;
      if (this.clackDist > 25) { this.clackDist -= 25; this.audio.clack(t.v, 0.45); }
      if (t.flags.arrived) {
        if (this.rideDist > 400) {
          const bonus = Math.round((50 + this.rideDist * 0.04) * t.type.mult * POS_MULT[kind] * this.moneyMul);
          this.earn(bonus, TR`Доехал до «${stationName(stationIndexAt(t.x))}»`);
          this.audio.coin();
          this.ui.toast(TR`Доехал до «${stationName(stationIndexAt(t.x))}» ${POS_NAME[kind]}: +${bonus} ₽`, 'money');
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

  updateHandTargets(aim, input) {
    this.handT = this.handT || [new THREE.Vector3(), new THREE.Vector3()];
    this.handTargets = [0, 1].map((i) => {
      if (this.mode === 'dead') return null;
      if (this.hands[i]) return this.holdWorld(this.hands[i], this.handT[i]);
      if (input.hands[i] && (this.mode === 'walk' || this.mode === 'hang')) return this.shoulderOf(i, this.handT[i]).addScaledVector(aim, this.reach * 0.92);
      return null;
    });
  }

  updateHang(dt, input) {
    const { train, pt } = this.attach;
    const c = train.cars[pt.car];
    train.attachWorld(pt, tmp);
    if (this.mode === 'climb') {
      this.climbT += dt;
      const k = Math.min(1, this.climbT / 0.85);
      const y0 = this.climbY0;
      this.p.set(tmp.x, y0 + (c.roofY - y0) * k * k, tmp.z + (train.z + pt.side * 0.9 - tmp.z) * Math.max(0, k * 2 - 1));
      if (this.climbT >= 0.85) this.finishClimb();
      return;
    }
    // отпустил кнопку — рука разжалась (только по отпусканию: рука, поставленная автоподъёмом, держит сама)
    const prev = this.prevHands || [true, true];
    for (let i = 0; i < 2; i++) if (this.hands[i] && !input.hands[i] && prev[i]) { this.hands[i] = null; this.audio.burst({ dur: 0.05, f: 900, vol: 0.08 }); }
    this.prevHands = [input.hands[0], input.hands[1]];
    if (input.jump || this.holdCount === 0) {
      if (!input.jump) this.ui.toast(TR('Отпустил поручень'));
      this.autoClimb = false;
      this.release();
      return;
    }
    // автоподъём: W / стик вверх / F — сам лезешь перехватами до края крыши и забираешься
    if (pt.side !== 0) {
      if (input.climb) this.autoClimb = true;
      const up = this.autoClimb || input.f || (input.jy || 0) > 0.5;
      this.climbStepT = Math.max(0, (this.climbStepT || 0) - dt);
      if (up && this.climbStepT <= 0) {
        train.grabSeg(pt, ga, gb);
        const railTop = gb.y;
        const hy = (h) => (h ? h.y : -1);
        if (hy(this.hands[0]) >= railTop - 0.05 && hy(this.hands[1]) >= railTop - 0.05) {
          // обе руки у верха поручня — перекидываем на край крыши
          const h = this.hands[0] || this.hands[1];
          train.roofEdge(pt.car, pt.side, ga, gb);
          cv.set(train.worldXFromOff(h.off), ga.y, ga.z);
          for (let i = 0; i < 2; i++) this.hands[i] = this.makeHold(train, pt, 'roof', cv);
        } else {
          const i = hy(this.hands[0]) <= hy(this.hands[1]) ? 0 : 1;
          const other = this.hands[1 - i];
          const top = Math.max(other ? other.y : this.hangY + 1.72, this.hangY + 1.2);
          cv.set(train.worldXFromOff(pt.off), Math.min(railTop, top + 0.5), gb.z);
          this.hands[i] = this.makeHold(train, pt, 'rail', cv);
        }
        this.climbStepT = 0.32;
        this.grip = Math.max(0, this.grip - 1.5);
        this.audio.burst({ dur: 0.07, f: 1300, vol: 0.18 });
      }
    }
    // свободная рука тянется: поручень выше, соседний поручень, ручка на торце или край крыши
    this.reachMark = null;
    for (let i = 0; i < 2; i++) {
      if (this.hands[i] || !input.hands[i]) continue;
      this.shoulderOf(i, sh);
      const b = this.probe(sh, this.aim, this.reach, [train], pt.side !== 0, pt.side !== 0 ? { car: pt.car, side: pt.side, off: pt.off, kind: 'roof' } : null);
      if (b && b.d < this.catchR * 1.2) {
        this.hands[i] = this.makeHold(train, b.kind === 'roof' ? pt : b.pt, b.kind, b.mark);
        this.audio.burst({ dur: 0.07, f: 1300, vol: 0.18 });
        if (b.kind !== 'roof' && b.pt !== pt && b.pt.kind === 'side') this.attach.pt = b.pt; // перехватился на соседний поручень
      }
      if (b && b.d < 3 && (!this.reachMark || b.d < this.reachMark.d)) this.reachMark = b;
    }
    // обеими руками за край крыши — подтягиваемся
    if (this.hands[0] && this.hands[1] && this.hands[0].kind === 'roof' && this.hands[1].kind === 'roof') {
      this.mode = 'climb'; this.climbT = 0; this.climbY0 = this.p.y; this.autoClimb = false;
      this.audio.burst({ dur: 0.25, f: 600, vol: 0.22 });
      this.trick(TR('Залез на крышу'), 15 + train.v * 3.6 * 0.5);
      return;
    }
    // тело висит под руками, ногами стоит на подножке или упирается в борт
    const ap = this.attach.pt;
    train.attachWorld(ap, tmp);
    let top = 0;
    for (const h of this.hands) if (h) top = Math.max(top, h.y);
    let want = ap.side === 0 ? 1.12 : clamp(top - 1.72, 1.0, c.roofY - 1.95);
    // у платформы поджимаем ноги выше её края — висеть так безопасно
    if (ap.side !== 0 && Math.abs(tmp.z) < PLATFORM_HALF_W + 0.35 && this.world.inPlatformX(tmp.x)) want = Math.max(want, Math.min(c.roofY - 1.95, PLATFORM_H + 0.15));
    this.hangY += clamp(want - this.hangY, -2.2 * dt, 2.2 * dt);
    this.p.set(tmp.x, this.hangY, tmp.z);
    this.yaw = ap.side === 0 ? (train.dir > 0 ? -Math.PI / 2 : Math.PI / 2) : (ap.side > 0 ? Math.PI : 0);
    const v = train.v * 3.6;
    // хват: на одной руке тает вдвое быстрее
    const one = this.holdCount === 1;
    let drain;
    if (train.v < 1) drain = one ? 3 : -6;
    else drain = 0.8 * (1 + v / 80) * train.type.grip * GRIP_MULT[ap.kind] * this.gripMul * this.rainGrip * (this.selfieT > 0 ? 2.5 : 1) * (one || this.phoneOpen ? 2 : 1);
    this.grip = clamp(this.grip - drain * dt, 0, 100);
    if (this.grip <= 0) {
      this.ui.toast(TR('Руки соскользнули!'), 'bad');
      this.release();
      return;
    }
    if (this.grip < 25) this.warning = TR('Хват на исходе! Q — энергетик, Пробел — спрыгнуть');
    else if (this.phoneOpen && train.v > 3) this.warning = TR('Телефон в руке — держишься одной! Хват тает вдвое быстрее');
    else if (one && train.v > 3) this.warning = this.touch ? TR('Держишься одной рукой! Хватайся второй') : TR('Держишься одной рукой! Хватайся второй');
    const roofOk = ap.side !== 0;
    this.prompt = one
      ? (this.touch ? TR('Вторая рука — «Л»/«П» · Отпустишь обе — сорвёшься') : TR('Хватайся второй рукой · отпустишь обе — сорвёшься'))
      : roofOk
        ? (this.touch ? TR('«Наверх» или стик вверх — залезть на крышу') : TR('W или F — залезть на крышу · Пробел — спрыгнуть'))
        : TR('Пробел — спрыгнуть');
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
    if (this.holdStill) {
      if (Math.hypot(fwd, str) < 0.15) this.holdStill = false;
      else { fwd = 0; str = 0; }
    }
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
        if (a > 2) this.warning = this.warning || TR('Встречный ветер сносит! Пригнись (C)');
      } else {
        this.grip = clamp(this.grip - 0.8 * (1 + v / 80) * this.carrier.type.grip * GRIP_MULT.roof * this.gripMul * this.rainGrip * dt, 0, 100);
        if (this.grip <= 0) this.ui.toast(TR('Хват кончился — тебя сдувает!'), 'bad');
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
        if (this.mode !== 'dead' && this.leftRoof && this.leftRoof.t === sup.t && this.leftRoof.i !== sup.i && sup.t.v > 8) this.trick(TR('Прыжок через вагон'), 60 + sup.t.v * 3.6 * 1.5);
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
    if (this.world.kioskNear(this.p) && !this.carrier) this.prompt = this.touch ? TR('Магазин — кнопка «Ларёк»') : TR('E — магазин снаряжения «Снаряга»');
    if (input.crouchToggle) {
      // встать под проводом = мгновенная смерть: просим нажать второй раз
      const standD = this.carrier ? Math.hypot(this.p.z - this.carrier.z, WIRE_Y - (this.p.y + 1.8)) : 9;
      if (this.crouch && this.carrier && standD < 0.9 && !(this.standConfirmT > 0)) {
        this.standConfirmT = 1.5;
        this.ui.toast(TR('Над головой провод 3000 В! Нажми ещё раз, если точно хочешь встать'), 'warn');
      } else { this.crouch = !this.crouch; this.standConfirmT = 0; }
    }
    if (this.standConfirmT > 0) this.standConfirmT -= dt;
  }

  landed(hsKmh, vs, cause) {
    const dmg = (Math.max(0, hsKmh - this.safeKmh) * 3.2 + Math.max(0, vs - 8.5) * 12) * this.fallMul;
    if (dmg > 2) {
      this.audio.thud(Math.min(1, dmg / 60));
      this.damage(dmg, cause);
      if (this.mode !== 'dead' && dmg > 10) this.ui.toast(TR`Жёсткое падение на ${Math.round(hsKmh)} км/ч: −${Math.round(dmg)} HP`, 'bad');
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
        if (Math.abs(this.p.x - wx) < 6 && Math.abs(dz) < 1.6) this.warning = TR('Токоприёмник! Не подходи — убьёт током');
      }
    }
    if (d < 0.35) { this.arc(); this.die({ cause: 'shock', direct: true, obj: t }); return; }
    const R = 0.92 + this.weather.wet * 0.38;
    if (d < R) {
      this.warning = this.weather.wet > 0.3 ? TR('Мокро! Дуга может пробить — отползи к краю крыши') : TR('Слишком близко к контактному проводу!');
      this.arcT += dt;
      const p = (0.55 + this.weather.rain * 0.6) * (1 - this.arcProtect);
      if (this.arcT > 0.25 && Math.random() < p * dt) {
        this.arcT = 0;
        this.arc();
        this.damage(65 * (1 - this.arcProtect * 0.6), { cause: 'shock', obj: t });
        if (this.mode !== 'dead') this.ui.toast(TR('Тебя ударило дугой!'), 'bad');
      }
    } else this.arcT = 0;
    if (!this.crouch && d < 1.2) this.warning = TR('ВСТАНЕШЬ — СГОРИШЬ. Пригнись (C)!');
  }

  arc() {
    this.arcFx = 0.5;
    this.audio.zap();
    this.ui.flash();
  }
}
