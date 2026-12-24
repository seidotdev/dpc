#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .tools
export LEAN_PATH=$(mktemp -d "$PWD/.tools/proof.XXXXXX")
for name in Assembly Core Envelope Bridge; do
  "${LEAN:-lean}" -o "$LEAN_PATH/$name.olean" "formal/$name.lean"
done
