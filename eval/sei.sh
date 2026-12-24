#!/bin/bash
set -euo pipefail
# A detached checkout protects the build, not other processes on the host.
if [[ "$(uname -s)" != Darwin || "$(sysctl -n kern.hv_vmm_present)" != 1 ||
      "${DPC_DISPOSABLE_VM:-}" != 1 ]] || mount | grep -q virtiofs; then
  echo "Use a disposable macOS VM without credentials or shared mounts." >&2
  exit 1
fi
cd "$(dirname "$0")/.."
root=$PWD
mkdir -p results/isolated .tools
export CARGO_TARGET_DIR=$(mktemp -d "$root/.tools/pin.XXXXXX")
cargo_bin=$(rustup which cargo)
export RUSTC=$(rustup which rustc)
unset RUSTC_WRAPPER
"$cargo_bin" -V
"$RUSTC" -V
cd "${SEI_DIR:-../sei}"
test "$(git rev-parse HEAD)" = 7314dae4fc372d83b89ed602bf4c0d2d34f362a7
test -z "$(git status --porcelain)"
export CARGO_INCREMENTAL=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_PROFILE_DEV_DEBUG=0
run() {
  local path="$root/results/isolated/sei-$1.log"
  shift
  "$cargo_bin" test --locked "$@" -- --test-threads=1 > "$path" 2>&1 || { tail -30 "$path"; return 1; }
  grep -F "$CARGO_TARGET_DIR/" "$path" | grep -q "Running tests"
  grep -Eq 'test result: ok. [1-9]' "$path"
  sed -n '/^running [0-9]/,$p' "$path" | sed '${/^$/d;}' > "${path%.log}.txt"
  tail -3 "$path"
}
run effects -p sei-control --test effects
for name in requested plugged agui; do run "$name" -p sei-cli --test exec "$name"; done
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD)" = 7314dae4fc372d83b89ed602bf4c0d2d34f362a7
