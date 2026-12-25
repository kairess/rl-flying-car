"""frames in which the number of near-white pixels jumps up for one frame only"""
import cv2, glob, sys, numpy as np, os
from concurrent.futures import ProcessPoolExecutor
def cnt(f):
    a = cv2.resize(cv2.imread(f), (960, 540), interpolation=cv2.INTER_AREA).min(2); return int((a > 225).sum())
if __name__ == '__main__':
    P = ProcessPoolExecutor(6)
    for d in sys.argv[1:]:
        F = sorted(glob.glob(d + '/*.png')); h = np.array(list(P.map(cnt, F, chunksize=8)))
        s = h[1:-1] - np.maximum(h[:-2], h[2:]); b = [(int(i) + 1, int(h[i]), int(h[i + 1]), int(h[i + 2])) for i in np.argsort(-s)[:3] if s[i] > 250]
        if b: print(os.path.basename(d), len(F), b)
