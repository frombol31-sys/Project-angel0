// Языки: русский (исходный текст) и английский (словарь lang-en.json).
// Все русские строки в коде при сборке оборачиваются в __t / __tt (см. build.mjs).
import EN from './lang-en.json';

const KEY = 'zaceper.lang';
function detect() {
  try { const v = localStorage.getItem(KEY); if (v === 'ru' || v === 'en') return v; } catch (e) { /* */ }
  const nav = (typeof navigator !== 'undefined' && (navigator.language || '')).toLowerCase();
  return /^(ru|uk|be|kk)/.test(nav) ? 'ru' : 'en';
}
export const LANG = detect();
const on = LANG === 'en';

export function __t(s) {
  if (!on) return s;
  const v = EN[s];
  return v === undefined ? s : v;
}
// шаблон `a${x}b`: ключ словаря 'a{}b', в переводе подстановки {0}, {1}…
export function __tt(q, ...v) {
  if (on) {
    const e = EN[q.join('{}')];
    if (e !== undefined) return e.replace(/\{(\d)\}/g, (_, i) => String(v[+i]));
  }
  let s = q[0];
  for (let i = 0; i < v.length; i++) s += String(v[i]) + q[i + 1];
  return s;
}
export function setLang(l) {
  try { localStorage.setItem(KEY, l); } catch (e) { /* */ }
  location.reload();
}

// статичный текст страницы
function translateDom() {
  document.documentElement.lang = LANG;
  if (!on) return;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const cy = /[А-Яа-яЁё]/;
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const raw = n.nodeValue; if (!cy.test(raw)) continue;
    const tr = raw.trim(), v = EN[tr];
    if (v !== undefined) n.nodeValue = raw.replace(tr, v);
  }
  for (const el of document.querySelectorAll('[placeholder],[title],[aria-label]')) {
    for (const a of ['placeholder', 'title', 'aria-label']) {
      const val = el.getAttribute(a); if (val && EN[val] !== undefined) el.setAttribute(a, EN[val]);
    }
  }
  if (EN[document.title]) document.title = EN[document.title];
}
if (typeof document !== 'undefined') translateDom();
