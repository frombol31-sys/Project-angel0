// Загрузочный экран: нарисованные кодом иллюстрации в духе комикса,
// медленный наезд камеры, смена слайдов, подсказки и «нажми любую клавишу».
import { TR } from '../../shared/i18n.js';
const W = 1600, H = 900;
const rnd = (() => { let s = 1337; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();

function canvas() { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; }

// полутоновая сетка и виньетка поверх любой картинки
function finish(g, tint) {
  const dots = document.createElement('canvas'); dots.width = dots.height = 8;
  const d = dots.getContext('2d'); d.fillStyle = 'rgba(0,0,0,.28)'; d.beginPath(); d.arc(4, 4, 1.6, 0, 7); d.fill();
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = g.createPattern(dots, 'repeat'); g.fillRect(0, 0, W, H); g.restore();
  g.save(); g.globalCompositeOperation = 'soft-light'; g.fillStyle = tint; g.fillRect(0, 0, W, H); g.restore();
  const v = g.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 1.05);
  v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.75)');
  g.fillStyle = v; g.fillRect(0, 0, W, H);
  // зерно
  const img = g.getImageData(0, 0, W, H), p = img.data;
  for (let i = 0; i < p.length; i += 4) { const n = (rnd() - 0.5) * 18; p[i] += n; p[i + 1] += n; p[i + 2] += n; }
  g.putImageData(img, 0, 0);
}
function sky(g, stops) {
  const s = g.createLinearGradient(0, 0, 0, H);
  stops.forEach(([o, c]) => s.addColorStop(o, c));
  g.fillStyle = s; g.fillRect(0, 0, W, H);
}
function clouds(g, n, y0, y1, col) {
  g.save(); g.filter = 'blur(18px)';
  for (let i = 0; i < n; i++) {
    g.fillStyle = col[(rnd() * col.length) | 0];
    g.beginPath(); g.ellipse(rnd() * W, y0 + rnd() * (y1 - y0), 120 + rnd() * 260, 30 + rnd() * 60, 0, 0, 7); g.fill();
  }
  g.restore();
}
// снег: хлопья разного размера, крупные ближе и мягче
function rain(g, n, ang, a) {
  g.save(); g.fillStyle = '#eef4f8';
  for (let i = 0; i < n; i++) { const x = rnd() * W, y = rnd() * H, r = 0.8 + Math.pow(rnd(), 3) * 4.5; g.globalAlpha = Math.min(1, a * 3.2 + rnd() * 0.3); g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  g.restore();
}
function ink(g, w = 6) { g.lineWidth = w; g.lineJoin = 'round'; g.lineCap = 'round'; g.strokeStyle = '#07080a'; g.stroke(); }

// 1. Силуэт на крыше под проводами, зимнее небо
function artRoof() {
  const c = canvas(), g = c.getContext('2d');
  sky(g, [[0, '#2a3440'], [0.55, '#7d8a96'], [0.74, '#c9d2da'], [1, '#e6ecf0']]);
  clouds(g, 60, 0, 520, ['#3a4550', '#56626e', '#6f7b86', '#9aa5ae']);
  // опоры слева от пути и провода к точке схода
  const vx = 260, vy = 560;
  g.fillStyle = '#07080a';
  for (let i = 0; i < 7; i++) {
    const t = Math.pow(0.7, i), px = vx - 40 - 520 * t, top = vy - 150 - 700 * t, w = 4 + 20 * t;
    g.fillRect(px - w / 2, top, w, 900);
    g.fillRect(px - w / 2, top + 26 * t, 300 * t + 30, 5 + 9 * t);
  }
  g.strokeStyle = '#07080a';
  for (const [k, sy] of [[0, 120], [1, 170]]) { g.lineWidth = 3 - k; g.beginPath(); g.moveTo(-60, sy); g.quadraticCurveTo(80, sy + 260 - k * 40, vx - 60, vy - 150 + k * 12); g.stroke(); }
  // контактный провод над крышей
  g.lineWidth = 2.5; g.beginPath(); g.moveTo(1700, 80); g.quadraticCurveTo(900, 330, vx + 20, vy - 112); g.stroke();
  // крыша вагона
  g.beginPath(); g.moveTo(-40, 760); g.lineTo(vx, vy + 10); g.lineTo(vx + 40, vy + 22); g.lineTo(1700, 920); g.lineTo(-40, 920); g.closePath();
  const rf = g.createLinearGradient(0, 560, 0, 900); rf.addColorStop(0, '#5a6066'); rf.addColorStop(1, '#1a1c1f');
  g.fillStyle = rf; g.fill(); ink(g, 7);
  g.strokeStyle = 'rgba(255,220,170,.35)'; g.lineWidth = 3; g.beginPath(); g.moveTo(-40, 772); g.lineTo(vx, vy + 14); g.stroke();
  for (let i = 0; i < 7; i++) { const t = i / 7, a = 1 - t; g.strokeStyle = 'rgba(0,0,0,.5)'; g.lineWidth = 3; g.beginPath(); g.moveTo(-40 + (vx + 40) * t, 760 - 200 * t); g.lineTo(1700 - (1700 - vx - 40) * t, 920 - 360 * t * a * 0 - 340 * t); g.stroke(); }
  // фигура: присел на крыше, капюшон
  g.save(); g.translate(1060, 700); g.scale(0.9, 0.9); g.fillStyle = '#07080a';
  g.beginPath();
  g.moveTo(-70, 110); g.lineTo(-40, 30); g.lineTo(-62, -40); g.quadraticCurveTo(-60, -120, -10, -150); // спина
  g.quadraticCurveTo(-20, -178, 6, -196); g.quadraticCurveTo(40, -210, 50, -180); g.quadraticCurveTo(54, -160, 36, -148); // капюшон
  g.quadraticCurveTo(80, -130, 120, -80); g.lineTo(170, -40); g.lineTo(176, -28); g.lineTo(110, -50); g.lineTo(60, -90); // рука вперёд
  g.lineTo(52, -20); g.lineTo(110, 30); g.lineTo(118, 112); g.lineTo(150, 118); g.lineTo(150, 130); g.lineTo(86, 128); g.lineTo(80, 50); // нога
  g.lineTo(20, 20); g.lineTo(-10, 110); g.lineTo(20, 118); g.lineTo(20, 130); g.lineTo(-74, 130); g.closePath(); g.fill();
  g.restore();
  // контровой свет от молнии
  rain(g, 1400, 0, 0.2);
  finish(g, '#7fa3c4');
  return c;
}

// 2. Фары поезда в метель
function artLights() {
  const c = canvas(), g = c.getContext('2d');
  sky(g, [[0, '#05070b'], [0.6, '#0d141c'], [1, '#05070a']]);
  clouds(g, 30, 0, 300, ['#121b24', '#0a1016']);
  // рельсы
  const vx = 820, vy = 470;
  g.fillStyle = '#0a0d10'; g.beginPath(); g.moveTo(vx - 30, vy); g.lineTo(vx + 30, vy); g.lineTo(1700, 900); g.lineTo(-100, 900); g.fill();
  for (let i = 0; i < 18; i++) { const t = Math.pow(i / 18, 2), y = vy + (900 - vy) * t, hw = 30 + 900 * t; g.fillStyle = `rgba(60,48,40,${0.3 + t * 0.4})`; g.fillRect(vx - hw, y, hw * 2, 4 + 18 * t); }
  g.strokeStyle = '#9fb1bf'; g.lineWidth = 4;
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(vx + s * 12, vy); g.lineTo(vx + s * 520, 900); g.stroke(); }
  // кабина
  g.fillStyle = '#101418'; g.beginPath(); g.moveTo(vx - 170, vy + 10); g.lineTo(vx - 150, vy - 210); g.quadraticCurveTo(vx, vy - 260, vx + 150, vy - 210); g.lineTo(vx + 170, vy + 10); g.closePath(); g.fill(); ink(g, 5);
  g.fillStyle = '#1d2a33'; g.beginPath(); g.moveTo(vx - 120, vy - 110); g.lineTo(vx - 110, vy - 190); g.quadraticCurveTo(vx, vy - 226, vx + 110, vy - 190); g.lineTo(vx + 120, vy - 110); g.closePath(); g.fill();
  g.fillStyle = '#b8231f'; g.fillRect(vx - 170, vy - 60, 340, 18);
  // свет
  g.save(); g.globalCompositeOperation = 'lighter';
  for (const s of [-1, 1]) {
    const lx = vx + s * 100, ly = vy - 22;
    const b = g.createRadialGradient(lx, ly, 2, lx, ly, 380); b.addColorStop(0, 'rgba(255,250,225,1)'); b.addColorStop(0.05, 'rgba(255,230,170,.55)'); b.addColorStop(0.3, 'rgba(255,210,140,.12)'); b.addColorStop(1, 'rgba(255,200,120,0)');
    g.fillStyle = b; g.fillRect(0, 0, W, H);
  }
  const beam = g.createLinearGradient(0, vy, 0, 900); beam.addColorStop(0, 'rgba(255,235,190,.16)'); beam.addColorStop(1, 'rgba(255,235,190,0)');
  g.fillStyle = beam; g.beginPath(); g.moveTo(vx - 120, vy); g.lineTo(vx + 120, vy); g.lineTo(vx + 900, 900); g.lineTo(vx - 900, 900); g.fill();
  // блик на рельсах
  g.strokeStyle = 'rgba(255,230,180,.6)'; g.lineWidth = 3;
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(vx + s * 30, vy + 30); g.lineTo(vx + s * 400, 900); g.stroke(); }
  g.restore();
  // снег в свете фар
  g.save(); g.strokeStyle = 'rgba(255,240,210,.5)'; g.lineWidth = 1.5;
  for (let i = 0; i < 700; i++) { const a = rnd() * Math.PI * 2, r = Math.pow(rnd(), 0.7) * 520, x = vx + Math.cos(a) * r * 1.6, y = vy - 30 + Math.sin(a) * r * 0.8; g.globalAlpha = Math.max(0, 1 - r / 520) * 0.45; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 2, y + 6); g.stroke(); }
  g.restore();
  rain(g, 600, -0.2, 0.1);
  finish(g, '#2b5f8a');
  return c;
}

