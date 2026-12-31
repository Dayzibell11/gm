// ลำดับหนังทั้งเรื่อง
import { COL } from './director.js';
import { act0 } from './act0.js';
import { act1 } from './act1.js';
import { act1b } from './act1b.js';
import { act2 } from './act2.js';
import { act3 } from './act3.js';
import { act3b, act4b } from './act3b.js';
/** แทรกชุดช็อตหลังช็อตชื่อ n */
const after = (l, n, x) => { const i = l.findIndex((s) => s.name === n) + 1; if (!i) throw Error(n); return [...l.slice(0, i), ...x, ...l.slice(i)]; };
export const shots = () => [...act0(), ...after(act1(), 'spin', act1b()), ...act2(), ...after(after(act3(), 'after', act4b()), 'barrage', act3b())];
/** หลุมบนพื้นที่ค้างจากช็อตก่อน */
export const world = ({ fx, dir, S }) => { if (S.nomarks) return; for (const s of dir.shots) { if (s === S) { for (const m of s.marks ?? []) if (m.t < 0) fx.crater(m.p, 1, { ...m, glow: 0, c1: COL.pok.hot, c2: COL.pok.col }); break; } for (const m of s.marks ?? []) fx.crater(m.p, 1, { R: m.R, seed: m.seed, size: m.size ?? .55, glow: 0, c1: COL.pok.hot, c2: COL.pok.col }); } };
