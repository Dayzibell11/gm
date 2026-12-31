// ตัวช่วยคณิตศาสตร์ พิกัดเมตร Y ขึ้น มุม yaw: 0 = หันไปทาง +Z
import * as THREE from '../vendor/three.module.min.js';
export { THREE };

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (list) => list[Math.floor(Math.random() * list.length)];
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

export const fwdOf = (yaw, out = V()) => out.set(Math.sin(yaw), 0, Math.cos(yaw));
export const rightOf = (yaw, out = V()) => out.set(-Math.cos(yaw), 0, Math.sin(yaw));
export const yawOf = (x, z) => Math.atan2(x, z);
export const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const dist2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const flat = (v, out = V()) => { const l = Math.hypot(v.x, v.z); return l > 1e-6 ? out.set(v.x / l, 0, v.z / l) : out.set(0, 0, 0); };
export const approach = (v, goal, step) => (v < goal ? Math.min(goal, v + step) : Math.max(goal, v - step));
export const damp = (v, goal, rate, dt) => lerp(v, goal, 1 - Math.exp(-rate * dt));
export const money = (n) => Math.round(n).toLocaleString('en-US');

export const COLOR = {
  cyan: new THREE.Color('#38bdf8'), orange: new THREE.Color('#ff8a1f'), red: new THREE.Color('#ff3b2f'),
  gold: new THREE.Color('#ffc53d'), white: new THREE.Color('#fff8ea'), dust: new THREE.Color('#e6d6bd'),
};

/** สุ่มทิศในทรงกลม */
export function randDir(out = V()) {
  const z = rand(-1, 1), a = rand(0, Math.PI * 2), r = Math.sqrt(1 - z * z);
  return out.set(r * Math.cos(a), z, r * Math.sin(a));
}

/** noise 1 มิติแบบนุ่ม ใช้กับกล้องสั่น */
export function noise1(x) {
  const h = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return lerp(h(i), h(i + 1), u);
}
