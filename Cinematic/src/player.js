// หน้าเล่นเรียลไทม์ : ตัวหนังเดียวกับไฟล์ MP4 แต่คำนวณสดในเบราว์เซอร์
import './main.js';
const $ = i => document.getElementById(i), fmt = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const CH = [['เผชิญหน้า', 'standoff'], ['หมัดต่อหมัด', 'clash'], ['พลังลม', 'wind'], ['ทุบพื้น', 'quake'], ['ปลดปลอกข้อมือ', 'release'], ['พลัง 100%', 'power'], ['เหนือเมฆ', 'sky'], ['ดาวตก', 'comet'], ['ระดับคอสมิก', 'space'], ['ดวงจันทร์แตก', 'cosmic'], ['หมัดสุดท้าย', 'final'], ['จบยกแรก', 'ending']];
const Q = { 540: [960, 540, 0], 720: [1280, 720, 2], 1080: [1920, 1080, 4] };
const get = async (u, on) => { const r = await fetch(u); if (!r.ok) throw Error(u + ' ' + r.status); const rd = r.body.getReader(), P = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; P.push(value); n += value.length; on(value.length); } const o = new Uint8Array(n); let i = 0; for (const p of P) { o.set(p, i); i += p.length; } return o.buffer; };
const F = { Min: 'min.glb', Pokpong: 'pokpong.glb', env: 'env.glb', motion: 'motion.bin', meta: 'motion.json', f4: 'kanit-400.ttf', f6: 'kanit-600.ttf', f8: 'kanit-800.ttf' };
let info, play = false, t = 0, last = 0, rate = 1, slow = 0, dirty = true, busy = false;
const au = $('au');
async function start() {
  if (busy) return; busy = true; $('go').hidden = true; $('bar').hidden = false; au.load(); let n = 0; const TOT = +document.body.dataset.bytes || 22e6;
  try {
    const on = k => { n += k; $('fill').style.width = Math.min(100, n / TOT * 100) + '%'; $('msg').textContent = `กำลังโหลด ${(n / 1e6).toFixed(1)} จาก ${(TOT / 1e6).toFixed(1)} MB`; };
    const B = Object.fromEntries(await Promise.all(Object.entries(F).map(async ([k, u]) => [k, await get(u, on)]))); $('msg').textContent = 'กำลังเตรียมเวที'; await new Promise(r => setTimeout(r, 30));
    const q = Q[$('q').value]; info = await window.boot({ ...B, meta: JSON.parse(new TextDecoder().decode(B.meta)), fonts: { 400: B.f4, 600: B.f6, 800: B.f8 } }, q[0], q[1], { samples: q[2], low: q[1] < 700 });
    const c = window.ST.r.domElement; c.id = 'cv'; $('stage').prepend(c); c.addEventListener('click', toggle); c.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(); fail('การ์ดจอหยุดทำงานชั่วคราว ลองโหลดหน้าใหม่แล้วเลือกความละเอียดต่ำลง'); });
    $('seek').max = info.dur - .02; $('ch').innerHTML = ''; for (const [nm, tk] of CH) { const s = info.shots.find(x => x[0] === tk); if (!s) continue; const b = document.createElement('button'); b.type = 'button'; b.textContent = nm; b.dataset.t = s[1]; b.onclick = () => { seek(s[1] + .01); if (!play) toggle(); }; $('ch').append(b); }
    $('cover').hidden = true; $('ui').hidden = false; if (/^#t\d+$/.test(location.hash)) t = +location.hash.slice(2); requestAnimationFrame(loop); toggle();
  } catch (e) { console.error(e); fail('เปิดฉากไม่สำเร็จ: เบราว์เซอร์นี้อาจไม่รองรับ WebGL 2 (' + e.message + ')'); }
}
const fail = m => { $('cover').hidden = false; $('bar').hidden = true; $('err').textContent = m; $('err').hidden = false; };
const stop = () => { play = false; au.pause(); ui(); };
const ui = () => { $('pp').textContent = play ? 'หยุด' : 'เล่น'; $('pp').setAttribute('aria-pressed', play); };
function toggle() { if (!info) return; if (!play && t > info.dur - .1) t = 0; play = !play; if (play) { au.currentTime = t; au.playbackRate = rate; au.play().catch(() => {}); } else au.pause(); ui(); }
function seek(x) { t = Math.max(0, Math.min(info.dur - .02, x)); au.currentTime = t; dirty = true; }
function loop(now) {
  requestAnimationFrame(loop); const d = Math.min(.1, (now - last) / 1000); last = now;
  if (play) { const a = au.currentTime; t += d * rate; if (!au.paused && au.readyState > 2) { const e = a - t; t += Math.abs(e) > .25 ? e : e * .08; } if (t >= info.dur - .03) { t = info.dur - .03; stop(); } dirty = true; slow = slow * .96 + d * .04; if (slow > .07 && t > 3 && $('q').value !== '540') $('hint').hidden = false; }
  if (!dirty) return; dirty = false; window.FILM.setFrame(t); window.ST.post.render(window.ST.scene, window.ST.cam); $('seek').value = t; $('tm').textContent = `${fmt(t)} / ${fmt(info.dur)}`;
  let cur; for (const b of $('ch').children) if (+b.dataset.t <= t + .02) cur = b; for (const b of $('ch').children) b.toggleAttribute('aria-current', b === cur);
}
$('go').onclick = start; $('pp').onclick = toggle; $('seek').oninput = e => seek(+e.target.value); $('bk').onclick = () => { if (play) toggle(); seek(t - 1 / 24); }; $('fw').onclick = () => { if (play) toggle(); seek(t + 1 / 24); };
$('sp').onchange = e => { rate = +e.target.value; au.playbackRate = rate; }; $('mu').onclick = () => { au.muted = !au.muted; $('mu').textContent = au.muted ? 'เปิดเสียง' : 'ปิดเสียง'; }; $('fs').onclick = () => { const s = $('stage'); (document.fullscreenElement ? document.exitFullscreen() : (s.requestFullscreen?.() ?? Promise.reject())).catch(() => {}); };
addEventListener('keydown', e => { if (!info || /SELECT|INPUT/.test(e.target.tagName) && e.code !== 'Space') return; if (e.code === 'Space') { if (e.target.tagName === 'BUTTON') return; e.preventDefault(); toggle(); } if (e.code === 'ArrowLeft') seek(t - 2); if (e.code === 'ArrowRight') seek(t + 2); });
try { const s = localStorage.getItem('ava-q'); if (Q[s]) $('q').value = s; else if (matchMedia('(pointer:coarse)').matches) $('q').value = '540'; } catch {} $('q').onchange = () => { try { localStorage.setItem('ava-q', $('q').value); } catch {} };
