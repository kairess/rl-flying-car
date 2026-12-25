"""steps.py folder...: places where smooth areas jump in brightness between two frames although the picture was steady before and after (a change of renderer, for example)"""
import cv2, glob, sys, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(d):
    F = sorted(glob.glob(d + '/*.png')); A = np.stack([cv2.resize(cv2.imread(f), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32) for f in F]); D = np.diff(A, axis=0)      # D[i]: i -> i+1
    a = np.abs(D[1:-1]).max(3); n = np.maximum(np.abs(D[:-2]).max(3), np.abs(D[2:]).max(3)); hit = ((a > 1.2) & (a > 3 * n + .3)).mean((1, 2))
    return os.path.basename(d), len(F), [(int(i) + 2, round(float(hit[i]) * 100, 1)) for i in np.argsort(-hit)[:6] if hit[i] > .03]
if __name__ == '__main__':
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(one, sys.argv[1:]):
            if r[2]: print('%-4s %4d  first frame after the step, %% of picture: %s' % r)
