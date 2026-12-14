import { STATION_SPACING, stationName } from './config.js';
import { TYPES } from './trains.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString('ru-RU');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const COL = { sapsan: '#e03a3e', dnipro: '#3b7ddd', lastochka: '#ff8c69', elektrichka: '#5cc47a', freight: '#b39b6b' };

const G = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const APPS = [
  { id: 'chat', name: 'Лёха', bg: 'linear-gradient(160deg,#3ecf6e,#1d8f45)', icon: G('<path d="M4 5h16v11H9l-5 4z"/>') },
  { id: 'sched', name: 'Расписание', bg: 'linear-gradient(160deg,#ffcf33,#e0a200)', icon: G('<rect x="5" y="3" width="14" height="14" rx="3"/><path d="M5 11h14M9 21l-2-4M15 21l2-4"/><circle cx="9" cy="14" r=".6"/><circle cx="15" cy="14" r=".6"/>') },
  { id: 'map', name: 'Карта', bg: 'linear-gradient(160deg,#4aa3ff,#1f62c9)', icon: G('<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>') },
  { id: 'bank', name: 'Банк', bg: 'linear-gradient(160deg,#2b2f36,#121418)', icon: G('<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>') },
  { id: 'weather', name: 'Погода', bg: 'linear-gradient(160deg,#8aa0b8,#4b5d73)', icon: G('<path d="M7 17a4 4 0 0 1 .5-8 5 5 0 0 1 9.5 1.5A3.5 3.5 0 0 1 17 17z"/><path d="M9 20l-1 2M13 20l-1 2M17 20l-1 2"/>') },
  { id: 'clock', name: 'Часы', bg: 'linear-gradient(160deg,#f2f2f2,#bdbdbd)', icon: G('<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/>'), dark: true },
];

export class Phone {
  constructor({ game, trains, weather, audio }) {
    Object.assign(this, { game, trains, weather, audio });
    this.el = $('phone');
    this.body = $('phBody');
    this.app = null;
    this.unread = 1;
    this.open = false;
    this.el.addEventListener('click', (e) => {
      const a = e.target.closest('[data-app]');
      if (a) { this.app = a.dataset.app; if (this.app === 'chat') this.unread = 0; this.tap(); this.render(); return; }
      if (e.target.closest('[data-back]')) { this.app = null; this.tap(); this.render(); }
    });
    $('phHomeBar').addEventListener('click', () => { this.app = null; this.tap(); this.render(); });
    game.onMessage = () => { this.unread++; this.buzz(); if (this.open) this.render(); };
  }

  tap() { this.audio.tone && this.audio.tone(2200, 0.015, 0.03, 'sine'); }
  buzz() {
    this.el.classList.remove('buzz'); void this.el.offsetWidth; this.el.classList.add('buzz');
    $('phoneBtnDot') && $('phoneBtnDot').classList.toggle('hidden', !this.unread);
  }

  toggle(on = !this.open) {
    this.open = on;
    this.game.phoneOpen = on;
    this.el.classList.toggle('hidden', !on);
    if (on) { this.render(); this.audio.tone && this.audio.tone(1400, 0.04, 0.05, 'sine'); }
  }

  update(dt) {
    if (!this.open) return;
    this.t = (this.t || 0) - dt;
    if (this.t <= 0) { this.t = 0.5; this.render(); }
  }

  status() {
    const g = this.game, b = Math.round(g.battery);
    $('phTime').textContent = g.clock.time;
    $('phBat').textContent = b + '%';
    $('phBatI').style.width = b + '%';
    $('phBatI').classList.toggle('low', b < 20);
  }

  render() {
    const g = this.game;
    this.status();
    if (g.battery <= 0) {
      this.shown = 'dead';
      this.body.innerHTML = `<div class="ph-dead">${G('<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 11v2"/>')}<b>Телефон сел</b><span>Заряди у ларька «Снаряга» на станции</span></div>`;
      return;
    }
    const fn = { chat: this.chat, sched: this.sched, map: this.map, bank: this.bank, weather: this.weatherApp, clock: this.clockApp }[this.app];
    const key = (this.app || 'home') + (g.battery > 0 ? '' : '!');
    if (key !== this.shown) {
      // сменился экран — строим каркас заново
      this.shown = key; this.last = null;
      this.body.innerHTML = fn ? `<div class="ph-app"><header><button class="ph-back" data-back>‹</button><span>${APPS.find((a) => a.id === this.app).name}</span></header><div class="ph-scroll" id="phScroll"></div></div>` : '<div id="phScroll" class="ph-homeWrap"></div>';
    }
    // внутри экрана меняем только содержимое и только если оно изменилось — прокрутка и нажатия не сбиваются
    const html = fn ? fn.call(this) : this.home();
    const box = $('phScroll');
    if (html !== this.last && box) { const st = box.scrollTop; box.innerHTML = html; box.scrollTop = st; this.last = html; }
    if (this.app === 'map') this.drawMap();
    $('phoneBtnDot') && $('phoneBtnDot').classList.toggle('hidden', !this.unread);
  }

