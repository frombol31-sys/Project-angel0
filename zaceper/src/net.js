// Мультиплеер: подключение к серверу комнат, другие игроки в мире, синхронизация поездов и чат.
// Хост (первый в комнате) ведёт поезда, время и погоду; гости получают от него снимки.
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';
import { PlayerModel } from './player.js';
import { TrainManager } from './trains.js';

const $ = (id) => document.getElementById(id);
const SEND_HZ = 15, TRAIN_HZ = 4, DELAY = 0.12; // задержка отрисовки чужих игроков — ради плавности
const r2 = (v) => Math.round(v * 100) / 100;
const MODES = ['walk', 'hang', 'climb', 'dead'];

export function normalizeUrl(s) {
  s = String(s || '').trim();
  if (!s) return '';
  if (/^wss?:\/\//i.test(s)) return s;
  if (/^https?:\/\//i.test(s)) return s.replace(/^http/i, 'ws');
  const local = /^(localhost|127\.|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(s);
  return (local ? 'ws://' : 'wss://') + s;
}

function nameSprite(name, color) {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64;
  const c = cv.getContext('2d');
  c.font = '600 30px Oswald, Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
  const w = Math.min(250, c.measureText(name).width + 28);
  c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(128 - w / 2, 8, w, 48);
  c.fillStyle = color; c.fillRect(128 - w / 2, 52, w, 4);
  c.fillStyle = '#fff'; c.fillText(name, 128, 32);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthWrite: false, transparent: true }));
  sp.scale.set(1.2, 0.3, 1); sp.position.y = 2.15; sp.renderOrder = 5;
  return sp;
}

class Remote {
  constructor(scene, info) {
    this.info = info; this.buf = []; this.scene = scene;
    this.m = new PlayerModel(scene);
    this.m.mHoodie.color.set(info.color); this.m.mHoodie2.color.set(info.color).multiplyScalar(0.7);
    this.label = nameSprite(info.name, info.color); this.m.root.add(this.label);
    this.m.root.visible = false;
    this.pos = new THREE.Vector3(); this.prev = new THREE.Vector3(); this.speed = 0;
  }
  push(s, now) { this.buf.push({ ...s, at: now }); if (this.buf.length > 20) this.buf.shift(); }
  dispose() {
    this.m.root.traverse((o) => { if (o.geometry) o.geometry.dispose(); });
    this.label.material.map.dispose(); this.label.material.dispose();
    this.scene.remove(this.m.root);
  }
}

export class Net {
  constructor({ scene, game, trains, weather, ui, audio }) {
    Object.assign(this, { scene, game, trains, weather, ui, audio });
    this.ws = null; this.id = 0; this.room = ''; this.hostId = 0; this.players = new Map(); this.remotes = new Map();
    this.sendT = 0; this.trainT = 0; this.evT = 0;
    this.chatOpen = false;
    const input = $('chatIn');
    input.addEventListener('keydown', (e) => {
      e.stopPropagation(); // буквы чата не управляют героем
      if (e.key === 'Enter') { this.say(input.value); input.value = ''; this.closeChat(); }
      if (e.key === 'Escape') this.closeChat();
    });
    input.addEventListener('keyup', (e) => e.stopPropagation());
    input.addEventListener('blur', () => setTimeout(() => this.closeChat(), 0));
  }

  get active() { return !!this.ws && this.ws.readyState === 1 && !!this.id; }
  get isHost() { return this.active && this.hostId === this.id; }

  // --- подключение ---
  connect(url, name, room) {
    this.leave();
    return new Promise((resolve, reject) => {
      let ws;
      try { ws = new WebSocket(normalizeUrl(url)); } catch (e) { reject(new Error(TR('Неверный адрес сервера'))); return; }
      this.ws = ws;
      const fail = setTimeout(() => { ws.close(); reject(new Error(TR('Сервер не отвечает'))); }, 8000);
      ws.onopen = () => ws.send(JSON.stringify({ t: 'join', name, create: !room, room }));
      ws.onerror = () => { clearTimeout(fail); if (!this.id) reject(new Error(TR('Не удалось подключиться к серверу'))); };
      ws.onclose = () => {
        clearTimeout(fail);
        if (this.ws !== ws) return;
        const was = this.id; this.cleanup();
        if (was) { this.ui.toast(TR('Связь с сервером потеряна'), 'warn'); if (this.onDrop) this.onDrop(); }
      };
      ws.onmessage = (e) => {
        let m; try { m = JSON.parse(e.data); } catch (er) { return; }
        if (m.t === 'error') { clearTimeout(fail); ws.close(); this.ws = null; reject(new Error(m.text)); return; }
        if (m.t === 'welcome') { clearTimeout(fail); this.welcome(m); resolve(m); return; }
        this.handle(m);
      };
    });
  }

