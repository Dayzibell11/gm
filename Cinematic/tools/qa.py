"""ตรวจข้อต่อกระตุกใน motion.bin : python3 tools/qa.py"""
import json, os, sys
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"); SET = sys.argv[1] if len(sys.argv) > 1 else "motion"; m = json.load(open(f"{A}/{SET}.json")); b = open(f"{A}/{SET}.bin", "rb").read(); N = len(m["main"]); tot = 0
for k, T in m["takes"].items():
    for w, d in T["tr"].items():
        o, n = d["main"]; q = np.frombuffer(b, "<i2", n, o).reshape(-1, N, 4) / 32767.; q = q / np.linalg.norm(q, axis=2, keepdims=True); a = 2 * np.degrees(np.arccos(np.abs((q[1:] * q[:-1]).sum(2)).clip(0, 1)))
        pd = np.pad(a, ((2, 2), (0, 0)), mode="edge"); pr = np.maximum(pd[:-4], pd[4:]); ev = [e["t"] for e in T["ev"] if e["kind"] in ("appear", "vanish") and e.get("who") == w]
        o, n = d["hips"]; h = np.frombuffer(b, "<f4", n, o).reshape(-1, 3); v = np.linalg.norm(np.diff(h, axis=0), axis=1); ac = np.abs(np.diff(v)); hp = [(round(f / 60, 2), round(float(ac[f]), 2)) for f in np.nonzero(ac > .12)[0] if all(abs(f / 60 - x) > .08 for x in ev)]
        L = [(round(f / 60, 2), m["main"][j], int(a[f, j])) for f, j in zip(*np.nonzero((a > 14) & (a > 2.6 * pr + 4))) if all(abs(f / 60 - x) > .08 for x in ev)]; tot += len(L)
        fast = int((a > 50).sum())
        if L or hp or fast: print(k, w, "กระตุก", L[:8], len(L), "| สะโพกกระชาก", hp[:6], "| >50°/เฟรม", fast)
print("รวมจุดกระตุก", tot)