  home() {
    const c = this.game.clock, w = this.weather;
    const apps = APPS.map((a) => `<button class="ph-icon" data-app="${a.id}"><i style="background:${a.bg};color:${a.dark ? '#222' : '#fff'}">${a.icon}${a.id === 'chat' && this.unread ? `<em>${this.unread}</em>` : ''}</i><span>${a.name}</span></button>`).join('');
    return `<div class="ph-lock"><div class="ph-big">${c.time}</div><div class="ph-date">${c.weekday}, ${c.date}</div>
      <div class="ph-wid"><span>${w.label()} · ${this.temp()}</span><span>День ${c.day}</span></div></div>
      <div class="ph-grid">${apps}</div>`;
  }

  temp() {
    const t = Math.round(1.5 - (this.game.clock.dark || 0) * 3.5 - this.weather.rain * 1.2);
    return (t > 0 ? '+' : t < 0 ? '−' : '') + Math.abs(t) + '°';
  }

  // --- Лёха: задания на день ---
  chat() {
    const T = this.game.tasks;
    if (!T) return '';
    const fmtP = (t) => ['roof', 'sapsan', 'lastochka', 'freight', 'night'].includes(t.id) ? `${fmt(t.prog)} / ${fmt(t.goal)} м` : t.id === 'earn' ? `${fmt(t.prog)} / ${fmt(t.goal)} ₽` : t.id === 'speed' ? `${fmt(t.prog)} / ${t.goal} км/ч` : `${fmt(t.prog)} / ${t.goal}`;
    let h = `<div class="ph-chatHead"><i>Л</i><div><b>Лёха</b><span>зацепер, снимает на ютуб</span></div></div>`;
    h += `<div class="ph-day">День ${T.day}</div><div class="msg">${esc(T.greet)}</div>`;
    for (const t of T.list) {
      h += `<div class="msg task ${t.done ? 'done' : ''}"><div class="tt">${t.done ? '✓ ' : ''}${esc(t.text)}</div>
        <div class="pb"><i style="width:${Math.min(100, (t.prog / t.goal) * 100)}%"></i></div>
        <div class="tm"><span>${fmtP(t)}</span><span>+${fmt(t.reward)} ₽</span></div></div>`;
      if (t.done) h += `<div class="msg">${esc(t.doneLine || 'Красава')} +${fmt(t.reward)} ₽</div>`;
    }
    if (T.list.every((t) => t.done)) h += '<div class="msg">На сегодня всё. Завтра скину ещё 🤙</div>';
    else h += '<div class="msg me">Принял, делаю</div>';
    return h;
  }

  // --- расписание ближайшей станции ---
  sched() {
    const g = this.game, c = g.clock;
    const k = Math.round(g.p.x / STATION_SPACING), X = k * STATION_SPACING;
    const rows = { 1: [], [-1]: [] };
    for (const t of this.trains.trains) {
      const atStation = t.state === 'dwell' && t.stopIdx === k;
      const s = (X - t.x) * t.dir;
      if (!atStation && (s < -20 || s > 9000)) continue;
      let when, stop = t.isStop ? t.isStop(k) : true;
      // время показываем реальное — столько и ждать
      const mmss = (sec) => sec < 60 ? `${Math.ceil(sec)} с` : `${Math.floor(sec / 60)} мин ${String(Math.round(sec % 60)).padStart(2, '0')} с`;
      if (atStation) when = `стоит · ещё ${mmss(Math.max(1, t.dwell))}`;
      else {
        const v = Math.max(t.v, t.type.vmax * 0.55, 6);
        const sec = (s / v) * (stop ? 1.25 : 1);
        when = sec < 8 ? 'прибывает' : `через ${mmss(sec)}`;
      }
      rows[t.dir].push({ t, when, stop, s: atStation ? -1 : s });
    }
    const block = (dir) => {
      const list = rows[dir].sort((a, b) => a.s - b.s).slice(0, 4);
      const to = stationName(k + dir);
      const body = list.length ? list.map((r) => `<div class="sr"><i style="background:${COL[r.t.typeKey]}"></i><div><b>${r.t.type.name}</b><span>${r.stop ? 'с остановкой' : 'без остановки'} · ×${r.t.type.mult}</span></div><em class="${r.when === 'прибывает' || r.when.startsWith('стоит') ? 'now' : ''}">${r.when}</em></div>`).join('')
        : '<div class="empty">Поездов пока нет</div>';
      return `<div class="sh">${dir > 0 ? '→' : '←'} на «${esc(to)}»</div>${body}`;
    };
    const night = c.noCommuter ? '<div class="note">Ночь: электрички и «Ласточки» не ходят до 5:00. Только экспрессы и товарняки.</div>' : '';
    return `<div class="st">о.п. ${esc(stationName(k))}<span>${c.time}</span></div>${night}${block(1)}${block(-1)}`;
  }

