"""python3 peek.py out.jpg clip:t0:t1:n [...]  ดูคลิปเป็นแผ่นภาพ"""
import json, subprocess, sys
import numpy as np
from clips import *
C = os.environ.get("CACHE", ".cache")
out = sys.argv[1]; tiles = []; n = 0
for a in sys.argv[2:]:
    c, t0, t1, n = a.split(":"); d = np.load(f"{C}/{c}.npz"); n = int(n); T = len(d["q"]) / 60; t1 = min(float(t1) or T, T - .02); t0 = float(t0); print(c, "len", round(T, 2))
    y0 = None
    for t in np.linspace(t0, t1, n):
        f = int(t * 60); q = d["q"][f].astype(float); h = d["h"][f].astype(float)
        if y0 is None: y0 = float(heading(qmul(q[0], qinv(SK.bq[0]))))
        a_ = y0 + .9; tiles.append(dict(who=[dict(name="Min" if len(tiles) // n % 2 else "Pokpong", q=q.ravel().tolist(), h=h.tolist())], cam=[h[0] + 4 * np.sin(a_), 1.3, h[2] + 4 * np.cos(a_)], at=[h[0], .85, h[2]], fov=30))
json.dump(dict(names=SK.names, tiles=tiles, cols=n, w=150, h=170), open(out + ".json", "w"))
subprocess.run(["node", os.path.join(HERE, "sheet.mjs"), out + ".json", out])
