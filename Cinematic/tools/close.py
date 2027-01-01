import subprocess, sys
from takes import *
T = build("standoff"); tiles = []; out = sys.argv[1]; f = 540
fs = [dict(), dict(angry=.8, mouth="grit"), dict(angry=1, mouth="yell", glow=1), dict(mouth="smile", open=.9), dict(open=.05, mouth="pain", angry=-.5), dict(mouth="open", open=1.1, browY=-14)]
for a, sgn in ((T.P, 1), (T.M, -1)):
    hp = a.wp[f, I["Head"]] + [0, .09, 0]
    for k, fc in enumerate(fs):
        an = (np.pi / 2 * sgn) + [0, .6, -.6, .9, -.9, 1.5][k]; tiles.append(dict(who=[dict(name=a.name, q=a.Q[f].ravel().tolist(), h=a.H[f].tolist())], cam=(hp + V(np.sin(an), .03, np.cos(an)) * 1.1).tolist(), at=hp.tolist(), fov=24, face=fc))
for a, sgn in ((T.P, 1), (T.M, -1)):
    c = a.H[f] + [0, .15, 0]
    for an, d, off in ((.7, 3.6, 0), (2.6, 3.6, 0), (.5, 1.5, .35)):
        for g in (f,): tiles.append(dict(who=[dict(name=a.name, q=a.Q[g].ravel().tolist(), h=a.H[g].tolist())], cam=(c + V(np.sin(np.pi / 2 * sgn + an), .1, np.cos(np.pi / 2 * sgn + an)) * d + [0, off, 0]).tolist(), at=(c + [0, off, 0]).tolist(), fov=32, face={}))
json.dump(dict(names=SK.names, tiles=tiles, cols=6, w=320, h=340), open(out + ".json", "w")); subprocess.run(["node", HERE + "/sheet.mjs", out + ".json", out])
