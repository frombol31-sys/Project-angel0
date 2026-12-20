// Сюжет «Конечной»: три главы и финал. Реплики приходят субтитрами (с именем говорящего)
// и сохраняются в «Заметках» телефона.
import { STATION_SPACING, PLATFORM_H, PROTO_I, stationIndexAt, stationName, isEnd } from './config.js';
import { dayOf } from './clock.js';
const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString('ru-RU');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const riding = (g) => (g.mode === 'hang' || g.mode === 'climb') && g.attach ? g.attach.train : g.carrier;
const onProtocol = (g) => { const t = riding(g); return !!t && t.typeKey === 'protocol'; };

const I = (t) => ['Ты', t], L = (t) => ['Лёха (запись 2015)', t], V = (t) => ['Валера', t], M = (t) => ['Марина', t], D = (t) => ['Директор', t], N = (t) => ['Записка', t];
const PX = PROTO_I * STATION_SPACING;

export const CHAPTERS = [
  { from: 0, name: 'Глава I · Станция' },
  { from: 10, name: 'Глава II · Не тот поезд' },
  { from: 14, name: 'Глава III · Свой' },
];

export const MISSIONS = [
  // ---------- Глава I. Станция (декабрь 2040) ----------
  {
    title: 'Холод', when: [2040, 12, 14],
    brief: [I('Минус восемнадцать. Бочка у вагона остыла ещё ночью.'), I('Дрова — у лесополосы за вагоном. Хотя бы три полена.')],
    obj: 'Собери дрова у лесополосы', count: (g) => g.surv.flags.woodTotal || 0, need: 3,
    done: [I('Хватит, чтобы дотянуть до вечера.')],
  },
  {
    title: 'Огонь',
    brief: [I('Бочка у двери вагона. Подойди и разожги.')],
    obj: 'Разожги огонь в бочке у вагона', cond: (g) => !!g.surv.flags.fire,
    done: [I('Пальцы снова чувствуют.')],
  },
  {
    title: 'Находка',
    start: (s) => { s.game.surv.flags.wantCamera = true; s.game.surv.refresh(); },
    brief: [I('Ночью ветер сорвал лист с крыши вагона. Под ним что-то блестит.')],
    obj: 'Найди, что лежит у вагона', cond: (g) => !!g.surv.flags.camera,
    done: [I('Экшн-камера. Старая, ещё 2015 год. Батарея почему-то держит.'),
      L('Здарова. Если смотришь это — значит, хочешь в зацеп.'),
      L('Правило одно: провод над головой — три тысячи вольт. Он не прощает.'),
      I('Кто-то снимал зацеп на этой самой линии. Двадцать пять лет назад.')],
  },
  {
    title: 'Металлолом',
    brief: [I('Денег нет. В ларьках на станциях принимают металлолом.'), I('Вдоль путей полно ржавых обрезков. Собери четыре.')],
    obj: 'Собери металлолом вдоль путей', count: (g) => g.surv.flags.scrapTotal || 0, need: 4,
    done: [I('Тяжёлый. Тащить на себе до Заречья — полдня по снегу.')],
  },
  {
    title: 'Как на записи',
    brief: [L('Начнём с простого. Подойди к поезду, наведи прицел на поручень у двери и зажми кнопку руки.'), I('Электрички на Конечной ещё тормозят. По старой памяти.')],
    obj: 'Схватись за поручень поезда', cond: (g) => g.mode === 'hang',
    done: [L('Норм хват. Запомни: отпустишь обе руки — сорвёшься.')],
  },
  {
    title: 'Заречье',
    brief: [I('До Заречья пешком два с половиной километра. На поезде — три минуты.'), L('У платформы ноги поджимай, а то зацепишь край.')],
    obj: 'Доедь зацепом до следующей станции', arrive: 300,
    done: [I('Живой. Руки не чувствую, но живой.')],
  },
  {
    title: 'Ларёк',
    brief: [I('Ларёк «Снаряга» в начале платформы. Сдать лом, купить поесть.')],
    obj: 'Сдай металлолом и поешь (ларёк на платформе)', cond: (g) => !!g.surv.flags.sold && !!g.surv.flags.ate,
    done: [I('Горячая еда. Лучшее за неделю.'), I('Пора обратно на Конечную, пока не стемнело.')],
  },
  {
    title: 'Сосед', meet: 'camp', npc: 'valera',
    brief: [I('На Конечной у вагона кто-то ходит. Надо вернуться.')],
    talk: [V('Не бойся. Я Валера. Живу в будке за вокзалом, восьмой год.'), I('Я тебя раньше не видел.'),
      V('А я тебя видел. Ты костёр ставишь правильно, по-людски.'), V('Совет хочешь? Ночью на платформу не выходи.'), I('Почему?'),
      V('Каждую ночь в 23:58 через Конечную идёт состав. Без номера, окна чёрные. Притормаживает — и дальше.'),
      V('Кто на него садился — не возвращался. Я видел двоих.'), I('Куда он идёт?'),
      V('Туда, где линия кончается. А она тут и кончается, понимаешь? Дальше рельсов нет. А он едет.'),
      V('И на столб в конце платформы глянь. Там какой-то Лёха расписался. В две тыщи шестом.')],
    done: [],
  },
  {
    title: 'ЛЁХА, 2006',
    brief: [I('Столб в конце платформы. Посмотреть, что там.')],
    obj: 'Осмотри столб в конце платформы', cond: (g) => !!g.surv.flags.pole,
    done: [I('«ЛЁХА, 2006». Тот самый Лёха с камеры?'), I('Но записи — 2015 год. А надпись старше на девять лет.')],
  },
  {
    title: 'Ночь',
    start: (s) => { s.game.surv.flags.slept = false; if (s.game.clock.hour > 7 && s.game.clock.hour < 17) s.game.clock.min = 17 * 60 + 40; },
    brief: [I('Темнеет в пять. Ночью без огня не выжить.'), I('Подбросить дров в бочку — и спать в вагоне.')],
    obj: 'Переживи ночь: разожги огонь и ляг спать в вагоне', cond: (g) => !!g.surv.flags.slept,
    done: [I('Ночью мимо прошёл поезд. Без гудка. Было слышно, как он притормозил.')],
  },
  // ---------- Глава II. Не тот поезд (январь 2041) ----------
  {
    title: 'Облава', when: [2041, 1, 17], meet: 'camp', npc: 'valera',
    brief: [V('Эй! Ты тут? Иди к вагону, быстро!')],
    talk: [V('Вставай! Быстро!'), I('Что случилось?'),
      V('Люди в чёрном. Без нашивок. С утра ходят по станции, переписывают всех, кто тут живёт.'),
      V('Мою будку уже сожгли. Твой вагон — следующий.'), I('Это полиция?'),
      V('Полиция так не работает. Они спрашивали, кто садился на состав без номера.'),
      V('Уходи. Сегодня же. Я на электричке в город, к сестре.'), I('А я?'),
      V('А тебе в город нельзя, сам знаешь. Документов нет. Решай.')],
    after: (s) => { const sv = s.game.surv; s.game.surv.fade(() => { sv.flags.burned = true; sv.fuel = 0; sv.refresh(); sv.save(); s.ui.toast('Вагон сгорел. Лагеря больше нет', 'bad'); }); },
    done: [],
  },
  {
    title: '23:58',
    start: (s) => { const c = s.game.clock; if (c.hour > 6 && c.hour < 23.3) c.min = 23 * 60 + 20; s.weather.force = 0.95; s.trainCalled = false; },
    brief: [I('Вагона больше нет. Ночевать негде.'), I('Остаётся одно: поезд в 23:58. Ждать на платформе Конечной.')],
    obj: 'Дождись поезда 23:58 на Конечной и зацепись за него', cond: onProtocol, waitTrain: true,
    done: [I('Окна чёрные. Внутри никого. Он уже набирает ход.')],
  },
  {
    title: 'Без номера',
    brief: [I('Не отпускай. Куда бы он ни шёл.')],
    obj: 'Продержись на составе без номера', dist: 2500, train: 'protocol',
    after: (s) => s.hooks.teleportProto(),
    done: [],
  },
  {
    title: 'Сумка',
    start: (s) => { s.weather.force = null; s.game.surv.flags.wantBag = true; s.game.surv.refresh(); },
    brief: [I('Состав встал у платформы, которой нет ни на одной карте. Белое здание за забором.'), I('На платформе чья-то сумка. Её выбросили из тамбура.')],
    obj: 'Подбери сумку на платформе', cond: (g) => !!g.surv.flags.bag,
    done: [I('Куртка, пропуск и бейдж: «AI PROTOCOL · ОПЕРАТОР». Фотографии нет.'), I('Хозяин сумки спрыгнул с поезда по дороге. Видимо, знал, куда едет.')],
  },
  // ---------- Глава III. Свой (февраль — март 2041) ----------
  {
    title: 'Опоздали', meet: 'protoDoor', npc: 'sci',
    brief: [I('У двери центра стоит женщина в белом. Смотрит прямо на тебя.')],
    talk: [M('Наконец-то. Вы опоздали на два дня.'), I('Поезд... задержался.'),
      M('Поезд никогда не задерживается. Ладно. Я Марина, ведущий инженер программы.'),
      M('Бейдж у вас есть, пропуск тоже. Пройдём формальности — и в работу.'),
      M('Комната, душ, ужин. Вы, похоже, давно нормально не ели.'), I('Давно.')],
    after: (s) => { const sv = s.game.surv; sv.flags.inside = true; sv.eat(100); sv.warm(100); },
    done: [],
  },
  {
    title: 'Анкета',
    brief: [I('Марина задаёт вопросы по анкете оператора. Отвечать надо так, чтобы не выдать себя.')],
    obj: 'Ответь на вопросы Марины', quiz: [
      { q: 'Ваш табельный номер? Он есть в анкете.', opts: [['Посмотреть на бейдж и прочитать вслух', 0], ['Назвать первые цифры, что пришли в голову', 35], ['Сказать, что не помнишь', 20]] },
      { q: 'Где вы работали до программы?', opts: [['«На железной дороге. В депо»', 10], ['«Не могу сказать. Подписка»', 0], ['«Нигде»', 40]] },
      { q: 'Вы понимаете, что оператор находится внутри симуляции весь срок теста?', opts: [['«Конечно. Я читал условия»', 0], ['«Внутри? Как это — внутри?»', 40], ['Промолчать и кивнуть', 10]] },
    ],
    doneFn: (s) => s.sus < 40 ? [M('Хорошо. Вы спокойнее, чем прошлый кандидат.')] : [M('...Странно. В анкете написано иначе. Ладно, разберёмся позже.')],
    done: [],
  },
  {
    title: 'Симуляция', when: [2041, 2, 10],
    start: (s) => s.hooks.enterSim(),
    brief: [M('Первый сеанс. Это модель вашей линии: мы собрали её по старым записям с камер.'), M('Нам нужна реакция на опасность. Крыша поезда, быстрее ста. Десять секунд.')],
    obj: 'В симуляции продержись на крыше быстрее 100 км/ч', timer: 10,
    cond: (g) => g.mode === 'walk' && !!g.carrier && g.carrier.v * 3.6 > 100,
    done: [M('Пульс сто восемьдесят. Страх настоящий. Отлично.')],
  },
  {
    title: 'Реалити-крашер',
    start: (s) => { s.game.surv.flags.created = false; },
    brief: [M('Теперь инструмент оператора. Реалити-крашер.'), M('Нажмите «Создать» — клавиша E — и симуляция поставит на путь новый состав.')],
    obj: 'Создай поезд Реалити-крашером (E или кнопка «Создать»)', cond: (g) => !!g.surv.flags.created, crusher: true,
    after: (s) => s.hooks.exitSim(),
    done: [M('Вы им пользуетесь, будто родились с ним.'), I('Люди на платформе обернулись на гудок. Как живые.')],
  },
  {
    title: 'Записка', when: [2041, 3, 9],
    start: (s) => { s.game.surv.flags.wantNote = true; s.game.surv.refresh(); },
    brief: [I('У двери центра кто-то обронил листок.')],
    obj: 'Подбери записку у двери центра', cond: (g) => !!g.surv.flags.note,
    done: [N('«Операторов копируют целиком. Копия остаётся в тесте. Оригинал больше не нужен».'),
      N('«Оператор №0 сбежал с поезда. Если вместо него приедет кто-то другой — не задавайте вопросов. Запуск 14 марта».'),
      I('Оригинал больше не нужен.')],
  },
  {
    title: 'Директор', meet: 'protoPlat', npc: 'dir', choice: true,
    brief: [M('Вас ждёт директор. На платформе. Он не любит ждать.')],
    talk: (s) => [D('Сядьте. Ваши данные не совпали с оператором. Ни отпечатки, ни зубы.'), D('Кто вы?'), I('Человек с Конечной.'),
      D(s.sus >= 50 ? 'Я так и думал. Марина заметила ещё на анкете.' : 'Марина за вас ручалась. Хорошо врёте.'),
      D('Запуск через пять дней. Финансирование горит. Искать нового оператора некогда.'),
      D('Вас никто не ищет. Документов нет. Это даже удобнее.'),
      D('Вас скопируют. Имя сотрём из всех записей. Внутри вы будете думать, что это работа.'), I('А если я откажусь?'),
      D('Состав 23:58 ходит только в одну сторону.')],
    done: [],
  },
];
// ветка «бежать»: последний зацеп на том же составе
export const RUN = {
  title: 'Последний зацеп', ends: 'run',
  start: (s) => { s.trainCalled = false; },
  brief: [I('Состав стоит у платформы. Двери закрываются.')],
  obj: 'Беги к составу без номера и зацепись', cond: onProtocol, waitTrain: true,
  done: [],
};
MISSIONS.forEach((m) => { if (m.when) m.day = dayOf(...m.when); });

