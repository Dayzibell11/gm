import { Stage } from './stage.js'; import { Film } from './film.js';
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
window.AVA = { Stage, Film, b64 };
window.boot = async (d, W, H, o) => { const fonts = []; for (const w in d.fonts) { const f = new FontFace('Kanit', d.fonts[w] instanceof ArrayBuffer ? d.fonts[w] : b64(d.fonts[w]), { weight: w }); fonts.push(f.load().then(x => document.fonts.add(x))); } await Promise.all(fonts); const B = x => x instanceof ArrayBuffer ? x : b64(x); const st = await new Stage().load({ Min: B(d.Min), Pokpong: B(d.Pokpong), env: B(d.env), motion: B(d.motion), meta: d.meta }, W, H, o); const film = new Film(st); window.ST = st; window.FILM = film; return { dur: film.dur, shots: film.shots.map(s => [s.take, +s.f0.toFixed(3), +s.f1.toFixed(3)]), cues: film.cues }; };
window.frame = (t, ty = 'image/jpeg', q = .95) => { FILM.setFrame(t); ST.post.render(ST.scene, ST.cam); return ST.r.domElement.toDataURL(ty, q); };
