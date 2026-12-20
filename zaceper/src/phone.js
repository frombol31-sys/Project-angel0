import { TR } from '../../shared/i18n.js';
import { STATION_SPACING, stationName } from './config.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString('ru-RU');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const COL = { sapsan: '#e03a3e', dnipro: '#3b7ddd', lastochka: '#ff8c69', elektrichka: '#5cc47a', freight: '#b39b6b', ivolga: '#9aa5b1', aero: '#ff5a4a', strizh: '#c78bff', passenger: '#d9a441' };

// плоские иконки в духе старой мобильной ОС: белый глиф на цветной плашке
const G = (d, w = 1.8) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const APPS = {
  msg: { name: TR('Сообщения'), bg: 'linear-gradient(#67ff81,#1ad23d)', icon: G('<path d="M12 4c5 0 9 3.1 9 7s-4 7-9 7c-1 0-2-.1-3-.4L5 19.5l1-3.4C4.2 14.8 3 13 3 11c0-3.9 4-7 9-7z" fill="currentColor" stroke="none"/>') },
  sched: { name: TR('Поезда'), bg: 'linear-gradient(#ffd84d,#ff9f0a)', icon: G('<rect x="5" y="3" width="14" height="14" rx="3"/><path d="M5 11h14M9 21l-2-4M15 21l2-4"/><circle cx="9" cy="14" r=".7" fill="currentColor"/><circle cx="15" cy="14" r=".7" fill="currentColor"/>') },
  map: { name: TR('Карты'), bg: 'linear-gradient(#7fe0ff,#1c8cf0)', icon: G('<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>') },
  bank: { name: TR('Банк'), bg: 'linear-gradient(#ffe066,#f2c200)', icon: G('<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>'), dark: true },
  weather: { name: TR('Погода'), bg: 'linear-gradient(#57c2ff,#1a6fe0)', icon: G('<path d="M7 18a4 4 0 0 1 .5-8 5 5 0 0 1 9.5 1.5A3.5 3.5 0 0 1 17 18z" fill="currentColor" stroke="none"/>') },
  clock: { name: TR('Часы'), bg: '#000', icon: G('<circle cx="12" cy="12" r="8.5" fill="#fff" stroke="#fff"/><path d="M12 7v5l3.5 2" stroke="#000" stroke-width="1.6"/>') },
  story: { name: TR('Сюжет'), bg: 'linear-gradient(#ff6a5c,#e0241a)', icon: G('<path d="M5 4h10l4 4v12H5z"/><path d="M14 4v5h5M8 13h8M8 16h6"/>') },
};
const HOME = ['weather', 'clock', 'story'];
const DOCK = ['msg', 'sched', 'map', 'bank'];

export class Phone {
  constructor({ game, trains, weather, audio }) {
    Object.assign(this, { game, trains, weather, audio });
    this.el = $('phone');
    this.p3 = $('ph3d');
    // на экранах с высокой плотностью 3D-слой рисуется мыльно: после анимации появления кладём телефон «плоско»
    this.el.querySelector('.ph-in').addEventListener('animationend', () => { if (devicePixelRatio > 1.25) this.el.classList.add('flat'); });
    this.tilt = { x: 0, y: 0, mx: 0.5, my: 0.5, t: 0 };
    addEventListener('mousemove', (e) => { this.tilt.mx = e.clientX / innerWidth; this.tilt.my = e.clientY / innerHeight; });
    this.screen = $('phScreen');
    this.body = $('phBody');
    this.app = null;     // открытое приложение
    this.thread = null;  // открытая переписка
    this.open = false;
    this.unread = { lexa: 0, job: 1 };
    this.story = null;   // подключается снаружи
    // пока палец/кнопка мыши нажаты — экран не перерисовываем, иначе нажатие теряется
    this.el.addEventListener('pointerdown', () => { this.pressing = true; });
    addEventListener('pointerup', () => { setTimeout(() => { this.pressing = false; }, 0); });
    addEventListener('pointercancel', () => { this.pressing = false; });
    this.el.addEventListener('click', (e) => {
      const a = e.target.closest('[data-app]');
      if (a) { this.app = a.dataset.app; this.thread = null; this.tap(); this.render(); return; }
      const th = e.target.closest('[data-thread]');
      if (th) { this.thread = th.dataset.thread; this.unread[this.thread] = 0; this.tap(); this.render(); return; }
      if (e.target.closest('[data-back]')) { if (this.thread) this.thread = null; else this.app = null; this.tap(); this.render(); }
    });
    // кнопка «Домой»: из приложения — на главный экран, с главного — убрать телефон
    $('phHome').addEventListener('click', () => {
      this.tap();
      if (this.app) { this.app = null; this.thread = null; this.render(); } else if (this.onClose) this.onClose();
    });
    game.onMessage = (who = 'job') => { this.unread[who] = (this.unread[who] || 0) + 1; this.buzz(); if (this.open) this.render(); };
  }

