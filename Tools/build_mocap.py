#!/usr/bin/env python3
"""โมชันแคปเจอร์ของคนจริง (CMU) -> รอบก้าวเดิน/วิ่ง และจังหวะยืนการ์ด สำหรับโครง stickman

  git clone --filter=blob:none https://github.com/una-dinosauria/cmu-mocap DIR
  python3 Tools/build_mocap.py DIR      -> film/assets/gait.json

The data used in this project was obtained from mocap.cs.cmu.edu.
The database was created with funding from NSF EIA-0196217.
"""
import json, os, sys
import numpy as np

U, N = .0254 / .45, 48                      # หน่วย BVH -> เมตร, ตัวอย่างต่อรอบก้าว
LEG, ARM, ANK = .784, .508, .077            # ความยาวขา แขน และความสูงข้อเท้าของโมเดล
CLIPS = {'min': {'walk': ['35_28'], 'run': ['09_01', '09_05', '09_09', '09_11'], 'fast': ['16_45', '16_46']},
         'pok': {'walk': ['16_47'], 'run': ['16_35', '16_36'], 'fast': ['16_45', '16_46']}}


def load(f):
    L = open(f).read().split('\n'); B = []; st = []; i = ch = 0; cur = None
    while not L[i].startswith('MOTION'):
        w = L[i].split(); i += 1
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'): B.append({'n': w[1], 'p': st[-1] if st else -1}); cur = len(B) - 1
        elif w[0] == 'End': cur = None
        elif w[0] == '{': st.append(cur if cur is not None else st[-1])
        elif w[0] == '}': st.pop()
        elif w[0] == 'OFFSET' and cur is not None: B[cur]['o'] = np.array([float(x) for x in w[1:]]) * U
        elif w[0] == 'CHANNELS': B[cur]['c'] = (ch, w[2:]); ch += int(w[1])
    n = int(L[i + 1].split()[1]); dt = float(L[i + 2].split()[2])
    return B, np.array([[float(x) for x in l.split()] for l in L[i + 3:i + 3 + n]]), dt


def rot(ax, a):
    c, s = np.cos(a), np.sin(a); R = np.zeros(a.shape + (3, 3)); i, j, k = {'X': (0, 1, 2), 'Y': (1, 2, 0), 'Z': (2, 0, 1)}[ax]
    R[..., i, i] = 1; R[..., j, j] = R[..., k, k] = c; R[..., j, k] = -s; R[..., k, j] = s; return R


def fk(f):
    B, D, dt = load(f); D = D[2:]; G, P = [], []
    for b in B:
        c, names = b['c']; R = np.tile(np.eye(3), (len(D), 1, 1)); T = np.tile(b['o'], (len(D), 1))
        for k, nm in enumerate(names):
            if nm.endswith('position'): T[:, 'XYZ'.index(nm[0])] += D[:, c + k] * U
            else: R = R @ rot(nm[0], np.radians(D[:, c + k]))
        if b['p'] < 0: G.append(R); P.append(T)
        else: G.append(G[b['p']] @ R); P.append(P[b['p']] + np.einsum('nij,nj->ni', G[b['p']], T))
    ix = {b['n']: j for j, b in enumerate(B)}; ln = lambda *q: sum(np.linalg.norm(B[ix[x]]['o']) for x in q)
    return {k: P[j] for k, j in ix.items()}, {k: G[j] for k, j in ix.items()}, dt, ln('LeftLeg', 'LeftFoot'), ln('LeftForeArm', 'LeftHand')


def ypr(R):
    """R = Ry(yaw) Rx(pitch) Rz(-roll) แบบเดียวกับ qe() ใน stick.js"""
    return np.degrees(np.stack([np.arctan2(R[..., 0, 2], R[..., 2, 2]), np.arcsin(np.clip(-R[..., 1, 2], -1, 1)), -np.arctan2(R[..., 1, 0], R[..., 1, 1])], -1))


smooth = lambda x, k: np.apply_along_axis(lambda c: np.convolve(np.pad(c, k, mode='edge'), np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), 'valid'), 0, x)