// 3. Рука в перчатке на поручне, фон смазан скоростью
function artHand() {
  const c = canvas(), g = c.getContext('2d');
  sky(g, [[0, '#2d3a3c'], [1, '#121718']]);
  // смаз скорости
  g.save(); g.filter = 'blur(3px)';
  for (let i = 0; i < 140; i++) { const y = rnd() * H, l = 300 + rnd() * 900, x = rnd() * W - 300; g.fillStyle = ['#53625f', '#8a8d7a', '#2a3332', '#c5b48a'][(rnd() * 4) | 0]; g.globalAlpha = 0.25 + rnd() * 0.3; g.fillRect(x, y, l, 2 + rnd() * 6); }
  g.restore();
  // борт вагона
  g.fillStyle = '#6e1d1c'; g.beginPath(); g.moveTo(0, 0); g.lineTo(560, 0); g.lineTo(700, H); g.lineTo(0, H); g.fill(); ink(g, 8);
  g.fillStyle = '#c9c2b0'; g.beginPath(); g.moveTo(0, 300); g.lineTo(600, 300); g.lineTo(612, 350); g.lineTo(0, 350); g.fill();
  g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 3; for (let i = 0; i < 10; i++) { g.beginPath(); g.moveTo(i * 70 - 10, 0); g.lineTo(i * 70 + 60, H); g.stroke(); }
  // поручень
  g.fillStyle = '#c4cbd1'; g.beginPath(); g.moveTo(640, -10); g.lineTo(676, -10); g.lineTo(748, 910); g.lineTo(712, 910); g.closePath(); g.fill(); ink(g, 5);
  g.fillStyle = '#eef3f6'; g.fillRect(650, 0, 6, H);
  // рука
  g.save(); g.translate(700, 440); g.rotate(-0.08);
  g.fillStyle = '#1f2326'; g.beginPath(); g.moveTo(150, -80); g.lineTo(820, -150); g.lineTo(900, 120); g.lineTo(170, 120); g.closePath(); g.fill(); ink(g, 7); // рукав
  g.strokeStyle = '#2f3438'; g.lineWidth = 4; for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(260 + i * 110, -100 - i * 8); g.quadraticCurveTo(300 + i * 110, 10, 250 + i * 110, 120); g.stroke(); }
  g.fillStyle = '#3a3f44'; g.beginPath(); g.moveTo(-60, -90); g.quadraticCurveTo(60, -150, 190, -100); g.lineTo(210, 110); g.quadraticCurveTo(80, 150, -40, 110); g.closePath(); g.fill(); ink(g, 7); // кисть
  for (let i = 0; i < 4; i++) { const y = -80 + i * 48; g.fillStyle = '#2b2f33'; g.beginPath(); g.ellipse(-70, y + 22, 46, 23, 0.2, 0, 7); g.fill(); ink(g, 5); }
  g.fillStyle = '#2b2f33'; g.beginPath(); g.ellipse(40, -120, 70, 26, -0.5, 0, 7); g.fill(); ink(g, 5); // большой палец
  g.strokeStyle = 'rgba(255,255,255,.18)'; g.lineWidth = 3; g.beginPath(); g.moveTo(-30, -110); g.quadraticCurveTo(80, -140, 170, -95); g.stroke();
  g.restore();
  // мел
  g.save(); g.fillStyle = 'rgba(255,255,255,.5)'; for (let i = 0; i < 80; i++) { g.globalAlpha = rnd() * 0.5; g.beginPath(); g.arc(620 + rnd() * 120, 330 + rnd() * 240, rnd() * 4, 0, 7); g.fill(); } g.restore();
  rain(g, 500, -1.6, 0.16);
  finish(g, '#8a7a60');
  return c;
}