  get unreadTotal() { return Object.values(this.unread).reduce((a, b) => a + b, 0); }
  tap() { this.audio.tone && this.audio.tone(2400, 0.012, 0.03, 'sine'); }
  buzz() {
    this.el.classList.remove('buzz'); void this.el.offsetWidth; this.el.classList.add('buzz');
    if (this.audio.tone) { this.audio.tone(1568, 0.09, 0.06, 'sine'); this.audio.tone(2093, 0.12, 0.05, 'sine', 0.1); }
    this.dot();
  }
  dot() { const d = $('phoneBtnDot'); if (d) d.classList.toggle('hidden', !this.unreadTotal); }

  toggle(on = !this.open) {
    this.open = on;
    this.game.phoneOpen = on;
    this.el.classList.toggle('hidden', !on);
    if (on) { this.el.classList.remove('flat'); this.tf = null; }
    if (on) { this.shown = null; this.render(); this.audio.tone && this.audio.tone(1400, 0.04, 0.05, 'sine'); }
  }

  update(dt) {
    if (!this.open) return;
    if (!this.el.classList.contains('flat')) this.tiltUpdate(dt);
    this.t = (this.t || 0) - dt;
    if (this.t <= 0) { this.t = 0.5; this.render(); }
  }

  tiltUpdate(dt) {
    // объём: телефон слегка поворачивается за курсором и покачивается в руке
    const T = this.tilt, g = this.game;
    T.t += dt;
    // качка только на ходу поезда: пока телефон неподвижен, браузер рисует экран чётко
    const sway = g.mode === 'hang' || g.mode === 'climb' ? 2.2 : g.carrier && g.carrier.v > 1 ? 1.4 : 0;
    const touch = document.body.classList.contains('touch');
    const ty = (touch ? -6 : -9 + (T.mx - 0.5) * 14) + Math.sin(T.t * 1.3) * sway;
    const tx = (touch ? 3 : 5 - (T.my - 0.5) * 10) + Math.sin(T.t * 1.7 + 1) * sway * 0.7;
    const k = Math.min(1, dt * 6);
    T.x += (tx - T.x) * k; T.y += (ty - T.y) * k;
    const tf = `rotateX(${T.x.toFixed(1)}deg) rotateY(${T.y.toFixed(1)}deg) rotateZ(${(Math.sin(T.t * 0.9) * sway * 0.3).toFixed(1)}deg)`;
    if (tf !== this.tf) { this.tf = tf; this.p3.style.transform = tf; this.p3.style.setProperty('--ga', (105 + T.y * 3).toFixed(0) + 'deg'); }
  }

  status() {
    const g = this.game, b = Math.round(g.battery);
    $('phTime').textContent = g.clock.time;
    $('phBat').textContent = b + ' %';
    $('phBatI').style.width = b + '%';
    $('phBatI').classList.toggle('low', b < 20);
  }

