# Replay first-result lowering

Use the earlier [thin storage environment](../stages/REPLAY.md) on the Apple M1, including the same Python version. For archive verification, start at the Advent repository root.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/first"
export PYTHONPATH="$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/first-result.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/replay.csv"
cmp "$V/replay.csv" "$P/comparisons.csv"
~~~

This validates workload, program, tools and plan identities, sample schedules, the query outcomes against the generated oracles, all process records and both sets of intervals. It cannot re-execute private data from digests.

## Public transfer cases

Set BEFORE to an unmodified Mech checkout at `0e5e1216667c4b4632ad810e743ac0e449da7aa4` and AFTER to `455c95774795e5007ac629c3270239412be06dde`. Use the same locked offline dependencies. The compiler executable digest can differ across checkout paths. Compare identities before combining any results.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
cp "$Q/reader/peaks.mec" "$V/"
mkdir "$V/signal"
for arm in stream early
do
  if test "$arm" = stream; then export C="$BEFORE"; name=old; else export C="$AFTER"; name=early-test; fi
  export CARGO_TARGET_DIR="$V/build-$arm"
  (cd "$C" && cargo build --offline --locked --release --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$arm"
  python3 -B concise/check.py --work "$V/$arm" --mech "$CARGO_TARGET_DIR/release/mech" --workspace "$C"
  sh "$Q/reader/read_signals.sh" "$arm"
  python3 -B "$P/compile_queries.py" "$V/$name" "$V/compiler-$arm" "$C" "$T/day-01/run.mcfg"
  cp "$V/signal/peaks-$arm" "$V/$name/peaks"
done
python3 -B "$Q/reader/proof_inputs.py" "$C" "$CARGO_TARGET_DIR"
python3 -B "$Q/stages/controls.py" "$V/signal" stream early > "$V/early-controls.ndjson"
python3 -B "$P/cases.py" "$V/old" "$V/early-test" > "$V/query-checks.ndjson"
python3 -B "$P/transfer.py" run "$V" > "$V/times.csv"
python3 -B "$P/transfer.py" report "$V"
~~~

## Original daily workloads

With the private AUDIT, PRIVATE and TRIAL directories from the [earlier instructions](../reader/REPLAY.md), run the following separately from transfer timing.

~~~sh
python3 -B -c 'import audit_cases,sys; from pathlib import Path; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/early"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/early" "$PRIVATE/daily"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 2 stream early
~~~
