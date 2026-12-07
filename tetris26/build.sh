#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/tmp
export TMPDIR="$PWD/build/tmp" PYTHONDONTWRITEBYTECODE=1
if [[ -d build/deps/python ]]; then
  export PYTHONPATH="$PWD/build/deps/python${PYTHONPATH:+:$PYTHONPATH}"
elif [[ -n ${PY65_PATH:-} ]]; then
  export PYTHONPATH="$PY65_PATH${PYTHONPATH:+:$PYTHONPATH}"
elif ! python3 -c 'import py65' 2>/dev/null; then
  printf '%s\n' 'Missing py65: run bash tools.sh first.' >&2
  exit 1
fi
if [[ -x build/deps/dasm/bin/dasm ]]; then export DASM=${DASM:-"$PWD/build/deps/dasm/bin/dasm"}; fi
if [[ -x build/deps/naken-asm/naken_asm ]]; then export NAKEN_ASM=${NAKEN_ASM:-"$PWD/build/deps/naken-asm/naken_asm"}; fi
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  exec python3 build.py "$@"
fi
