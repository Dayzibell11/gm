"""python3 view.py out.jpg take t0 t1 n [cols] [side|front|top|P|M]  แผ่นภาพทั้งเทค"""
import subprocess, sys
from takes import *
from takes_g import *
from takes_d import *
out, tk, t0, t1, n = sys.argv[1:6]; cols = int(sys.argv[6]) if len(sys.argv) > 6 else 8; v = sys.argv[7] if len(sys.argv) > 7 else "side"; T = build(tk); tiles = []
for x in np.linspace(float(t0), float(t1), int(n)):
    f = min(int(round(x * 60)), len(T.t) - 1); who = []; c = []
    for a in (T.P, T.M):
        if a.segs: who.append(dict(name=a.name, q=a.Q[f].ravel().round(4).tolist(), h=a.H[f].tolist())); c.append(a.H[f])
    c = np.mean(c, 0) if v in ("side", "top", "front") else dict(P=T.P, M=T.M)[v].H[f]; d = max(2.3, max([np.linalg.norm(w["h"] - c) for w in who]) * 1.4 + 1.9) if v in ("side", "top") else 2.3; y = c[1]
    cam = [c[0], y + .35, c[2] + d * 1.55] if v != "top" else [c[0], y + 5, c[2] + .5]
    if v in "PM": cam = [c[0] + (2.6 if v == "P" else -2.6), y + .45, c[2] + 2.2]
    tiles.append(dict(who=who, cam=cam, at=[c[0], y + .05, c[2]], fov=34))
w = 1950 // cols; json.dump(dict(names=SK.names, tiles=tiles, cols=cols, w=w, h=int(w * .8)), open(out + ".json", "w")); subprocess.run(["node", HERE + "/sheet.mjs", out + ".json", out], stdout=subprocess.DEVNULL)
