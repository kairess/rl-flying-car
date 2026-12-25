#!/bin/zsh
# draft.sh QUALITY "shots to redo" : waits for the farm, redoes shots, then composites, mixes and joins
cd "$(dirname "$0")/.."; q=$1
while pgrep -f "src/farm.py $q" >/dev/null; do sleep 3; done
for s in ${=2}; do rm -rf out/$q/$s; done          # only frames this project rendered itself
.venv/bin/python src/farm.py $q workers=3 > out/farm_${q}_2.log 2>&1
.venv/bin/python edit/comp.py $q p=14 > out/comp_$q.log 2>&1 &
.venv/bin/python audio/mix.py $q > out/mix_$q.log 2>&1 &
wait; .venv/bin/python edit/join.py $q > out/join_$q.log 2>&1; echo FINISHED; grep -h "ERROR\|RETRY" out/farm_${q}*.log out/comp_$q.log | head; tail -1 out/mix_$q.log; ls -la out/film_$q.mp4