export const ENDINGS = {
  truth: { name: 'Тестер №0', kind: 'Основная', lines: [
    'Тебя отвели в подвал. Сервер гудел, как контактный провод.',
    'Марина не смотрела в глаза. «Это не больно», — сказала она.',
    'Ты закрыл глаза на Конечной. А открыл — у двери склада, которой раньше не было.',
    'Имя стёрли из всех записей. Осталась строка в журнале.',
    '[AI PROTOCOL] Тест №4471 запущен. Оператор: Тестер №0'] },
  run: { name: 'Последний зацеп', kind: 'Другая', lines: [
    'Ты успел. Поручень, лёд, сто километров в час.',
    'Состав шёл без огней. Ты почти поверил, что уехал.',
    'Потом он встал. У той же белой платформы.',
    'Он ходит только в одну сторону. Директор не врал.',
    '[AI PROTOCOL] Тест №4471 запущен. Оператор: Тестер №0'] },
};
export const ENDING_ORDER = ['truth', 'run'];
export function unlockedEndings() { try { return JSON.parse(localStorage.getItem('konechnaya.endings.v1') || '[]'); } catch (e) { return []; } }

// где ждёт собеседник
export function meetPlace(kind, px) {
  if (kind === 'camp') return { x: 36, y: 0, z: -11.5, text: 'к вагону на Конечной', at: 'у вагона на Конечной' };
  if (kind === 'protoDoor') return { x: PX, y: 0, z: 13, text: 'к двери центра (за забором)', at: 'у двери центра' };
  if (kind === 'protoPlat') return { x: PX + 40, y: PLATFORM_H, z: 0.6, text: 'на платформу центра', at: 'на платформе центра' };
  const k = stationIndexAt(px), X = k * STATION_SPACING;
  return { x: X + 138, y: PLATFORM_H, z: 0.6, text: `в конец платформы «${stationName(k)}»`, at: `в конце платформы «${stationName(k)}»` };
}

