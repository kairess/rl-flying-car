#!/bin/zsh
# samples.sh OUT QUALITY : three frames of every shot, three processes
cd "$(dirname "$0")/.."; O=$1; Q=$2
A=(o1 o2 o3a o3b o3c o4 o5 ttl c1 c2a c2b c3 c4 c5 c6 c7 c7b n1 n2 n3 h1); B=(h2 h3 h4 h5 h6 h7 h8 r1 r2 r3 r4 r5 f1 f2 f3 f4 f5 f6 f7); C=(g1 g2 g3 g4 g5 s1 s2a s2b s2c s3 s4 p1 p2 p3 p4 z1 z2a z2b z2c z2d z3 z4)
for G in "$A" "$B" "$C"; do .venv/bin/python - $O $Q ${=G} > $O.${${=G}[1]}.log 2>&1 <<'P' &
import sys; sys.path.insert(0, 'blender'); O, Q_, *N = sys.argv[1:]; sys.argv = ['x']; import shots, json; D = json.load(open('edit/durs.json'))
for n in N:
    try: s = shots.Shot(n, D[n], Q_); shots.SH[n](s); [s.run(O + '/' + n, int(s.n * k), int(s.n * k) + 1, 1, skip=False) for k in (.15, .5, .88)]
    except Exception: import traceback; print('ERROR', n, traceback.format_exc()[-600:], flush=True)
P
done; wait
