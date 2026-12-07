#!/usr/bin/env bash
# Repository-local public tool bootstrap. No system install.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/tmp build/deps
export TMPDIR="$PWD/build/tmp"
fetch() {
  local name=$1 repo=$2 revision=$3 root=build/deps
  if [[ ! -f "$root/$name/.ready" ]]; then
    curl -fSL --retry 2 "https://codeload.github.com/$repo/tar.gz/$revision" -o "$root/$name.tgz"
    mkdir -p "$root/$name"
    tar -xzf "$root/$name.tgz" -C "$root/$name" --strip-components=1
    touch "$root/$name/.ready"
  fi
}
fetch dasm dasm-assembler/dasm e629d260b92dd8d2b5c2ff11cbbc6265ebb46946
fetch naken-asm mikeakohn/naken_asm 247c23706909f09bac77c587780b8a826bbda27c
make -C build/deps/dasm -j4 >build/setup-dasm.log 2>&1 &
dasm_pid=$!
(cd build/deps/naken-asm && ./configure && make -j4) >build/setup-naken-asm.log 2>&1 &
naken_pid=$!
(
  wheel=build/deps/py65-1.2.0-py2.py3-none-any.whl
  if [[ ! -f "$wheel" ]]; then
    curl -fSL --retry 2 https://files.pythonhosted.org/packages/f6/3d/7171f8401bb3cf058d233af314d3e314a348488bd22b2143b3591566a172/py65-1.2.0-py2.py3-none-any.whl -o "$wheel"
  fi
  echo "8e51f149647f2c2b44e5eb54350057771ccaef97f5f3d593fa3737e44c1ce4b7  $wheel" | sha256sum -c
  python3 -m zipfile -e "$wheel" build/deps/python
) >build/setup-py65.log 2>&1 &
py65_pid=$!
if [[ "${1:-}" == '--verify' ]]; then
  fetch vdream fodsoft/vdream 5a321ee2d2ba4cb94ffaff547822eceacf1b2a9f &
  vd_pid=$!
  fetch veesem TimmyTurner51/VSmileEmu-Android 8e36fefa4ce56fe9defe0565a196317876dc502a &
  ve_pid=$!
  wait "$vd_pid"
  wait "$ve_pid"
fi
wait "$dasm_pid"
wait "$naken_pid"
wait "$py65_pid"
