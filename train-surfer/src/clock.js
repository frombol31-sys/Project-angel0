// Игровое время: 1 реальная секунда = 1 игровая минута, сутки — 24 минуты.
// Декабрь: светает к девяти, темнеет к пяти вечера.
const DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'];
const DAYS_S = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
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
  get dow() { return (this.day - 1) % 7; }
  get weekday() { return DAYS[this.dow]; }
  get weekdayShort() { return DAYS_S[this.dow]; }
  // дата: игра начинается 1 декабря
  get date() {
    const d = new Date(2026, 11, 1 + this.day - 1);
    return `${d.getDate()} ${MONTHS[d.getMonth()]}`;
  }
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
    if (h < 5) return 'ночь';
    if (h < 11) return 'утро';
    if (h < 17) return 'день';
    if (h < 22) return 'вечер';
    return 'ночь';
  }
  // ночью пригородные не ходят
  get noCommuter() { return this.hour >= 0.75 && this.hour < 5.0; }
  get label() { return `${this.weekdayShort}, ${this.time}`; }
}

// --- задания на день от знакомого зацепера ---
const STATION_GOAL = () => 2 + Math.floor(Math.random() * 3);
const POOL = [
  { id: 'earn', make: () => { const n = [400, 600, 900][Math.floor(Math.random() * 3)]; return { text: `Заработай за день ${n} ₽`, goal: n, reward: Math.round(n * 0.35) }; } },
  { id: 'tricks', make: () => { const n = 2 + Math.floor(Math.random() * 3); return { text: `Сделай трюков: ${n}`, goal: n, reward: 60 * n }; } },
  { id: 'roof', make: () => ({ text: 'Проедь 1 км на крыше', goal: 1000, reward: 280 }) },
  { id: 'speed', make: () => { const n = [90, 120, 160][Math.floor(Math.random() * 3)]; return { text: `Разгонись на поезде до ${n} км/ч`, goal: n, reward: n * 2 }; } },
  { id: 'sapsan', make: () => ({ text: 'Прокатись на «Сапсане» 500 м', goal: 500, reward: 350 }) },
  { id: 'lastochka', make: () => ({ text: 'Прокатись на «Ласточке» 500 м', goal: 500, reward: 220 }) },
  { id: 'freight', make: () => ({ text: 'Прокатись на товарняке 700 м', goal: 700, reward: 200 }) },
  { id: 'stations', make: () => { const n = STATION_GOAL(); return { text: `Побывай на ${n} разных станциях`, goal: n, reward: 90 * n }; } },
  { id: 'night', make: () => ({ text: 'Прокатись ночью 1 км', goal: 1000, reward: 320 }) },
  { id: 'climb', make: () => ({ text: 'Залезь на крышу на ходу', goal: 1, reward: 180 }) },
];
const GREET = [
  'Здарова. На сегодня вот что:',
  'Привет! Есть пара тем на сегодня:',
  'Йо. Подписчики ждут контент, держи список:',
  'Не спишь? Вот задачи на день:',
];
const DONE = ['Красава 🔥', 'Лови перевод 💸', 'Вот это я понимаю!', 'Чётко. Деньги скинул.'];

export function makeTasks(day) {
  const pool = POOL.slice().sort(() => Math.random() - 0.5);
  const pick = pool.slice(0, 3);
  return {
    day,
    greet: GREET[Math.floor(Math.random() * GREET.length)],
    list: pick.map((p) => ({ id: p.id, ...p.make(), prog: 0, done: false })),
  };
}
export const doneLine = () => DONE[Math.floor(Math.random() * DONE.length)];
