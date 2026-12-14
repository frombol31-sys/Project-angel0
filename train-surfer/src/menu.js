import { TYPES } from './trains.js';
import { ITEMS } from './game.js';

const KEY = 'zaceper.settings.v1';
const DEF = { q: null, sens: 1, vol: 0.8, view: '3' };
const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.floor(n).toLocaleString('ru-RU');
const COL = { sapsan: '#e03a3e', dnipro: '#3b7ddd', lastochka: '#ff8c69', elektrichka: '#5cc47a', freight: '#b39b6b' };

export function loadSettings(touch) {
  let s = {};
  try { s = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { /* нет хранилища */ }
  const out = { ...DEF, ...s };
  if (!out.q) out.q = touch ? 'mid' : 'high';
  return out;
}
export function saveSettings(s) {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* ignore */ }
}

export function initMenu({ settings, game, audio, onView, onSens, onVol, onQuality, onToMenu }) {
  const activeQ = settings.q;
  let openPanel = null;

  // звук наведения
  const tick = () => { if (audio.ctx) audio.tone(1500, 0.03, 0.04, 'square'); };
  for (const b of document.querySelectorAll('[data-sfx]')) {
    b.addEventListener('mouseenter', () => { select(b); tick(); });
    b.addEventListener('focus', () => select(b));
  }
  function select(b) {
    const nav = b.closest('.mnav');
    if (!nav) return;
    for (const x of nav.querySelectorAll('.mi')) x.classList.toggle('sel', x === b);
  }

  // панели
  function open(id) {
    closePanel();
    openPanel = $(id);
    openPanel.classList.remove('hidden');
    const f = openPanel.querySelector('button, input');
    if (f) f.focus({ preventScroll: true });
  }
  function closePanel() {
    if (openPanel) openPanel.classList.add('hidden');
    openPanel = null;
  }
  for (const b of document.querySelectorAll('.mi[data-panel]')) b.addEventListener('click', () => { tick(); open(b.dataset.panel); });
  for (const b of document.querySelectorAll('.side .back')) b.addEventListener('click', () => closePanel());
  $('btnToMenu').addEventListener('click', () => { closePanel(); onToMenu(); });

  // настройки
  const segs = (id, val, fn) => {
    const el = $(id);
    const paint = (v) => { for (const b of el.querySelectorAll('button')) b.classList.toggle('on', b.dataset.v === v); };
    paint(val);
    el.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; paint(b.dataset.v); fn(b.dataset.v); tick(); });
    return paint;
  };
  segs('sQuality', settings.q, (v) => {
    settings.q = v; saveSettings(settings);
    $('qHint').textContent = v === activeQ ? '' : 'Применится после перезапуска.';
    if (v !== activeQ) {
      $('qHint').innerHTML = '';
      const b = document.createElement('button'); b.className = 'ghost'; b.textContent = 'Перезапустить сейчас';
      b.style.cssText = 'font-size:13px;padding:6px 12px;min-height:36px;margin-top:4px';
      b.onclick = () => onQuality(v);
      $('qHint').append('Применится после перезапуска. ', b);
    }
  });
  const paintView = segs('sView', settings.view, (v) => { settings.view = v; saveSettings(settings); onView(v === '1'); });
  const sens = $('sSens'), vol = $('sVol');
  sens.value = settings.sens; vol.value = settings.vol;
  const showVals = () => { $('oSens').textContent = Number(sens.value).toFixed(2); $('oVol').textContent = Math.round(vol.value * 100) + '%'; };
  showVals();
  sens.addEventListener('input', () => { settings.sens = +sens.value; showVals(); onSens(settings.sens); saveSettings(settings); });
  vol.addEventListener('input', () => { settings.vol = +vol.value; showVals(); onVol(settings.vol); saveSettings(settings); });

  // составы
  $('trainRows').innerHTML = Object.entries(TYPES).map(([k, t]) =>
    `<tr><td><i style="background:${COL[k]}"></i>${t.name}</td><td>${Math.round(t.vmax * 3.6)} км/ч</td><td>×${t.mult}</td><td>${t.stopEvery === 1 ? 'везде' : 'каждая ' + t.stopEvery + '-я'}</td></tr>`).join('');

  // клавиатура в меню
  addEventListener('keydown', (e) => {
    const menu = !$('menu').classList.contains('hidden') ? $('mnav') : !$('pause').classList.contains('hidden') ? $('pnav') : null;
    if (!menu) return;
    if (e.code === 'Escape' && openPanel) { e.stopImmediatePropagation(); closePanel(); return; }
    if (openPanel) return;
    const items = [...menu.querySelectorAll('.mi')];
    let i = items.findIndex((x) => x.classList.contains('sel'));
    if (e.code === 'ArrowDown' || e.code === 'KeyS') { i = (i + 1) % items.length; select(items[i]); items[i].focus(); tick(); e.preventDefault(); }
    if (e.code === 'ArrowUp' || e.code === 'KeyW') { i = (i - 1 + items.length) % items.length; select(items[i]); items[i].focus(); tick(); e.preventDefault(); }
    if ((e.code === 'Enter' || e.code === 'Space') && i >= 0 && document.activeElement !== items[i]) { items[i].click(); e.preventDefault(); }
  }, true);

  return {
    closePanel,
    setView(fp) { settings.view = fp ? '1' : '3'; paintView(settings.view); saveSettings(settings); },
    refresh(strip) {
      $('mStrip').textContent = strip;
      $('pStrip').textContent = strip;
      const b = game.best || {};
      const gear = [...game.owned].length;
      $('profile').innerHTML = `<b>Профиль</b><div class="big">${fmt(game.money)} ₽</div>
        <div class="r"><span>Рекорд скорости</span><span>${Math.round(b.speed || 0)} км/ч</span></div>
        <div class="r"><span>Трюков</span><span>${b.tricks || 0}</span></div>
        <div class="r"><span>Снаряжение</span><span>${gear} из ${ITEMS.filter((i) => !i.consumable).length}</span></div>`;
      $('btnPlay').textContent = game.money > 0 || gear > 0 ? 'Продолжить' : 'Играть';
    },
    selectFirst(navId) { const f = $(navId).querySelector('.mi'); select(f); },
  };
}
