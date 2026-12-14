// Процедурный звук на WebAudio
export class GameAudio {
  constructor() { this.ctx = null; this.muted = false; }

  init() {
    if (this.ctx) { this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const ctx = (this.ctx = new AC());
    this.master = ctx.createGain(); this.master.gain.value = this.volume ?? 0.8;
    this.post = ctx.createBiquadFilter(); this.post.type = 'lowpass'; this.post.frequency.value = 20000;
    this.master.connect(this.post); this.post.connect(ctx.destination);
    this.direct = ctx.createGain(); this.direct.gain.value = this.volume ?? 0.8; this.direct.connect(ctx.destination);
    const len = ctx.sampleRate * 3;
    this.white = ctx.createBuffer(1, len, ctx.sampleRate);
    this.brown = ctx.createBuffer(1, len, ctx.sampleRate);
    const w = this.white.getChannelData(0), b = this.brown.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      w[i] = Math.random() * 2 - 1;
      last = (last + 0.02 * w[i]) / 1.02; b[i] = last * 3.5;
    }
    const loop = (buf, filters, gain0 = 0) => {
      const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
      let node = src;
      const fl = filters.map(([type, f, q]) => { const bq = ctx.createBiquadFilter(); bq.type = type; bq.frequency.value = f; bq.Q.value = q || 0.7; node.connect(bq); node = bq; return bq; });
      const g = ctx.createGain(); g.gain.value = gain0; node.connect(g); g.connect(this.master);
      src.start();
      return { g, fl };
    };
    this.rain = loop(this.white, [['highpass', 900], ['lowpass', 7000]]);
    this.rainLow = loop(this.brown, [['lowpass', 500]]);
    this.wind = loop(this.white, [['bandpass', 400, 0.6]]);
    this.rumble = loop(this.brown, [['lowpass', 160]]);
    this.hiss = loop(this.white, [['bandpass', 2500, 1.5]]);
    // гудение контактной сети
    const hum = ctx.createOscillator(); hum.type = 'sawtooth'; hum.frequency.value = 100;
    const hf = ctx.createBiquadFilter(); hf.type = 'lowpass'; hf.frequency.value = 400;
    this.humG = ctx.createGain(); this.humG.gain.value = 0;
    hum.connect(hf); hf.connect(this.humG); this.humG.connect(this.master); hum.start();
  }

  set(p, v, t = 0.15) { if (this.ctx) p.setTargetAtTime(v, this.ctx.currentTime, t); }

  update({ rain = 0, wind = 0, rumble = 0, hum = 0 }) {
    if (!this.ctx) return;
    this.set(this.rain.g.gain, rain * 0.16);
    this.set(this.rainLow.g.gain, rain * 0.12);
    this.set(this.wind.g.gain, Math.min(0.5, wind * wind * 0.5));
    this.set(this.wind.fl[0].frequency, 250 + wind * 900);
    this.set(this.rumble.g.gain, Math.min(1.2, rumble));
    this.set(this.hiss.g.gain, Math.min(0.15, rumble * 0.08));
    this.set(this.humG.gain, hum * 0.07);
  }

