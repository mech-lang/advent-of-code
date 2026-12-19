# Replaying the buffer experiments

From the Advent checkout use Python 3.14 with assertions enabled. These checks require no personal inputs.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/arena"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/arena.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

The verifier checks the old observer failure, pre-timing hashes, oracle outputs, execution order, program identities, timestamps, review inputs and paired samples. The earlier three-arm probe script is preserved at `vector/probes.py`. The top-level script generalizes the same schedule for the four-arm run. The historical `pinned.txt` files refer to the original staging paths. The verifier resolves their names in this archive.

## Rebuild the independent experiment

Use the [Apple Silicon build environment](../stages/REPLAY.md), including the locked nightly runtime dependencies. Set BEFORE to clean compiler revision `79b3f923cba6ab5f1863f4a92e546376506ffe8b` and AFTER to `f0b69383626bb6cf2b8b0cd1871ae70f8e1f025b`. The classifiers use the existing line-output linker adapter. Its directory `08-short` is a staging key. The compiled source is `cuts/direct.mec`.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for build in owned arena
do
  if test "$build" = owned; then export C="$BEFORE"; else export C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/target-$build"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$build"
  python3 -B concise/check.py --work "$V/$build" --mech "$V/compiler-$build" --workspace "$C"
  python3 -B "$P/prepare.py" "$V/compiler-$build" "$C" "$T" "$V/labels-$build"
done
(cd "$AFTER" && cargo test --release --offline --locked --features cranelift_build --test canonical_native_build join -- --ignored --test-threads=1)
HOST=$(find "$V/target-owned/release/build" -type d -name thin-runtime -print | head -1)
cd "$V"
python3 -B "$P/storage.py" labels-owned "$HOST" build
python3 -B "$P/storage.py" labels-owned "$HOST" append extend
for src in build append
do
  if test "$src" = build; then dest=vector; else dest=next; fi
  python3 -B "$P/probes.py" check "$src" > "$src/checks.csv"
  python3 -B "$P/monitor.py" "$V/$src" "$V/$dest"
  python3 -B "$P/probes.py" run "$dest" > "$dest/raw.csv"
  python3 -B "$P/probes.py" report "$dest" > "$dest/summary.csv"
done
cmp labels-arena/08-short/solver append/both/08-short/solver
cmp labels-arena/08-short/solver.project/program.o append/both/08-short/app/program.o
~~~

Use absolute working directories for the builds and keep scratch directories on local storage. The original CLI integration tests were compiled directly with rustc against the release dependencies. The Cargo command exercises the same ignored join tests. The recorded baseline run used the newer tests with the earlier executable. No earlier timings are substituted during fresh collection.

## Private replay

Use the [private replay requirements](../reader/REPLAY.md) for AUDIT, TRIAL and PRIVATE. Preserve any differences in the rebuilt tool identities. These commands use the same schedules on the local input files.

~~~sh
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/arena"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/arena" "$PRIVATE/daily"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 8 owned arena
~~~
