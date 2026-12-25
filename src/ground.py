"""ground.py folder...: single frames whose smooth areas (ground, sky) change brightness against both neighbours: a lamp dropped or doubled by the renderer"""
import cv2, glob, sys, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(d):
    F = sorted(glob.glob(d + '/*.png')); A = np.stack([cv2.resize(cv2.imread(f), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32) for f in F]); d2 = A[1:-1] - (A[:-2] + A[2:]) / 2; nb = np.abs(A[2:] - A[:-2]).max(3)
    s = np.abs(d2).max(3); ok = nb < np.maximum(1.0, .35 * s); hit = ((s > 2.5) & ok).mean((1, 2))      # neighbours agree with each other, the middle one does not
    return os.path.basename(d), len(F), [(int(i) + 1, round(float(hit[i]) * 100, 1)) for i in np.argsort(-hit)[:6] if hit[i] > .04]
if __name__ == '__main__':
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(one, sys.argv[1:]):
            if r[2]: print('%-4s %4d  frame, %% of picture: %s' % r)
