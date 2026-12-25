#!/bin/zsh
# Every task from scratch: train_all.sh [NAME]  ->  ../data/NAME_hover, NAME_ramp, ...
# Hovering comes first. The other tasks continue from that network, in parallel. A task stops after ten generations in a row at 98 % success.
cd "$(dirname "$0")"; V=${1:-v5}; D=../data; mkdir -p $D
t() { l=$1; o=$2; g=$3; shift 3; echo "start $o"; ../.venv/bin/python train.py --level $l --gens $g --threads 3 --until .98 --out $D/${V}_$o $@ > $D/${V}_$o.txt 2>&1; echo "end   $o: $(tail -1 $D/${V}_$o.txt | cut -c1-120)"; }
from() { echo --init $D/${V}_$1/last.pt; }
t hover hover 400
t ramp ramp 400 $(from hover) --std .45 &
t park park 400 $(from hover) --std .45 &
t form form 1200 $(from hover) --std .45 &
# Gap and holes in two steps: first only fly through (12=0), then hanging in the air above the runway costs points, so they land.
(t gap gap_fly 400 $(from hover) --std .45 --rc 12=0; t flip flip 600 $(from gap_fly) --std .45 & t gap gap 500 $(from gap_fly) --std .35 & wait) &
(t show show_fly 500 $(from hover) --std .45 --rc 12=0; t show show 700 $(from show_fly) --std .36) &
wait
