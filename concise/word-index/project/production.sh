#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
idx=$1
compiler=$2
dir=hosts/gpu/src/native_artifact/program/thin
mkdir thin
git -C "$compiler" show "8558b5b2685daa33c22e2afaec169f5c23dd21b7:$dir/word_index.rs" > baseline.rs
git -C "$compiler" show "8558b5b2685daa33c22e2afaec169f5c23dd21b7:$dir/word_index_tests.rs" > word_index_tests.rs
python3 -B "$root/production.py" "$idx"
sed 's/word_index_tests.rs/project_tests.rs/' "$compiler/$dir/word_index.rs" >project.rs
cp "$compiler/$dir/word_index_tests.rs" project_tests.rs
deps="$CARGO_TARGET_DIR/release/deps"
args=(--edition=2024 -C opt-level=2 -L "dependency=$deps")
(cd "$deps" && shasum -a 256 -c "$idx/rlibs.sha256")
while read -r checksum file; do
    lib="${file#lib}"
    args+=(--extern "${lib%%-*}=$deps/$file")
done < "$idx/rlibs.sha256"
rustc "${args[@]}" --test release.rs -o tests
./tests --test-threads=1
rustc "${args[@]}" -C panic=abort release.rs -o bench
shasum -a 256 bench tests release.rs