  welcome(m) {
    this.id = m.id; this.room = m.room; this.hostId = m.host;
    TrainManager.prefix = m.id * 1e6;
    this.players.clear();
    for (const p of m.players) this.players.set(p.id, p);
    for (const p of m.players) if (p.id !== this.id) this.addRemote(p);
    if (!this.isHost) { this.trains.clearAll(); this.trains.remote = true; } // поезда пришлёт хост
    $('chatWrap').classList.remove('hidden');
    this.sys(TR`Комната ${this.room}. ${this.isHost ? TR('Ты хост: поезда и время идут у тебя.') : TR('Поезда ведёт хост.')} Enter — чат.`);
    this.info();
  }

  leave() {
    if (this.ws) { const ws = this.ws; this.ws = null; try { ws.close(); } catch (e) { /* */ } }
    this.cleanup();
  }
  cleanup() {
    for (const r of this.remotes.values()) r.dispose();
    this.remotes.clear(); this.players.clear();
    this.id = 0; this.room = ''; this.hostId = 0;
    this.trains.remote = false; this.trains.others = [];
    for (const t of this.trains.trains) t.netId = undefined;
    TrainManager.prefix = 0;
    $('chatWrap').classList.add('hidden'); $('chatLog').innerHTML = ''; this.closeChat();
  }

