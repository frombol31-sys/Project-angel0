import { TR } from '../../shared/i18n.js';
import { ITEMS, CATS } from './game.js';
import { ICONS } from './icons.js';
import { STATION_SPACING, TRACK_Z, stationIndexAt, stationName } from './config.js';
import { TYPES } from './trains.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.floor(n).toLocaleString('ru-RU');

const TRAIN_COL = { sapsan: '#e03a3e', dnipro: '#3b7ddd', lastochka: '#ff8c69', elektrichka: '#5cc47a', freight: '#b39b6b', ivolga: '#9aa5b1', aero: '#ff5a4a', strizh: '#c78bff', passenger: '#d9a441' };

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
      if (b.dataset.armed) { game.reset(); this.emit('reset'); this.toast(TR('Прогресс сброшен')); delete b.dataset.armed; b.textContent = TR('Сбросить прогресс'); }
      else { b.dataset.armed = '1'; b.textContent = TR('Точно сбросить? Нажми ещё раз'); }
    };
    this.shopCat = 'hands'; this.shopSel = null;
    $('shopTabs').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-cat]');
      if (!b) return;
      this.shopCat = b.dataset.cat; this.shopSel = null; this.emit('tick'); this.renderShop();
    });
    $('shopList').addEventListener('click', (e) => {
      const b = e.target.closest('[data-id]');
      if (!b) return;
      if (this.shopSel === b.dataset.id && e.detail > 1) game.buy(b.dataset.id);
      this.shopSel = b.dataset.id; this.emit('tick'); this.renderShop();
    });
    $('shopDetail').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-buy]');
      if (!b) return;
      game.buy(b.dataset.buy);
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
    el.append(n);
    if (bonus >= 1) { const m = document.createElement('div'); m.className = 'tmoney'; m.textContent = `+${fmt(bonus)} ₽`; el.append(m); }
    el.classList.remove('go'); void el.offsetWidth; el.classList.add('go');
  }
  photo() { this.photoV = 1; }
  hurt(a) { this.hurtV = Math.min(1, this.hurtV + a); }
  flash() { this.flashV = 1; }

  showDeath(c, lost) {
    const sp = c.speed ? Math.round(c.speed) : 0;
    const text = {
      hit: TR`Сбит поездом${c.train ? ` «${c.train}»` : ''}${sp ? TR` на ${sp} км/ч` : ''}`,
      fall: TR`Сорвался и разбился на скорости ${sp} км/ч`,
      platform: TR`Снесло о край платформы на ${sp} км/ч`,
      shock: c.direct ? TR('Коснулся контактного провода: 3000 вольт') : TR('Пробило электрической дугой 3 кВ'),
      pantograph: TR('Полез к токоприёмнику под напряжением'),
      cold: TR('Замёрз насмерть. Зимой на станции без огня не выжить'),
      hunger: TR('Ослаб от голода и холода'),
    }[c.cause] || TR('Погиб');
    $('deathCause').textContent = text;
    const b = this.game.best || {};
    $('deathStats').textContent = TR`Рекорд скорости: ${Math.round(b.speed || 0)} км/ч`;
    $('deathLost').textContent = lost > 0 ? TR`Потеряно ${fmt(lost)} ₽ на лечение и штраф` : TR('Денег на лечение не было');
    this.emit('dead');
  }

  itemState(it) {
    const g = this.game;
    const owned = !it.consumable && g.owned.has(it.id);
    const locked = !!(it.req && !g.owned.has(it.req));
    const cnt = it.id === 'drink' ? g.drinks : it.id === 'medkit' ? g.medkits : null;
    return { owned, locked, cnt, can: !owned && !locked && g.money >= it.price };
  }

  renderShop(where) {
    const g = this.game;
    if (where) $('shopWhere').textContent = where;
    $('shopMoney').textContent = fmt(g.money) + ' ₽';
    $('shopTabs').innerHTML = CATS.map((c) => {
      const list = ITEMS.filter((i) => i.cat === c.id);
      const have = list.filter((i) => !i.consumable && g.owned.has(i.id)).length;
      const tail = list.some((i) => i.consumable) ? '' : `<i>${have}/${list.length}</i>`;
      return `<button data-cat="${c.id}" class="${c.id === this.shopCat ? 'on' : ''}">${c.name}${tail}</button>`;
    }).join('');
    const list = ITEMS.filter((i) => i.cat === this.shopCat);
    if (!list.some((i) => i.id === this.shopSel)) this.shopSel = (list.find((i) => !this.itemState(i).owned) || list[0]).id;
    $('shopList').innerHTML = list.map((it) => {
      const st = this.itemState(it);
      const tag = st.owned ? TR('<span class="tag own">Куплено</span>') : st.locked ? TR('<span class="tag lock">Закрыто</span>') : st.cnt != null ? `<span class="tag cnt">×${st.cnt}</span>` : '';
      return `<button class="card ${it.id === this.shopSel ? 'sel' : ''} ${st.owned ? 'owned' : ''}" data-id="${it.id}">
        ${tag}${ICONS[it.icon] || ''}<span class="n">${it.name}</span><span class="f">${it.fx}</span>
        <span class="p ${st.owned || st.locked ? 'no' : ''}">${st.owned ? '—' : fmt(it.price) + ' ₽'}</span></button>`;
    }).join('');
    const it = ITEMS.find((i) => i.id === this.shopSel);
    const st = this.itemState(it);
    const req = st.locked ? TR`<div class="req">Сначала нужно: ${ITEMS.find((i) => i.id === it.req).name}</div>` : '';
    const btn = st.owned ? TR('<button disabled>Уже есть</button>')
      : st.locked ? TR('<button disabled>Закрыто</button>')
      : `<button data-buy="${it.id}" ${st.can ? '' : 'disabled'}>${st.can ? TR('Купить') : TR('Не хватает')}</button>`;
    const after = !st.owned && !st.locked ? `<div class="after">${st.can ? TR`Останется ${fmt(g.money - it.price)} ₽` : TR`Ещё ${fmt(it.price - g.money)} ₽`}${st.cnt != null ? TR` · в сумке ${st.cnt}` : ''}</div>` : '';
    $('shopDetail').innerHTML = `${ICONS[it.icon] || ''}
      <div class="cat">${CATS.find((c) => c.id === it.cat).name}</div>
      <h4>${it.name}</h4><span class="fx">${it.fx}</span><p>${it.desc}</p>${req}
      <div class="buy"><b>${st.owned ? '' : fmt(it.price) + ' ₽'}</b>${btn}</div>${after}`;
  }

  update(dt, s) {
    const g = this.game;
    $('money').textContent = fmt(g.money) + ' ₽';
    $('rate').textContent = g.rate > 0 ? TR`+${g.rate.toFixed(1)} ₽/с` : '';
    $('hpBar').style.width = Math.max(0, g.hp) + '%';
    $('gripBar').style.width = g.grip + '%';
    $('gripBar').classList.toggle('low', g.grip < 25);
    const sv = g.surv;
    if (sv) {
      $('warmBar').style.width = sv.warmth + '%'; $('warmBar').classList.toggle('low', sv.warmth < 20);
      $('foodBar').style.width = sv.food + '%'; $('foodBar').classList.toggle('low', sv.food < 15);
    }
    const bag = sv ? TR` · Дрова ×${sv.wood} · Лом ×${sv.scrap}` : '';
    $('inv').textContent = document.body.classList.contains('touch') ? TR`Чай ×${g.drinks} · Аптечка ×${g.medkits}${bag}` : TR`Чай ×${g.drinks} (Q) · Аптечка ×${g.medkits} (H)${bag}`;
    $('speed').textContent = Math.round(s.speedKmh);
    $('trainInfo').textContent = s.trainLabel || TR('Пешком');
    $('weather').textContent = s.weather;
    $('station').textContent = s.station;
    const T = this.touch ??= document.body.classList.contains('touch');
    const tr = (x) => !T || !x ? x : x.replace(TR('Пробел'), TR('Прыжок')).replace('F —', TR('Наверх —')).replace('(F)', TR('(Наверх)')).replace('(C)', TR('(Присесть)')).replace('Q —', TR('Чай —'));
    $('prompt').textContent = tr(g.prompt);
    $('prompt').classList.toggle('hidden', !g.prompt);
    const w = $('warning');
    w.textContent = tr(g.warning);
    w.classList.toggle('hidden', !g.warning);
    const wire = $('wire');
    if (s.wireDist != null) {
      wire.classList.remove('hidden');
      wire.textContent = TR`До провода ${s.wireDist.toFixed(2)} м`;
      wire.classList.toggle('danger', s.wireDanger);
    } else wire.classList.add('hidden');

    this.hurtV = Math.max(0, this.hurtV - dt * 0.8);
    this.flashV = Math.max(0, this.flashV - dt * 3);
    this.hurtEl.style.opacity = Math.max(this.hurtV, g.hp < 30 && g.mode !== 'dead' ? 0.35 + Math.sin(performance.now() / 200) * 0.1 : 0);
    this.photoV = Math.max(0, (this.photoV || 0) - dt * 2.5);
    this.flashEl.style.opacity = Math.max(this.flashV, this.photoV);
    const cb = document.getElementById('combo');
    cb.textContent = g.combo > 1 ? TR`Комбо ×${g.combo.toFixed(1)} · ${Math.ceil(g.comboT)} с` : '';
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
    x.fillText(TR('→ путь 1'), 4, ty[0] - 6); x.fillText(TR('← путь 2'), 4, ty[1] - 6);
  }

  legend() {
    if (!$('legend')) return;
    $('legend').innerHTML = Object.entries(TYPES).map(([k, t]) =>
      `<span><i style="background:${TRAIN_COL[k]}"></i>${t.name} ×${t.mult}</span>`).join('');
  }
}
