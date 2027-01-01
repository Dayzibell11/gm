// node sheet.mjs job.json out.jpg   job = {names,tiles,cols,w,h}
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const require = createRequire(import.meta.url); let pw; try { pw = require('playwright'); } catch { pw = require('/opt/node22/lib/node_modules/playwright'); }
import { buildSync } from 'esbuild';
const D = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const js = buildSync({ entryPoints: [D + '/src/sheet.js'], bundle: true, write: false, format: 'iife' }).outputFiles[0].text;
const job = JSON.parse(fs.readFileSync(process.argv[2])); const b = await pw.chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage(); p.on('console', m => console.log(m.text().slice(0, 600))); p.on('pageerror', e => console.log('ERR', e.stack.slice(0, 800)));
await p.setContent('<body></body>'); await p.addScriptTag({ content: js });
const g = n => fs.readFileSync(`${D}/../SourceArt/Original/${n}.glb`).toString('base64'); const rows = Math.ceil(job.tiles.length / job.cols);
const k = await p.evaluate(([g, w, h]) => init(g, w, h), [{ Min: g('min'), Pokpong: g('pokpong') }, job.cols * job.w, rows * job.h]); console.log(k.join());
const u = await p.evaluate(j => sheet(j.names, j.tiles, j.cols, j.w, j.h), job); fs.writeFileSync(process.argv[3], Buffer.from(u.split(',')[1], 'base64')); await b.close();
