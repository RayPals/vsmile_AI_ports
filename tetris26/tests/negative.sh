#!/usr/bin/env bash
set -euo pipefail
case_dir=build/negative-rotation
mkdir -p "$case_dir/source"
cp reference/{tetris.s,vcs.h} "$case_dir/source/"
python3 - "$case_dir/source/tetris.s" <<'PY'
import sys
from pathlib import Path
path=Path(sys.argv[1])
data=path.read_bytes()
old=b'adc\t#4\r\n\tand\t#15'
assert data.count(old)==1
path.write_bytes(data.replace(old,b'adc\t#0\r\n\tand\t#15'))
PY
python3 build.py --source "$case_dir/source" --out "$case_dir"
build/test-vdream "$case_dir/Tetris26-VSmile.bin" "$case_dir" game > "$case_dir/core.json"
set +e
python3 tests/verify.py "$case_dir" vdream build > "$case_dir/assertion.log" 2>&1
status=$?
set -e
test "$status" = 1
test "$(cat "$case_dir/assertion.log")" = 'rotation must advance the original piece table by four bytes'
cat "$case_dir/assertion.log"
