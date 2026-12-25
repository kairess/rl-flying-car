"""The cut. (shot, voice lines, lead-in, gap between lines, tail, optional minimum length)"""
import json, os, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, R + '/audio'); from script import L
RATE = 1.0    # narration is played as recorded
LOCK = json.load(open(R + '/edit/lock.json')) if os.path.exists(R + '/edit/lock.json') else {}     # shots rendered before the second narration: they keep their length as long as the new line fits
T = [
 # cold open
 ('o1', 'a1 a2', .75, .20, .25), ('o2', 'a3', .15, 0, .75), ('o3a', '', 0, 0, 0, 1.05), ('o3b', '', 0, 0, 0, 1.1), ('o3c', '', 0, 0, 0, 1.25), ('o4a', 'a4', .06, 0, 0, .64), ('o4b', '', 0, 0, 0, .90), ('o4c', '', 0, 0, 0, 1.0), ('o5', 'a5', .1, 0, 2.6), ('ttl', 'hi', .3, 0, .1, 3.0),
 # the car
 ('c1', 'b1', .35, 0, .2), ('c2a', '', 0, 0, 0, 1.85), ('c2b', '', 0, 0, 0, 2.0), ('c3', 'b3', .2, 0, .35), ('c4', 'b4', .1, 0, .3), ('c5', 'b5', .1, 0, .5), ('c6', 'b6', .1, 0, 1.9), ('c7', 'b7', .1, 0, 3.0), ('c7b', 'b8', .0, 0, .4),
 # the brain
 ('n1', 'c1 c2', .1, .2, .3), ('n2', 'c3', .1, 0, .6), ('n3', 'c4 c5', .1, .35, .5),
 # hover
 ('h1', 'd1', .3, 0, .4), ('h2', 'd2 d3', .1, 2.4, .4), ('h3', 'd4', .1, 0, 1.3), ('h4', 'd5 d6 d7', .15, .35, .55), ('h5', 'd8', .1, 0, .3), ('h6', 'd9 d10', .2, 1.1, .7), ('h7', 'd11', .2, 0, 1.2), ('h8', 'd12', 1.7, 0, .7),
 # ramp
 ('r1', 'e1', .4, 0, .2), ('r2', 'e2', .17, 0, .15), ('r3', 'e3', .5, 0, 4.0), ('r4', 'e4', .1, 0, .3), ('r5', 'e5', .1, 0, 8.0),
 # kickflip
 ('f1', 'f1', .4, 0, .2), ('f2', 'f2', .2, 0, 2.7), ('f3', 'f3', .1, 0, 1.9), ('f4', 'f4 f5', .1, .25, .35), ('f5', 'f6', .1, 0, .2), ('f6', '', 0, 0, 0, 6.6), ('f7', '', 0, 0, 0, 3.0),
 # gap
 ('g1', 'g1', .4, 0, .4), ('g2', 'g2', .1, 0, .5), ('g3', 'g3 g4', .1, 2.3, .35), ('g4', '', 0, 0, 0, 6.8), ('g5', 'g5', .3, 0, 1.5),
 # hole in the wall
 ('s1', 'h1', .3, 0, 0), ('s1a', '', 0, 0, 0), ('s1b', '', 0, 0, 0), ('s1c', '', 0, 0, 0), ('s2a', 'h2', .1, 0, .7), ('s2b', '', 0, 0, 0, 2.0), ('s2c', 'h2b', 1.5, 0, 1.0), ('s3', 'h3', .75, 0, 1.5), ('s4', 'h4', .1, 0, 5.8),
 # parking
 ('p1', 'i1 i2', .5, .5, .5), ('p2', 'i3', .1, 0, .3), ('p3', 'i4', .9, 0, .7), ('p4', 'i5', 6.0, 0, .7),
 # finale
 ('z1', 'j1', .3, 0, 1.0), ('z2a', 'j2', .1, 0, 0, 1.55), ('z2b', '', 0, 0, 0, 1.5), ('z2c', '', 0, 0, 0, 1.4), ('z2d', '', 0, 0, 0, 1.7), ('z3', 'j3', .3, 0, 0, 9.3333), ('z4', '', 0, 0, 0, 16),
]
SPAN = {'c1': 'b1', 'c2a': 'b2'}     # b2 runs over c2a + c2b
EXTRA = {'c2a': [('b2', .05)], 'z3': [('j4', 6.9)]}     # the goodbye starts under the finished letters and ends in z4, where they fall
def build():
    W = json.load(open(R + '/audio/lines/words.json')); w = lambda k, i, e=1: W[k]['words'][i][e] / RATE; FIX = {'o4a': .80, 'z2a': 1.55, 's1': .3 + w('h1', 7) - .10, 's1a': w('h1', 8) - w('h1', 7), 's1b': w('h1', 9) - w('h1', 8), 's1c': w('h1', 9, 2) - w('h1', 9) + .45}   # cuts that fall on a word
    dur = lambda k: W[k]['dur'] / RATE if k in W else len(L[k][1]) * .15; out, t0 = [], 0
    for row in T:
        n, vo, a, g, z = row[:5]; t = a; v = []
        for k in vo.split(): v.append((k, round(t, 3), round(dur(k), 3))); t += dur(k) + g
        d = max(t - (g if vo else 0) + z, row[5] if len(row) > 5 else 0) if n not in FIX else FIX[n]
        for k, o in EXTRA.get(n, []): v.append((k, o, round(dur(k), 3)))
        if n == 'z4': d = 6.9 + dur('j4') - out[-1]['dur'] + 10.2
        if n in LOCK:
            end = max([q[1] + q[2] for q in v] or [0]) if n not in ('c2a', 'z2a', 'o4a') else 0
            if end <= LOCK[n] - .08: d = LOCK[n]
            else: print('LONGER', n, 'voice ends', round(end, 2), 'shot', LOCK[n])
        d = round(d * 30) / 30; out.append(dict(shot=n, t0=round(t0, 4), dur=round(d, 4), vo=v)); t0 += d
    json.dump(out, open(R + '/edit/cut.json', 'w'), ensure_ascii=False, indent=0); json.dump({o['shot']: o['dur'] for o in out}, open(R + '/edit/durs.json', 'w')); return out, t0
if __name__ == '__main__':
    o, t = build(); [print(f"{q['shot']:4s} {q['t0']:6.1f} {q['dur']:5.2f}", ' '.join(k for k, *_ in q['vo'])) for q in o]; print('total %.1f s = %d:%04.1f' % (t, t // 60, t % 60), 'frames', round(t * 30))
