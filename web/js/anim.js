// ตัวเล่นแอนิเมชัน: ชั้นพื้น (เดิน/วิ่ง) ผสมกันได้ + montage ทับทั้งตัว
import { THREE, clamp } from './util.js';

export class ClipSet {
  constructor(pack) {
    this.fps = pack.meta.fps; this.bones = pack.meta.bones; this.clips = {};
    for (const [name, c] of Object.entries(pack.meta.clips)) this.clips[name] = { ...c, name, q: pack.view(c.q), p: pack.view(c.p) };
  }
  get(name) { return this.clips[name]; }
}

export function makeSkeleton(meta) {
  const bones = meta.bones.map((b) => { const o = new THREE.Bone(); o.name = b.n; o.position.fromArray(b.t); o.quaternion.fromArray(b.q); return o; });
  meta.bones.forEach((b, i) => { if (b.p >= 0) bones[b.p].add(bones[i]); });
  bones[0].updateMatrixWorld(true);
  return new THREE.Skeleton(bones);
}

export class Animator {
  constructor(set, skeleton) {
    this.set = set; this.bones = skeleton.bones; this.n = this.bones.length;
    this.a = new Float32Array(this.n * 4 + 3); this.b = new Float32Array(this.n * 4 + 3);
    this.base = null; this.prev = null; this.mix = 1; this.mixTime = .16;
    this.mont = null; this.w = 0;
  }

  setBase(name, rate = 1, blend = .16, loop = true) {
    if (this.base?.name === name) { this.base.rate = rate; return; }
    const clip = this.set.get(name);
    // เดิน <-> วิ่ง ต่อจังหวะเท้าเดิม
    const keep = loop && this.base?.loop && this.base.clip.speed && clip.speed ? this.base.t / this.base.clip.length * clip.length : 0;
    this.prev = this.base; this.mix = this.base ? 0 : 1; this.mixTime = blend;
    this.base = { name, clip, t: keep, rate, loop };
  }

  play(name, rate = 1, hold = false) {
    if (this.mont) this.old = { ...this.mont, w: this.w };
    this.mont = { name, clip: this.set.get(name), t: 0, rate, hold, in: 0, out: 0, stop: false };
    this.lastPose = this.w > .05;
    if (this.lastPose) this.snap = (this.snap ??= new Float32Array(this.a.length)), this.snap.set(this.out ?? this.a);
    return this.mont;
  }
  stop(blend = .12) { if (this.mont && !this.mont.stop) { this.mont.stop = true; this.mont.outTime = blend; } }

  sample(clip, t, loop, out) {
    const last = clip.n - 1, L = last / this.set.fps;
    let f = loop ? (((t % L) + L) % L) * this.set.fps : clamp(t, 0, L) * this.set.fps;
    const i = Math.min(last, Math.floor(f)), j = Math.min(last, i + 1), k = f - i, q = clip.q, N = this.n * 4, A = i * N, B = j * N;
    for (let o = 0; o < N; o += 4) {
      let x = 0, y = 0, z = 0, w = 0;
      const ax = q[A + o], ay = q[A + o + 1], az = q[A + o + 2], aw = q[A + o + 3], h = 1 - k;
      x = ax * h + q[B + o] * k; y = ay * h + q[B + o + 1] * k; z = az * h + q[B + o + 2] * k; w = aw * h + q[B + o + 3] * k;
      const s = 1 / Math.hypot(x, y, z, w);
      out[o] = x * s; out[o + 1] = y * s; out[o + 2] = z * s; out[o + 3] = w * s;
    }
    const p = clip.p, a = i * 3, b = j * 3;
    for (let c = 0; c < 3; c++) out[N + c] = p[a + c] + (p[b + c] - p[a + c]) * k;
  }

  static blend(a, b, w, n) { // a <- ผสม b ด้วยน้ำหนัก w
    if (w <= 0) return;
    const N = n * 4;
    for (let o = 0; o < N; o += 4) {
      const s = a[o] * b[o] + a[o + 1] * b[o + 1] + a[o + 2] * b[o + 2] + a[o + 3] * b[o + 3] < 0 ? -w : w, h = 1 - w;
      const x = a[o] * h + b[o] * s, y = a[o + 1] * h + b[o + 1] * s, z = a[o + 2] * h + b[o + 2] * s, q = a[o + 3] * h + b[o + 3] * s, l = 1 / Math.hypot(x, y, z, q);
      a[o] = x * l; a[o + 1] = y * l; a[o + 2] = z * l; a[o + 3] = q * l;
    }
    for (let c = N; c < N + 3; c++) a[c] += (b[c] - a[c]) * w;
  }

  /** คืน true เมื่อ montage จบ */
  update(dt) {
    let ended = false;
    const { a, b, n } = this;
    if (this.base) {
      this.base.t += dt * this.base.rate;
      this.sample(this.base.clip, this.base.t, this.base.loop, a);
      if (this.prev && this.mix < 1) {
        this.mix = Math.min(1, this.mix + dt / this.mixTime);
        this.prev.t += dt * this.prev.rate;
        this.sample(this.prev.clip, this.prev.t, this.prev.loop, b);
        Animator.blend(a, b, 1 - this.mix * this.mix * (3 - 2 * this.mix), n);
      }
    }
    const m = this.mont;
    if (m) {
      m.t += dt * m.rate; m.in = Math.min(1, m.in + dt / .06);
      if (!m.hold && !m.stop && m.t >= m.clip.length) { m.stop = true; m.outTime = .14; ended = true; }
      if (m.stop) m.out += dt / m.outTime;
      this.w = m.stop ? Math.max(0, 1 - m.out) : (this.lastPose ? 1 : m.in);
      this.sample(m.clip, m.t, false, b);
      if (this.lastPose && m.in < 1) Animator.blend(b, this.snap, 1 - m.in, n);
      Animator.blend(a, b, this.w, n);
      if (m.stop && m.out >= 1) { this.mont = null; this.w = 0; }
    }
    this.out = a;
    for (let i = 0; i < n; i++) this.bones[i].quaternion.set(a[i * 4], a[i * 4 + 1], a[i * 4 + 2], a[i * 4 + 3]);
    this.bones[0].position.set(a[n * 4], a[n * 4 + 1], a[n * 4 + 2]);
    return ended;
  }
}
