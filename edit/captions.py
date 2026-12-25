"""Caption timing from the forced alignment. chunks(cut, words, L) -> per shot [(t0, t1, text, line id)]"""
import re
bare = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', s); hang = lambda s: re.sub(r'[^가-힣]', '', s)
def nth(W, i):
    """index of a narration word: a number, or the first word that starts with the given text"""
    return i if not isinstance(i, str) else next(k for k, w in enumerate(W) if bare(w[0]).startswith(i))
def split(cap, W):
    """first spoken word index of every '|' part of the caption"""
    parts = cap.split('|'); idx = [0]; cur = 0; spoken = [bare(w[0]) for w in W]
    for a, b in zip(parts, parts[1:]):
        tail = hang(re.sub(r'^[0-9]+', '', bare(a.split()[-1]))); head = bare(b.split()[0]); lo = cur + max(0, len(a.split()) - 2); hit = None
        for i in range(lo, len(spoken) - 1):
            if tail and spoken[i].endswith(tail) and len(tail) > 1: hit = i + 1; break
            if spoken[i + 1] == head: hit = i + 1; break
        cur = hit if hit is not None else min(len(spoken) - 1, cur + len(a.split())); idx.append(cur)
    return parts, idx
def chunks(o, WJ, L, rate, hold=.38):
    out = []
    for k, t, d in o['vo']:
        if k not in WJ: continue
        W = WJ[k]['words']; parts, idx = split(L[k][0], W); st = [t + W[i][1] / rate for i in idx]
        for j, p in enumerate(parts): out.append([max(0, st[j] - .06), (st[j + 1] - .06) if j + 1 < len(parts) else t + d + hold, p, k])
    for a, b in zip(out, out[1:]): a[1] = min(a[1], b[0])
    return out
