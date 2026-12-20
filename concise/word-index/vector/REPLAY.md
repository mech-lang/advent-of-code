# Release verification

Use Python 3.14 with assertions enabled, starting at the Advent checkout root. No private data or program execution is needed for this check.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/vector"
V=$(mktemp -d /private/tmp/vector.XXXXXXXX)
export PYTHONPATH="$Q/lifetime:$Q/records:$Q/reader:$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/recomputed.csv"
cmp "$P/comparisons.csv" "$V/recomputed.csv"
cmp "$P/comparisons.csv" "$Q/packs/comparisons.csv"
~~~

[The paired experiment](../packs/REPLAY.md) describes the original collection and the separate validation of both probe streams. The current verifier reconstructs the generated answers and boundary outcomes. It checks the digests of retained outputs. It does not regenerate machine instructions from those digests.

## Build from source

Use the cached offline dependencies and [M1 toolchain](../stages/REPLAY.md). Set OLD and NEW to separate, clean Mech checkouts. Keep the same checkout path when a compiler digest must reproduce. The previous compiler binary is the retained [records build](../records/README.md). Its test-only follow-up 8558b5b268 is the parent of the release change.

~~~sh
git -C "$NEW" diff --no-color --unified=0 8558b5b268 1608ba0ed3 | cmp - "$P/source.patch"
test "$(git -C "$NEW" rev-parse HEAD)" = 1608ba0ed354fef168ee3eca4c4b16c9017bffa3
test "$(git -C "$OLD" rev-parse HEAD)" = 0d2ca63c1192fdfd43a9b8713b89590930e4a6fd
export CARGO_TARGET_DIR="$V/target" RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for arm in scalar release
do
  C="$OLD"
  if test "$arm" = release; then C="$NEW"; fi
  (cd "$C" && cargo build --release --locked --offline --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/$arm-cli"
done
python3 -B concise/check.py --work "$V/release" --mech "$V/release-cli" --workspace "$NEW"
python3 -B "$Q/joins/boundaries.py" build "$V/classifier" "$V/scalar-cli" "$V/release-cli" "$NEW" "$T/day-08/run.mcfg"
python3 -B "$Q/joins/boundaries.py" check "$V/classifier"
python3 -B "$P/oracle.py" "$V/generated" "$V/scalar-cli" "$V/release-cli" "$NEW" "$T/day-08/run.mcfg" "$(cat "$P/seed.txt")"
cmp "$P/generated.csv" "$V/generated/generated.csv"
~~~

The retained runner used `rustc --test` on `tests/canonical_native_build.rs` with `full_compiler` and `cranelift_build` and the release dependency archive `libmech_build-710bc64b586c7b72.rlib`. The supplied [runner recipe](build-cli.sh) requires the matching dependency cache. From the scratch directory, run `sh "$P/build-cli.sh" "$NEW"` then `./test-cli --ignored --test-threads=1 public_thin_host_`. A Cargo rebuild can instead use `cargo test --release --offline --locked --features cranelift_build,full_compiler --test canonical_native_build -- public_thin_host_ --ignored --test-threads=1` from the new checkout. Record the actual test inventory and CLI digest for that build.

## Private checks

Set AUDIT and PRIVATE according to the [private replay instructions](../reader/REPLAY.md). This run used the exact daily inputs and answers from a prior retained panel after checking all four sets against the frozen manifest.

~~~sh
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/release" "$PRIVATE/daily"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/release"
~~~