  // --- карта линии ---
  map() { return '<canvas id="phMap" width="520" height="560"></canvas><div class="note">Ты — жёлтая точка. Цвет — тип поезда.</div>'; }
  drawMap() {
    const cv = $('phMap'); if (!cv) return;
    const x = cv.getContext('2d'), W = cv.width, H = cv.height, g = this.game;
    const range = 7000, Y = (wx) => H / 2 - ((wx - g.p.x) / range) * (H / 2);
    x.fillStyle = '#0f1216'; x.fillRect(0, 0, W, H);
    const tx = [W * 0.38, W * 0.62];
    x.strokeStyle = '#3a414a'; x.lineWidth = 4;
    for (const t of tx) { x.beginPath(); x.moveTo(t, 0); x.lineTo(t, H); x.stroke(); }
    x.font = '22px Inter, sans-serif'; x.textBaseline = 'middle';
    const k0 = Math.floor((g.p.x - range) / STATION_SPACING), k1 = Math.ceil((g.p.x + range) / STATION_SPACING);
    for (let k = k0; k <= k1; k++) {
      const y = Y(k * STATION_SPACING);
      x.fillStyle = '#2a3038'; x.fillRect(tx[0] - 14, y - 10, tx[1] - tx[0] + 28, 20);
      x.fillStyle = '#e8e4da'; x.textAlign = 'right'; x.fillText(stationName(k), tx[0] - 24, y);
    }
    for (const t of this.trains.trains) {
      const a = Y(t.x), b = Y(t.tailX());
      x.fillStyle = COL[t.typeKey] || '#ccc';
      x.fillRect(tx[t.track] - 7, Math.min(a, b), 14, Math.max(4, Math.abs(a - b)));
      x.beginPath(); x.moveTo(tx[t.track], a - t.dir * 14); x.lineTo(tx[t.track] - 9, a); x.lineTo(tx[t.track] + 9, a); x.fill();
    }
    x.fillStyle = '#ffd400'; x.beginPath(); x.arc(g.p.z < -2.5 ? tx[0] : g.p.z > 2.5 ? tx[1] : W / 2, H / 2, 9, 0, 7); x.fill();
    x.strokeStyle = '#000'; x.lineWidth = 3; x.stroke();
    x.textAlign = 'left'; x.fillStyle = '#8d9297'; x.font = '18px Inter, sans-serif';
    x.fillText('путь 1 ↑', tx[1] + 18, 24); x.fillText('путь 2 ↓', tx[1] + 18, 50);
  }

  // --- банк ---
  bank() {
    const g = this.game;
    const rows = g.log.length ? g.log.slice(0, 25).map((r) => `<div class="br"><div><b>${esc(r.text)}</b><span>${r.t}</span></div><em class="${r.amount < 0 ? 'neg' : ''}">${r.amount > 0 ? '+' : r.amount < 0 ? '−' : ''}${fmt(Math.abs(r.amount))} ₽</em></div>`).join('')
      : '<div class="empty">Операций пока нет</div>';
    return `<div class="card"><span>Карта •• 4417</span><b>${fmt(g.money)} ₽</b><div><span>Сегодня</span><span>+${fmt(g.today.earned)} ₽</span></div></div><div class="sh">История</div>${rows}`;
  }

  // --- погода ---
  weatherApp() {
    const c = this.game.clock, w = this.weather;
    const now = w.label();
    const next = w.target > 0.5 ? (w.target > 0.9 ? 'Ливень' : 'Дождь') : 'Пасмурно';
    const hours = [];
    for (let i = 1; i <= 5; i++) {
      const h = (c.hh + i) % 24;
      const lab = i <= 1 ? now : next;
      hours.push(`<div><span>${String(h).padStart(2, '0')}:00</span><b>${lab === 'Пасмурно' ? '☁' : lab === 'Ливень' ? '⛈' : '🌧'}</b></div>`);
    }
    return `<div class="wx"><b>${this.temp()}</b><span>${now}</span><small>${c.period[0].toUpperCase() + c.period.slice(1)} · ветер ${Math.round(4 + w.rain * 6)} м/с · влажность ${Math.round(82 + w.rain * 16)}%</small></div>
      <div class="wh">${hours.join('')}</div>
      <div class="note">Рассвет 08:52 · закат 16:05. Мокрая крыша — дуга бьёт чаще.</div>`;
  }

  clockApp() {
    const c = this.game.clock;
    return `<div class="wx"><b>${c.time}</b><span>${c.weekday}, ${c.date}</span><small>День ${c.day} · ${c.period}</small></div>
      <div class="note">1 минута в игре — 1 секунда. Сутки проходят за 24 минуты.</div>
      <div class="note">${c.noCommuter ? 'Сейчас ночь — электрички не ходят до 5:00.' : 'Электрички ходят с 5:00 до 0:45.'}</div>`;
  }
}

export { TYPES };
