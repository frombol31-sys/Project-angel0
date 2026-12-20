// Игровое время: 1 реальная секунда = 1 игровая минута, сутки — 24 минуты.
// Декабрь: светает к девяти, темнеет к пяти вечера.
import { TR } from '../../shared/i18n.js';
const BASE = new Date(2040, 11, 3); // сюжет начинается в декабре 2040 (3 декабря — понедельник)
const MONTHS_N = [TR('Январь'), TR('Февраль'), TR('Март'), TR('Апрель'), TR('Май'), TR('Июнь'), TR('Июль'), TR('Август'), TR('Сентябрь'), TR('Октябрь'), TR('Ноябрь'), TR('Декабрь')];
export const dayOf = (y, m, d) => Math.round((new Date(y, m - 1, d) - BASE) / 864e5) + 1;
const DAYS = [TR('Понедельник'), TR('Вторник'), TR('Среда'), TR('Четверг'), TR('Пятница'), TR('Суббота'), TR('Воскресенье')];
const DAYS_S = [TR('Пн'), TR('Вт'), TR('Ср'), TR('Чт'), TR('Пт'), TR('Сб'), TR('Вс')];
const MONTHS = [TR('января'), TR('февраля'), TR('марта'), TR('апреля'), TR('мая'), TR('июня'), TR('июля'), TR('августа'), TR('сентября'), TR('октября'), TR('ноября'), TR('декабря')];
const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const pad = (n) => String(n).padStart(2, '0');

export class GameClock {
  constructor() {
    this.day = 1;
    this.min = 7 * 60 + 40; // начинаем утром
    this.rate = 1;          // игровых минут в реальную секунду
    this.onNewDay = null;
  }
  load(s) { if (s && s.day) { this.day = s.day; this.min = s.min ?? this.min; } }
  dump() { return { day: this.day, min: Math.floor(this.min) }; }

  update(dt) {
    this.min += dt * this.rate;
    if (this.min >= 1440) {
      this.min -= 1440; this.day++;
      if (this.onNewDay) this.onNewDay(this.day);
    }
  }
  get hour() { return this.min / 60; }
  get hh() { return Math.floor(this.min / 60) % 24; }
  get mm() { return Math.floor(this.min % 60); }
  get time() { return `${pad(this.hh)}:${pad(this.mm)}`; }
  get dow() { return (this.day - 1) % 7; } // 3 декабря 2040 — понедельник
  get weekday() { return DAYS[this.dow]; }
  get weekdayShort() { return DAYS_S[this.dow]; }
  // дата: игра идёт с 3 декабря 2040
  get jsDate() { return new Date(BASE.getFullYear(), BASE.getMonth(), BASE.getDate() + this.day - 1); }
  get year() { return this.jsDate.getFullYear(); }
  get date() {
    const d = this.jsDate;
    return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
  }
  get short() { const d = this.jsDate; return `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getFullYear()).slice(2)}`; }
  get monthYear() { const d = this.jsDate; return `${MONTHS_N[d.getMonth()]} ${d.getFullYear()}`; }
  // перемотать календарь вперёд (сюжетные главы), назад не ходит
  jumpTo(day) { if (day > this.day) { this.day = day; this.min = 9 * 60 + 30; return true; } return false; }
  // 0 — день, 1 — глубокая ночь
  get dark() {
    const h = this.hour;
    return 1 - ss(6.8, 9.0, h) + ss(15.8, 18.0, h);
  }
  // оттенок заката/рассвета: 0..1
  get dusk() {
    const h = this.hour;
    const a = Math.max(0, 1 - Math.abs(h - 8.2) / 1.1), b = Math.max(0, 1 - Math.abs(h - 16.6) / 1.1);
    return Math.max(a, b);
  }
  get period() {
    const h = this.hour;
    if (h < 5) return TR('ночь');
    if (h < 11) return TR('утро');
    if (h < 17) return TR('день');
    if (h < 22) return TR('вечер');
    return TR('ночь');
  }
  // ночью пригородные не ходят
  get noCommuter() { return this.hour >= 0.75 && this.hour < 5.0; }
  get label() { return `${this.weekdayShort}, ${this.time}`; }
}

// --- задания на день от знакомого зацепера ---
const STATION_GOAL = () => 2 + Math.floor(Math.random() * 3);
const POOL = [
  { id: 'earn', make: () => { const n = [400, 600, 900][Math.floor(Math.random() * 3)]; return { text: TR`Заработай за день ${n} ₽`, goal: n, reward: Math.round(n * 0.35) }; } },
  { id: 'tricks', make: () => { const n = 2 + Math.floor(Math.random() * 3); return { text: TR`Сделай трюков: ${n}`, goal: n, reward: 60 * n }; } },
  { id: 'roof', make: () => ({ text: TR('Проедь 1 км на крыше'), goal: 1000, reward: 280 }) },
  { id: 'speed', make: () => { const n = [90, 120, 160][Math.floor(Math.random() * 3)]; return { text: TR`Разгонись на поезде до ${n} км/ч`, goal: n, reward: n * 2 }; } },
  { id: 'sapsan', make: () => ({ text: TR('Прокатись на «Сапсане» 500 м'), goal: 500, reward: 350 }) },
  { id: 'lastochka', make: () => ({ text: TR('Прокатись на «Ласточке» 500 м'), goal: 500, reward: 220 }) },
  { id: 'freight', make: () => ({ text: TR('Прокатись на товарняке 700 м'), goal: 700, reward: 200 }) },
  { id: 'stations', make: () => { const n = STATION_GOAL(); return { text: TR`Побывай на ${n} разных станциях`, goal: n, reward: 90 * n }; } },
  { id: 'night', make: () => ({ text: TR('Прокатись ночью 1 км'), goal: 1000, reward: 320 }) },
  { id: 'climb', make: () => ({ text: TR('Залезь на крышу на ходу'), goal: 1, reward: 180 }) },
];
const GREET = [
  TR('Здарова. На сегодня вот что:'),
  TR('Привет! Есть пара тем на сегодня:'),
  TR('Йо. Подписчики ждут контент, держи список:'),
  TR('Не спишь? Вот задачи на день:'),
];
const DONE = [TR('Красава 🔥'), TR('Лови перевод 💸'), TR('Вот это я понимаю!'), TR('Чётко. Деньги скинул.')];

export function makeTasks(day) {
  // в «Конечной» нет заданий от Лёхи: на станции никто не пишет
  const pick = [];
  return {
    day,
    greet: GREET[Math.floor(Math.random() * GREET.length)],
    list: pick.map((p) => ({ id: p.id, ...p.make(), prog: 0, done: false })),
  };
}
export const doneLine = () => DONE[Math.floor(Math.random() * DONE.length)];
