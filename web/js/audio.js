// เสียงผ่าน WebAudio เริ่มได้หลังผู้เล่นแตะจอครั้งแรกเท่านั้น (กติกาของเบราว์เซอร์)
import { rand, clamp } from './util.js';
import { url } from './assets.js';

export class Audio {
  constructor() { this.buf = {}; this.last = {}; this.ear = null; this.want = null; this.volume = { sfx: .9, music: .55 }; this.muted = false; }

  unlock() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    this.ctx = new C();
    this.master = this.ctx.createDynamicsCompressor(); this.out = this.ctx.createGain(); this.out.gain.value = this.muted ? 0 : 1;
    this.master.connect(this.out).connect(this.ctx.destination);
    this.sfx = this.ctx.createGain(); this.sfx.gain.value = this.volume.sfx; this.sfx.connect(this.master);
    this.music = this.ctx.createGain(); this.music.gain.value = this.volume.music; this.music.connect(this.master);
    this.load();
  }
  async load() {
    try {
      this.len = await (await fetch(url('audio/index.json'))).json();
      const names = Object.keys(this.len).sort((a, b) => a.startsWith('bgm') - b.startsWith('bgm'));
      await Promise.all(names.map(async (n) => {
        const data = await (await fetch(url(`audio/${n}.mp3`))).arrayBuffer();
        this.buf[n] = await new Promise((ok, no) => this.ctx.decodeAudioData(data, ok, no));
        if (this.want?.name === n) this.startMusic(this.want);
      }));
    } catch (e) { console.warn('เสียงโหลดไม่ครบ', e); }
  }
  setMuted(m) { this.muted = m; if (this.out) this.out.gain.setTargetAtTime(m ? 0 : 1, this.ctx.currentTime, .05); }

  ui(name, vol = 1, rate = 1) { this.play(name, vol, rate); }
  at(name, pos, vol = 1, rate = 1) {
    if (!this.ear || !this.ctx) return;
    const dx = pos.x - this.ear.x, dz = pos.z - this.ear.z, d = Math.hypot(dx, dz), gain = vol * clamp(1 - (d - 6) / 40, 0, 1);
    if (gain < .02) return;
    this.play(name, gain, rate * rand(.95, 1.05), clamp((dx * this.ear.rx + dz * this.ear.rz) / Math.max(4, d), -.7, .7));
  }
  play(name, vol, rate, pan = 0) {
    const b = this.buf[name];
    if (!b || this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;
    if (now - (this.last[name] ?? -1) < .035) return;
    this.last[name] = now;
    const s = this.ctx.createBufferSource(), g = this.ctx.createGain();
    s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g);
    if (pan && this.ctx.createStereoPanner) { const p = this.ctx.createStereoPanner(); p.pan.value = pan; g.connect(p).connect(this.sfx); } else g.connect(this.sfx);
    s.start();
  }
  playMusic(name, vol = .7) {
    if (this.want?.name === name) return;
    this.want = { name, vol };
    if (this.now) { const { g, s } = this.now; g.gain.setTargetAtTime(0, this.ctx.currentTime, .3); s.stop(this.ctx.currentTime + 1.5); this.now = null; }
    if (this.buf[name]) this.startMusic(this.want);
  }
  startMusic({ name, vol }) {
    if (!this.ctx || this.now) return;
    const s = this.ctx.createBufferSource(), g = this.ctx.createGain();
    s.buffer = this.buf[name]; s.loop = true; s.loopStart = 0; s.loopEnd = Math.min(this.len[name], s.buffer.duration);
    g.gain.value = 0; g.gain.setTargetAtTime(vol, this.ctx.currentTime, .4);
    s.connect(g).connect(this.music); s.start(); this.now = { s, g };
  }
}
