#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
DEPS="$(cd ../tetris26 && pwd)/build/deps"
VD=${VD:-$DEPS/vdream/core}
VE=${VE:-$DEPS/veesem/app/src/main/cpp/veesem/src}
export NAKEN_ASM=${NAKEN_ASM:-$DEPS/naken-asm/naken_asm}
export DASM=${DASM:-$DEPS/dasm/bin/dasm}
export PYTHONPATH="$DEPS/python${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p build/tmp
export TMPDIR="$PWD/build/tmp"
flags=(-O2)
if [[ ${SANITIZE:-0} == 1 ]]; then flags=(-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie); fi
python3 build.py | tee build/assembly.log
gcc "${flags[@]}" -ffunction-sections -fdata-sections -DNO_THREADS -I"$VD" tests/vdream.c "$VD"/vsmile/*.c "$VD"/jit/*.c "$VD"/video.c "$VD"/sound.c "$VD"/threads.c "$VD"/config.c "$VD"/log.c "$VD"/state.c -Wl,--gc-sections -lm -o build/test-vdream
g++ -std=c++20 "${flags[@]}" -I"$VE" tests/veesem.cpp "$VE"/core/spg200/*.cc "$VE"/core/vsmile/*.cc -o build/test-veesem
for core in vdream veesem; do "build/test-$core" build/Pong2600-VSmile.bin game 2>&1 | tee "build/$core.log"; done
(cd reference && "$DASM" Pong2600.dasm -f3 -o../build/atari.bin -s../build/atari.sym -l../build/atari.lst)
python3 tests/source_parity.py
cmp build/Pong2600-VSmile.bin dist/Pong2600-VSmile.bin
sha256sum build/Pong2600-VSmile.bin | tee build/SHA256SUMS