  burst({ t = 0, dur = 0.05, f = 1800, q = 2, vol = 0.3, type = 'bandpass', buf } = {}) {
    if (!this.ctx) return;
    const ctx = this.ctx, now = ctx.currentTime + t;
    const src = ctx.createBufferSource(); src.buffer = buf || this.white;
    src.playbackRate.value = 0.8 + Math.random() * 0.4;
    const bq = ctx.createBiquadFilter(); bq.type = type; bq.frequency.value = f; bq.Q.value = q;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, now); g.gain.linearRampToValueAtTime(vol, now + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0005, now + dur);
    src.connect(bq); bq.connect(g); g.connect(this.master);
    src.start(now, Math.random() * 2); src.stop(now + dur + 0.05);
  }

  clack(v, vol = 0.5) {
    if (!this.ctx || v < 0.5) return;
    const offs = [0, 2.5 / v, 17 / v, 19.5 / v];
    for (const o of offs) if (o < 1.5) {
      this.burst({ t: o, dur: 0.07, f: 900, q: 1.2, vol: vol * 0.6 });
      this.burst({ t: o, dur: 0.12, f: 180, q: 1, vol: vol, type: 'lowpass', buf: this.brown });
    }
  }

  horn(kind, vol = 0.5) {
    if (!this.ctx || vol < 0.02) return;
    const ctx = this.ctx, now = ctx.currentTime;
    const freqs = { sapsan: [554, 659], dnipro: [440, 554], lastochka: [494, 587], elektrichka: [311, 370], freight: [233, 277] }[kind] || [330, 392];
    const dur = kind === 'elektrichka' || kind === 'freight' ? 1.6 : 1.1;
    const g = ctx.createGain();
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2200;
    g.gain.setValueAtTime(0, now); g.gain.linearRampToValueAtTime(vol * 0.18, now + 0.06);
    g.gain.setValueAtTime(vol * 0.18, now + dur - 0.15); g.gain.linearRampToValueAtTime(0, now + dur);
    lp.connect(g); g.connect(this.master);
    for (const f of freqs) {
      const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f;
      o.connect(lp); o.start(now); o.stop(now + dur + 0.05);
    }
  }

  tone(f, dur, vol = 0.2, type = 'sine', t = 0) {
    if (!this.ctx) return;
    const ctx = this.ctx, now = ctx.currentTime + t;
    const o = ctx.createOscillator(); o.type = type; o.frequency.value = f;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, now); g.gain.linearRampToValueAtTime(vol, now + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0005, now + dur);
    o.connect(g); g.connect(this.master); o.start(now); o.stop(now + dur + 0.05);
  }

  chime() { this.tone(784, 0.6, 0.15, 'sine', 0); this.tone(659, 0.6, 0.15, 'sine', 0.35); this.tone(523, 0.9, 0.15, 'sine', 0.7); }
  coin() { this.tone(1318, 0.12, 0.1, 'square'); this.tone(1760, 0.25, 0.08, 'square', 0.07); }
  buy() { this.tone(660, 0.1, 0.15, 'triangle'); this.tone(990, 0.2, 0.15, 'triangle', 0.08); }
  denied() { this.tone(180, 0.25, 0.2, 'square'); }
  thunder(vol = 1) {
    this.burst({ dur: 3.5, f: 120, q: 0.5, vol: 0.9 * vol, type: 'lowpass', buf: this.brown });
    this.burst({ t: 0.1, dur: 2.5, f: 300, q: 0.5, vol: 0.4 * vol, type: 'lowpass' });
  }
  zap() {
    for (let i = 0; i < 14; i++) this.burst({ t: i * 0.035 + Math.random() * 0.02, dur: 0.06, f: 3000 + Math.random() * 3000, q: 0.8, vol: 0.5 });
    this.tone(100, 0.6, 0.25, 'sawtooth'); this.tone(50, 0.8, 0.3, 'square');
  }
  thud(vol = 0.8) { this.burst({ dur: 0.35, f: 140, q: 0.7, vol, type: 'lowpass', buf: this.brown }); }
  whoosh(vol = 0.6) { this.burst({ dur: 1.2, f: 600, q: 0.4, vol, type: 'bandpass' }); }

  // приглушение мира после смерти + сердце и звон в ушах (идут мимо фильтра)
  deathMuffle(on) {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    this.post.frequency.cancelScheduledValues(now);
    this.post.frequency.setTargetAtTime(on ? 380 : 20000, now, on ? 0.25 : 0.4);
    if (!on) { clearInterval(this.hb); return; }
    const ring = this.ctx.createOscillator(); ring.frequency.value = 3800 + Math.random() * 600;
    const rg = this.ctx.createGain(); rg.gain.setValueAtTime(0, now); rg.gain.linearRampToValueAtTime(0.05, now + 0.3); rg.gain.exponentialRampToValueAtTime(0.0005, now + 6);
    ring.connect(rg); rg.connect(this.direct); ring.start(now); ring.stop(now + 6.1);
    let n = 0, gap = 0.75;
    const beat = () => {
      if (!this.ctx || n++ > 7) { clearInterval(this.hb); return; }
      const t = this.ctx.currentTime, v = 0.5 * Math.pow(0.82, n);
      for (const [o, f] of [[0, 55], [0.16, 48]]) {
        const osc = this.ctx.createOscillator(); osc.frequency.value = f;
        const g = this.ctx.createGain(); g.gain.setValueAtTime(0, t + o); g.gain.linearRampToValueAtTime(v, t + o + 0.02); g.gain.exponentialRampToValueAtTime(0.0005, t + o + 0.25);
        osc.connect(g); g.connect(this.direct); osc.start(t + o); osc.stop(t + o + 0.3);
      }
    };
    clearInterval(this.hb);
    setTimeout(() => { beat(); this.hb = setInterval(beat, gap * 1000 * 1.4); }, 500);
  }
  crunch(vol = 1) {
    this.thud(vol);
    for (let i = 0; i < 4; i++) this.burst({ t: i * 0.018, dur: 0.04, f: 2500 + Math.random() * 2000, q: 3, vol: 0.25 * vol });
    this.burst({ dur: 0.5, f: 90, q: 0.8, vol: 0.9 * vol, type: 'lowpass', buf: this.brown });
  }
  sizzle(dur = 2) { for (let i = 0; i < dur * 12; i++) this.burst({ t: i / 12 + Math.random() * 0.05, dur: 0.12, f: 5000 + Math.random() * 3000, q: 0.6, vol: 0.06 }); }
  brakes() { this.burst({ dur: 3, f: 2800, q: 12, vol: 0.12 }); this.tone(1900, 2.5, 0.03, 'sawtooth'); }

  setVolume(v) {
    this.volume = v;
    if (this.master && !this.muted) { this.master.gain.value = v; this.direct.gain.value = v; }
  }

  toggleMute() {
    this.muted = !this.muted;
    if (this.master) { this.master.gain.value = this.muted ? 0 : (this.volume ?? 0.8); this.direct.gain.value = this.master.gain.value; }
    return this.muted;
  }
}