  render() {
    const g = this.game;
    this.status();
    this.dot();
    if (g.battery <= 0) {
      this.shown = 'dead'; this.screen.classList.remove('light');
      this.body.innerHTML = TR`<div class="ph-dead">${G('<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 11v2"/>')}<b style="color:#eee">Телефон сел</b><span>Заряди у ларька «Снаряга» на станции</span></div>`;
      return;
    }
    const fns = { msg: this.messages, sched: this.sched, map: this.map, bank: this.bank, weather: this.weatherApp, clock: this.clockApp, story: this.storyApp };
    const fn = fns[this.app];
    const title = this.app === 'msg' && this.thread ? (this.thread === 'lexa' ? TR('Лёха') : TR('Подработка')) : this.app ? APPS[this.app].name : '';
    const back = this.app === 'msg' && this.thread ? TR('Сообщения') : TR('Домой');
    const key = (this.app || 'home') + ':' + (this.thread || '');
    this.screen.classList.toggle('light', !!this.app && this.app !== 'clock');
    if (key !== this.shown) {
      this.shown = key; this.last = null;
      this.body.innerHTML = fn
        ? `<div class="ph-app"><header><button class="ph-back" data-back>${back}</button>${esc(title)}</header><div class="ph-scroll" id="phScroll"></div></div>`
        : '<div class="ph-homeWrap"><div class="ph-wall"></div><div id="phScroll" class="ph-homeWrap"></div></div>';
    }
    const html = fn ? fn.call(this) : this.home();
    const box = $('phScroll');
    if (html !== this.last && box && !this.pressing) {
      const st = box.scrollTop, atEnd = box.scrollTop + box.clientHeight >= box.scrollHeight - 4;
      box.innerHTML = html; this.last = html;
      box.scrollTop = this.thread && (atEnd || st === 0) ? box.scrollHeight : st;
    }
    if (this.app === 'map') this.drawMap();
  }

  icon(id) {
    const a = APPS[id];
    const n = id === 'msg' ? this.unreadTotal : id === 'story' && this.story && this.story.needsAttention ? 1 : 0;
    return `<button class="ph-icon" data-app="${id}"><i style="background:${a.bg};color:${a.dark ? '#5a4500' : '#fff'}">${a.icon}${n ? `<em>${n}</em>` : ''}</i><span>${a.name}</span></button>`;
  }

  home() {
    const c = this.game.clock;
    return `<div class="ph-lockw"><div class="ph-big">${c.time}</div><div class="ph-date">${c.weekday}, ${c.date}</div></div>
      <div class="ph-grid">${HOME.map((id) => this.icon(id)).join('')}</div>
      <div class="ph-pdots"><i></i><i></i></div>
      <div class="ph-dock">${DOCK.map((id) => this.icon(id)).join('')}</div>`;
  }

  temp() {
    const t = Math.round(1.5 - (this.game.clock.dark || 0) * 3.5 - this.weather.rain * 1.2);
    return (t > 0 ? '+' : t < 0 ? '−' : '') + Math.abs(t) + '°';
  }

  // --- Сообщения ---
  messages() {
    if (this.thread === 'lexa') return this.lexa();
    if (this.thread === 'job') return this.job();
    const st = this.story, T = this.game.tasks;
    const lastL = st && st.log.length ? st.log[st.log.length - 1].text : TR('Есть тема. Выбери «Сюжет» в меню.');
    const left = T ? T.list.filter((t) => !t.done).length : 0;
    const row = (id, av, bg, name, last, when) => `<div class="cell" data-thread="${id}">${this.unread[id] ? '<i class="unr"></i>' : '<i style="width:2.6cqw;flex:none"></i>'}<i class="av" style="background:${bg}">${av}</i><div style="min-width:0;flex:1"><b style="font-weight:600">${name}</b><span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(last)}</span></div><em>${when}</em></div>`;
    return `<div class="grp threads">${row('lexa', TR('Л'), 'linear-gradient(#a8b0bd,#7d8594)', TR('Лёха'), lastL, this.game.clock.time)}${row('job', '₽', 'linear-gradient(#67ff81,#1ad23d)', TR('Подработка'), left ? TR`Осталось заданий: ${left}` : TR('На сегодня всё выполнено'), TR`день ${this.game.clock.day}`)}</div>`;
  }