  send(o) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); }

  addRemote(p) { if (!this.remotes.has(p.id)) this.remotes.set(p.id, new Remote(this.scene, p)); }

  handle(m) {
    const now = performance.now() / 1000;
    if (m.t === 'p') {
      const r = this.remotes.get(m.id); if (r) r.push(m, now);
      if (this.needTeleport && m.id === this.hostId) { this.needTeleport = false; if (this.onTeleport) this.onTeleport(m.x); }
    }
    else if (m.t === 'tr' && !this.isHost) {
      this.trains.applySnapshot(m.list, DELAY);
      if (m.clock) { const c = this.game.clock; if (Math.abs(c.min - m.clock.min) > 1 || c.day !== m.clock.day) { c.min = m.clock.min; c.day = m.clock.day; } }
      if (m.rain != null) {
        const w = this.weather; w.target = m.rain;
        if (m.cur != null && Math.abs(w.rain - m.cur) > 0.08) w.rain = m.cur; // погода как у хоста, а не своя
      }
    } else if (m.t === 'joined') {
      this.players.set(m.id, m); this.addRemote(m);
      this.sys(TR`${m.name} зашёл в комнату`, m.color); this.audio.tone && this.audio.tone(880, 0.12, 0.05, 'sine'); this.info();
    } else if (m.t === 'left') {
      this.players.delete(m.id); const r = this.remotes.get(m.id); if (r) { r.dispose(); this.remotes.delete(m.id); }
      this.sys(TR`${m.name} вышел`); this.info();
    } else if (m.t === 'host') {
      this.hostId = m.id;
      for (const p of this.players.values()) p.host = p.id === m.id;
      if (this.isHost) { this.trains.remote = false; this.sys(TR('Хост вышел — теперь поезда ведёшь ты')); }
      else this.sys(TR`Новый хост: ${(this.players.get(m.id) || {}).name || '?'}`);
      this.info();
    } else if (m.t === 'chat') {
      this.line(m.name, m.text, m.color);
      if (m.id !== this.id && this.audio.tone) this.audio.tone(1320, 0.05, 0.03, 'sine');
    } else if (m.t === 'ev') this.sys(`${m.name}: ${m.text}`, m.color);
  }

  // --- каждый кадр ---
  update(dt, carrier) {
    if (!this.active) return;
    const g = this.game, now = performance.now() / 1000;
    // своё положение
    if ((this.sendT -= dt) <= 0) {
      this.sendT = 1 / SEND_HZ;
      const tr = g.mode === 'hang' || g.mode === 'climb' ? g.attach && g.attach.train : g.carrier;
      const h = (g.handTargets || []).map((v) => (v ? [r2(v.x - g.p.x), r2(v.y - g.p.y), r2(v.z - g.p.z)] : 0));
      this.send({ t: 'p', x: r2(g.p.x), y: r2(g.p.y), z: r2(g.p.z), yaw: r2(g.yaw), m: Math.max(0, MODES.indexOf(g.mode)), c: g.crouch ? 1 : 0,
        tr: tr ? TrainManager.nid(tr) : null, ox: tr ? r2(g.p.x - tr.x) : 0, h });
    }
    // хост рассылает поезда, время и погоду
    if (this.isHost && (this.trainT -= dt) <= 0) {
      this.trainT = 1 / TRAIN_HZ;
      this.send({ t: 'tr', list: this.trains.snapshot(), clock: { min: Math.floor(this.game.clock.min), day: this.game.clock.day }, rain: r2(this.weather.target), cur: r2(this.weather.rain) });
    }
    // где остальные — чтобы хост держал поезда и возле них
    const xs = [];
    for (const r of this.remotes.values()) {
      const s = this.sample(r, now - DELAY);
      if (!s) { r.m.root.visible = false; continue; }
      xs.push(s.x);
      const dead = MODES[s.m] === 'dead';
      r.m.root.visible = !dead;
      if (dead) continue;
      r.prev.copy(r.pos); r.pos.set(s.x, s.y, s.z);
      const sp = dt > 0 ? Math.hypot(r.pos.x - r.prev.x - (s.trV || 0) * dt, r.pos.z - r.prev.z) / dt : 0;
      r.speed += (Math.min(8, sp) - r.speed) * Math.min(1, dt * 6);
      const hands = (s.h || []).map((v) => (v ? new THREE.Vector3(r.pos.x + v[0], r.pos.y + v[1], r.pos.z + v[2]) : null));
      r.m.update(dt, { pos: r.pos, yaw: s.yaw, speed: MODES[s.m] === 'walk' && !s.tr ? r.speed : 0, crouch: !!s.c, mode: MODES[s.m] || 'walk',
        air: false, side: 0, windLean: 0, wind: s.trV ? Math.abs(s.trV) : 0, hands, look: 0 });
    }
    this.trains.others = xs;
  }

  // положение игрока на момент t: между двумя последними пакетами; на поезде — относительно поезда
  sample(r, t) {
    const b = r.buf; if (!b.length) return null;
    let a = b[0], c = b[b.length - 1];
    for (let i = 0; i < b.length - 1; i++) if (b[i].at <= t && b[i + 1].at >= t) { a = b[i]; c = b[i + 1]; break; }
    if (t >= c.at) a = c;
    const k = c.at > a.at ? Math.min(1, Math.max(0, (t - a.at) / (c.at - a.at))) : 1;
    const L = (p, q) => p + (q - p) * k;
    let dy = c.yaw - a.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
    const out = { x: L(a.x, c.x), y: L(a.y, c.y), z: L(a.z, c.z), yaw: a.yaw + dy * k, m: c.m, c: c.c, h: c.h, tr: c.tr };
    if (c.tr != null) {
      const train = this.trains.trains.find((q) => TrainManager.nid(q) === c.tr);
      if (train) { out.x = train.x + (a.tr === c.tr ? L(a.ox, c.ox) : c.ox); out.trV = train.v * train.dir; }
    }
    if (b.length && performance.now() / 1000 - b[b.length - 1].at > 5) return null; // давно не было вестей
    return out;
  }

  trick(name) {
    if (!this.active || performance.now() - this.evT < 2500) return;
    this.evT = performance.now();
    this.send({ t: 'ev', text: name });
  }
  died() { if (this.active) this.send({ t: 'ev', text: TR('сорвался 💀') }); }

  // --- чат ---
  openChat() {
    if (!this.active) return;
    this.chatOpen = true;
    $('chatWrap').classList.add('typing');
    const i = $('chatIn'); i.classList.remove('hidden'); i.focus();
  }
  closeChat() {
    this.chatOpen = false;
    const w = $('chatWrap'); if (w) w.classList.remove('typing');
    const i = $('chatIn'); if (i) { i.classList.add('hidden'); i.blur(); }
  }
  say(text) {
    text = String(text || '').trim().slice(0, 200);
    if (text) this.send({ t: 'chat', text });
  }
  line(name, text, color) {
    const el = document.createElement('div'); el.className = 'cl';
    const b = document.createElement('b'); b.textContent = name + ': '; b.style.color = color || '#ffd400';
    const s = document.createElement('span'); s.textContent = text;
    el.append(b, s); this.addLine(el);
  }
  sys(text, color) {
    const el = document.createElement('div'); el.className = 'cl sys'; el.textContent = text;
    if (color) el.style.borderLeftColor = color;
    this.addLine(el);
  }
  addLine(el) {
    const log = $('chatLog'); log.appendChild(el);
    while (log.children.length > 40) log.firstChild.remove();
    log.scrollTop = log.scrollHeight;
    setTimeout(() => el.classList.add('old'), 12000);
  }
  info() {
    const ps = [...this.players.values()];
    $('mpInfo').textContent = TR`Комната ${this.room} · ${ps.length}/4 · ${ps.map((p) => p.name + (p.host ? ' ★' : '')).join(', ')}`;
  }
}
