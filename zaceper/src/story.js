// Сюжет: цепочка миссий от Лёхи. Реплики приходят субтитрами и в «Сообщения» телефона.
import { TR } from '../../shared/i18n.js';
import { STATION_SPACING, PLATFORM_H, stationIndexAt, stationName } from './config.js';
import { stationKind } from './world.js';
const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString('ru-RU');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const riding = (g) => (g.mode === 'hang' || g.mode === 'climb') && g.attach ? g.attach.train : g.carrier;

// встречи: Лёха ждёт в месте у ближайшей станции, разговор — сценкой
import { dayOf } from './clock.js';
const L = (t) => [TR('Лёха'), t], I = (t) => [TR('Ты'), t], V = (t) => [TR('Вика'), t], S = (t) => [TR('Серёга'), t], P = (t) => [TR('Петрович'), t];
export const MISSIONS = [
  {
    title: TR('Знакомство'), reward: 50, meet: 'behind',
    brief: [TR('Здарова. Это Лёха. Говорят, ты хочешь в зацеп.'), TR('Не по телефону. Подходи {place}. Я в красной олимпийке.')],
    talk: [L(TR('О, пришёл. Я Лёха. Снимаю зацеп третий год.')), I(TR('Видел твой канал. Хочу так же.')),
      L(TR('Так же — это сначала пару раз чуть не сорваться. Шучу. Почти.')),
      L(TR('Правило одно: провод над головой — три тысячи вольт. Он не прощает.')), I(TR('Понял. С чего начнём?')),
      L(TR('С поручня. Пошли на платформу, электричка скоро.'))],
    done: [],
  },
  {
    title: TR('Первый зацеп'), reward: 100,
    brief: [TR('Здарова. Это Лёха. Говорят, ты хочешь в зацеп.'), TR('Начнём с простого. Подойди к поезду на станции, наведи прицел на поручень у двери и зажми кнопку руки.')],
    obj: TR('Схватись за поручень поезда'),
    cond: (g) => g.mode === 'hang',
    done: [TR('Норм хват. Запомни: отпустишь обе руки — сорвёшься.')],
  },
  {
    title: TR('Двумя руками'), reward: 150,
    brief: [TR('Теперь главное. Когда поезд едет, держись двумя руками. На одной хват тает вдвое быстрее.')],
    obj: TR('Провиси на двух руках на едущем поезде'), timer: 10,
    cond: (g) => g.mode === 'hang' && g.holdCount === 2 && g.attach.train.v > 3,
    done: [TR('Вот. Чувствуешь, как тянет? Это ещё медленно.')],
  },
  {
    title: TR('Зацеп на ходу'), reward: 200,
    brief: [TR('Поезд уже тронулся — не повод стоять. Догони, прыгни и хватайся.'), TR('Только пока он медленный. Быстрее двадцати даже не пробуй.')],
    obj: TR('Зацепись за поезд, который уже едет'), trick: /^Зацеп (на ходу|в прыжке)/,
    done: [TR('Вот это уже похоже на зацеп.')],
  },
  {
    title: TR('До следующей'), reward: 250,
    brief: [TR('Доедь так до следующей станции. У платформы ноги поджимай, а то зацепишь край.')],
    obj: TR('Доедь зацепом до следующей станции'), arrive: 300,
    done: [TR('Живой? Отлично. Дальше будет интереснее.')],
  },
  {
    title: TR('Перегон'), reward: 350,
    brief: [TR('Теперь выносливость. Четыре километра на одном составе.'), TR('На станциях можно перехватиться и выдохнуть, но с поезда не сходи — начнёшь сначала.')],
    obj: TR('Проедь 4 км на одном поезде, не слезая'), dist: 4000, oneTrain: true,
    done: [TR('Четыре километра. Руки как чужие, да? Привыкнешь.')],
  },
  {
    title: TR('Разбор'), reward: 100, meet: 'behind',
    brief: [TR('Видел, как ты доехал. Надо поговорить. Жду {place}.')],
    talk: [L(TR('Ну ты дал. Ноги у платформы чуть не оставил.')), I(TR('Да там край близко...')),
      L(TR('Край всегда близко. Поджимай заранее, а не когда уже скребёт.')),
      L(TR('Дальше — крыша. Там и кадры, и провод.')), I(TR('Не боишься, что я сорвусь?')),
      L(TR('Боюсь. Поэтому и говорю. Слушай меня — и будешь жить.'))],
    done: [],
  },
  {
    title: TR('Крыша'), reward: 300,
    brief: [TR('С крыши снимать — совсем другой контент.'), TR('Повисни на поручне и зажми W — на телефоне «Наверх» или стик вверх. Сам доберёшься перехватами до края крыши. И сразу пригнись: над головой 3000 вольт.')],
    obj: TR('Залезь на крышу поезда'),
    cond: (g) => g.mode === 'walk' && !!g.carrier,
    done: [TR('Вид, да? Только не вставай под проводом.')],
  },
  {
    title: TR('Встречный'), reward: 300,
    brief: [TR('Самый страшный кадр — когда встречный проносится в метре от тебя.'), TR('Катайся, пока мимо по соседнему пути не пролетит поезд. Голову не высовывай.')],
    obj: TR('Дождись, чтобы встречный пронёсся рядом'), trick: /На волоске|Встречный рядом/,
    done: [TR('Ветер от встречного чуть не сдул, да? Вот за такое и смотрят.')],
  },
  {
    title: TR('Камера'), reward: 200,
    brief: [TR('Без камеры это не считается. В ларьке «Снаряга» на станции есть экшн-камера. Подкопи и купи.')],
    obj: TR('Купи экшн-камеру в ларьке'),
    cond: (g) => g.owned.has('camera'),
    done: [TR('Теперь каждый метр — деньги. Монтаж за мной.')],
  },
  {
    title: TR('Селфи'), reward: 250,
    brief: [TR('Камера есть — теперь лицо. Все сейчас помешаны на селфи, подписчики хотят видеть тебя, а не рельсы.'), TR('Сделай два селфи на ходу: держи R, на телефоне — кнопку «Селфи».')],
    obj: TR('Сделай селфи на ходу'), trick: /^Селфи/, need: 2,
    done: [TR('Балаклава, скорость в кадре. Огонь.')],
  },
  {
    title: TR('Машинист'), reward: 100, meet: 'end', npc: 'driver',
    brief: [TR('Тебя заметил машинист. Петрович, старый. Говорит, ждёт {place}.'), TR('Не бойся, не сдаст. Наверное.')],
    talk: [P(TR('Значит, это ты на моей электричке катаешься.')), I(TR('Ну... да.')),
      P(TR('Тридцать лет вожу. Знаешь, сколько я вас таких видел? И не всех потом на платформе.')),
      P(TR('Дуга — не искра. Она тебя за полметра достанет, если провод мокрый.')), I(TR('Я пригибаюсь.')),
      P(TR('Пригибаешься... Увижу у токоприёмника — встану посреди перегона и сдам в полицию. Понял?')), I(TR('Понял.')),
      P(TR('И ещё. Если когда-нибудь надоест — приходи в депо. Нормальное дело покажу.'))],
    done: [TR('Петрович? Нормальный мужик. Меня он тоже когда-то гонял.')],
  },
  {
    title: TR('Сапсан'), reward: 600,
    brief: [TR('Пора по-взрослому. «Сапсан» на малых станциях не тормозит. Лови его на остановке — или на ходу, если псих.'), TR('Проедь на нём километр.')],
    obj: TR('Проедь на «Сапсане»'), dist: 1000, train: 'sapsan',
    done: [TR('Двести с лишним в час... Я сам на нём ни разу не решился.'), TR('Старые зацеперы говорят: кто прокатится на всех составах линии, тот однажды доедет до Конечной. Байки, наверное.')],
  },
  {
    title: TR('Через вагон'), reward: 400,
    brief: [TR('Классика крыши — перепрыгнуть с вагона на вагон на ходу.'), TR('Только на прямом, и сразу пригнись после прыжка.')],
    obj: TR('Перепрыгни на крыше с вагона на вагон'), trick: /Прыжок через вагон/,
    done: [TR('Красиво. Только не увлекайся: зазор больше, чем кажется.')],
  },
  {
    title: TR('Под мостом'), reward: 150, meet: 'bridge',
    brief: [TR('Двести пятьдесят в час... Приходи {place}. Разговор есть.')],
    talk: [L(TR('Ты псих, знаешь? Двести пятьдесят.')), I(TR('Ты же сам сказал.')),
      L(TR('Сказал... Мне вчера написал брат одного парня. Тот мой канал смотрел.')), I(TR('И что с ним?')),
      L(TR('В ожоговом. Встал на крыше под проводом. Дуга — и всё.')),
      L(TR('Говорят, ему за тот трюк кто-то заплатил. Кто-то из наших.')),
      I(TR('Я так не встану.')), L(TR('Он тоже так говорил. Ладно. Ночная смена — и последний кадр. Потом решим.'))],
    done: [],
  },
  {
    title: TR('Стриж'), reward: 500,
    brief: [TR('«Стриж» — короткие вагоны и двести в час. Ему ещё и пяти лет нет, такого в канале ещё не было.'), TR('Проедь на нём полтора километра. Он тормозит только на каждой третьей станции.')],
    obj: TR('Проедь на «Стриже»'), dist: 1500, train: 'strizh', script: TR('Стриж'),
    done: [TR('Трясёт, да? Маленькие вагоны качает сильнее.')],
  },
  {
    title: TR('Вся линия'), reward: 300,
    brief: [TR('Подписчики спрашивают, где мы снимаем. Покажем всю линию.'), TR('Побывай на четырёх разных станциях.')],
    obj: TR('Побывай на разных станциях'), count: (g) => g.today.stations.length, need: 4,
    done: [TR('Карту линии нарисую в описании. Без депо, конечно.')],
  },
  {
    title: TR('Ночная смена'), reward: 500,
    brief: [TR('Ночью электрички не ходят, только товарняки и экспрессы. Темно, никого.'), TR('Дождись ночи — после десяти вечера — и проедь на товарняке полтора километра.')],
    obj: TR('Ночью проедь на товарняке'), dist: 1500, train: 'freight', night: true,
    done: [TR('Кадры огонь. Свет фонарей, дождь... Подписчики в шоке.')],
  },
  {
    title: TR('Под проводом'), reward: 1500,
    brief: [TR('Последнее. Кадр, который никто не снимал: крыша, больше 120 в час, провод над головой.'), TR('Двадцать секунд. Пригнись и не подходи к токоприёмнику.')],
    obj: TR('Продержись на крыше быстрее 120 км/ч'), timer: 20,
    cond: (g) => g.mode === 'walk' && !!g.carrier && g.carrier.v * 3.6 > 120,
    done: [TR('Есть. Это лучшее, что у нас было. Приходи, обсудим.')],
  },
  {
    title: TR('Разговор'), reward: 0, meet: 'end', choice: true,
    brief: [TR('Жду {place}. Это важно.')],
    talk: [L(TR('Ролик залетел. Миллион за ночь.')), I(TR('Так это же круто?')),
      L(TR('Вчера на Сортировочной парень сорвался. Насмерть. Ему было двадцать три.')),
      L(TR('Мне пишут рекламщики. Хотят ещё. Жёстче.')), I(TR('А ты что?')),
      L(TR('И ещё. Вика нашла запись с его камеры. Говорит, там слышно, кто ему заплатил.')),
      L(TR('Я не знаю, что дальше. Решай сам.'))],
    done: [],
  },
];
// где Лёха ждёт: от вида ближайшей станции
export function meetPlace(kind, px, world) {
  const k = stationIndexAt(px), X = k * STATION_SPACING, sk = stationKind(k), nm = stationName(k);
  const gy = (x, z) => (world && world.heightAt ? world.heightAt(x, z) : 0);
  if (kind === 'bridge' && sk === 'big') return { x: X + 97, y: PLATFORM_H, z: -0.9, text: TR`под пешеходный мост на «${nm}»`, at: TR`под мостом на «${nm}»` };
  if (kind === 'end' || sk === 'small') return { x: X + 138, y: PLATFORM_H, z: 0.6, text: TR`в конец платформы «${nm}»`, at: TR`в конце платформы «${nm}»` };
  if (sk === 'big') return { x: X - 10, y: gy(X - 10, 34.5), z: 34.5, text: TR`за вокзал «${nm}», с обратной стороны здания`, at: TR`за вокзалом «${nm}»` };
  return { x: X + 22, y: gy(X + 22, 24), z: 24, text: TR`за кассы на «${nm}» (за путями)`, at: TR`за кассами на «${nm}»` };
}
// После восьмой миссии — выбор. От него и от того, как ты прошёл сюжет, зависит концовка.
const BEFORE_CHOICE = [
  TR('Ролик залетел. Миллион за ночь.'),
  TR('Только знаешь... Вчера на Сортировочной парень сорвался. Насмерть. Ему было двадцать три.'),
  TR('Мне пишут рекламщики. Хотят ещё. Жёстче.'),
  TR('Я не знаю, что дальше. Решай сам.'),
];
// дополнительная миссия, если выбрал «ещё ролик»
export const FINAL_STUNT = {
  title: TR('Последний кадр'), reward: 3000, final: true,
  brief: [TR('Ладно. Тогда так: встань во весь рост на крыше, больше девяноста в час. Пять секунд.'), TR('Держись у самого края, подальше от провода. Я... не буду смотреть.')],
  obj: TR('Стой во весь рост на крыше быстрее 90 км/ч'), timer: 5,
  cond: (g) => g.mode === 'walk' && !!g.carrier && !g.crouch && g.carrier.v * 3.6 > 90,
  done: [],
};
// ветка «Предатель»: кто заплатил парню на Сортировочной
export const TRAITOR = [
  {
    title: TR('Улика'), reward: 0, meet: 'behind', npc: 'vika',
    brief: [TR('Вика ждёт тебя {place}. Она монтирует мои ролики, ей можно верить.')],
    talk: [V(TR('Ты от Лёхи? Я Вика. Смотри сюда, это с камеры того парня. Последние секунды.')),
      V(TR('Слышишь голос за кадром? «Встань во весь рост — получишь десятку».')), I(TR('Знакомый голос...')),
      V(TR('Серёга. Охранник с вокзала.')), I(TR('Он же нас всегда в депо пускал.')),
      V(TR('Пускал. И принимал ставки — на тех, кто сорвётся. На тебя, кстати, тоже ставят.'))],
    done: [],
  },
  {
    title: TR('Предатель'), reward: 0, meet: 'bridge', npc: 'guard',
    brief: [TR('Серёга? Не может быть... Он сейчас {place}, на смене. Будь осторожен.')],
    talk: [S(TR('О, звезда. Чего хотел?')), I(TR('Сортировочная. Десятка. Это был ты.')),
      S(TR('Парень сам полез. Я только деньги держал.')),
      S(TR('А на тебя знаешь, сколько поставили? Что ты не доедешь до конца сезона.')), I(TR('Доеду.')),
      S(TR('Посмотрим. Крыша электрички, на ходу. Залезай — поговорим по-взрослому.'))],
    done: [],
  },
  {
    title: TR('На ходу'), reward: 0, ends: 'traitor',
    brief: [TR('Не ходи туда. Он здоровый и он не шутит.'), TR('...Ладно. Я на связи. Пригибайся под проводом.')],
    obj: TR('Жди Серёгу на крыше электрички на ходу'), timer: 8,
    cond: (g) => g.mode === 'walk' && !!g.carrier && g.carrier.typeKey === 'elektrichka' && g.carrier.v * 3.6 > 40,
    done: [],
  },
];
export const ALL_TRAINS = ['elektrichka', 'lastochka', 'dnipro', 'sapsan', 'ivolga', 'aero', 'strizh', 'passenger', 'freight'];
// даты глав: сентябрь 2014 — июнь 2015
const WHEN = [[2014,9,6],[2014,9,7],[2014,9,13],[2014,9,20],[2014,9,27],[2014,10,11],[2014,10,18],[2014,11,1],[2014,11,15],[2014,11,29],
  [2014,12,13],[2015,1,10],[2015,1,24],[2015,2,14],[2015,3,1],[2015,3,21],[2015,4,11],[2015,4,25],[2015,5,16],[2015,5,30]];