export class Story {
  constructor({ game, ui, audio, weather }) {
    Object.assign(this, { game, ui, audio, weather });
    this.missions = MISSIONS;
    this.idx = 0; this.on = false; this.phase = 'idle';
    this.log = []; this.subs = []; this.subT = 0; this.t = 0; this.prog = 0;
    this.deaths = 0; this.sus = 0; this.branch = false; this.ending = null;
    this.hooks = {};
    this.load();
    game.onTrick = () => {};
    const sub = $('subs');
    if (sub) sub.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.subT = Math.min(this.subT, 0.01); });
  }

  get cur() {
    if (this.idx < this.missions.length) return this.missions[this.idx];
    if (this.ending) return null;
    if (this.branch) return this.idx === this.missions.length ? RUN : null;
    return null;
  }
  get finished() { return !!this.ending; }
  get chapter() { let c = CHAPTERS[0]; for (const h of CHAPTERS) if (this.idx >= h.from) c = h; return c; }
  load() {
    try {
      const s = JSON.parse(localStorage.getItem('konechnaya.story.v1') || 'null');
      if (s) { this.idx = s.idx || 0; this.log = s.log || []; this.deaths = s.deaths || 0; this.sus = s.sus || 0; this.branch = !!s.branch; this.ending = s.ending || null; }
    } catch (e) { /* */ }
  }
  save() { try { localStorage.setItem('konechnaya.story.v1', JSON.stringify({ idx: this.idx, log: this.log.slice(-80), deaths: this.deaths, sus: this.sus, branch: this.branch, ending: this.ending })); } catch (e) { /* */ } }
  reset() { this.idx = 0; this.log = []; this.phase = 'idle'; this.deaths = 0; this.sus = 0; this.branch = false; this.ending = null; this.choiceAsk = false; this.save(); }

  // реплика: строка (говорит «Ты») или [кто, текст]
  say(line) {
    const [who, text] = Array.isArray(line) ? line : ['Ты', line];
    const c = this.game.clock;
    this.log.push({ who, text, me: who === 'Ты', day: c.day, time: c.time });
    this.subs.push([who, text]);
    this.save();
  }

  start() {
    this.on = true;
    if (this.ending) { this.ui.toast(`Сюжет пройден: концовка «${ENDINGS[this.ending].name}». Сбрось прогресс, чтобы пройти заново`); return; }
    if (!this.cur) { this.phase = 'passed'; this.t = 0; this.choiceAsk = true; return; }
    if (this.phase === 'idle' || this.phase === 'passed') this.begin();
  }
  stop() { this.on = false; this.phase = 'idle'; this.subs = []; $('subs').classList.add('hidden'); $('objective').classList.add('hidden'); }

  begin() {
    const m = this.cur;
    this.phase = 'brief'; this.t = 0; this.prog = 0; this.dist = 0; this.trainRef = null; this.cbase = null; this.qi = 0; this.asking = false;
    const c = this.game.clock;
    if (m.day && c.jumpTo(m.day) && this.game.onDateJump) this.game.onDateJump();
    if (m.start) m.start(this);
    const chap = CHAPTERS.slice().reverse().find((h) => h.from === this.idx);
    this.banner(`<small>${chap ? esc(chap.name) + ' · ' : ''}Миссия ${this.idx + 1} · ${c.monthYear}</small>${esc(m.title)}`, 'start');
    this.meet = m.meet ? meetPlace(m.meet, this.game.p.x) : null;
    m.brief.forEach((b) => this.say(b));
    this.needsAttention = true;
    if (this.game.onMessage) this.game.onMessage('lexa');
  }

  objectiveText() {
    const m = this.cur;
    if (!m) return '';
    if (m.meet && this.meet) {
      const d = Math.hypot(this.meet.x - this.game.p.x, this.meet.z - this.game.p.z);
      const who = { valera: 'с Валерой', sci: 'с Мариной', dir: 'с директором' }[m.npc] || '';
      return `Встреться ${who} ${this.meet.at}: ${d < 3 ? 'рядом' : fmt(d) + ' м'}`;
    }
    if (m.waitTrain) {
      const c = this.game.clock, left = Math.round((23 * 60 + 58) - c.min);
      const k = stationIndexAt(this.game.p.x);
      const where = m === RUN || isEnd(k) ? '' : ' · ты не на Конечной!';
      return `${m.obj}${left > 0 && !this.trainCalled ? ` · до поезда ${left} мин` : ''}${where}`;
    }
    if (m.quiz) return `${m.obj} · подозрение ${Math.min(100, this.sus)}%`;
    if (m.count) return `${m.obj}: ${Math.min(m.need, this.prog)} / ${m.need}`;
    if (m.timer) return `${m.obj}: ${Math.min(m.timer, this.prog).toFixed(0)} / ${m.timer} с`;
    if (m.dist) return `${m.obj}: ${fmt(Math.min(m.dist, this.prog))} / ${fmt(m.dist)} м`;
    return m.obj;
  }

  banner(html, kind) {
    const el = $('mbanner');
    el.innerHTML = html; el.className = 'mb ' + kind;
    void el.offsetWidth; el.classList.add('show');
    clearTimeout(this.bT);
    this.bT = setTimeout(() => el.classList.remove('show'), kind === 'start' ? 3800 : 4800);
  }

  passed() {
    const m = this.cur;
    this.banner(`ГОТОВО<small>${esc(m.title)}</small>`, 'pass');
    if (this.audio.tone) [523, 659, 784].forEach((f, i) => this.audio.tone(f, 0.5, 0.08, 'triangle', i * 0.12));
    (m.doneFn ? m.doneFn(this) : m.done).forEach((d) => this.say(d));
    if (m.after) m.after(this);
    if (m.ends) { this.phase = 'passed'; this.idx++; this.finish(m.ends); return; }
    this.idx++;
    this.phase = 'passed'; this.t = 0; this.meet = null;
    if (m.choice) this.choiceAsk = true;
    this.save();
  }

  get waiting() { const m = this.cur; return this.on && m && m.meet && this.meet && (this.phase === 'brief' || this.phase === 'active') ? this.meet : null; }
  talkLines() { const m = this.cur; return m && (typeof m.talk === 'function' ? m.talk(this) : m.talk); }
  get npc() { return (this.cur && this.cur.npc) || 'valera'; }
  talked() { if (this.cur && this.cur.meet) { this.subs = []; this.subT = 0; this.passed(); } }

  // финальный выбор
  options() { return [{ id: 'truth', text: 'Согласиться. Хотя бы будет тепло' }, { id: 'run', text: 'Бежать к составу без номера' }]; }
  choose(id) {
    if (id.startsWith('q')) { // ответ на вопрос анкеты
      const [qi, oi] = id.slice(1).split(':').map(Number);
      const q = this.cur.quiz[qi];
      this.sus += q.opts[oi][1];
      if (q.opts[oi][1] >= 30) this.ui.toast('Марина что-то записала в планшет', 'warn');
      this.qi = qi + 1; this.asking = false; this.save();
      return;
    }
    if (id === 'run') { this.branch = true; this.save(); this.on = true; this.begin(); return; }
    this.finish('truth');
  }
  finish(id) {
    this.ending = id; this.phase = 'idle'; this.on = false; this.subs = [];
    const u = unlockedEndings(); if (!u.includes(id)) u.push(id);
    try {
      localStorage.setItem('konechnaya.endings.v1', JSON.stringify(u));
      localStorage.setItem('konechnaya.done', '1'); // меню трилогии открывает Gore Zone
    } catch (e) { /* */ }
    this.save();
    $('objective').classList.add('hidden');
    if (this.onEnding) this.onEnding(id);
  }

  failed() {
    if (this.on) { this.deaths++; this.save(); }
    if (!this.on || this.phase !== 'active' || (this.cur && (this.cur.meet || this.cur.waitTrain))) return;
    if (this.cur.dist || this.cur.timer || this.cur.arrive) {
      this.banner('НЕ ВЫШЛО<small>Попробуй снова</small>', 'fail');
      this.prog = 0; this.dist = 0; this.phase = 'brief'; this.t = 2;
    }
  }

  update(dt) {
    const g = this.game;
    const subEl = $('subs');
    if (this.subT > 0) { this.subT -= dt; if (this.subT <= 0) subEl.classList.add('hidden'); }
    if (this.subT <= 0 && this.subs.length) {
      const [who, s] = this.subs.shift();
      subEl.innerHTML = `<b>${esc(who)}:</b> ${esc(s)}`;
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
      if (this.choiceAsk && this.t > (this.subs.length ? 1e9 : 2) && this.subT <= 0) { this.choiceAsk = false; if (this.onChoice) this.onChoice(this.options(), { sub: 'Директор ждёт ответа', title: 'Что дальше?' }); }
      if (this.cur && this.t > 6 && !this.choiceAsk && !this.subs.length) this.begin();
    } else if (this.phase === 'active') {
      const m = this.cur, t = riding(g);
      if (m.waitTrain && !this.trainCalled) {
        const c = g.clock;
        if (m === RUN || c.min >= 23 * 60 + 54 || c.min < 60) { this.trainCalled = !!this.hooks.protocolTrain(m === RUN ? PROTO_I : 0); }
      }
      if (m.quiz) {
        if (this.qi >= m.quiz.length) this.passed();
        else if (!this.asking && this.subT <= 0 && !this.subs.length && this.onChoice) {
          this.asking = true;
          const q = m.quiz[this.qi];
          this.onChoice(q.opts.map((o, i) => ({ id: `q${this.qi}:${i}`, text: o[0] })), { sub: `Вопрос ${this.qi + 1} из ${m.quiz.length} · подозрение ${Math.min(100, this.sus)}%`, title: q.q, keepPlay: true });
        }
      } else if (m.count) {
        this.prog = m.count(g);
        if (this.prog >= m.need) this.passed();
      } else if (m.cond && !m.timer && m.cond(g)) this.passed();
      else if (m.timer) {
        if (m.cond(g)) this.prog += dt; else this.prog = Math.max(0, this.prog - dt * 2);
        if (this.prog >= m.timer) this.passed();
      } else if (m.dist) {
        if (t && (!m.train || t.typeKey === m.train)) this.prog += t.v * dt;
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
