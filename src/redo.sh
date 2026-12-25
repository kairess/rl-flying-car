#!/bin/zsh
# redo.sh QUALITY "shots" [workers] : renders the named shots again, then composites them, mixes and joins the film
cd "$(dirname "$0")/.."; q=$1; w=${3:-3}
while pgrep -f "src/draft.sh $q|src/farm.py $q" >/dev/null; do sleep 3; done
for s in ${=2}; do rm -rf out/$q/$s; done          # only frames this project rendered itself
only=${2// /,}; .venv/bin/python src/farm.py $q workers=$w only=$only > out/farm_${q}_r.log 2>&1
.venv/bin/python edit/comp.py $q p=14 > out/comp_$q.log 2>&1 &
.venv/bin/python audio/mix.py $q > out/mix_$q.log 2>&1 &
wait; .venv/bin/python edit/join.py $q > out/join_$q.log 2>&1; echo FINISHED; grep -h "ERROR\|RETRY" out/farm_${q}_r.log out/comp_$q.log | head; tail -1 out/mix_$q.log; ls -la out/film_$q.mp4
