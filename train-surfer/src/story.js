// Сюжет: цепочка миссий от Лёхи. Реплики приходят субтитрами и в «Сообщения» телефона.
const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString('ru-RU');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const riding = (g) => (g.mode === 'hang' || g.mode === 'climb') && g.attach ? g.attach.train : g.carrier;

export const MISSIONS = [
  {
    title: 'Первый зацеп', reward: 100,
    brief: ['Здарова. Это Лёха. Говорят, ты хочешь в зацеп.', 'Начнём с простого. Подойди к поезду на станции, наведи прицел на поручень у двери и зажми кнопку руки.'],
    obj: 'Схватись за поручень поезда',
    cond: (g) => g.mode === 'hang',
    done: ['Норм хват. Запомни: отпустишь обе руки — сорвёшься.'],
  },
  {
    title: 'Двумя руками', reward: 150,
    brief: ['Теперь главное. Когда поезд едет, держись двумя руками. На одной хват тает вдвое быстрее.'],
    obj: 'Провиси на двух руках на едущем поезде', timer: 10,
    cond: (g) => g.mode === 'hang' && g.holdCount === 2 && g.attach.train.v > 3,
    done: ['Вот. Чувствуешь, как тянет? Это ещё медленно.'],
  },
  {
    title: 'До следующей', reward: 250,
    brief: ['Доедь так до следующей станции. У платформы ноги поджимай, а то зацепишь край.'],
    obj: 'Доедь зацепом до следующей станции', arrive: 300,
    done: ['Живой? Отлично. Дальше будет интереснее.'],
  },
  {
    title: 'Крыша', reward: 300,
    brief: ['С крыши снимать — совсем другой контент.', 'Повисни на поручне и зажми W — на телефоне «Наверх» или стик вверх. Сам доберёшься перехватами до края крыши. И сразу пригнись: над головой 3000 вольт.'],
    obj: 'Залезь на крышу поезда',
    cond: (g) => g.mode === 'walk' && !!g.carrier,
    done: ['Вид, да? Только не вставай под проводом.'],
  },
  {
    title: 'Камера', reward: 200,
    brief: ['Без камеры это не считается. В ларьке «Снаряга» на станции есть экшн-камера. Подкопи и купи.'],
    obj: 'Купи экшн-камеру в ларьке',
    cond: (g) => g.owned.has('camera'),
    done: ['Теперь каждый метр — деньги. Монтаж за мной.'],
  },
  {
    title: 'Сапсан', reward: 600,
    brief: ['Пора по-взрослому. «Сапсан» на малых станциях не тормозит. Лови его на остановке — или на ходу, если псих.', 'Проедь на нём километр.'],
    obj: 'Проедь на «Сапсане»', dist: 1000, train: 'sapsan',
    done: ['Двести с лишним в час... Я сам на нём ни разу не решился.'],
  },
  {
    title: 'Ночная смена', reward: 500,
    brief: ['Ночью электрички не ходят, только товарняки и экспрессы. Темно, никого.', 'Дождись ночи — после десяти вечера — и проедь на товарняке полтора километра.'],
    obj: 'Ночью проедь на товарняке', dist: 1500, train: 'freight', night: true,
    done: ['Кадры огонь. Свет фонарей, дождь... Подписчики в шоке.'],
  },
  {
    title: 'Под проводом', reward: 1500,
    brief: ['Последнее. Кадр, который никто не снимал: крыша, больше 120 в час, провод над головой.', 'Двадцать секунд. Пригнись и не подходи к токоприёмнику.'],
    obj: 'Продержись на крыше быстрее 120 км/ч', timer: 20,
    cond: (g) => g.mode === 'walk' && !!g.carrier && g.carrier.v * 3.6 > 120,
    done: ['Есть. Это лучшее, что у нас было.'],
  },
];
const EPILOGUE = [
  'Ролик залетел. Миллион за ночь.',
  'Только знаешь... Вчера на Сортировочной пацан сорвался. Насмерть. Ему было шестнадцать.',
  'Я удаляю канал. И завязываю.',
  'Ты тоже подумай. Это не игра.',
];

