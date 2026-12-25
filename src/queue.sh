#!/bin/sh
# final render in two parts: shots whose length does not depend on the new narration first
cd "$(dirname "$0")/.."; F="caffeinate -i .venv/bin/python src/farm.py fin workers=3"
OLD_UNDER=1 $F only=o5 > out/farm_fin_0.log 2>&1
$F only=o4c,c2b,c1,c7,c7b,f2,f6,f7,g4,s4,p4,r5,g3,g1,g5,s2a,s2b,s2c,p1,p3,r3,r4,n2,h2,h3,h6,z1,z2a,z2b,z2c,z2d,z3,c6,z4 > out/farm_fin_1.log 2>&1
tail -1 out/farm_fin_1.log
