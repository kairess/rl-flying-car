#!/bin/sh
# paints every texture and models every vehicle: fills assets/ (about 20 seconds)
cd "$(dirname "$0")/.." && P=.venv/bin/python
for s in car_tex signs screens interiors car vehicles; do $P blender/$s.py || exit 1; done
