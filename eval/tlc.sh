#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .tools
jar=$(realpath "${TLA_JAR:-$PWD/.tools/tla2tools.jar}")
for model in DPC Counted; do
  for c in 1 2; do
    run=$(mktemp -d .tools/tlc.XXXXXX)
    sed "s/Capacity = 2/Capacity = $c/" formal/DPC.cfg > "$run/$model.cfg"
    cat "formal/$model.tla" > "$run/$model.tla"
    (cd "$run" && java -Xmx256m -cp "$jar" tlc2.TLC -workers 1 -fp 49 -seed 6278836669851330865 "$model.tla") > "$run/report" || { tail -30 "$run/report"; exit 1; }
    sed -E 's|^Parsing file .*[/]([^/]+\.tla).*|Parsing file \1|' "$run/report" > "results/$model-$c.txt"
    grep -E 'Model checking completed|states generated|depth of the complete' "$run/report"
  done
done
