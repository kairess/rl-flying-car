#!/bin/sh
# fills every gap (graphics chip only: the processor draws coinciding faces black), checks for flicker, builds the film. finish.sh [fin]
cd "$(dirname "$0")/.."; q=${1:-fin}; P=.venv/bin/python
caffeinate -i $P src/farm.py $q workers=3 chunk=60 > out/farm_${q}_3.log 2>&1
$P src/flicker.py out/$q/*[a-z0-9] > out/flicker_$q.log 2>&1 &
$P edit/comp.py $q > out/comp_$q.log 2>&1; $P audio/mix.py $q > out/mix_$q.log 2>&1; $P edit/join.py $q > out/join_$q.log 2>&1
$P edit/srt.py > /dev/null; $P edit/publish.py > /dev/null; wait; tail -2 out/farm_${q}_3.log out/join_$q.log; echo FINISHED
