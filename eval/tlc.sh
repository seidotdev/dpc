#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
jar=${TLA_JAR:-"$PWD/.tools/tla2tools.jar"}
for c in 1 2; do
  run=$(mktemp -d .tools/tlc.XXXXXX)
  sed "s/Capacity = 2/Capacity = $c/" formal/DPC.cfg > "$run/DPC.cfg"
  cat formal/DPC.tla > "$run/DPC.tla"
  (cd "$run" && java -Xmx256m -cp "$jar" tlc2.TLC -workers 1 -fp 49 -seed 6278836669851330865 DPC.tla) > "$run/report"
  grep -E 'TLC2 Version|Model checking completed|states generated|depth of the complete' "$run/report" > "results/tlc-$c.txt"
done
