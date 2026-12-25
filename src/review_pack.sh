#!/bin/zsh
# review_pack.sh FILM : time-stamped contact sheets, waveform and script for a reviewer -> out/review
cd "$(dirname "$0")/.."; F=$1; rm -f out/review/sheet_*.png
for i in {0..9}; do ffmpeg -y -loglevel error -ss $((i*30)) -i $F -t 30 -vf "fps=1.6,scale=480:-1,tile=6x8" -frames:v 1 out/review/sheet_$(printf %02d $((i*30))).png & done; wait
.venv/bin/python - <<'P'
import json,sys; sys.path[:0]=['audio','edit']
from script import L
cut=json.load(open('edit/cut.json')); o=open('out/review/script.md','w'); o.write('| 시작 | 길이 | 장면 | 내레이션 |\n|---|---|---|---|\n')
for c in cut: o.write(f"| {int(c['t0']//60)}:{c['t0']%60:04.1f} | {c['dur']:.1f} | {c['shot']} | {' / '.join(L[k][0] for k,_,_ in c['vo'])} |\n")
P
ls out/review
