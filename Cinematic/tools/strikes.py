"""หาจังหวะโจมตีในคลิป: เวลา แขนขา ความเร็วสูงสุด ความสูงปลาย ระยะเอื้อม ทิศเทียบทิศมองของลำตัว"""
import sys
from clips import *
C = os.environ.get("CACHE", ".cache")
I = SK.idx
def strikes(c, minv=(4.5, 6.0)):
    d = np.load(f"{C}/{c}.npz"); q = d["q"].astype(float); h = d["h"].astype(float); wq, wp = SK.fk(q, h); out = []
    hy = heading(qmul(wq[:, I["Chest"]], qinv(SK.bq[I["Chest"]])))
    for lb, rt, e, L in (("LH", "UpperArm.L", "Hand.L", .507), ("RH", "UpperArm.R", "Hand.R", .507), ("LF", "UpperLeg.L", "Foot.L", .783), ("RF", "UpperLeg.R", "Foot.R", .783)):
        p = wp[:, I[e]]; r = p - wp[:, I[rt]]; ext = np.linalg.norm(r, axis=1) / L; v = np.linalg.norm(np.gradient(p - h * [1, 0, 1], axis=0) * 60, axis=1)
        foot = lb[1] == "F"
        for f in range(20, len(p) - 10):
            if ext[f] < .8 or ext[f] < ext[f - 6:f + 7].max() or (foot and p[f, 1] < .45): continue
            vm = v[max(0, f - 15):f + 1].max()
            if vm < minv[foot]: continue
            if out and out[-1][1] == lb and f / 60 - out[-1][0] < .2: continue
            a = np.degrees((np.arctan2(r[f, 0], r[f, 2]) - hy[f] + np.pi) % (2 * np.pi) - np.pi); out.append((f / 60, lb, vm, p[f, 1], ext[f], a))
    return sorted(out)
if __name__ == "__main__":
    for c in sys.argv[1:]:
        s = strikes(c); print(c, round(len(np.load(f"{C}/{c}.npz")["q"]) / 60, 1), " ".join(f"{t:.2f}{l}{v:.0f}h{y:.1f}a{a:.0f}" for t, l, v, y, e, a in s))
