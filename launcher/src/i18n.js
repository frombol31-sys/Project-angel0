// Angel Launcher: русский и английский язык.
// При запуске запоминаем русский текст каждого элемента и по словарю EN
// подставляем английский. Тексты, которые меняет main.js (ник, статус, ошибки),
// помечены data-dynamic: их main.js переводит сам через t().

(() => {
const EN = {
  "Главная": "Home",
  "Много сборок": "Many instances",
  "Тёмная тема": "Dark theme",
  "Название": "Name",
  "Например, Выживание с модами": "For example, Modded survival",
  "Версия игры": "Game version",
  "У каждой сборки свои миры, моды и настройки. Версию и загрузчик можно поменять потом внизу.": "Each instance has its own worlds, mods and settings. You can change the version and loader later at the bottom.",
  "Удаление стирает папку сборки: её миры, моды и настройки. Игра и Java останутся.": "Deleting erases the instance folder: its worlds, mods and settings. The game and Java stay.",
  "Изменить": "Edit",
  "Как вставлять": "How to paste",
  "Мир, куда положить постройку": "World to put the build into",
  "Обновить": "Refresh",
  "Выберите мир этой сборки и нажмите кнопку: лаунчер положит постройку в мир и скопирует одну команду.": "Choose a world of this instance and press the button: the launcher puts the build into the world and copies one command.",
  "В игре откройте чат (T), вставьте (Ctrl+V) и нажмите Enter. Постройка появится сразу.": "In the game, open the chat (T), paste it (Ctrl+V) and press Enter. The build appears at once.",
  "Если мир был открыт, перед этим один раз введите <code>/reload</code>.": "If the world was open, type <code>/reload</code> once before that.",
  "В чат влезает только 256 символов, поэтому постройка лежит в мире файлом (датапак), а в чат идёт короткая команда. Для чужого сервера выберите «По командам в чат».": "The chat fits only 256 characters, so the build goes into the world as a file (a data pack) and the chat gets a short command. For someone else's server, choose “Chat commands”.",
  "Вы вводите в чат одну команду <code>/function</code> (лаунчер кладёт постройку в мир файлом) или по очереди вставляете команды. Строит сама игра.": "You type one <code>/function</code> command in the chat (the launcher puts the build into the world as a file), or paste commands one by one. The game itself builds.",
  "Постройка одной командой в чат": "Build with one chat command",
  "Одной командой": "One command",
  "По командам в чат": "Chat commands",
  "Открылось окно Microsoft. Войдите в аккаунт, на котором куплен Minecraft.": "A Microsoft window has opened. Sign in to the account that owns Minecraft.",
  "Почта и пароль вводятся на странице Microsoft. Лаунчер их не видит и не хранит, он получает только разрешение на вход в игру. После входа в меню аккаунта появится офлайн-режим.": "You enter your email and password on the Microsoft page. The launcher never sees or stores them, it only gets permission to sign in to the game. After signing in, offline mode appears in the account menu.",
  "Окно не открылось? Войти по коду": "No window? Sign in with a code",
  "Войти по коду": "Sign in with a code",
  "Вход в окне Microsoft": "Sign-in in a Microsoft window",
  "Заставка студии AI Protocol": "AI Protocol studio intro",
  "представляет": "presents",
  "Angel Launcher сделан студией AI Protocol": "Angel Launcher is made by AI Protocol studio",
  "Студия <b>AI Protocol</b>": "Studio <b>AI Protocol</b>",
  "Поиск модов с Modrinth": "Mod search on Modrinth",
  "Моды с Modrinth": "Mods from Modrinth",
  "Найти мод, например sodium или jei": "Find a mod, for example sodium or jei",
  "Поиск модов": "Search mods",
  "Найти": "Search",
  "Моды скачиваются с modrinth.com и проверяются по SHA-1. Показываются только моды для версии и загрузчика сборки. Нужные моды-зависимости (например, Fabric API) ставятся сами.": "Mods are downloaded from modrinth.com and checked by SHA-1. Only mods for the instance's version and loader are shown. Required dependencies (for example, Fabric API) install themselves.",
  "Запуск игры с Fabric, Forge и NeoForge": "Play with Fabric, Forge and NeoForge",
  "Java для игры ставится сама": "Java for the game installs itself",
  "Английский язык": "English language",
  "Постройки": "Builds",
  "Моды": "Mods",
  "Настройки": "Settings",
  "Войти через Microsoft": "Sign in with Microsoft",
  "офлайн": "offline",
  "Свернуть": "Minimize",
  "Закрыть": "Close",
  "Сборки": "Instances",
  "+ Новая сборка": "+ New instance",
  "Папка": "Folder",
  "В этой сборке модов нет.": "No mods in this instance.",
  "Выберите внизу Fabric, Forge или NeoForge и положите .jar-файлы модов в папку mods.": "Pick Fabric, Forge or NeoForge below and put the mod .jar files into the mods folder.",
  "Открыть папку mods": "Open the mods folder",
  "Загрузчик модов": "Mod loader",
  "Наш сервер": "Our server",
  "Адрес не указан": "No address yet",
  "Адрес пока не указан. Когда появится, здесь будет онлайн и кнопка входа.": "No address yet. Once there is one, you will see who is online and a join button here.",
  "Новости": "News",
  "Строитель выдаёт команды для чата": "The builder now gives chat commands",
  "Строитель умеет работать и через Gemini": "The builder can also use Gemini",
  "Ангел-строитель: постройки по описанию": "Angel Builder: builds from a description",
  "Вход через Microsoft и офлайн-режим": "Microsoft sign-in and offline mode",
  "Новый дизайн: полупрозрачное окно": "New look: translucent window",
  "Первая версия лаунчера": "First version of the launcher",
  "Ангел-строитель": "Angel Builder",
  "Опишите постройку словами. ИИ соберёт её из блоков, а вы вставите готовые команды в игру.": "Describe a build in words. The AI puts it together from blocks, and you paste the ready commands into the game.",
  "Какой ИИ строит": "Which AI builds",
  "Ключ <span class=\"ai-name\">Claude</span> API": "<span class=\"ai-name\">Claude</span> API key",
  "Строитель работает через Claude, поэтому нужен ваш личный ключ.": "The builder works through Claude, so it needs your own key.",
  "Зайдите на <b>console.anthropic.com</b> и войдите или зарегистрируйтесь.": "Go to <b>console.anthropic.com</b> and sign in or sign up.",
  "Пополните баланс в разделе Billing (от 5 долларов).": "Add credit under Billing (from 5 dollars).",
  "В разделе API Keys нажмите Create Key и скопируйте ключ.": "Under API Keys, click Create Key and copy the key.",
  "Строитель работает через Gemini от Google, поэтому нужен ваш личный ключ.": "The builder works through Google's Gemini, so it needs your own key.",
  "Зайдите на <b>aistudio.google.com</b> и войдите через аккаунт Google.": "Go to <b>aistudio.google.com</b> and sign in with your Google account.",
  "Нажмите Get API key, затем Create API key.": "Click Get API key, then Create API key.",
  "Скопируйте ключ целиком.": "Copy the whole key.",
  "Вставьте ключ": "Paste the key",
  "Сохранить": "Save",
  "Ключ хранится только на этом компьютере и отправляется только в <span class=\"ai-name\">Claude</span>. Не давайте ключ другим людям.": "The key stays on this computer and is sent only to <span class=\"ai-name\">Claude</span>. Do not give your key to anyone.",
  "Каждая постройка списывает деньги с вашего баланса: обычно от 10 центов до 1,5 доллара.": "Each build is paid from your credit: usually 10 cents to 1.5 dollars.",
  "У Gemini есть бесплатный тариф с ограничением числа запросов. На бесплатном тарифе Google может использовать ваши запросы для улучшения своих моделей.": "Gemini has a free tier with a request limit. On the free tier, Google may use your requests to improve its models.",
  "Что построить": "What to build",
  "Например: средневековый замок со рвом и подъёмным мостом": "For example: a medieval castle with a moat and a drawbridge",
  "Размер": "Size",
  "Маленькая<small>до 33×33, высота 32</small>": "Small<small>up to 33×33, height 32</small>",
  "Средняя<small>до 81×81, высота 96</small>": "Medium<small>up to 81×81, height 96</small>",
  "Большая<small>до 193×193, высота 250</small>": "Large<small>up to 193×193, height 250</small>",
  "Где строить: координаты из F3 (строка Block)": "Where to build: coordinates from F3 (the Block line)",
  "Встаньте туда, где должна начаться постройка, нажмите F3 и перепишите три числа. Постройка пойдёт к югу от этой точки.": "Stand where the build should start, press F3 and copy the three numbers. The build goes south from that spot.",
  "Сменить ключ <span class=\"ai-name\">Claude</span> API": "Change <span class=\"ai-name\">Claude</span> API key",
  "Как это работает": "How it works",
  "<span class=\"ai-name\">Claude</span> продумывает постройку и присылает список блоков.": "<span class=\"ai-name\">Claude</span> designs the build and sends back a list of blocks.",
  "Лаунчер проверяет каждый блок и превращает список в команды <code>/fill</code> и <code>/setblock</code> с точными координатами.": "The launcher checks every block and turns the list into <code>/fill</code> and <code>/setblock</code> commands with exact coordinates.",
  "1 блок = 1 метр. Очень высокие здания уменьшаются, чтобы поместиться в выбранный размер. Получается узнаваемая копия, а не точный чертёж.": "1 block = 1 metre. Very tall buildings are scaled down to fit the chosen size. You get a recognisable copy, not an exact blueprint.",
  "<span class=\"ai-name\">Claude</span> строит…": "<span class=\"ai-name\">Claude</span> is building…",
  "Большие постройки собираются до нескольких минут.": "Big builds can take a few minutes.",
  "Нажмите кнопку, в игре откройте чат (T), вставьте (Ctrl+V) и нажмите Enter. Потом следующую.": "Click the button, open chat in the game (T), paste (Ctrl+V) and press Enter. Then the next one.",
  "Нужны читы (при создании мира или «Открыть для сети → Разрешить читы») или права оператора на сервере. Стойте рядом с постройкой, чтобы место было загружено.": "Cheats must be on (when creating the world or via Open to LAN → Allow Cheats), or you need operator rights on a server. Stay near the build so the area is loaded.",
  "Версия": "Version",
  "Вход через Microsoft": "Sign in with Microsoft",
  "Получаем код для входа…": "Getting a sign-in code…",
  "Откройте страницу входа Microsoft.": "Open the Microsoft sign-in page.",
  "Введите этот код и войдите в аккаунт, на котором куплен Minecraft.": "Enter this code and sign in to the account that owns Minecraft.",
  "Скопировать код и открыть страницу": "Copy the code and open the page",
  "<span class=\"spinner\" aria-hidden=\"true\"></span>Ждём, пока вы войдёте…": "<span class=\"spinner\" aria-hidden=\"true\"></span>Waiting for you to sign in…",
  "Пароль вводится только на сайте Microsoft. Лаунчер его не видит. После входа в меню аккаунта появится офлайн-режим.": "You type your password only on the Microsoft site. The launcher never sees it. After you sign in, offline mode appears in the account menu.",
  "Попробовать ещё раз": "Try again",
  "Играть офлайн…": "Play offline…",
  "Выйти из аккаунта": "Sign out",
  "Офлайн-режим": "Offline mode",
  "Для игры без интернета, по локальной сети и на своём сервере. На обычные серверы с проверкой аккаунта так не зайти.": "For playing without internet, over LAN and on your own server. Servers that check accounts will not let you in this way.",
  "Ник": "Nickname",
  "Например, Angel_123": "For example, Angel_123",
  "Отмена": "Cancel",
  "Играть офлайн": "Play offline"
};

const CYR = /[А-Яа-яЁё]/;
const ATTRS = ['title', 'aria-label', 'placeholder'];
const norm = (s) => s.replace(/\s+/g, ' ').trim();
const nodes = [];

function collect(el) {
  if (el.matches('script, style, [data-dynamic]')) return;
  for (const a of ATTRS) {
    const v = el.getAttribute(a);
    if (v && CYR.test(v)) nodes.push({ el, attr: a, ru: v });
  }
  const ownText = [...el.childNodes].some((n) => n.nodeType === 3 && CYR.test(n.textContent));
  if (ownText) {
    nodes.push({ el, ru: el.innerHTML });
    return;
  }
  for (const child of el.children) collect(child);
}

// Без сохранённого выбора: русский для русской системы, иначе английский.
let lang = localStorage.getItem('lang') || ((navigator.language || 'ru').toLowerCase().startsWith('ru') ? 'ru' : 'en');
const listeners = [];

function t(ru, en) {
  return lang === 'en' ? en : ru;
}

function applyLang() {
  document.documentElement.lang = lang;
  for (const n of nodes) {
    const text = lang === 'en' ? EN[norm(n.ru)] ?? n.ru : n.ru;
    if (n.attr) n.el.setAttribute(n.attr, text);
    else n.el.innerHTML = text;
  }
  for (const f of listeners) f(lang);
}

function setLang(next) {
  lang = next;
  localStorage.setItem('lang', lang);
  applyLang();
}

collect(document.body);
window.i18n = {
  t,
  get lang() { return lang; },
  set: setLang,
  onChange: (f) => listeners.push(f),
  apply: applyLang,
  missing: () => nodes.map((n) => norm(n.ru)).filter((k) => !(k in EN)),
};
})();
