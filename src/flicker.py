"""flicker.py folder... : frame-to-frame brightness jumps and local flicker (2nd difference), worst frames per shot"""
import sys, cv2, numpy as np, glob, os
from concurrent.futures import ProcessPoolExecutor
def one(d):
    F = sorted(glob.glob(d + '/*.png'))
    if len(F) < 5: return None
    A = np.stack([cv2.resize(cv2.imread(f, 0), (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32) for f in F]); m = A.mean((1, 2)); j = np.abs(m[2:] - 2 * m[1:-1] + m[:-2]); lo = np.abs(A[2:] - 2 * A[1:-1] + A[:-2]); loc = np.percentile(lo, 99, axis=(1, 2)); k = int(j.argmax()); k2 = int(loc.argmax())
    return os.path.basename(d), len(F), round(float(m.mean()), 1), round(float(j.max()), 2), k + 1, round(float(np.median(loc)), 1), round(float(loc.max()), 1), k2 + 1
if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex:
        R = [r for r in ex.map(one, sys.argv[1:]) if r]
    print('shot frames mean  global2nd(max)@f   local2nd median / max@f')
    for r in sorted(R, key=lambda r: -r[3]): print('%-5s %4d %6.1f   %6.2f @%-4d   %5.1f / %5.1f @%d' % r)
