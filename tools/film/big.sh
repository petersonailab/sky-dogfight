#!/bin/sh
# The aircraft built with Blender once more (those of the trailer; f15 works as well), with textures of 4096 instead of 2048 pixels, for close-ups in the trailer.
# They go into the folder given as the first argument, not into the game: sh tools/film/big.sh /tmp/film/models [idf f14 f22]
cd "$(dirname "$0")/../.." && mkdir -p "$1" && export HD_SCALE=2 HD_SRC="$1/src" HD_OUT="$1"; mkdir -p "$HD_SRC"; shift
for a in ${*:-idf f14 f22}; do python3 tools/hd/$a/make.py && python3 tools/hd/build_hd.py $a || exit 1; done
