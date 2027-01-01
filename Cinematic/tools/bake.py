"""อบทุกเทคเป็น assets/motion.bin + motion.json  ใช้: CACHE=... python3 bake.py"""
import sys
from multiprocessing import Pool
from takes import *
SET = sys.argv[1] if len(sys.argv) > 1 else "motion"
if SET == "genga": from takes_g import *
if SET == "duet": from takes_g import *; from takes_d import *
MB = [I[n] for n in MAIN]; PTS = ["Hand.L", "Hand.R", "Foot.L", "Foot.R", "Hips", "Chest", "Head"]; FD = 6


def one(n):
    T = build(n); out = []; print(n, [(getattr(a, 'fixed_frames', 0), getattr(a, 'spikes', 0)) for a in (T.P, T.M)], flush=True)
    for a in (T.P, T.M):
        if not a.segs: out.append(None); continue
        q = (a.Q[:, MB] * 32767).round().astype("<i2"); pts = a.wp[:, [I[p] for p in PTS]].copy()
        for k, l in enumerate("LR"):  # ปลายหมัด ปลายเท้า
            d = a.wp[:, I["Hand." + l]] - a.wp[:, I["LowerArm." + l]]; pts[:, k] += d / np.linalg.norm(d, axis=1, keepdims=True) * .09
            pts[:, 2 + k] += qrot(qmul(a.wq[:, I["Foot." + l]], qinv(SK.bq[I["Foot." + l]])), V(0, -.03, .12))
        out.append(dict(main=q, hips=a.H.astype("<f4"), lag=T.lag(a).astype("<f4"), pts=pts.astype("<f4"), fing=(a.Q[::FD][:, FI] * 32767).round().astype("<i2"), steps=T.steps(a) if a.grounded else []))
    return n, T.dur, len(T.t), sorted(T.ev, key=lambda e: e["t"]), out


if __name__ == "__main__":
    with Pool(4) as p: R_ = p.map(one, GENGA if SET == "genga" else DUET if SET == "duet" else list(TAKES), 1)
    blob = b""; J = dict(fps=60, fd=FD, main=MAIN, fing=[SK.names[i] for i in FI], pts=PTS, takes={})
    for n, dur, fr, ev, tr in R_:
        t = J["takes"][n] = dict(dur=dur, n=fr, ev=ev, tr={})
        for nm, d in zip(("Pokpong", "Min"), tr):
            if d is None: continue
            e = t["tr"][nm] = dict(steps=d.pop("steps"))
            for k, v in d.items():
                blob += b"\0" * (-len(blob) % 4); e[k] = [len(blob), v.size]; blob += v.tobytes()
    o = os.path.join(HERE, "..", "assets"); open(o + f"/{SET}.bin", "wb").write(blob); json.dump(J, open(o + f"/{SET}.json", "w"), separators=(",", ":")); print(len(blob) / 1e6, "MB", sum(t["dur"] for t in J["takes"].values()), "s")