  lexa() {
    const st = this.story;
    let h = TR('<div class="chat"><div class="chathead"><i>Л</i><span>Лёха · зацепер, снимает на ютуб</span></div>');
    if (!st || !st.log.length) return h + TR('<div class="msg">Здарова. Хочешь в тему — выбери «Сюжет» в меню игры.</div></div>');
    let lastDay = null;
    for (const m of st.log) {
      if (m.day !== lastDay) { h += TR`<div class="ph-day"><b>День ${m.day}</b> ${m.time}</div>`; lastDay = m.day; }
      h += `<div class="msg ${m.me ? 'me' : ''}">${esc(m.text)}</div>`;
    }
    return h + '</div>';
  }

  job() {
    const T = this.game.tasks;
    if (!T) return '';
    const fmtP = (t) => ['roof', 'sapsan', 'lastochka', 'freight', 'night'].includes(t.id) ? TR`${fmt(t.prog)} / ${fmt(t.goal)} м` : t.id === 'earn' ? `${fmt(t.prog)} / ${fmt(t.goal)} ₽` : t.id === 'speed' ? TR`${fmt(t.prog)} / ${t.goal} км/ч` : `${fmt(t.prog)} / ${t.goal}`;
    let h = TR`<div class="chat"><div class="chathead"><i style="background:linear-gradient(#67ff81,#1ad23d)">₽</i><span>Подработка · задания на день</span></div><div class="ph-day"><b>День ${T.day}</b></div><div class="msg">${esc(T.greet)}</div>`;
    for (const t of T.list) {
      h += `<div class="msg sys task ${t.done ? 'done' : ''}"><div class="tt">${t.done ? '✓ ' : ''}${esc(t.text)}</div>
        <div class="pb"><i style="width:${Math.min(100, (t.prog / t.goal) * 100)}%"></i></div>
        <div class="tm"><span>${fmtP(t)}</span><span>+${fmt(t.reward)} ₽</span></div></div>`;
      if (t.done) h += `<div class="msg">${esc(t.doneLine || TR('Красава'))} +${fmt(t.reward)} ₽</div>`;
    }
    if (T.list.every((t) => t.done)) h += TR('<div class="msg">На сегодня всё. Завтра скину ещё 🤙</div>');
    return h + '</div>';
  }

  // --- Сюжет: список миссий ---
  storyApp() {
    const st = this.story;
    if (!st) return '';
    const list = st.missions.map((m, i) => {
      const state = i < st.idx ? 'done' : i === st.idx && st.on ? 'cur' : 'lock';
      return `<div class="cell"><i style="flex:none;width:2.4cqw;height:2.4cqw;border-radius:50%;background:${state === 'done' ? '#4cd964' : state === 'cur' ? '#ff9500' : '#d1d1d6'}"></i><div><b style="${state === 'cur' ? 'font-weight:600' : ''}">${i + 1}. ${esc(m.title)}</b><span>${state === 'lock' ? TR('Не открыта') : state === 'done' ? TR('Пройдена') : esc(st.objectiveText())}</span></div><em>+${fmt(m.reward)} ₽</em></div>`;
    }).join('');
    const head = st.idx >= st.missions.length ? TR('<div class="note">Сюжет пройден. Дальше — свободная езда.</div>')
      : !st.on ? TR('<div class="note">Сюжет запускается из главного меню: пункт «Сюжет».</div>')
        : TR`<div class="bal"><span>Миссия ${st.idx + 1} из ${st.missions.length}</span><b style="font-size:7cqw;font-weight:500">${esc(st.cur.title)}</b><small style="color:#ff9500">${esc(st.objectiveText())}</small></div>`;
    return TR`${head}<div class="sh">Миссии</div><div class="grp">${list}</div>`;
  }

