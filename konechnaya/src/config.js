// Общие константы мира
export const STATION_SPACING = 2400;   // м между станциями
export const PLATFORM_HALF = 150;      // половина длины ровной части платформы
export const PLATFORM_RAMP = 16;       // длина пандуса
export const PLATFORM_H = 1.15;        // высота платформы
export const PLATFORM_HALF_W = 2.5;    // половина ширины островной платформы
export const TRACK_Z = [-4.3, 4.3];    // путь 0 — на восток (+X), путь 1 — на запад (−X)
export const TRACK_DIR = [1, -1];
export const CAR_HALF_W = 1.6;
export const FLOOR_Y = 1.3;
export const BODY_BOTTOM = 1.05;
export const WIRE_Y = 6.35;            // контактный провод
export const MESSENGER_Y = 7.7;        // несущий трос
export const POLE_SPACING = 60;
export const POLE_Z = 8.2;
export const GRAVITY = 18;

// Конечная — нулевая станция: с неё начинается игра. Линия та же, что в «Зацепере», только через 25 лет.
export const STATION_NAMES = [
  'Конечная', 'Заречье', 'Берёзки', 'Сортировочная', 'Новые Дачи', 'Депо', 'Промзона',
  'Лесная', 'Красный Луч', 'Озёрная', 'Платформа 47 км', 'Тихая', 'Кирпичный завод',
  'Садовая', 'Рябиновка', 'Узловая', 'Пасмурная', 'Северный вокзал', 'Дачная', 'Совхоз',
  'Электрозавод', 'Платформа 63 км', 'Солнечная', 'Товарная', 'Сосновый Бор', 'Мостовая',
  'Каменка', 'Старый парк', 'Огни', 'Вагоноремонтная', 'Ключи', 'Луговая'
];
// закрытая платформа исследовательского центра: туда приходит состав 23:58
export const PROTO_I = 50;
export const PROTO_NAME = 'НИЦ «Протокол»';
export const isEnd = (i) => i !== PROTO_I && STATION_NAMES[((i % STATION_NAMES.length) + STATION_NAMES.length) % STATION_NAMES.length] === 'Конечная';

export function stationIndexAt(x) { return Math.round(x / STATION_SPACING); }
export function stationName(i) {
  if (i === PROTO_I) return PROTO_NAME;
  const n = STATION_NAMES.length;
  return STATION_NAMES[((i % n) + n) % n];
}

export const kmh = (ms) => ms * 3.6;
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