// 4. Ночной город, мост и световой след поезда
function artCity() {
  const c = canvas(), g = c.getContext('2d');
  sky(g, [[0, '#0b0e16'], [0.5, '#232a38'], [0.68, '#4b5466'], [1, '#0d0f14']]);
  clouds(g, 40, 80, 460, ['#1a1e28', '#262c38', '#30384a']);
  // дома-панельки
  for (let layer = 2; layer >= 0; layer--) {
    const base = 610 - layer * 30, sh = 1 - layer * 0.25;
    let x = -40;
    while (x < W) {
      const w = 90 + rnd() * 140, h = (160 + rnd() * 260) * sh;
      g.fillStyle = ['#0a0b10', '#121219', '#1a1820'][layer]; g.fillRect(x, base - h, w, h + 300);
      {
        for (let wy = base - h + 14; wy < base - 10; wy += 22) for (let wx = x + 10; wx < x + w - 14; wx += 18) {
          if (rnd() < 0.3 - layer * 0.08) { g.fillStyle = rnd() < 0.7 ? '#ffc36e' : '#9fc4e8'; g.globalAlpha = (0.5 + rnd() * 0.5) * (1 - layer * 0.3); g.fillRect(wx, wy, 9, 12); g.globalAlpha = 1; }
        }
      }
      x += w + 6;
    }
  }
  // мост
  g.fillStyle = '#050507'; g.fillRect(0, 610, W, 36);
  for (let i = 0; i < 9; i++) { const x = i * 200 + 40; g.fillRect(x, 646, 26, 260); }
  g.strokeStyle = '#050507'; g.lineWidth = 6; for (let i = 0; i < 8; i++) { const x = i * 200 + 53; g.beginPath(); g.moveTo(x, 646); g.quadraticCurveTo(x + 100, 560, x + 200, 646); g.stroke(); }
  // световой след
  g.save(); g.globalCompositeOperation = 'lighter';
  const tr = g.createLinearGradient(0, 0, W, 0); tr.addColorStop(0, 'rgba(255,190,90,0)'); tr.addColorStop(0.7, 'rgba(255,210,140,.8)'); tr.addColorStop(1, 'rgba(255,240,210,1)');
  g.fillStyle = tr; g.filter = 'blur(4px)'; g.fillRect(0, 590, W, 8); g.fillRect(0, 602, W * 0.9, 3);
  g.fillStyle = 'rgba(200,40,30,.8)'; g.fillRect(0, 598, W * 0.3, 3);
  g.restore();
  // отражение в воде
  g.save(); g.globalAlpha = 0.35; g.scale(1, -0.5); g.drawImage(c, 0, 0, W, 650, 0, -1950, W, 650); g.restore();
  g.fillStyle = 'rgba(5,6,10,.55)'; g.fillRect(0, 650, W, 250);
  rain(g, 500, -0.1, 0.1);
  finish(g, '#4a6a9a');
  return c;
}

