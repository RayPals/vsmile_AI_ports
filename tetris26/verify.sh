#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./build.sh
VD=${VD:-$PWD/build/deps/vdream/core}
VE=${VE:-$PWD/build/deps/veesem/app/src/main/cpp/veesem/src}
python3 build.py
cmp reference/tetris.bin build/original.bin
gcc -O2 -ffunction-sections -fdata-sections -DNO_THREADS -I"$VD" tests/vdream.c "$VD"/vsmile/*.c "$VD"/jit/*.c "$VD"/video.c "$VD"/sound.c "$VD"/threads.c "$VD"/config.c "$VD"/log.c "$VD"/state.c -Wl,--gc-sections,--wrap=CPU_Tick -lm -o build/test-vdream >build/compile-vdream.log 2>&1 &
vd_pid=$!
g++ -std=c++20 -O2 -I"$VE" tests/veesem.cpp "$VE"/core/spg200/*.cc "$VE"/core/vsmile/*.cc -o build/test-veesem >build/compile-veesem.log 2>&1 &
ve_pid=$!
wait "$vd_pid"
wait "$ve_pid"
for core in vdream veesem; do
  build/test-"$core" build/Tetris26-VSmile.bin build game | tee "build/$core-game.json"
  python3 tests/verify.py build "$core" | tee "build/$core-parity.json"
  build/test-"$core" build/Tetris26-VSmile.bin build fixture | tee "build/$core-fixture.json"
  python3 tests/verify.py build "$core-fixture" | tee "build/$core-fixture-parity.json"
  build/test-"$core" build/Tetris26-VSmile.bin build scoring | tee "build/$core-scoring.json"
  python3 tests/verify.py build "$core-scoring" | tee "build/$core-scoring-parity.json"
done
python3 tests/visual.py build | tee build/visual.log
bash tests/negative.sh | tee build/negative.log
python3 tests/results.py
if [[ -f ROM.sha256 ]]; then sha256sum -c ROM.sha256; fi
