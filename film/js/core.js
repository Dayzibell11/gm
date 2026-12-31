// คณิตศาสตร์พื้นฐาน + โหลดไฟล์  พิกัดเมตร Y ขึ้น หน้า +Z ซ้าย +X
import * as THREE from '../../web/vendor/three.module.min.js';
export { THREE };
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const rmp = (a, b, v) => clamp((v - a) / (b - a));
export const TAU = Math.PI * 2, D = Math.PI / 180;
export const hash = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
export const hsh = (n, a, b) => a + hash(n) * (b - a);
export const noise = (x) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(hash(i), hash(i + 1), u) * 2 - 1; };
export const E = {
  lin: (t) => t, in: (t) => t * t * t, out: (t) => 1 - (1 - t) ** 3, s: (t) => t * t * (3 - 2 * t), in2: (t) => t * t, out2: (t) => 1 - (1 - t) ** 2,
  expo: (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)), back: (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2,
};
/** ทิศสุ่มบนทรงกลมจากเลขเมล็ด */
export const dirOf = (n, o = V()) => { const z = hsh(n, -1, 1), a = hash(n + .37) * TAU, r = Math.sqrt(1 - z * z); return o.set(r * Math.cos(a), z, r * Math.sin(a)); };
/** ติดตามค่าตามคีย์ [[t, ค่า(เลข/อาร์เรย์), ease]] */
export const track = (k, t) => {
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (t <= k[i][0]) {
    const [t0, a] = k[i - 1], [t1, b, e] = k[i], u = (E[e] ?? E.s)((t - t0) / (t1 - t0));
    return Array.isArray(a) ? a.map((v, j) => lerp(v, b[j], u)) : lerp(a, b, u);
  }
  return k[k.length - 1][1];
};
/** pchip ค่าเดียว: ผ่านคีย์ลื่น ๆ ไม่ล้น */
export function slope(h0, h1, d0, d1) { if (d0 * d1 <= 0) return 0; const a = 2 * h1 + h0, b = h1 + 2 * h0; return (a + b) / (a / d0 + b / d1); }
export function herm(a, b, ma, mb, h, u) { const u2 = u * u, u3 = u2 * u; return a * (2 * u3 - 3 * u2 + 1) + h * ma * (u3 - 2 * u2 + u) + b * (3 * u2 - 2 * u3) + h * mb * (u3 - u2); }
/** เส้นทางลื่นผ่านทุกคีย์ [[t, [..]]] */
export const flow = (k, t) => {
  const n = k.length; if (n === 1 || t <= k[0][0]) return k[0][1].slice(); if (t >= k[n - 1][0]) return k[n - 1][1].slice();
  let i = 0; while (t > k[i + 1][0]) i++;
  const [t0, a] = k[i], [t1, b, e] = k[i + 1], h = t1 - t0;
  if (e && e !== 'f') { const u = E[e]((t - t0) / h); return a.map((v, j) => lerp(v, b[j], u)); }
  const p = k[i - 1], q = k[i + 2], u = (t - t0) / h;
  return a.map((v, j) => {
    const d = (b[j] - v) / h, ma = p ? slope(t0 - p[0], h, (v - p[1][j]) / (t0 - p[0]), d) : 0, mb = q ? slope(h, q[0] - t1, d, (q[1][j] - b[j]) / (q[0] - t1)) : 0;
    return herm(v, b[j], ma, mb, h, u);
  });
};
const TYPES = { float32: Float32Array, int16: Int16Array, uint16: Uint16Array, uint32: Uint32Array, int8: Int8Array, uint8: Uint8Array };
export async function pack(base) {
  const [meta, bin] = await Promise.all([fetch(base + '.json').then((r) => r.json()), fetch(base + '.bin').then((r) => r.arrayBuffer())]);
  return { meta, view: ([at, n, type]) => new TYPES[type](bin, at, n) };
}
export async function texture(url, flip = false) {
  const img = new Image(); img.src = url; await img.decode();
  const t = new THREE.Texture(img); t.flipY = flip; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t;
}
const SIZE = { position: 3, normal: 4, uv: 2, base: 4, shade: 4, skinIndex: 4, skinWeight: 4, viewR: 3, viewL: 3, soft: 4, color: 4, mat: 4 };
export function geometry(p, m) {
  const g = new THREE.BufferGeometry();
  for (const [k, r] of Object.entries(m.attr)) { const a = p.view(r), i8 = r[2] !== 'float32'; g.setAttribute(k, new THREE.BufferAttribute(a, SIZE[k] ?? 3, i8 && k !== 'skinIndex')); }
  g.setIndex(new THREE.BufferAttribute(p.view(m.index), 1)); return g;
}
