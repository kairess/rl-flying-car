#!/bin/sh
cd "$(dirname "$0")" && clang++ -std=c++17 -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC -o .new.dylib flysim.cpp && mv .new.dylib libflysim.dylib
clang++ -std=c++17 -O3 -march=native -ffast-math -fno-finite-math-only -DDENSE -shared -fPIC -o .new.dylib flysim.cpp && mv .new.dylib libflysim_dense.dylib   # replays with full-skin contact
clang++ -std=c++17 -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC -o .new.dylib plume.cpp && mv .new.dylib libplume.dylib   # nitrogen plumes for the renders
