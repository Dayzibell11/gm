"""ตรวจแขน: ศอกพับผิดทาง / ข้อมือหักเกิน  python3 tools/arms.py take ..."""
import sys
from takes_g import *
from takes_d import *
from multiprocessing import Pool


def local_axis(Q, H, s):
    """แกนพับศอก เทียบกรอบของต้นแขน (ท่า bind) + มุมงอ + มุมข้อมือ"""
    wq, wp = SK.fk(Q, H); a, b, c = (wp[:, I[n + s]] for n in ("UpperArm.", "LowerArm.", "Hand.")); u = b - a; f = c - b; u /= np.linalg.norm(u, axis=1, keepdims=True); f /= np.linalg.norm(f, axis=1, keepdims=True); n = np.cross(u, f); fl = np.degrees(np.arccos(np.clip((u * f).sum(1), -1, 1))); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    d = lambda bn: qmul(wq[:, I[bn + s]], qinv(SK.bq[I[bn + s]])); la = qrot(qinv(d("UpperArm.")), n); hw = qrot(d("Hand."), np.array([0, -1., 0])); wr = np.degrees(np.arccos(np.clip((hw * f).sum(1), -1, 1))); return la, fl, wr


def ref(s):
    A = []
    for c in ("14_01", "14_02", "14_03", "17_10", "09_01"):
        q, h = clip(c, False); la, fl, wr = local_axis(q, h, s); A.append(la[fl > 35])
    m = np.concatenate(A).mean(0); return m / np.linalg.norm(m)


def torso(a, s):
    """ศอก/ท่อนแขนจมในอกแค่ไหน (<1 = อยู่ในวงรีลำตัว) และต้นแขนบิดรอบตัวเองกี่องศาเทียบท่า bind"""
    wq, wp = SK.fk(a.Q, a.H); g = lambda b: qmul(wq[:, I[b]], qinv(SK.bq[I[b]])); c = g("Chest"); iv = qinv(c); U, E, Hd = (wp[:, I[n + s]] for n in ("UpperArm.", "LowerArm.", "Hand.")); base = (wp[:, I["UpperArm.L"]] + wp[:, I["UpperArm.R"]]) / 2; r = []
    for p in (U * .25 + E * .75, E, E * .6 + Hd * .4): v = qrot(iv, p - base); r.append(np.where((v[:, 1] < .0) & (v[:, 1] > -.42), np.sqrt((v[:, 0] / .125) ** 2 + ((v[:, 2] - .01) / .095) ** 2), 9.))
    q = qmul(iv, g("UpperArm." + s)); ax = SK.bp[I["LowerArm." + s]] - SK.bp[I["UpperArm." + s]]; ax = ax / np.linalg.norm(ax); tw = np.degrees(2 * np.arctan2((q[:, :3] * ax).sum(1), q[:, 3])); return np.min(r, 0), (tw + 180) % 360 - 180


def one(n):
    T = build(n); o = []
    for a in (T.P, T.M):
        if not a.segs: continue
        for s in "LR":
            la, fl, wr = local_axis(a.Q, a.H, s); ang = np.degrees(np.arccos(np.clip(la @ REF[s], -1, 1))); bad = (ang > 65) & (fl > 18); w2 = wr > 80
            run = lambda m: [(round(g[0] / 60, 2), round(g[-1] / 60, 2)) for g in np.split(np.where(m)[0], np.where(np.diff(np.where(m)[0]) > 1)[0] + 1) if len(g) > 2]
            _, wp = SK.fk(a.Q, a.H); sh, el, ha = (wp[:, I[n_ + s], 1] for n_ in ('UpperArm.', 'LowerArm.', 'Hand.')); wing = (el > sh - .03) & (ha < el - .10)
            sink, tw = torso(a, s); wq, wp = SK.fk(a.Q, a.H); ud = wp[:, I['LowerArm.' + s]] - wp[:, I['UpperArm.' + s]]; sl = wp[:, I['UpperArm.L']] - wp[:, I['UpperArm.R']]; cr = (ud * sl).sum(1) / np.linalg.norm(ud, axis=1) / np.linalg.norm(sl, axis=1) * (1 if s == 'L' else -1) < -.5; deep = sink < .8; o.append(f'จมอก {run(deep)[:6]} ' * int(deep.sum() > 2) + f'ไขว้อก {run(cr)[:8]} ' * int(cr.sum() > 2) + f'บิดไหล่ [{tw.min():.0f},{tw.max():.0f}] ' + f'ศอกกาง {run(wing)[:6]} ' * int(wing.mean() > .01) + f"{n} {a.name} {s} ศอกผิดทาง {bad.mean():.0%} max{ang[fl > 18].max() if (fl > 18).any() else 0:.0f} {run(bad)[:9]} | ข้อมือ max{wr.max():.0f} {run(w2)[:6]}")
    return o


REF = {s: ref(s) for s in "LR"}
if __name__ == "__main__":
    print({k: v.round(2).tolist() for k, v in REF.items()})
    for s in "LR":
        for c in ("14_01", "14_03", "88_06", "90_12", "139_02", "77_09"): q, h = clip(c, False); la, fl, wr = local_axis(q, h, s); ang = np.degrees(np.arccos(np.clip(la @ REF[s], -1, 1))); print(c, s, "p50/p95 axis", np.percentile(ang[fl > 18], [50, 95]).round() if (fl > 18).any() else "-", "wrist p95", np.percentile(wr, 95).round())
    with Pool(4) as p: [print("\n".join(r)) for r in p.imap(one, sys.argv[1:])]
