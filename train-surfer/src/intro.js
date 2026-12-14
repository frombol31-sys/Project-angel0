// Кинематографичное интро: пролёты камеры по линии, титры поверх кадров, своя музыка.
// Всё оригинальное — кадры собраны из мира игры, мелодия написана здесь же нотами.
import * as THREE from 'three';
import { Train } from './trains.js';

const $ = (id) => document.getElementById(id);
const ease = (k) => k * k * (3 - 2 * k);
const L = (a, b, k) => a + (b - a) * k;

// титры: момент появления, длительность, строка роли, имя, угол экрана
const CREDITS = [
  [0.6, 2.6, '', 'ЛИНИЯ 3 кВ представляет', 'c'],
  [3.8, 4.2, 'в главной роли', 'СЕРОЕ НЕБО', 'bl'],
  [10.2, 4.0, 'скорость', '«САПСАН» · 250 км/ч', 'tr'],
  [16.6, 4.2, 'под напряжением', 'КОНТАКТНЫЙ ПРОВОД', 'br'],
  [23.0, 4.2, 'без страховки', 'ТЫ', 'tl'],
];
const SHOTS = [3.2, 9.6, 16.0, 22.4, 28.6, 36.0]; // границы кадров
export const INTRO_LEN = 36.0;
const CAMX = -560; // где стоит камера во втором кадре (подальше от платформы)

// гармония: ля минор — фа — до — соль, по 2.9 с
const BEAT = 60 / 82;
const CHORDS = [[45, 48, 52], [41, 45, 48], [48, 52, 55], [43, 47, 50]];
const LEAD = [[0, 76, 2], [2, 74, 1], [3, 72, 1], [4, 69, 3], [8, 72, 2], [10, 71, 1], [11, 67, 1], [12, 69, 4],
  [16, 76, 2], [18, 77, 1], [19, 76, 1], [20, 74, 2], [22, 72, 2], [24, 71, 2], [26, 74, 2], [28, 69, 4]];
const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);

export class Intro {
  constructor({ scene, camera, trains, world, game, fx, audio, weather, model }) {
    Object.assign(this, { scene, camera, trains, world, game, fx, audio, weather, model });
    this.root = $('intro');
    this.t = 0; this.active = false; this.voices = [];
  }

  start(onDone) {
    this.onDone = onDone; this.active = true; this.t = 0; this.done = false; this.musicAt = null;
    this.weather.rain = this.weather.target = Math.max(this.weather.rain, 0.85); this.weather.wet = 1;
    this.root.classList.remove('hidden', 'out'); this.root.classList.add('on');
    $('inCred').innerHTML = ''; $('inTitle').classList.remove('show');
    this.express = null; this.sparked = false;
    // составы у платформы дождутся конца интро — они в кадре
    for (const tr of this.trains.trains) if (tr.state === 'dwell') tr.dwell = Math.max(tr.dwell, INTRO_LEN + 8);
    this.tryMusic();
    this.hint(this.audio.ctx && this.audio.ctx.state === 'running' ? 'Любая клавиша — пропустить' : 'Коснись — включить звук · ещё раз — пропустить');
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
      this.hint('Любая клавиша — пропустить');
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
    setTimeout(() => { this.active = false; this.root.classList.add('hidden'); this.root.classList.remove('on', 'out'); if (this.onDone) this.onDone(); }, 650);
  }