export class Story {
  constructor({ game, ui, audio, clock }) {
    Object.assign(this, { game, ui, audio });
    this.missions = MISSIONS;
    this.idx = 0;
    this.on = false;
    this.phase = 'idle'; // idle | brief | active | passed
    this.log = [];
    this.subs = [];
    this.subT = 0;
    this.t = 0;
    this.prog = 0;
    this.needsAttention = false;
    this.load();
    // тап по субтитрам — следующая реплика
    const sub = $('subs');
    if (sub) sub.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.subT = Math.min(this.subT, 0.01); });
  }

  get cur() { return this.missions[this.idx]; }
  load() {
    try {
      const s = JSON.parse(localStorage.getItem('zaceper.story.v1') || 'null');
      if (s) { this.idx = s.idx || 0; this.log = s.log || []; }
    } catch (e) { /* */ }
  }
  save() { try { localStorage.setItem('zaceper.story.v1', JSON.stringify({ idx: this.idx, log: this.log.slice(-60) })); } catch (e) { /* */ } }
  reset() { this.idx = 0; this.log = []; this.phase = 'idle'; this.save(); }

  say(text, me = false) {
    const c = this.game.clock;
    this.log.push({ text, me, day: c.day, time: c.time });
    if (!me) this.subs.push(text);
    this.save();
  }

  // включить сюжет (из меню)
  start() {
    this.on = true;
    if (this.idx >= this.missions.length) { this.ui.toast('Сюжет пройден. Можно кататься свободно.'); return; }
    if (this.phase === 'idle' || this.phase === 'passed') this.begin();
  }
  stop() { this.on = false; this.phase = 'idle'; this.subs = []; $('subs').classList.add('hidden'); $('objective').classList.add('hidden'); }

  begin() {
    const m = this.cur;
    this.phase = 'brief'; this.t = 0; this.prog = 0; this.dist = 0; this.trainRef = null;
    this.banner(`<small>Миссия ${this.idx + 1}</small>${esc(m.title)}`, 'start');
    m.brief.forEach((b) => this.say(b));
    this.needsAttention = true;
    if (this.game.onMessage) this.game.onMessage('lexa');
  }

  objectiveText() {
    const m = this.cur;
    if (!m) return '';
    if (m.timer) return `${m.obj}: ${Math.min(m.timer, this.prog).toFixed(0)} / ${m.timer} с`;
    if (m.dist) return `${m.obj}: ${fmt(Math.min(m.dist, this.prog))} / ${fmt(m.dist)} м`;
    return m.obj;
  }

  banner(html, kind) {
    const el = $('mbanner');
    el.innerHTML = html;
    el.className = 'mb ' + kind;
    void el.offsetWidth; el.classList.add('show');
    clearTimeout(this.bT);
    this.bT = setTimeout(() => el.classList.remove('show'), kind === 'start' ? 3800 : 4800);
  }

  passed() {
    const m = this.cur, g = this.game;
    g.money += m.reward;
    g.addLog(`Миссия: ${m.title}`, m.reward);
    g.save();
    this.banner(`МИССИЯ ВЫПОЛНЕНА<small>+${fmt(m.reward)} ₽</small>`, 'pass');
    if (this.audio.tone) [523, 659, 784, 1047].forEach((f, i) => this.audio.tone(f, 0.5, 0.09, 'triangle', i * 0.12));
    m.done.forEach((d) => this.say(d));
    this.idx++;
    this.phase = 'passed'; this.t = 0;
    if (this.idx >= this.missions.length) { EPILOGUE.forEach((d) => this.say(d)); this.finale = true; }
    this.save();
  }

  failed() {
    if (!this.on || this.phase !== 'active') return;
    this.banner('МИССИЯ ПРОВАЛЕНА<small>Начни со станции и попробуй снова</small>', 'fail');
    this.prog = 0; this.dist = 0; this.phase = 'brief'; this.t = 2;
  }

  update(dt) {
    const g = this.game;
    // субтитры
    const subEl = $('subs');
    if (this.subT > 0) { this.subT -= dt; if (this.subT <= 0) subEl.classList.add('hidden'); }
    if (this.subT <= 0 && this.subs.length) {
      const s = this.subs.shift();
      subEl.innerHTML = `<b>Лёха:</b> ${esc(s)}`;
      subEl.classList.remove('hidden');
      this.subT = 2.2 + s.length * 0.055;
    }
    const obj = $('objective');
    if (!this.on || g.mode === 'dead') { obj.classList.add('hidden'); return; }
    if (this.phase === 'brief') {
      this.t += dt;
      if (this.t > 2.5) this.phase = 'active';
    } else if (this.phase === 'passed') {
      this.t += dt;
      if (this.finale && this.t > 14) { this.finale = false; this.banner('СЮЖЕТ ПРОЙДЕН<small>Спасибо, что играл. Береги себя.</small>', 'pass'); }
      if (this.idx < this.missions.length && this.t > 7) this.begin();
    } else if (this.phase === 'active') {
      const m = this.cur, t = riding(g);
      if (m.cond && !m.timer && m.cond(g)) this.passed();
      else if (m.timer) {
        if (m.cond(g)) this.prog += dt; else this.prog = Math.max(0, this.prog - dt * 2);
        if (this.prog >= m.timer) this.passed();
      } else if (m.dist) {
        const okNight = !m.night || g.clock.dark > 0.6;
        if (t && t.typeKey === m.train && okNight) this.prog += t.v * dt;
        if (this.prog >= m.dist) this.passed();
      } else if (m.arrive) {
        if (t) { if (this.trainRef !== t) { this.trainRef = t; this.dist = 0; } this.dist += t.v * dt; }
        if (t && t.flags.arrived && this.dist > m.arrive) this.passed();
      }
    }
    const show = this.phase === 'active' || this.phase === 'brief';
    obj.classList.toggle('hidden', !show || !this.cur);
    if (show && this.cur) obj.textContent = this.objectiveText();
  }
}
