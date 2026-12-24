// Языки «Зацепера» и «Конечной». Русский — исходный текст, en.js и uk.js сопоставляют ему
// английский и украинский.
// TR('строка') или TR`строка ${x}` (ключ — текст с {0}, {1} на месте вставок). Язык общий для всей
// трилогии: ключ localStorage `trilogy.lang` ('ru' | 'en' | 'uk'), смена языка перезагружает страницу.
import EN from './en.js';
import UK from './uk.js';

const KEY = 'trilogy.lang';
function detect() {
  try { const v = localStorage.getItem(KEY); if (v === 'ru' || v === 'en' || v === 'uk') return v; } catch (e) { /* нет хранилища */ }
  const n = (navigator.language || 'ru').toLowerCase();
  return /^uk/.test(n) ? 'uk' : /^(ru|be|kk)/.test(n) ? 'ru' : 'en';
}
export const LANG = detect();
export const EN_ON = LANG === 'en';
const DICT = LANG === 'en' ? EN : LANG === 'uk' ? UK : null;
const ON = !!DICT;

export function setLang(v) {
  try { localStorage.setItem(KEY, v); } catch (e) { /* нет хранилища */ }
  location.reload();
}

const missing = new Set();
if (typeof window !== 'undefined') window.__i18nMissing = missing;
function tr(key) {
  if (!ON) return key;
  const t = DICT[key];
  if (t == null) { missing.add(key); return key; }
  return t;
}
const fill = (s, a) => (a.length ? s.replace(/\{(\d+)\}/g, (m, i) => (i < a.length ? a[i] : m)) : s);

export function TR(s, ...a) {
  if (Array.isArray(s) && s.raw) {
    let key = s[0];
    for (let i = 1; i < s.length; i++) key += '{' + (i - 1) + '}' + s[i];
    return fill(tr(key), a);
  }
  return fill(tr(s), a);
}

// Статический текст страницы (меню, настройки, подсказки): переводится один раз при загрузке.
// Абзац со строчными тегами внутри (<b>, <span class="kc">…) переводится целиком по innerHTML.
const INLINE = new Set(['SPAN', 'B', 'I', 'EM', 'STRONG', 'SMALL', 'BR', 'KBD', 'CODE', 'A', 'U', 'S', 'SUB', 'SUP']);
const CY = /[А-Яа-яЁё]/;
const norm = (s) => s.replace(/\s+/g, ' ').trim();
function mixed(el) {
  let cy = false;
  for (const c of el.childNodes) {
    if (c.nodeType === 3) { if (CY.test(c.nodeValue)) cy = true; } else if (c.nodeType === 1 && !INLINE.has(c.tagName)) return false;
  }
  return cy && el.children.length > 0;
}
export function translateDOM(root) {
  if (!ON || !root) return;
  const els = root.querySelectorAll('*');
  for (const el of els) {
    for (const at of ['placeholder', 'title', 'aria-label', 'alt', 'data-label']) {
      const v = el.getAttribute(at);
      if (v && CY.test(v)) el.setAttribute(at, tr(norm(v)));
    }
    if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue;
    if (mixed(el)) {
      const key = norm(el.innerHTML);
      if (DICT[key] != null) { el.innerHTML = DICT[key]; continue; }
    }
    for (const c of el.childNodes) {
      if (c.nodeType !== 3 || !CY.test(c.nodeValue)) continue;
      const v = c.nodeValue, key = norm(v);
      const t = tr(key);
      if (t !== key) c.nodeValue = v.match(/^\s*/)[0] + t + v.match(/\s*$/)[0];
    }
  }
}

if (typeof document !== 'undefined') {
  document.documentElement.lang = LANG;
  if (ON) {
    document.title = tr(document.title);
    translateDOM(document.body);
  }
}