  // --- музыка: пэд, бас, бочка, хэт и тихая мелодия; планируется сразу, с учётом уже прошедшего времени ---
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
      for (const m of ch) for (const det of [-6, 6]) {
        const o = note(t0, hz(m) * Math.pow(2, det / 1200), bar + 0.15, 0.05, 'sawtooth', lp, 0.6);
      }
      if (t0 >= SHOTS[0]) for (let b = 0; b < 4; b++) note(t0 + b * BEAT, hz(ch[0] - 12), BEAT * 0.9, 0.22, 'triangle', out, 0.01);
      if (t0 >= SHOTS[1] - 0.2 && t0 < SHOTS[4] + 3) for (let b = 0; b < 4; b++) kick(t0 + b * BEAT, b % 2 ? 0.55 : 0.9);
      if (t0 >= SHOTS[2] - 0.2 && t0 < SHOTS[4] + 3) for (let b = 0; b < 8; b++) if (b % 2) noise(t0 + b * BEAT / 2, 0.06, 8000, 0.12, 0.8);
    }
    const lstart = SHOTS[3] - BEAT * 2;
    for (const [b, m, d] of LEAD) note(lstart + b * BEAT / 2, hz(m), d * BEAT / 2 + 0.1, 0.07, 'triangle', out, 0.03);
    // удар на титул
    const tt = SHOTS[4] + 2.2;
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

  // --- титры ---
  credits() {
    const box = $('inCred');
    CREDITS.forEach(([t0, dur, role, name, pos], i) => {
      let el = document.getElementById('cr' + i);
      const on = this.t >= t0 && this.t < t0 + dur;
      if (on && !el) {
        el = document.createElement('div');
        el.className = 'icr ' + pos; el.id = 'cr' + i;
        el.innerHTML = (role ? `<i>${role}</i>` : '') + `<b>${name}</b>`;
        box.appendChild(el);
      }
      if (el && this.t > t0 + dur - 0.7) el.classList.add('out');
      if (el && !on) el.remove();
    });
    $('inTitle').classList.toggle('show', this.t >= SHOTS[4] + 2.2);
  }

  // замедление в кадре с проносящимся поездом
  get timeScale() { return this.t > SHOTS[1] + 1.4 && this.t < SHOTS[2] - 0.3 ? 0.45 : 1; }

  update(rdt) {
    if (!this.active) return;
    this.t += rdt;
    if (this.t >= INTRO_LEN) { this.finish(); return; }
    this.credits();
    const cam = this.camera, t = this.t, g = this.game;
    // кадр 2 готовим заранее: «Сапсан» летит по второму пути от станции
    if (!this.express && t > SHOTS[1] - 1.2) {
      // голова чуть впереди камеры; весь состав должен поместиться на свободном пути (у платформы стоит «Ласточка»)
      let head = CAMX + 150;
      while (!this.trains.spanFree('sapsan', 1, head, 40) && head > CAMX - 200) head -= 40;
      if (this.trains.spanFree('sapsan', 1, head, 40)) {
        const tr = new Train('sapsan', 1, head, this.scene);
        tr.v = 62; tr.stopIdx = -3;
        this.trains.trains.push(tr);
        this.express = tr;
      } else this.express = { x: CAMX };
    }
    let shot = 0; while (shot < SHOTS.length - 1 && t >= SHOTS[shot]) shot++;
    const k0 = shot === 0 ? 0 : SHOTS[shot - 1], k1 = SHOTS[shot] ?? INTRO_LEN;
    const k = Math.min(1, Math.max(0, (t - k0) / (k1 - k0)));
    const fade = t < SHOTS[0] ? 1 : Math.max(0, 1 - (t - SHOTS[0]) / 1.4);
    $('inFade').style.opacity = Math.min(1, fade + Math.max(0, (t - (INTRO_LEN - 1.2)) / 1.2));
    if (shot <= 1) {
      // кадр 1: низко над рельсами, камера ползёт вдоль пути к станции под дождём
      const x = L(-760, -660, ease(k));
      cam.position.set(x, 0.55 + k * 0.25, -4.3 + 0.35);
      cam.lookAt(x + 60, 2.4, -4.6);
    } else if (shot === 2) {
      // кадр 2: у самого пути, мимо проносится экспресс
      const tr = this.express;
      cam.position.set(CAMX + k * 3, 1.3, 4.3 - 3.4);
      const lookX = Math.min(CAMX + 24, Math.max(CAMX - 40, tr.x));
      cam.lookAt(lookX, 2.2, 4.3 + 1);
    } else if (shot === 3) {
      // кадр 3: над крышей электрички, вдоль контактного провода к токоприёмнику
      const tr = this.trains.trains.find((q) => q.typeKey === 'elektrichka' && q.state === 'dwell') || this.trains.trains[0];
      if (tr) {
        let ci = tr.cars.findIndex((q) => q.panto && q.panto.length); if (ci < 0) ci = 0;
        const c = tr.cars[ci];
        const px = tr.carCenterX(ci) + tr.dir * ((c.panto && c.panto[0]) || 0);
        cam.position.set(px - tr.dir * L(16, 7, ease(k)), c.roofY + 2.6 - k * 0.5, tr.z + 1.6);
        cam.lookAt(px, c.roofY + 1.4, tr.z);
        if (!this.sparked && k > 0.55) { this.sparked = true; this.fx.sparks(new THREE.Vector3(px, 6.3, tr.z), 40, 4, 1); this.audio.zap(); }
      }
    } else if (shot === 4) {
      // кадр 4: герой на платформе, камера обходит его со спины
      const a = L(2.6, 3.9, ease(k)), r = L(3.4, 2.6, k);
      g.yaw = Math.PI * 0.5;
      cam.position.set(g.p.x + Math.sin(a) * r, g.p.y + 1.55 + k * 0.2, g.p.z + Math.cos(a) * r);
      cam.lookAt(g.p.x - 1.2, g.p.y + 1.35, g.p.z);
    } else {
      // кадр 5: кран вверх над станцией — в конце титул
      const e = ease(k);
      cam.position.set(L(g.p.x + 30, g.p.x + 70, e), L(3, 46, e), L(16, 70, e));
      cam.lookAt(g.p.x - 40 * e, L(3, 0, e), -4 * e);
    }
  }
}
