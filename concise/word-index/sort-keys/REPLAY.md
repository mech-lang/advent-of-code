# Replay and inspection

Use Python 3.14 with assertions. From the Advent repository root, check the archived rows without executing a solver.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/sort-keys"
V=$(mktemp -d /private/tmp/ordered.XXXXXXXX)
export PYTHONPATH="$Q/stages:$Q/records:$Q/reader:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/recount.csv"
cmp "$P/comparisons.csv" "$V/recount.csv"
~~~

This reconstructs the public inputs and expected streams, validates the case and CLI inventories and recomputes the public and private paired intervals. The private checks use recorded digests. Running the private binaries again requires the original files.

## Build and check

Use the same Apple M1 toolchain as [the prior release](../vector/REPLAY.md), with clean compiler checkouts in OLD and NEW. The target path, working directory and cached dependencies can affect executable identity. Compare digests before attributing a rerun to the same builds. The compiler patch contains the entire change including tests.

~~~sh
test "$(git -C "$OLD" rev-parse HEAD)" = 1608ba0ed354fef168ee3eca4c4b16c9017bffa3
git -C "$NEW" diff --no-color --unified=0 "$(cat "$P/compiler.txt")^" "$(cat "$P/compiler.txt")" | cmp - "$P/source.patch"
test "$(git -C "$NEW" rev-parse HEAD)" = "$(cat "$P/compiler.txt")"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
export CARGO_TARGET_DIR="$V/target" CARGO_NET_OFFLINE=true
for arm in base keys
do
  C="$OLD"
  if test "$arm" = keys; then C="$NEW"; fi
  (cd "$C" && cargo build --release --locked --offline --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/$arm-cli"
  python3 -B concise/check.py --work "$V/$arm" --mech "$V/$arm-cli" --workspace "$C"
done
(cd "$NEW" && cargo test -p mech-gpu --lib --features canonical-native-program-host --offline --locked --release -j1 sort_keys::)
(cd "$V" && sh "$Q/vector/build-cli.sh" "$NEW" && ./test-cli --ignored --test-threads=1 public_thin_host_)
python3 -B "$P/study.py" build "$V/public" "$V/base-cli" "$V/keys-cli" "$NEW" "$T/day-01/run.mcfg"
cp "$P/seed.txt" "$V/public/"
python3 -B "$P/study.py" check "$V/public" > "$V/public/cases.csv"
cmp "$V/public/cases.csv" "$P/cases.csv"
~~~

## Timing

Keep fresh runs in a new directory. The Day 1 pilot requires the pinned trial tools in TRIAL, private inputs in PRIVATE, and the [original verification setup](../reader/REPLAY.md). Run the checks in [vector](../vector/REPLAY.md) for both builds. Wait for concurrent compilation or other benchmark work to finish.

~~~sh
python3 -B "$P/study.py" measure "$V/public" > "$V/public/times.csv"
python3 -B "$P/study.py" report "$V/public"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 1 base keys
~~~

## Test build record

The filtered Cargo test build shown above was stopped while compiling mech-math with 1.1 GiB free. The [interrupted log](interrupted.txt) substitutes NEW, HOME and SCRATCH for local roots. To run the same three unit tests without compiling the workspace's dev dependencies, use the cached engine rlib matching [engine-hash.txt](engine-hash.txt). The [isolated driver](light.py) copies the original type declarations and imports the actual sort pass and its unit tests. It passed all three. The CLI integration runner was built against the release dependencies before launching the separate Cargo test build.

~~~sh
python3 -B "$P/light.py" "$NEW" "$CARGO_TARGET_DIR/release/deps/libmech_engine-2796f78e2146647b.rlib"
~~~
