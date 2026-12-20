// Интро в духе «загрузочных» роликов: заставка студии, титул, затем герои игры по одному —
// в полном цвете на светлом обесцвеченном фоне нашего же мира, медленный наезд камеры, подпись имени.
// Персонажи, лого и музыка — свои: собраны из моделей игры, мелодия написана здесь нотами.
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { makeCast } from './cast.js';
import { STATION_SPACING, PLATFORM_H, stationIndexAt } from './config.js';

const $ = (id) => document.getElementById(id);
const ease = (k) => k * k * (3 - 2 * k);
const L = (a, b, k) => a + (b - a) * k;

const T_STUDIO = 3.8;   // заставка студии на чёрном
const T_TITLE = 9.0;    // титул над станцией
const CARD = 5.6;       // одна карточка персонажа
// x — смещение по платформе от центра станции, z — поперёк, face — куда смотрит (+1/-1 вдоль пути),
// d0→d1 — наезд камеры, h — высота камеры, o — камера сбоку, aim — где персонаж в кадре, fov — «объектив»
// pose: цели рук [своя сторона, высота, вперёд] для правой (с предметом) и левой руки
const CARDS = [
  { key: 'hero', x: -50, z: 1.4, face: 1, d0: 3.6, d1: 2.5, h: 1.45, o: 0.7, aim: -0.55, fov: 38, look: 0.1, cap: 'bl',
    pose: [[0.1, 1.28, 0.16], null] },
  { key: 'lexa', x: 34, z: 1.1, face: -1, d0: 3.4, d1: 2.3, h: 1.5, o: -0.6, aim: 0.55, fov: 36, look: 0.25, cap: 'br',
    pose: [[0.04, 1.46, 0.3], [0.3, 0.98, 0.1]] },
  { key: 'driver', x: -98, z: -1.3, face: 1, d0: 3.8, d1: 2.6, h: 1.25, o: -0.7, aim: 0.5, fov: 40, look: -0.05, cap: 'br',
    pose: [[0.24, 0.98, 0.1], [0.17, 1.74, 0.08]] },
  { key: 'duty', x: 66, z: -1.0, face: -1, d0: 4.2, d1: 2.9, h: 2.1, o: 0.8, aim: -0.55, fov: 38, look: 0.3, cap: 'bl',
    pose: [[0.2, 1.86, 0.24], [0.24, 0.95, 0.06]] },
  { key: 'guard', x: 104, z: -1.3, face: -1, d0: 3.4, d1: 2.4, h: 0.75, o: 0.6, aim: -0.5, fov: 42, look: -0.2, cap: 'bl',
    pose: [[-0.1, 1.18, 0.24], [-0.1, 1.12, 0.2]] },
  { key: 'vika', x: -14, z: -1.4, face: 1, d0: 3.4, d1: 2.3, h: 1.6, o: -0.65, aim: 0.55, fov: 36, look: -0.25, cap: 'br',
    pose: [[0.05, 1.3, 0.3], [-0.02, 1.28, 0.3]] },
];
const T_GROUP = T_TITLE + CARDS.length * CARD;
export const INTRO_LEN = T_GROUP + 6.0;
const CUTS = [T_TITLE, ...CARDS.map((c, i) => T_TITLE + (i + 1) * CARD)];

// гармония: ля минор — фа — до — соль
const BEAT = 60 / 82;
const CHORDS = [[45, 48, 52], [41, 45, 48], [48, 52, 55], [43, 47, 50]];
const LEAD = [[0, 76, 2], [2, 74, 1], [3, 72, 1], [4, 69, 3], [8, 72, 2], [10, 71, 1], [11, 67, 1], [12, 69, 4],
  [16, 76, 2], [18, 77, 1], [19, 76, 1], [20, 74, 2], [22, 72, 2], [24, 71, 2], [26, 74, 2], [28, 69, 4]];
const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);

const _p = new THREE.Vector3(), _f = new THREE.Vector3(), _r = new THREE.Vector3(), _a = new THREE.Vector3();

export class Intro {
  constructor({ scene, camera, trains, world, game, fx, audio, weather, model }) {
    Object.assign(this, { scene, camera, trains, world, game, fx, audio, weather, model });
    this.root = $('intro');
    this.t = 0; this.active = false; this.voices = []; this.sel = 0; this.fov = 0;
    this.cast = null;
  }

