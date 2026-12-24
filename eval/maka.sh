#!/bin/bash
# Compile an added workload in an isolated export to reuse the native test plan.
set -eu
cd "$(dirname "$0")/.."
mkdir -p .tools
root=$PWD
dir=$(mktemp -d "$PWD/.tools/maka.XXXXXX")
git -C "${MAKA_DIR:-$HOME/github.com/apache/maka}" archive 7cb0109c31f239467d8ae95df59bfb1caa13b0e9 | tar -x -C "$dir"
cd "$dir"
cat >> platform/plugin-core/src/runtime/tests.rs <<'RS'

#[test]
fn dpc_admission_history() {
    let probe = std::env::var("DPC_JOB").ok();
    for guarded in [false,true] {
        if probe.is_some() && guarded { break }
        let f = Fixture::new();
        let mut rt = Runtime::new(f.plan());
        let owner = f.activate(&mut rt, "p", published(42usize));
        let mut receipts = std::collections::BTreeSet::new();
        for key in probe.as_deref().map_or_else(|| vec!["a","a","b"], |k| vec![k]) {
            if guarded && !receipts.insert(key) {continue}
            let cap = rt.own_export(&owner, "action").unwrap();
            let work = rt.admit(&cap).unwrap();
            println!("DPC maka {guarded} {key} {}",work.value());
            rt.settle(&work, Ok(())).unwrap();
        }
    }
}
RS
export CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0
cargo_bin=$(rustup which cargo)
"$cargo_bin" test --locked -p maka-plugin-core --lib runtime::tests:: -- --nocapture --test-threads=1
find "$dir/target/debug" -type f -name 'maka_plugin_core-*' -perm -100 | head -1 > "$root/.tools/maka-bin"
