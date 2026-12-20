// Установщик Angel Launcher: русский и английский язык (по языку Windows).
// При запуске запоминаем русский текст каждого элемента и по словарю EN
// подставляем английский. Тексты, которые меняет main.js (ник, статус, ошибки),
// помечены data-dynamic: их main.js переводит сам через t().

(() => {
const EN = {
  "от студии <b>AI Protocol</b>": "by <b>AI Protocol</b> studio",
  "Установка": "Setup",
  "Закрыть": "Close",
  "Версия": "Version",
  "Папка установки": "Install folder",
  "Ярлык на рабочем столе": "Desktop shortcut",
  "Запустить после установки": "Launch after setup",
  "Отмена": "Cancel",
  "Установить": "Install",
  "Удалить Angel Launcher с этого компьютера?": "Remove Angel Launcher from this computer?",
  "Удалить также сборки, миры и настройки": "Also remove instances, worlds and settings",
  "Если не отмечать, всё останется на месте и вернётся при следующей установке.": "If unchecked, everything stays in place and comes back when you install again.",
  "Удалить": "Remove",
  "Подготовка…": "Preparing…",
  "Готово.": "Done.",
  "Запустить": "Launch",
  "Назад": "Back"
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
