#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
idx=$1
label=$2
shift 2
test ! -e "$label.csv"
mkdir -p thin
python3 -B "$root/index_variants.py" "$idx/release.rs" "$label.rs" "$@"
deps="$CARGO_TARGET_DIR/release/deps"
args=(--edition=2024 -C opt-level=2 -L "dependency=$deps")
(cd "$deps" && shasum -a 256 -c "$idx/rlibs.sha256")
while read -r checksum file; do
    lib="${file#lib}"
    args+=(--extern "${lib%%-*}=$deps/$file")
done < "$idx/rlibs.sha256"
rustc "${args[@]}" -C panic=abort "$label.rs" -o "$label"
./"$label" >"$label.csv"
python3 -B "$idx/summary.py" "$label.csv" >"$label-summary.csv"