  // --- расписание ближайшей станции ---
  sched() {
    const g = this.game, c = g.clock;
    const k = Math.round(g.p.x / STATION_SPACING), X = k * STATION_SPACING;
    const rows = { 1: [], [-1]: [] };
    const mmss = (sec) => sec < 60 ? TR`${Math.ceil(sec)} с` : TR`${Math.floor(sec / 60)} мин ${String(Math.round(sec % 60)).padStart(2, '0')} с`;
    for (const t of this.trains.trains) {
      const atStation = t.state === 'dwell' && t.stopIdx === k;
      const s = (X - t.x) * t.dir;
      if (!atStation && (s < -20 || s > 9000)) continue;
      const stop = t.isStop ? t.isStop(k) : true;
      let when;
      if (atStation) when = TR`стоит ${mmss(Math.max(1, t.dwell))}`;
      else {
        const v = Math.max(t.v, t.type.vmax * 0.55, 6);
        const sec = (s / v) * (stop ? 1.25 : 1);
        when = sec < 8 ? TR('прибывает') : mmss(sec);
      }
      rows[t.dir].push({ t, when, stop, s: atStation ? -1 : s });
    }
    const block = (dir) => {
      const list = rows[dir].sort((a, b) => a.s - b.s).slice(0, 4);
      const body = list.length ? list.map((r) => TR`<div class="cell"><i class="dot" style="background:${COL[r.t.typeKey]}"></i><div><b>${r.t.type.name}</b><span>${r.stop ? TR('с остановкой') : TR('без остановки')} · доход ×${r.t.type.mult}</span></div><em class="${r.when === TR('прибывает') || r.when.startsWith(TR('стоит')) ? 'now' : ''}">${r.when}</em></div>`).join('')
        : TR('<div class="empty">Поездов пока нет</div>');
      return TR`<div class="sh">${dir > 0 ? '→' : '←'} на «${esc(stationName(k + dir))}»</div><div class="grp">${body}</div>`;
    };
    const night = c.noCommuter ? TR('<div class="note">Ночь: электрички и «Ласточки» не ходят до 5:00.</div>') : '';
    return TR`<div class="sh">о.п. ${esc(stationName(k))} · ${c.time}</div>${night}${block(1)}${block(-1)}<div class="note">Время — сколько ждать в реальности.</div>`;
  }