  start(onDone) {
    this.onDone = onDone; this.active = true; this.t = 0; this.done = false; this.musicAt = null;
    // светлый пасмурный полдень: фон ролика — серый, высокий ключ
    this.savedMin = this.game.clock.min;
    this.game.clock.min = 12 * 60 + 40;
    this.weather.rain = this.weather.target = 0; this.weather.wet = Math.max(this.weather.wet, 0.6);
    this.root.classList.remove('hidden', 'out'); this.root.classList.add('on');
    $('inCred').innerHTML = ''; $('inTitle').classList.remove('show'); $('inStudio').classList.remove('show');
    if (!this.cast) this.cast = Object.fromEntries(CARDS.map((c) => [c.key, makeCast(this.scene, c.key)]));
    const k = stationIndexAt(this.game.p.x);
    this.X = k * STATION_SPACING;
    // составы у платформы дождутся конца интро — они в кадре
    for (const tr of this.trains.trains) if (tr.state === 'dwell' && Math.abs(tr.x - this.X) < 400) tr.dwell = Math.max(tr.dwell, INTRO_LEN + 8);
    this.tryMusic();
    this.hint(this.audio.ctx && this.audio.ctx.state === 'running' ? TR('Любая клавиша — пропустить') : TR('Коснись — включить звук · ещё раз — пропустить'));
  }

  hint(s) { $('inSkip').textContent = s; }

  // жест пользователя: сначала включает звук (если браузер его не дал), потом — пропуск
  press() {
    if (!this.active) return;
    const ctx = this.audio.ctx;
    if ((!ctx || ctx.state !== 'running') && !this.soundAsked) {
      this.soundAsked = true;
      this.audio.init();
      setTimeout(() => this.tryMusic(), 60);
      this.hint(TR('Любая клавиша — пропустить'));
      return;
    }
    this.finish();
  }

  tryMusic() {
    const ctx = this.audio.ctx;
    if (!ctx || ctx.state !== 'running' || this.musicAt != null) return;
    this.musicAt = this.t;
    this.music(this.t);
  }

  finish() {
    if (this.done) return;
    this.done = true;
    this.stopMusic();
    this.root.classList.add('out');
    setTimeout(() => {
      this.active = false; this.sel = 0; this.fov = 0;
      if (this.cast) for (const m of Object.values(this.cast)) m.root.visible = false;
      if (this.savedMin != null) { this.game.clock.min = this.savedMin; this.savedMin = null; }
      this.root.classList.add('hidden'); this.root.classList.remove('on', 'out');
      if (this.onDone) this.onDone();
    }, 650);
  }