def channels(f, yaw=None):
    """ทุกช่องในกรอบหันหน้า (x ซ้าย y ขึ้น z หน้า) ขนาดเท่าโมเดล"""
    P, G, dt, leg, arm = fk(f); h = P['Hips']
    if yaw is None: d = h[-1] - h[0]; yaw = np.full(len(h), np.arctan2(d[0], d[2]))
    W = np.transpose(rot('Y', yaw), (0, 2, 1)); L = lambda v: np.einsum('nij,nj->ni', W, v); M = lambda n: W @ G[n]; kl, ka = LEG / leg, ARM / arm
    hip = (P['LeftUpLeg'] + P['RightUpLeg']) / 2; C = {'hip': hip * kl, 'pel': M('Hips'), 'che': M('Spine1'), 'head': M('Head'), 'W': W, 'kl': kl, 'dt': dt}
    sh = (P['LeftArm'] + P['RightArm']) / 2
    for s, n in (('l', 'Left'), ('r', 'Right')):
        C['h' + s] = L(P[n + 'Hand'] - P[n + 'Arm']) * ka; a = P[n + 'Hand'] - P[n + 'Arm']; e = P[n + 'ForeArm'] - P[n + 'Arm']; C['e' + s] = L(e - a * ((e * a).sum(1) / (a * a).sum(1))[:, None])
        C['f' + s] = P[n + 'Foot'] * kl; a = P[n + 'Foot'] - P[n + 'UpLeg']; e = P[n + 'Leg'] - P[n + 'UpLeg']; C['k' + s] = L(e - a * ((e * a).sum(1) / (a * a).sum(1))[:, None]); C['q' + s] = M(n + 'Foot'); C['t' + s] = P[n + 'ToeBase'] * kl
    return C


MIR = np.ones(44)                          # สลับซ้ายขวา: กลับเครื่องหมาย x, yaw, roll
for i in (0, 3, 5, 6, 8, 9, 11): MIR[i] = -1
for o in (12, 28):
    for i in (0, 3, 6, 9, 11, 12): MIR[o + i] = -1


def cycles(f, rows, info):
    C = channels(f); dt = C['dt']; fw, side = C['W'][0][2], C['W'][0][0]; n = len(C['hip']); x = smooth(C['hip'], 4) @ fw; t = np.arange(n)
    for lead, other in (('l', 'r'), ('r', 'l')):  # รอบเริ่มตอนเท้านำยื่นไกลสุด (ก่อนแตะพื้นนิดเดียว)
        q = smooth((C['f' + lead] - C['hip'])[:, [0, 1, 2]], 3) @ fw; pk = [i for i in range(3, n - 3) if q[i] == q[max(0, i - 30):i + 31].max() and q[i] > .15]
        for a, b in zip(pk, pk[1:]):
            T = (b - a) * dt
            if not .5 < T < 1.5: continue
            u = a + (b - a) * np.arange(N) / N; lin = lambda q: np.stack([np.interp(u, t, q[:, k]) for k in range(q.shape[1])], 1); sl = (x[b] - x[a]) / (b - a); pr = x[a] + sl * (t - a)
            h = C['hip'] @ side; lat = h[a:b].mean() + (h[b] - h[a]) / (b - a) * (t - (a + b) / 2); loc = lambda p: np.stack([p @ side - lat, p[:, 1], p @ fw - pr], 1)
            floor = (C['fl'][a:b, 1].min() + C['fr'][a:b, 1].min()) / 2 - ANK; R = [lin(loc(C['hip'])) - [0, floor, 0], lin(ypr(C['pel'])), lin(ypr(np.transpose(C['pel'], (0, 2, 1)) @ C['che'])), lin(ypr(np.transpose(C['che'], (0, 2, 1)) @ C['head']))]
            for s in (lead, other): R += [lin(C['h' + s]), lin(C['e' + s]), lin(loc(C['f' + s])) - [0, floor, 0], lin(ypr(C['q' + s])), lin(C['k' + s]), np.zeros((N, 1))]
            R = np.concatenate(R, 1)
            if lead == 'r': R = R * MIR
            rows.append(R); info.append((T, sl / dt))


def contact(B, T, v):
    """ช่วงเท้ารับน้ำหนัก: ต่ำและเลื่อนถอยหลังเท่าความเร็วตัว"""
    for o in (12, 28):
        z = B[:, o + 8] + .11 * np.cos(np.radians(B[:, o + 10])); y = B[:, o + 7] - .11 * np.sin(np.radians(B[:, o + 10])); w = (np.roll(z, -1) - np.roll(z, 1)) / (2 * T / N) + v; B[:, o + 15] = (np.abs(w) < .42 * v) & (y < y.min() + .035)


