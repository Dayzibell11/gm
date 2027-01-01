"""แปลงคลิป CMU ที่เลือกไว้เป็น cache .npz  ใช้: python3 clips.py <cmu-mocap dir> <cache dir>"""
import glob, os, sys
import numpy as np
from multiprocessing import Pool
from rig import *
SK = Skeleton(os.path.join(ROOT, "SourceArt/Original/pokpong.glb"))
def one(a):
    f, out = a; n = os.path.basename(f)[:-4]; o = os.path.join(out, n + ".npz")
    if os.path.exists(o): return
    q, h = retarget(read_bvh(f), SK); np.savez(o, q=q.astype("f4"), h=h.astype("f4"))
if __name__ == "__main__":
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    fs = sorted(glob.glob(os.path.join(src, "data/*/*.bvh")))
    with Pool(4) as p: list(p.imap_unordered(one, [(f, out) for f in fs], 1))
    print(len(os.listdir(out)), "clips")