const TIPS = [
  TR('Хватайся двумя руками: ЛКМ и ПКМ. Одной рукой хват кончается вдвое быстрее.'),
  TR('Чтобы залезть на крышу — повисни на поручне и зажми W (на телефоне — «Наверх ↑» или стик вверх).'),
  TR('Не цепляйся на ходу быстрее 34 км/ч: может вырвать руку. Выше 60 — верная смерть.'),
  TR('Контактный провод под 3 кВ. На крыше не вставай во весь рост под проводом.'),
  TR('Холод убивает медленнее поезда, но наверняка. Следи за полоской «Тепло».'),
  TR('Дрова лежат у лесополосы за вагоном. Каждый день появляются новые.'),
  TR('Металлолом вдоль путей сдаётся в любом ларьке. Это твои единственные деньги.'),
  TR('Горячий чай (Q) греет и возвращает хват.'),
  TR('Ночью электрички не ходят — только товарняки. Ровно с 0:45 до 5:00.'),
  TR('Телефон — Tab. Там расписание и заметки по сюжету.'),
  TR('Ватник в ларьке — лучшая покупка зимой: тепло уходит вдвое медленнее.'),
  TR('Всё это — игра. В жизни зацеп убивает тех, кто «умеет».'),
];

export class Loader {
  constructor(root) {
    this.root = root;
    root.innerHTML = TR`<div class="ld-art"><canvas></canvas></div>
      <div class="ld-cap"></div>
      <div class="ld-tip"><b>Совет</b><span></span></div>
      <div class="ld-logo"><svg viewBox="0 0 100 88"><rect x="6" y="10" width="88" height="68" rx="8" fill="#e8eef3" stroke="#111" stroke-width="6"/><rect x="22" y="38" width="56" height="12" fill="#111"/><path d="M50 18v10M50 60v10" stroke="#111" stroke-width="6"/></svg><span>КОНЕЧНАЯ</span></div>
      <div class="ld-bar"><i></i></div>
      <div class="ld-st">Загрузка… · коснись, чтобы пропустить</div>
      <div class="ld-any hidden">Нажми любую клавишу</div>`;
    this.cv = root.querySelector('canvas');
    this.g = this.cv.getContext('2d');
    this.bar = root.querySelector('.ld-bar i');
    this.st = root.querySelector('.ld-st');
    this.tip = root.querySelector('.ld-tip span');
    this.cap = root.querySelector('.ld-cap');
    this.any = root.querySelector('.ld-any');
    this.arts = [];
    this.caps = [TR('Конечная'), TR('Зима 2040'), TR('Состав без номера'), TR('Минус восемнадцать'), '23:58'];
    this.makers = [artRoof, artLights, artHand, artCity];
    this.t0 = performance.now();
    this.listenSkip();
    this.slide = 0; this.slideT = 0;
    this.tipI = (Math.random() * TIPS.length) | 0;
    this.nextTip();
    // первая картинка сразу, остальные дорисовываются в паузах загрузки
    this.arts.push(this.makers[0]());
    this.resize(); addEventListener('resize', this.onR = () => this.resize());
    this.loop = this.loop.bind(this);
    this.raf = requestAnimationFrame(this.loop);
  }
  resize() { const d = Math.min(devicePixelRatio || 1, 1.5); this.cv.width = innerWidth * d; this.cv.height = innerHeight * d; }
  nextTip() { this.tip.textContent = TIPS[this.tipI++ % TIPS.length]; }
  more() { if (this.arts.length < this.makers.length) this.arts.push(this.makers[this.arts.length]()); }
  set(text, pct) { this.st.textContent = text + (this.skip ? TR(' · сейчас начнём') : ''); if (pct != null) this.bar.style.width = pct + '%'; this.more(); }
  draw(art, t, alpha, dir) {
    const g = this.g, cw = this.cv.width, ch = this.cv.height;
    const s = Math.max(cw / W, ch / H) * (1.08 + t * 0.1);
    const dx = (cw - W * s) / 2 + dir * (t - 0.5) * cw * 0.06, dy = (ch - H * s) / 2 + (t - 0.5) * ch * 0.03;
    g.globalAlpha = alpha; g.drawImage(art, dx, dy, W * s, H * s); g.globalAlpha = 1;
  }
  loop(now) {
    const dt = Math.min(0.05, (now - (this.last || now)) / 1000); this.last = now;
    const SL = 6.5, FADE = 1.2;
    this.slideT += dt;
    if (this.slideT > SL && this.arts.length > 1) { this.slideT -= SL; this.slide++; this.nextTip(); }
    const n = this.arts.length, a = this.arts[this.slide % n], b = this.arts[(this.slide + 1) % n];
    const k = this.slideT / (SL + FADE);
    this.g.fillStyle = '#000'; this.g.fillRect(0, 0, this.cv.width, this.cv.height);
    this.draw(a, k, 1, this.slide % 2 ? -1 : 1);
    if (n > 1 && this.slideT > SL - FADE) this.draw(b, (this.slideT - SL + FADE) / (SL + FADE), (this.slideT - SL + FADE) / FADE, this.slide % 2 ? 1 : -1);
    const ci = this.slideT > SL - FADE * 0.5 && n > 1 ? this.slide + 1 : this.slide;
    const cap = this.caps[ci % n]; if (this.cap.textContent !== cap) this.cap.textContent = cap;
    this.raf = requestAnimationFrame(this.loop);
  }
  // ждать нажатия (не раньше, чем через minMs после старта)
  // пропуск: нажатие или касание в любой момент — пока грузится, запоминаем и сразу идём в меню, когда готово
  listenSkip() {
    this.onSkip = (e) => {
      if (e.type === 'keydown' && (e.repeat || e.code === 'Tab')) return;
      if (e.cancelable) e.preventDefault();
      e.stopImmediatePropagation();
      if (e.type !== 'keydown') { const eat = (c) => { c.stopImmediatePropagation(); c.preventDefault(); }; addEventListener('click', eat, { capture: true, once: true }); setTimeout(() => removeEventListener('click', eat, true), 700); }
      this.skip = true;
      if (this.ready) this.ready(); else this.st.textContent = TR('Загрузка… сейчас начнём');
    };
    for (const t of ['keydown', 'pointerdown', 'touchstart']) addEventListener(t, this.onSkip, { capture: true, passive: false });
  }
  stopSkip() { for (const t of ['keydown', 'pointerdown', 'touchstart']) removeEventListener(t, this.onSkip, { capture: true }); }
  waitKey(minMs = 2500) {
    return new Promise((res) => {
      const done = () => { this.ready = null; this.stopSkip(); res(); };
      if (this.skip) { done(); return; }
      this.ready = done;
      setTimeout(() => {
        if (!this.ready) return; this.st.textContent = ''; this.any.classList.remove('hidden');
        setTimeout(() => { if (this.ready) this.ready(); }, 3500); // не заставляем ждать нажатия вечно
      }, Math.max(0, minMs - (performance.now() - this.t0)));
    });
  }
  hide() {
    this.root.classList.add('ld-out');
    setTimeout(() => { cancelAnimationFrame(this.raf); removeEventListener('resize', this.onR); this.root.classList.add('hidden'); this.arts = []; }, 700);
  }
}