  // --- музыка: пэд, бас, бочка, хэт и мелодия; планируется сразу, с учётом уже прошедшего времени ---
  music(from) {
    const ctx = this.audio.ctx, now = ctx.currentTime - from;
    const out = (this.mus = ctx.createGain()); out.gain.value = 0.9; out.connect(this.audio.direct || this.audio.master);
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1100; lp.connect(out);
    const add = (n) => { this.voices.push(n); return n; };
    const note = (t, f, dur, vol, type, dest, att = 0.02) => {
      if (t + dur < from) return;
      const o = add(ctx.createOscillator()); o.type = type; o.frequency.value = f;
      const g = ctx.createGain(); const s = now + t;
      g.gain.setValueAtTime(0, s); g.gain.linearRampToValueAtTime(vol, s + att); g.gain.setValueAtTime(vol, s + dur * 0.7); g.gain.linearRampToValueAtTime(0, s + dur);
      o.connect(g); g.connect(dest); o.start(Math.max(ctx.currentTime, s)); o.stop(s + dur + 0.05);
    };
    const noise = (t, dur, f, vol, q = 1) => {
      if (t < from || !this.audio.white) return;
      const src = add(ctx.createBufferSource()); src.buffer = this.audio.white;
      const bq = ctx.createBiquadFilter(); bq.type = 'bandpass'; bq.frequency.value = f; bq.Q.value = q;
      const g = ctx.createGain(); const s = now + t;
      g.gain.setValueAtTime(vol, s); g.gain.exponentialRampToValueAtTime(0.0005, s + dur);
      src.connect(bq); bq.connect(g); g.connect(out); src.start(s, Math.random()); src.stop(s + dur + 0.05);
    };
    const kick = (t, vol = 0.9) => {
      if (t < from) return;
      const o = add(ctx.createOscillator()); const g = ctx.createGain(); const s = now + t;
      o.frequency.setValueAtTime(120, s); o.frequency.exponentialRampToValueAtTime(42, s + 0.22);
      g.gain.setValueAtTime(vol, s); g.gain.exponentialRampToValueAtTime(0.001, s + 0.45);
      o.connect(g); g.connect(out); o.start(s); o.stop(s + 0.5);
    };
    const bar = BEAT * 4;
    for (let i = 0; i * bar < INTRO_LEN - 1; i++) {
      const t0 = i * bar, ch = CHORDS[i % 4];
      for (const m of ch) for (const det of [-6, 6]) note(t0, hz(m) * Math.pow(2, det / 1200), bar + 0.15, 0.05, 'sawtooth', lp, 0.6);
      if (t0 >= T_STUDIO - 0.3) for (let b = 0; b < 4; b++) note(t0 + b * BEAT, hz(ch[0] - 12), BEAT * 0.9, 0.22, 'triangle', out, 0.01);
      if (t0 >= T_TITLE - 0.3 && t0 < T_GROUP) for (let b = 0; b < 4; b++) kick(t0 + b * BEAT, b % 2 ? 0.55 : 0.9);
      if (t0 >= T_TITLE + CARD - 0.3 && t0 < T_GROUP) for (let b = 0; b < 8; b++) if (b % 2) noise(t0 + b * BEAT / 2, 0.06, 8000, 0.12, 0.8);
    }
    for (const lstart of [T_TITLE + CARD * 2 - BEAT * 2, T_TITLE + CARD * 2 - BEAT * 2 + 16 * BEAT])
      for (const [b, m, d] of LEAD) note(lstart + b * BEAT / 2, hz(m), d * BEAT / 2 + 0.1, 0.07, 'triangle', out, 0.03);
    // удар на титул в конце
    const tt = T_GROUP + 0.6;
    if (tt >= from) {
      kick(tt, 1.2);
      for (const m of [33, 45, 48, 52, 57]) note(tt, hz(m), 5.5, 0.06, 'sawtooth', lp, 0.02);
      noise(tt, 2.5, 300, 0.25, 0.4);
    }
  }

  stopMusic() {
    if (!this.mus) return;
    const ctx = this.audio.ctx, g = this.mus.gain;
    g.cancelScheduledValues(ctx.currentTime); g.setValueAtTime(g.value, ctx.currentTime); g.linearRampToValueAtTime(0, ctx.currentTime + 0.5);
    const vs = this.voices; this.voices = [];
    setTimeout(() => { for (const v of vs) { try { v.stop(); } catch (e) { /* уже остановлен */ } } this.mus && this.mus.disconnect(); this.mus = null; }, 600);
  }

  // подпись персонажа: роль мелко, имя крупно — появляется и уходит вместе с карточкой
  caption(i) {
    const box = $('inCred');
    const id = i >= 0 ? 'cr' + i : '';
    for (const el of [...box.children]) if (el.id !== id) el.remove();
    if (i < 0 || document.getElementById(id)) return;
    const c = CARDS[i], s = this.cast[c.key].spec;
    const el = document.createElement('div');
    el.className = 'icr ' + c.cap; el.id = id;
    el.innerHTML = `<i>${s.role}</i><b>${s.name}</b>`;
    box.appendChild(el);
  }

  // ставит персонажа на платформу и складывает руки в позу
  stage(m, c, x, z, face, dt, t) {
    const yaw = (face > 0 ? Math.PI / 2 : -Math.PI / 2) + Math.sin(t * 0.7 + x) * 0.03;
    _p.set(x, PLATFORM_H, z);
    const sy = Math.sin(yaw), cy = Math.cos(yaw);
    const hands = [null, null];
    m.arms.forEach((a, i) => {
      const q = c.pose[i]; if (!q) return;
      const breath = Math.sin(t * 1.6 + i) * 0.008;
      hands[1 - i] = new THREE.Vector3(
        _p.x + a.s * -cy * q[0] + sy * q[2],
        _p.y + q[1] + breath,
        _p.z + a.s * sy * q[0] + cy * q[2]);
    });
    m.root.visible = true;
    m.update(dt, { pos: _p, yaw, speed: 0, crouch: false, mode: 'walk', air: false, side: 0, windLean: 0, wind: 6, look: c.look, hands });
  }