def periodic(A):
    """เฉลี่ยทุกรอบ แล้วลบเสียงกระตุกด้วยฮาร์มอนิก 9 ตัวแรก (รอบปิดสนิทเอง)"""
    F = np.fft.rfft(A, axis=0); F[10:] = 0; return np.fft.irfft(F, N, axis=0)


def sway(files, sec, quiet):
    """จังหวะโยกตัวของคนจริงขณะยืน: ช่วงที่มือนิ่งที่สุด ตัดการเคลื่อนช้าออก ต่อหัวท้ายให้วน -> ตำแหน่ง/มุมสะโพก มุมอก"""
    best = None
    for f in files:
        P, G, dt, leg, arm = fk(f); h = (P['LeftUpLeg'] + P['RightUpLeg']) / 2 * LEG / leg; d = P['LeftUpLeg'] - P['RightUpLeg']; yaw = np.unwrap(np.arctan2(-d[:, 2], d[:, 0])); ys = smooth(yaw[:, None], 90)[:, 0]; W = np.transpose(rot('Y', ys), (0, 2, 1)); hs = h - smooth(h, 90)
        R = np.concatenate([np.einsum('nij,nj->ni', W, hs), ypr(W @ G['Hips']), ypr(np.transpose(G['Hips'], (0, 2, 1)) @ G['Spine1'])], 1); R -= np.stack([smooth(R[:, [k]], 90)[:, 0] for k in range(9)], 1)
        hv = sum(np.linalg.norm(np.gradient(P[a + 'Hand'] - P['Spine1'], dt, axis=0), axis=1) for a in ('Left', 'Right')); walk = np.linalg.norm(np.gradient(smooth(h, 30), dt, axis=0), axis=1); n = int(sec / dt); m = int(.5 / dt)
        for a in range(120, len(h) - n - m - 120, 40):
            c = np.percentile(hv[a:a + n], 92) + 2 * walk[a:a + n].max() + quiet * max(0, .02 - R[a:a + n, 1].std()) * 200
            if best is None or c < best[0]: best = (c, f[-9:-4], a * dt, R[a:a + n + m].copy(), n, m, dt)
    c, f, a, R, n, m, dt = best; k = np.linspace(0, 1, m)[:, None]; R[:m] = R[:m] * k + R[n:n + m] * (1 - k); q = int(round(1 / 30 / dt)); R = smooth(R[:n], 3)[::q]; print('โยกตัว', f, 'เริ่ม %.1f วิ' % a, 'คะแนน %.2f' % c, R.std(0).round(3)); return {'hz': 30, 'd': R.round(4).tolist()}


if __name__ == '__main__':
    src = sys.argv[1]; path = lambda c: f"{src}/data/{int(c.split('_')[0]):03d}/{c}.bvh"; out = {'n': N, 'cols': 'hip3 pel3 spine3 head3 | l,r: hand3 elbow3 foot3 footr3 knee3 contact1'}
    for who, G in CLIPS.items():
        out[who] = {}
        for g, cl in G.items():
            rows, info = [], []
            for c in cl: cycles(path(c), rows, info)
            A = np.mean(rows, 0); B = periodic(A); i = np.array(info)
            T, v = i.mean(0); contact(B, T, v); print(''.join('.L'[int(q)] for q in B[:, 27]), ''.join('.R'[int(q)] for q in B[:, 43])); print(who, g, 'รอบ', len(rows), 'T %.3f v %.2f ก้าวยาว %.2f' % (T, v, T * v), 'สัมผัส', B[:, 27].mean().round(2), B[:, 43].mean().round(2), 'สะโพกสูง', B[:, 1].min().round(3), B[:, 1].max().round(3), 'เชิงกราน', B[:, 3:6].min(0).round(), B[:, 3:6].max(0).round(), 'เอว', B[:, 6:9].min(0).round(), B[:, 6:9].max(0).round(), 'หัว', B[:, 9:12].mean(0).round())
            out[who][g] = {'T': round(float(T), 4), 'v': round(float(v), 4), 'd': B.round(4).tolist()}
    out['guard'] = sway([path(c) for c in ('13_17', '13_18', '14_01', '14_02', '14_03')], 5.0, 1)
    o = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'film/assets/gait.json'); json.dump(out, open(o, 'w'), separators=(',', ':')); print(o, os.path.getsize(o))
