// วาดหนังทีละเฟรมใน Chromium
//  node Tools/film_render.js info
//  node Tools/film_render.js sheet OUT.jpg W cols t0,t1,...   (t เป็นวินาที หรือ ชื่อช็อต:เวลาในช็อต หรือ ชื่อช็อต:*N)
//  node Tools/film_render.js frames DIR W FPS worker/total [t0 t1]      (STICK=1 = วาดโครง stickman แทนโมเดล BONES=1 = โมเดลจริงมีกระดูก stickman ทับ ใช้ได้กับ sheet และ frames)
//  node Tools/film_render.js strobe OUT.jpg W 'ช็อต:t0:t1:n[:cx|fly],...'  (ภาพซ้อนจังหวะของโครงเส้น มองข้าง)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const T = { html: 'text/html', js: 'text/javascript', json: 'application/json', webp: 'image/webp', woff2: 'font/woff2' }, root = path.dirname(__dirname);
(async () => {
  const [, , cmd, ...A] = process.argv, W = cmd === 'info' ? 320 : +A[1], STICK = process.env.BONES ? 'bones' : process.env.STICK ? 'stick' : '';
  const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root)) { r.writeHead(403); return r.end(); } fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[f.split('.').pop()] ?? 'application/octet-stream' }); r.end(b); }); }).listen(0, '127.0.0.1');
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 640, height: 360 } }), errs = new Set();
  p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver|favicon|404/.test(m.text())) errs.add(m.text().slice(0, 1200)); }); p.on('pageerror', (e) => errs.add('PAGE ' + e.stack.slice(0, 700)));
  await p.goto(`http://127.0.0.1:${srv.address().port}/film/index.html?w=${STICK === 'stick' || cmd === 'strobe' ? 320 : W}&aa=${process.env.AA ?? 4}`); const ok = await p.waitForFunction(() => window.film, null, { timeout: 90000 }).then(() => 1, () => 0);
  if (!ok) { console.log('ไม่พร้อม', [...errs].join('\n')); process.exit(1); }
  const I = await p.evaluate(() => ({ len: film.length, info: film.info, hits: film.hits }));
  if (cmd === 'info') { I.foley = await p.evaluate(() => film.foley()); console.log(I.info.map((x) => x.join(' ')).join('\n'), '\nยาว', I.len.toFixed(2)); if (A[0]) fs.writeFileSync(A[0], JSON.stringify(I)); }
  if (cmd === 'strobe') { const d = fs.mkdtempSync(path.join(require('os').tmpdir(), 'strobe-')); let i = 0; for (const q of A[2].split(',')) { const [n, a, z, c, x] = q.split(':'); fs.writeFileSync(`${d}/${String(i++).padStart(3, '0')}.jpg`, Buffer.from(await p.evaluate(([n, a, z, c, x, w]) => film.strobe(n, +a, +z, +c, { w, h: Math.round(w * .2), cx: x && x !== 'fly' ? +x : null, fly: x === 'fly', y: x === 'fly' ? 1 : .95, gap: 2.6 }), [n, a, z, c, x, W]), 'base64')); }
    execFileSync('python3', ['-c', 'import sys,glob\nfrom PIL import Image\nF=[Image.open(f) for f in sorted(glob.glob(sys.argv[1]+"/*.jpg"))]\nS=Image.new("RGB",(F[0].width,sum(f.height+6 for f in F)))\ny=0\nfor f in F: S.paste(f,(0,y)); y+=f.height+6\nS.save(sys.argv[2],quality=88)', d, A[0]]); fs.rmSync(d, { recursive: true }); }
  if (cmd === 'sheet') {
    const ts = []; for (const k of A[3].split(',')) { const m = k.match(/^([a-zA-Z]\w*):(.*)$/); if (!m) { ts.push([+k, k]); continue; } const s = I.info.find((x) => x[1] === m[1]); if (!s) { console.log('ไม่มีช็อต', m[1]); continue; } if (m[2][0] === '*') { const n = +m[2].slice(1); for (let i = 0; i < n; i++) ts.push([s[2] + s[3] * (i + .5) / n, `${m[1]} ${(s[3] * (i + .5) / n).toFixed(2)}`]); } else ts.push([s[2] + +m[2], k]); }
    const d = fs.mkdtempSync(path.join(require('os').tmpdir(), 'sheet-')), t0 = Date.now(); let n = 0; for (const [t] of ts) fs.writeFileSync(`${d}/${String(n++).padStart(4, '0')}.jpg`, Buffer.from(await p.evaluate(([t, s, w]) => (s === 'bones' ? film.bones(t) : s ? film.stick(t, w) : film.shot(t)), [t, STICK, W]), 'base64')); console.log(`${ts.length} ภาพ เฉลี่ย ${((Date.now() - t0) / ts.length / 1000).toFixed(2)} วิ`);
    fs.writeFileSync(d + '/l.json', JSON.stringify(ts.map((x) => x[1]))); execFileSync('python3', ['-c', `
import sys,json,glob
from PIL import Image,ImageDraw
d,o,c=sys.argv[1],sys.argv[2],int(sys.argv[3]); L=json.load(open(d+'/l.json')); F=[Image.open(f) for f in sorted(glob.glob(d+'/*.jpg'))]; w,h=F[0].size
S=Image.new('RGB',(c*w,-(-len(F)//c)*h))
for i,f in enumerate(F):
  ImageDraw.Draw(f).text((6,4),L[i],fill='white',stroke_width=2,stroke_fill='black'); S.paste(f,(i%c*w,i//c*h))
S.save(o,quality=88)`, d, A[0], A[2]]); fs.rmSync(d, { recursive: true });
  }
  if (cmd === 'frames') {
    const fps = +A[2], [w, tot] = A[3].split('/').map(Number), a = +(A[4] ?? 0), z = Math.min(I.len, +(A[5] ?? 1e9)); fs.mkdirSync(A[0], { recursive: true });
    for (let f = Math.ceil(a * fps - 1e-6); f / fps < z - 1e-6; f++) { if (Math.floor(f / 4) % tot !== w) continue; const o = `${A[0]}/${String(f).padStart(5, '0')}.jpg`; if (fs.existsSync(o)) continue; fs.writeFileSync(o + '.t', Buffer.from(await p.evaluate(([t, s, w]) => (s === 'bones' ? film.bones(t, .95) : s ? film.stick(t, w, .92) : film.shot(t, 'image/jpeg', .97)), [f / fps + 1e-4, STICK, W]), 'base64')); fs.renameSync(o + '.t', o); }
  }
  console.log(errs.size ? [...errs].slice(0, 6).join('\n') : 'ไม่มี error'); await b.close(); srv.close(); process.exit(0);
})();
