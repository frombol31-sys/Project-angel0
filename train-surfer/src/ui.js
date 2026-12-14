import { ITEMS } from './game.js';
import { STATION_SPACING, TRACK_Z, stationIndexAt, stationName } from './config.js';
import { TYPES } from './trains.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.floor(n).toLocaleString('ru-RU');

const TRAIN_COL = { sapsan: '#e03a3e', dnipro: '#3b7ddd', lastochka: '#ff8c69', elektrichka: '#5cc47a', freight: '#b39b6b' };

export class UI {
  constructor() {
    this.toasts = $('toasts');
    this.hurtEl = $('hurt');
    this.flashEl = $('flash');
    this.map = $('map');
    this.mctx = this.map.getContext('2d');
    this.hurtV = 0;
    this.flashV = 0;
    this.handlers = {};
  }

  on(name, fn) { this.handlers[name] = fn; }
  emit(name, ...a) { this.handlers[name] && this.handlers[name](...a); }

  bind(game) {
    this.game = game;
    $('btnPlay').onclick = () => this.emit('play');
    $('btnResume').onclick = () => this.emit('resume');
    $('btnRespawn').onclick = () => this.emit('respawn');
    $('btnCloseShop').onclick = () => this.emit('closeShop');
    $('btnReset').onclick = () => {
      const b = $('btnReset');
      if (b.dataset.armed) { game.reset(); this.toast('Прогресс сброшен'); delete b.dataset.armed; b.textContent = 'Сбросить прогресс'; }
      else { b.dataset.armed = '1'; b.textContent = 'Точно сбросить? Нажми ещё раз'; }
    };
    $('shopList').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-id]');
      if (!b) return;
      game.buy(b.dataset.id);
      this.renderShop();
    });
  }

  show(id, on) { $(id).classList.toggle('hidden', !on); }

  toast(msg, kind = '') {
    const d = document.createElement('div');
    d.className = 'toast ' + kind;
    d.textContent = msg;
    this.toasts.prepend(d);
    setTimeout(() => d.classList.add('out'), 3200);
    setTimeout(() => d.remove(), 3800);
    while (this.toasts.children.length > 5) this.toasts.lastChild.remove();
  }

  trick(name, bonus, combo) {
    const el = document.getElementById('trick');
    el.innerHTML = '';
    const n = document.createElement('div'); n.className = 'tname'; n.textContent = name;
    const m = document.createElement('div'); m.className = 'tmoney'; m.textContent = `+${fmt(bonus)} ₽`;
    el.append(n, m);
    el.classList.remove('go'); void el.offsetWidth; el.classList.add('go');
  }
  photo() { this.photoV = 1; }
  hurt(a) { this.hurtV = Math.min(1, this.hurtV + a); }
  flash() { this.flashV = 1; }

  showDeath(c, lost) {
    const sp = c.speed ? Math.round(c.speed) : 0;
    const text = {
      hit: `Сбит поездом${c.train ? ` «${c.train}»` : ''}${sp ? ` на ${sp} км/ч` : ''}`,
      fall: `Сорвался и разбился на скорости ${sp} км/ч`,
      platform: `Снесло о край платформы на ${sp} км/ч`,
      shock: c.direct ? 'Коснулся контактного провода: 3000 вольт' : 'Пробило электрической дугой 3 кВ',
      pantograph: 'Полез к токоприёмнику под напряжением',
    }[c.cause] || 'Погиб';
    $('deathCause').textContent = text;
    const b = this.game.best || {};
    $('deathStats').textContent = `Рекорд скорости: ${Math.round(b.speed || 0)} км/ч · трюков: ${b.tricks || 0} · всего заработано: ${fmt(b.earned || 0)} ₽`;
    $('deathLost').textContent = lost > 0 ? `Потеряно ${fmt(lost)} ₽ на лечение и штраф` : 'Денег на лечение не было';
    this.emit('dead');
  }

  renderShop() {
    const g = this.game;
    $('shopMoney').textContent = fmt(g.money) + ' ₽';
    $('shopList').innerHTML = ITEMS.map((it) => {
      const owned = !it.consumable && g.owned.has(it.id);
      const locked = it.req && !g.owned.has(it.req);
      const cnt = it.id === 'drink' ? g.drinks : it.id === 'medkit' ? g.medkits : null;
      const can = !owned && !locked && g.money >= it.price;
      const label = owned ? 'Есть' : locked ? 'Нужно ' + ITEMS.find((i) => i.id === it.req).name.toLowerCase() : `${fmt(it.price)} ₽`;
      return `<div class="item ${owned ? 'owned' : ''}">
        <div><b>${it.name}${cnt != null ? ` <small>×${cnt}</small>` : ''}</b><span>${it.desc}</span></div>
        <button data-id="${it.id}" ${can ? '' : 'disabled'}>${label}</button></div>`;
    }).join('');
  }

  update(dt, s) {
    const g = this.game;
    $('money').textContent = fmt(g.money) + ' ₽';
    $('rate').textContent = g.rate > 0 ? `+${g.rate.toFixed(1)} ₽/с` : '';
    $('hpBar').style.width = Math.max(0, g.hp) + '%';
    $('gripBar').style.width = g.grip + '%';
    $('gripBar').classList.toggle('low', g.grip < 25);
    $('inv').textContent = document.body.classList.contains('touch') ? `Энергетик ×${g.drinks} · Аптечка ×${g.medkits}` : `Энергетик ×${g.drinks} (Q) · Аптечка ×${g.medkits} (H)`;
    $('speed').textContent = Math.round(s.speedKmh);
    $('trainInfo').textContent = s.trainLabel || 'Пешком';
    $('weather').textContent = s.weather;
    $('station').textContent = s.station;
    const T = this.touch ??= document.body.classList.contains('touch');
    const tr = (x) => !T || !x ? x : x.replace(/^E — /, 'Зацеп — ').replace('E — магазин', 'Зацеп — магазин').replace('Пробел', 'Прыжок').replace('F —', 'Наверх —').replace('(F)', '(Наверх)').replace('(C)', '(Присесть)').replace('Q —', 'Энерг. —');
    $('prompt').textContent = tr(g.prompt);
    $('prompt').classList.toggle('hidden', !g.prompt);
    const w = $('warning');
    w.textContent = tr(g.warning);
    w.classList.toggle('hidden', !g.warning);
    const wire = $('wire');
    if (s.wireDist != null) {
      wire.classList.remove('hidden');
      wire.textContent = `До провода ${s.wireDist.toFixed(2)} м`;
      wire.classList.toggle('danger', s.wireDanger);
    } else wire.classList.add('hidden');

    this.hurtV = Math.max(0, this.hurtV - dt * 0.8);
    this.flashV = Math.max(0, this.flashV - dt * 3);
    this.hurtEl.style.opacity = Math.max(this.hurtV, g.hp < 30 && g.mode !== 'dead' ? 0.35 + Math.sin(performance.now() / 200) * 0.1 : 0);
    this.photoV = Math.max(0, (this.photoV || 0) - dt * 2.5);
    this.flashEl.style.opacity = Math.max(this.flashV, this.photoV);
    const cb = document.getElementById('combo');
    cb.textContent = g.combo > 1 ? `Комбо ×${g.combo.toFixed(1)} · ${Math.ceil(g.comboT)} с` : '';
    cb.classList.toggle('hidden', !(g.combo > 1));
    this.drawMap(s);
  }

  drawMap(s) {
    const c = this.map, x = this.mctx;
    const W = c.width, H = c.height;
    const g = this.game;
    const range = 3200;
    const px = g.p.x;
    const X = (wx) => ((wx - px) / range) * (W / 2) + W / 2;
    x.clearRect(0, 0, W, H);
    x.fillStyle = 'rgba(10,12,14,0.55)'; x.fillRect(0, 0, W, H);
    const ty = [H * 0.36, H * 0.72];
    x.strokeStyle = 'rgba(255,255,255,0.25)'; x.lineWidth = 1;
    for (const y of ty) { x.beginPath(); x.moveTo(0, y); x.lineTo(W, y); x.stroke(); }
    x.font = '11px Inter, system-ui, sans-serif'; x.textAlign = 'center';
    const k0 = Math.floor((px - range) / STATION_SPACING), k1 = Math.ceil((px + range) / STATION_SPACING);
    for (let k = k0; k <= k1; k++) {
      const sx = X(k * STATION_SPACING);
      x.fillStyle = 'rgba(255,255,255,0.18)'; x.fillRect(sx - 5, ty[0] - 3, 10, ty[1] - ty[0] + 6);
      x.fillStyle = 'rgba(255,255,255,0.7)'; x.fillText(stationName(k), sx, H - 3);
    }
    for (const t of s.trains) {
      const a = X(t.x), b = X(t.tailX());
      x.fillStyle = TRAIN_COL[t.typeKey] || '#ccc';
      const y = ty[t.track];
      x.fillRect(Math.min(a, b), y - 3, Math.max(2, Math.abs(a - b)), 6);
      // стрелка направления
      x.beginPath(); x.moveTo(a + t.dir * 6, y); x.lineTo(a, y - 5); x.lineTo(a, y + 5); x.fill();
    }
    const pz = g.p.z;
    const py = pz < -2.5 ? ty[0] : pz > 2.5 ? ty[1] : (ty[0] + ty[1]) / 2;
    x.fillStyle = '#ffd400'; x.beginPath(); x.arc(W / 2, py, 4, 0, 7); x.fill();
    x.strokeStyle = '#000'; x.stroke();
    x.textAlign = 'left'; x.fillStyle = 'rgba(255,255,255,0.55)';
    x.fillText('→ путь 1', 4, ty[0] - 6); x.fillText('← путь 2', 4, ty[1] - 6);
  }

  legend() {
    if (!$('legend')) return;
    $('legend').innerHTML = Object.entries(TYPES).map(([k, t]) =>
      `<span><i style="background:${TRAIN_COL[k]}"></i>${t.name} ×${t.mult}</span>`).join('');
  }
}
