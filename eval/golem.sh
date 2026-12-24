#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .tools
golem=${GOLEM:-"$PWD/.tools/golem"}
dir=$(mktemp -d "$PWD/.tools/go.XXXXXX")
export HOME="$dir/home"
mkdir -p "$HOME"
cd "$dir"
"$golem" new dpcdemo --template ts -Y
cd dpcdemo
"$golem" server run --router-addr 127.0.0.1 --data-dir "$dir/storage" --ports-file "$dir/ports" >"$dir/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..60}; do
    if [[ -f "$dir/ports" ]]; then break; fi
    kill -0 "$pid" || exit 1
    sleep 1
done
test -f "$dir/ports"
"$golem" deploy -L -Y
if [[ -n "${DPC_REPLAY:-}" ]]; then
    "$root/.venv/bin/python" "$root/eval/replay.py" golem "$golem"
    exit
fi
for policy in native guarded; do
    actor="CounterAgent(\"$policy\")"
    for key in a a b; do
        if [[ "$policy" = guarded && -f "$dir/$key" ]]; then continue; fi
        if [[ "$policy" = guarded ]]; then touch "$dir/$key"; fi
        echo "DPC golem $policy $key"
        "$golem" actor invoke -L -F json "$actor" increment
    done
    "$golem" actor invoke -L -F json "$actor" value
done