  update(rdt) {
    if (!this.active) return;
    this.t += rdt;
    if (this.t >= INTRO_LEN) { this.finish(); return; }
    const t = this.t, cam = this.camera, X = this.X;
    const dt = Math.min(rdt, 0.05);
    // заставка, титул, затемнения на склейках
    $('inStudio').classList.toggle('show', t > 0.4 && t < T_STUDIO - 0.5);
    $('inTitle').classList.toggle('show', (t > T_STUDIO + 0.8 && t < T_TITLE - 0.4) || t > T_GROUP + 0.6);
    let fade = t < T_STUDIO ? 1 : Math.max(0, 1 - (t - T_STUDIO) / 1.0);
    for (const c of CUTS) fade = Math.max(fade, 1 - Math.abs(t - c) / 0.28);
    fade = Math.max(fade, (t - (INTRO_LEN - 1.2)) / 1.2);
    $('inFade').style.opacity = Math.min(1, fade);
    this.sel = t < T_STUDIO ? 0 : 1;
    for (const m of Object.values(this.cast)) m.root.visible = false;

    if (t < T_TITLE) {
      // титул: медленный кран над серой станцией
      this.caption(-1);
      const k = ease(Math.max(0, (t - T_STUDIO + 1) / (T_TITLE - T_STUDIO + 1)));
      this.fov = 50;
      cam.position.set(X + L(62, 44, k), L(12, 8, k), L(7.5, 6, k));
      cam.lookAt(X - 40, 2, -1);
    } else if (t < T_GROUP) {
      const i = Math.min(CARDS.length - 1, Math.floor((t - T_TITLE) / CARD));
      const c = CARDS[i], m = this.cast[c.key];
      const k = (t - T_TITLE - i * CARD) / CARD;
      this.caption(k > 0.12 && k < 0.92 ? i : -1);
      const px = X + c.x, pz = c.z;
      this.stage(m, c, px, pz, c.face, dt, t);
      // камера: перед лицом, чуть сбоку; медленный наезд
      const e = ease(k);
      _f.set(c.face, 0, 0); _r.set(0, 0, c.face);
      const d = L(c.d0, c.d1, e), o = c.o * (1 - e * 0.25);
      cam.position.set(px, PLATFORM_H + c.h + (1.3 - c.h) * e * 0.15, pz).addScaledVector(_f, d).addScaledVector(_r, o);
      _a.set(px, PLATFORM_H + 1.3, pz).addScaledVector(_r, c.aim);
      cam.lookAt(_a);
      this.fov = c.fov;
    } else {
      // все вместе: строй на платформе, камера отъезжает, титул
      this.caption(-1);
      const k = ease(Math.min(1, (t - T_GROUP) / (INTRO_LEN - T_GROUP)));
      const order = ['guard', 'driver', 'lexa', 'hero', 'vika', 'duty'];
      order.forEach((key, j) => {
        const c = CARDS.find((q) => q.key === key), m = this.cast[key];
        const x = X - 38 + (j - 2.5) * 0.95, z = -1.4 + Math.abs(j - 2.5) * 0.12;
        const yaw = -(j - 2.5) * 0.06;
        _p.set(x, PLATFORM_H, z);
        const sy = Math.sin(yaw), cy = Math.cos(yaw);
        const hands = [null, null];
        m.arms.forEach((a, n) => { const q = c.pose[n]; if (q) hands[1 - n] = new THREE.Vector3(x + a.s * -cy * q[0] + sy * q[2], PLATFORM_H + q[1], z + a.s * sy * q[0] + cy * q[2]); });
        m.root.visible = true;
        m.update(dt, { pos: _p, yaw, speed: 0, crouch: false, mode: 'walk', air: false, side: 0, windLean: 0, wind: 6, look: 0, hands });
      });
      this.fov = L(42, 62, k);
      cam.position.set(X - 38, PLATFORM_H + L(1.2, 1.9, k), 2.4);
      cam.lookAt(X - 38, PLATFORM_H + 1.0, -2);
    }
  }

  get timeScale() { return 1; }
}
