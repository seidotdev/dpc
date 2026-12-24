#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
root=$PWD
mkdir -p .tools
d=$(mktemp -d "$root/.tools/store.XXXXXX")
git -C "${SEI_DIR:-../sei}" archive 7314dae4fc372d83b89ed602bf4c0d2d34f362a7 | tar -x -C "$d"
cat eval/store.rs eval/stale.rs >> "$d/crates/sei-store/src/sqlite/flows.rs"
cd "$d"
export CARGO_INCREMENTAL=0 CARGO_PROFILE_TEST_DEBUG=0
"$(rustup which cargo)" test --locked -p sei-store --lib --no-run --message-format=json > build.json
python3 -c 'import json; print(next(a["executable"] for a in map(json.loads,open("build.json")) if a.get("executable") and a["target"]["name"]=="sei_store"))' > "$root/.tools/driver"
cat "$root/.tools/driver" > "$root/.tools/stale-driver"
