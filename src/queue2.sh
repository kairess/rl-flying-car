#!/bin/sh
# light shots on the processor, taken from the end of the list while the graphics chip works from the front; stops as soon as the graphics queue is done
cd "$(dirname "$0")/.."
ON_CPU=1 nice -n 10 .venv/bin/python src/farm.py fin workers=1 chunk=30 only=z1,p3,g5,g3,r4,f5,r1,h8,h7,f1,h5,r2,f4,f3 > out/farm_fin_cpu.log 2>&1 &
F=$!
while kill -0 $F 2>/dev/null; do if grep -q "ALL DONE" out/farm_fin_2.log; then pkill -P $F; kill $F; fi; sleep 5; done
tail -1 out/farm_fin_cpu.log