MISSIONS.forEach((m, i) => { if (WHEN[i]) m.when = dayOf(...WHEN[i]); });
FINAL_STUNT.when = dayOf(2015, 6, 6);
TRAITOR.forEach((m, i) => { m.when = dayOf(2015, 6, 1 + i * 2); });
export const ENDINGS = {
  vbad: { name: TR('Прямой эфир'), kind: TR('Очень плохая'), lines: [
    TR('Ты встал во весь рост. Ветер, дождь, сто километров в час.'),
    TR('Трансляцию смотрели сорок тысяч человек.'),
    TR('Вспышку они увидели раньше, чем поняли, что случилось.'),
    TR('Запись удалили через час. Её успели скачать.'),
    TR('Лёха больше никогда не выходил на связь.')] },
  bad: { name: TR('Миллион просмотров'), kind: TR('Плохая'), lines: [
    TR('Ты выстоял. Ролик набрал миллион за ночь.'),
    TR('Потом второй. Потом третий.'),
    TR('Лёха перестал отвечать. Ты снимал уже один.'),
    TR('Реклама в пабликах, фанаты, интервью. И каждый раз — чуть быстрее, чуть выше.'),
    TR('Остановиться так и не получилось.')] },
  normal: { name: TR('Обычная жизнь'), kind: TR('Нормальная'), lines: [
    TR('Ты удалил карту депо и продал экшн-камеру.'),
    TR('Учёба, подработка, друзья. Обычные вечера.'),
    TR('Иногда, стоя на платформе, ты слышишь, как гудит провод.'),
    TR('И просто ждёшь свою электричку. Внутри.')] },
  good: { name: TR('Лёха'), kind: TR('Хорошая'), lines: [
    TR('Ты позвонил Лёхе. Говорили до утра.'),
    TR('Летом 2015-го вы сняли новый ролик — без зацепов.'),
    TR('Про парня с Сортировочной. Про то, как бьёт дуга. Про тех, кто не доехал.'),
    TR('Его показали в школах по всей области.'),
    TR('Лёха теперь волонтёр. Ты — монтажёр. Канал жив.')] },
  best: { name: TR('Кабина'), kind: TR('Самая лучшая'), lines: [
    TR('Ты не сорвался ни разу. И всё равно решил, что хватит.'),
    TR('Осенью ты пошёл учиться на машиниста.'),
    TR('В 2018-м ты впервые сам повёл «Ласточку».'),
    TR('На одной станции парень с экшн-камерой примеривался к поручню последнего вагона.'),
    TR('Ты дал гудок. Он опустил камеру и остался на платформе.'),
    TR('Лучший кадр в твоей жизни. И его никто не снимал.')] },
  traitor: { name: TR('Предатель'), kind: TR('Месть'), lines: [
    TR('Он поднялся на крышу на перегоне. Без слов — сразу на тебя.'),
    TR('Вы сцепились у самого края. Ветер, сто километров в час.'),
    TR('Ты вывернулся и толкнул его назад. Он выпрямился во весь рост — прямо под провод.'),
    TR('Вспышка. Электричка шла дальше, как будто ничего не случилось.'),
    TR('Вика выложила запись с Сортировочной. Ставки закрыли. Про Серёгу написали: «несчастный случай».'),
    TR('Только ты знаешь, что это был не случай.')] },
  secret: { name: TR('Конечная'), kind: TR('Секретная'), lines: [
    TR('Последняя электричка до Конечной ушла в 23:58. Ты был в ней один.'),
    TR('Станция заброшена лет двадцать. Табло погасло, фонарь мигает.'),
    TR('На бетонном столбе выцарапано: «ЛЁХА, 2006».'),
    TR('Ты открыл телефон. Все сообщения от Лёхи на месте. С номера, которого не существует.'),
    TR('Новое сообщение: «Спасибо, что доехал. Теперь — домой. Внутри вагона».')] },
};
export const ENDING_ORDER = ['vbad', 'bad', 'normal', 'good', 'best', 'traitor', 'secret'];
export function unlockedEndings() { try { return JSON.parse(localStorage.getItem('zaceper.endings.v1') || '[]'); } catch (e) { return []; } }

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
    this.deaths = 0; this.rode = []; this.extra = false; this.branch = false; this.ending = null;
    this.needsAttention = false;
    this.load();
    game.onTrick = (name) => { const m = this.cur; if (this.on && this.phase === 'active' && m && m.trick && m.trick.test(name)) this.prog++; };
    // тап по субтитрам — следующая реплика
    const sub = $('subs');
    if (sub) sub.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.subT = Math.min(this.subT, 0.01); });
  }

  get cur() {
    if (this.idx < this.missions.length) return this.missions[this.idx];
    if (this.ending) return null;
    if (this.extra) return this.idx === this.missions.length ? FINAL_STUNT : null;
    if (this.branch) return TRAITOR[this.idx - this.missions.length] || null;
    return null;
  }
  get finished() { return !!this.ending; }
  load() {
    try {
      const s = JSON.parse(localStorage.getItem('zaceper.story.v1') || 'null');
      if (s && !s.v) { s.idx = [1, 2, 3, 5, 6, 7, 9, 10, 11][s.idx || 0] ?? 11; s.v = 2; } // старое сохранение: 8 миссий без встреч
      if (s && s.v === 2) { const i = s.idx || 0; s.idx = i < 12 ? [0, 1, 2, 4, 6, 7, 9, 12, 14, 17, 18, 19][i] : i + 8; s.v = 3; } // 12 миссий → 20
      if (s) { this.idx = s.idx || 0; this.log = s.log || []; this.deaths = s.deaths || 0; this.rode = s.rode || []; this.extra = !!s.extra; this.branch = !!s.branch; this.ending = s.ending || null; }
    } catch (e) { /* */ }
  }
  save() { try { localStorage.setItem('zaceper.story.v1', JSON.stringify({ v: 3, idx: this.idx, log: this.log.slice(-60), deaths: this.deaths, rode: this.rode, extra: this.extra, branch: this.branch, ending: this.ending })); } catch (e) { /* */ } }
  reset() { this.idx = 0; this.log = []; this.phase = 'idle'; this.deaths = 0; this.rode = []; this.extra = false; this.branch = false; this.ending = null; this.choiceAsk = false; this.save(); }

  say(text, me = false) {
    const c = this.game.clock;
    this.log.push({ text, me, day: c.day, time: c.time });
    if (!me) this.subs.push(text);
    this.save();
  }

  // включить сюжет (из меню)
  start() {
    this.on = true;
    if (this.ending) { this.ui.toast(TR`Сюжет пройден: концовка «${ENDINGS[this.ending].name}». Сбрось прогресс, чтобы пройти заново`); return; }
    if (!this.cur) { this.phase = 'passed'; this.t = 0; this.choiceAsk = true; return; } // выбор ещё не сделан
    if (this.phase === 'idle' || this.phase === 'passed') this.begin();
  }
  stop() { this.on = false; this.phase = 'idle'; this.subs = []; $('subs').classList.add('hidden'); $('objective').classList.add('hidden'); }

  begin() {
    const m = this.cur;
    this.phase = 'brief'; this.t = 0; this.prog = 0; this.dist = 0; this.trainRef = null; this.scriptT = 3; this.cbase = null;
    const c = this.game.clock;
    if (m.when && c.jumpTo(m.when) && this.game.onDateJump) this.game.onDateJump();
    this.banner(TR`<small>Миссия ${this.idx + 1} · ${c.monthYear}</small>${esc(m.title)}`, 'start');
    this.meet = m.meet ? meetPlace(m.meet, this.game.p.x, this.game.world) : null;
    m.brief.forEach((b) => this.say(this.meet ? b.replace('{place}', this.meet.text) : b));
    this.needsAttention = true;
    if (this.game.onMessage) this.game.onMessage('lexa');
  }

  objectiveText() {
    const m = this.cur;
    if (!m) return '';
    if (m.meet && this.meet) {
      const d = Math.hypot(this.meet.x - this.game.p.x, this.meet.z - this.game.p.z);
      return TR`Встреться ${{ vika: TR('с Викой'), guard: TR('с Серёгой'), driver: TR('с Петровичем') }[this.npc] || TR('с Лёхой')} ${this.meet.at || this.meet.text}: ${d < 3 ? TR('рядом') : fmt(d) + TR(' м')}`;
    }
    if (m.trick || m.count) return (m.need || 1) > 1 ? `${m.obj}: ${Math.min(m.need, this.prog)} / ${m.need}` : m.obj;
    if (m.timer) return TR`${m.obj}: ${Math.min(m.timer, this.prog).toFixed(0)} / ${m.timer} с`;
    if (m.dist) return TR`${m.obj}: ${fmt(Math.min(m.dist, this.prog))} / ${fmt(m.dist)} м`;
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
    if (m.reward) { g.money += m.reward; g.addLog(TR`Миссия: ${m.title}`, m.reward); g.save(); }
    this.banner(TR`МИССИЯ ВЫПОЛНЕНА<small>${m.reward ? '+' + fmt(m.reward) + ' ₽' : esc(m.title)}</small>`, 'pass');
    if (this.audio.tone) [523, 659, 784, 1047].forEach((f, i) => this.audio.tone(f, 0.5, 0.09, 'triangle', i * 0.12));
    m.done.forEach((d) => this.say(d));
    if (m.final) { this.phase = 'passed'; this.idx++; this.finish('bad'); return; }
    if (m.ends) { this.phase = 'passed'; this.idx++; this.finish(m.ends); return; }
    this.idx++;
    this.phase = 'passed'; this.t = 0;
    this.meet = null;
    if (this.idx >= this.missions.length && !this.branch) { if (!m.choice) BEFORE_CHOICE.forEach((d) => this.say(d)); this.choiceAsk = true; }
    this.save();
  }

  // Лёха ждёт на месте встречи (пока миссия-встреча идёт)
  get waiting() { const m = this.cur; return this.on && m && m.meet && this.meet && (this.phase === 'brief' || this.phase === 'active') ? this.meet : null; }
  talkLines() { return this.cur && this.cur.talk; }
  get npc() { return (this.cur && this.cur.npc) || 'lexa'; }
  talked() { if (this.cur && this.cur.meet) { this.subs = []; this.subT = 0; this.passed(); } }

  // выбор в конце сюжета
  options() {
    const o = [{ id: 'more', text: TR('Ещё один ролик. Самый жёсткий') }, { id: 'quit', text: TR('Завязать') }, { id: 'traitor', text: TR('Найти того, кто заплатил парню') }];
    if (ALL_TRAINS.every((k) => this.rode.includes(k))) o.push({ id: 'end', text: TR('Поехать на Конечную'), secret: true });
    return o;
  }
  choose(id) {
    if (id === 'more') { this.extra = true; this.save(); this.on = true; this.begin(); return; }
    if (id === 'traitor') { this.branch = true; this.save(); this.on = true; this.begin(); return; }
    if (id === 'end') return this.finish('secret');
    this.finish(this.deaths === 0 ? 'best' : this.deaths <= 3 ? 'good' : 'normal');
  }
  finish(id) {
    this.ending = id; this.phase = 'idle'; this.on = false; this.subs = [];
    const u = unlockedEndings(); if (!u.includes(id)) u.push(id);
    try { localStorage.setItem('zaceper.endings.v1', JSON.stringify(u)); } catch (e) { /* */ }
    this.save();
    $('objective').classList.add('hidden');
    if (this.onEnding) this.onEnding(id);
  }

  failed() {
    if (this.on) { this.deaths++; this.save(); }
    // сорвался на последнем трюке — это и есть концовка
    if (this.on && this.cur && this.cur.final && this.phase === 'active') { this.on = false; setTimeout(() => this.finish('vbad'), 4200); return; }
    if (!this.on || this.phase !== 'active' || (this.cur && this.cur.meet)) return;
    this.banner(TR('МИССИЯ ПРОВАЛЕНА<small>Начни со станции и попробуй снова</small>'), 'fail');
    this.prog = 0; this.dist = 0; this.phase = 'brief'; this.t = 2;
  }

  update(dt) {
    const g = this.game;
    // субтитры
    const subEl = $('subs');
    if (this.subT > 0) { this.subT -= dt; if (this.subT <= 0) subEl.classList.add('hidden'); }
    if (this.subT <= 0 && this.subs.length) {
      const s = this.subs.shift();
      subEl.innerHTML = TR`<b>Лёха:</b> ${esc(s)}`;
      subEl.classList.remove('hidden');
      this.subT = 2.2 + s.length * 0.055;
    }
    const obj = $('objective');
    if (!this.on || g.mode === 'dead') { obj.classList.add('hidden'); return; }
    // на каких составах уже прокатился (для секретной концовки)
    const rt = riding(g);
    if (rt && rt.v > 2 && !this.rode.includes(rt.typeKey)) { this.rode.push(rt.typeKey); this.save(); }
    if (this.cur && this.cur.meet && !this.meet && (this.phase === 'brief' || this.phase === 'active')) this.meet = meetPlace(this.cur.meet, g.p.x, g.world);
    if (this.phase === 'brief') {
      this.t += dt;
      if (this.t > 2.5) this.phase = 'active';
    } else if (this.phase === 'passed') {
      this.t += dt;
      if (this.choiceAsk && this.t > (this.subs.length ? 1e9 : 3) && this.subT <= 0) { this.choiceAsk = false; if (this.onChoice) this.onChoice(this.options()); }
      if (this.cur && this.t > 7 && !this.choiceAsk) this.begin();
    } else if (this.phase === 'active') {
      const m = this.cur, t = riding(g);
      if (m.trick) { if (this.prog >= (m.need || 1)) this.passed(); }
      else if (m.count) {
        const c = m.count(g);
        if (this.cbase == null || c < this.cbase) this.cbase = c - this.prog;
        this.prog = c - this.cbase;
        if (this.prog >= m.need) this.passed();
      } else if (m.cond && !m.timer && m.cond(g)) this.passed();
      else if (m.timer) {
        if (m.cond(g)) this.prog += dt; else this.prog = Math.max(0, this.prog - dt * 2);
        if (this.prog >= m.timer) this.passed();
      } else if (m.dist) {
        // миссия «Сапсан»: если поблизости его нет — он сам приходит на твою станцию и ждёт
        if ((m.train === 'sapsan' || m.script) && (!t || t.typeKey !== m.train) && (this.scriptT = (this.scriptT ?? 3) - dt) <= 0) {
          this.scriptT = 20;
          const near = g.trains.trains.some((q) => q.typeKey === m.train && Math.min(Math.abs(q.x - g.p.x), Math.abs(q.tailX() - g.p.x)) < 3000);
          if (!near) {
            const k = stationIndexAt(g.p.x);
            const tr = g.trains.scriptArrival(m.train, k, g.p.x);
            if (tr) this.say(TR`«${m.script || TR('Сапсан')}» идёт на ${stationName(k)}, путь ${tr.track + 1}. Встанет у платформы${m.train === 'sapsan' ? TR(', ждать будет долго') : ''}. Беги туда.`);
          }
        }
        const okNight = !m.night || g.clock.dark > 0.6;
        if (m.oneTrain && t !== this.trainRef) { this.trainRef = t; this.prog = 0; }
        if (t && (!m.train || t.typeKey === m.train) && okNight) this.prog += t.v * dt;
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
