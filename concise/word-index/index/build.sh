#!/bin/bash
# Run from an empty scratch directory with CARGO_TARGET_DIR from the release build.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
compiler="$1"
before=e7a33a7b7629dab32670621339d19597a1ddd274
after=d6e66f7ba19a06e3a1c164b174c0d6ede42dd173
dir=hosts/gpu/src/native_artifact/program/thin
mkdir thin
git -C "$compiler" show "$before:$dir/word_index.rs" > word_index.rs
git -C "$compiler" show "$before:$dir/word_index_tests.rs" > word_index_tests.rs
git -C "$compiler" show "$after:$dir/word_index.rs" | sed 's/word_index_tests.rs/final_tests.rs/' > final.rs
git -C "$compiler" show "$after:$dir/word_index_tests.rs" > final_tests.rs
cp "$root/release.rs" .
deps="$CARGO_TARGET_DIR/release/deps"
args=(--edition=2024 -C opt-level=2 -L "dependency=$deps")
# The crate-test profile and the CLI profile can leave multiple rlibs.
# Preserve the exact five used for the isolated JIT experiment.
(cd "$deps" && shasum -a 256 -c "$root/rlibs.sha256")
while read -r checksum file; do
    lib="${file#lib}"
    args+=(--extern "${lib%%-*}=$deps/$file")
done < "$root/rlibs.sha256"
rustc "${args[@]}" --test release.rs -o unit-test
./unit-test revised::tests --test-threads=1
rustc "${args[@]}" -C panic=abort release.rs -o release
./release > release.csv