  // --- карта ---
  map() { return TR('<canvas id="phMap" width="480" height="640"></canvas><div class="note">Ты — синяя точка. Цвет полосы — тип поезда.</div>'); }
  drawMap() {
    const cv = $('phMap'); if (!cv) return;
    const x = cv.getContext('2d'), W = cv.width, H = cv.height, g = this.game;
    const range = 6000, Y = (wx) => H / 2 - ((wx - g.p.x) / range) * (H / 2);
    x.fillStyle = '#f4f1ea'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#dfe8d3'; x.fillRect(0, 0, W * 0.25, H); x.fillRect(W * 0.78, 0, W * 0.22, H);
    const tx = [W * 0.46, W * 0.58];
    x.strokeStyle = '#9b9b9b'; x.lineWidth = 6;
    for (const t of tx) { x.beginPath(); x.moveTo(t, 0); x.lineTo(t, H); x.stroke(); }
    x.font = '600 22px Helvetica Neue, Inter, sans-serif'; x.textBaseline = 'middle';
    const k0 = Math.floor((g.p.x - range) / STATION_SPACING), k1 = Math.ceil((g.p.x + range) / STATION_SPACING);
    for (let k = k0; k <= k1; k++) {
      const y = Y(k * STATION_SPACING);
      x.fillStyle = '#fff'; x.strokeStyle = '#555'; x.lineWidth = 3;
      x.beginPath(); x.roundRect(tx[0] - 16, y - 11, tx[1] - tx[0] + 32, 22, 11); x.fill(); x.stroke();
      x.fillStyle = '#333'; x.textAlign = 'right'; x.fillText(stationName(k), tx[0] - 26, y);
    }
    for (const t of this.trains.trains) {
      const a = Y(t.x), b = Y(t.tailX());
      x.fillStyle = COL[t.typeKey] || '#888';
      x.fillRect(tx[t.track] - 7, Math.min(a, b), 14, Math.max(4, Math.abs(a - b)));
      x.beginPath(); x.moveTo(tx[t.track], a - t.dir * 14); x.lineTo(tx[t.track] - 9, a); x.lineTo(tx[t.track] + 9, a); x.fill();
    }
    const px = g.p.z < -2.5 ? tx[0] : g.p.z > 2.5 ? tx[1] : (tx[0] + tx[1]) / 2;
    x.fillStyle = 'rgba(0,122,255,.2)'; x.beginPath(); x.arc(px, H / 2, 22, 0, 7); x.fill();
    x.fillStyle = '#007aff'; x.strokeStyle = '#fff'; x.lineWidth = 4; x.beginPath(); x.arc(px, H / 2, 10, 0, 7); x.fill(); x.stroke();
  }

  // --- банк ---
  bank() {
    const g = this.game;
    const rows = g.log.length ? g.log.slice(0, 25).map((r) => `<div class="cell"><div><b>${esc(r.text)}</b><span>${r.t}</span></div><em class="${r.amount < 0 ? 'neg' : 'pos'}">${r.amount > 0 ? '+' : r.amount < 0 ? '−' : ''}${fmt(Math.abs(r.amount))} ₽</em></div>`).join('')
      : TR('<div class="empty">Операций пока нет</div>');
    return TR`<div class="bal"><span>Баланс карты •• 4417</span><b>${fmt(g.money)} ₽</b><small>Сегодня +${fmt(g.today.earned)} ₽</small></div><div class="sh">История</div><div class="grp">${rows}</div>`;
  }

  // --- погода ---
  weatherApp() {
    const c = this.game.clock, w = this.weather, now = w.label();
    const next = w.target > 0.5 ? (w.target > 0.9 ? TR('Ливень') : TR('Дождь')) : TR('Пасмурно');
    let hours = '';
    for (let i = 0; i < 5; i++) {
      const h = (c.hh + i) % 24, lab = i <= 1 ? now : next;
      hours += `<div><span>${i ? String(h).padStart(2, '0') : TR('Сейчас')}</span><b>${lab === TR('Пасмурно') ? '☁' : lab === TR('Ливень') ? '⛈' : '🌧'}</b><span>${this.temp()}</span></div>`;
    }
    return TR`<div class="wx"><span style="font-size:5.5cqw">Заречье</span><b>${this.temp()}</b><span>${now}</span><small>Ветер ${Math.round(4 + w.rain * 6)} м/с · влажность ${Math.round(82 + w.rain * 16)}%</small></div>
      <div class="wh">${hours}</div><div class="note">Рассвет 08:52 · закат 16:05. Мокрая крыша — дуга бьёт чаще.</div>`;
  }

  clockApp() {
    const c = this.game.clock;
    return TR`<div class="clk"><b>${c.time}</b><span>${c.weekday}, ${c.date} · день ${c.day}</span></div>
      <div class="note" style="color:#aaa;background:#000;margin:0;padding:4cqw">1 минута в игре — 1 секунда. Сутки проходят за 24 минуты. ${c.noCommuter ? TR('Сейчас ночь — электрички не ходят до 5:00.') : TR('Электрички ходят с 5:00 до 0:45.')}</div>`;
  }
}
