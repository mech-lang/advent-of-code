# Replay the independent join changes

Use the Advent repository root and Python 3.14.6 with assertions enabled. The archive includes the measurements and program identities. Personal inputs remain private.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/joins"
export PYTHONPATH="$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/joins.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

This checks the private input and answer digests, previous and current builds, generated classifier answers, the instrumented development schedule, link order experiment and uninstrumented timing records. It recomputes intervals. Replaying a record cannot identify a historical process beyond the evidence it carries.

## Public checks

Use the [thin build environment](../stages/REPLAY.md) on Apple Silicon with the locked dependencies. Set BEFORE to a clean Mech checkout at `455c95774795e5007ac629c3270239412be06dde` and AFTER to the [revision listed in the report](README.md). The integration tests recorded here ran through rustc with the release dependencies and the newly built CLI. The Cargo command below runs the same ignored tests. Keep the compiler identities for the new builds. Checkout paths can affect the compiler hash.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for build in early owned
do
  if test "$build" = early; then export C="$BEFORE"; else export C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/target-$build"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$build"
  python3 -B concise/check.py --work "$V/$build" --mech "$V/compiler-$build" --workspace "$C"
done
(cd "$AFTER" && cargo test --release --offline --locked --features cranelift_build --test canonical_native_build join -- --ignored --test-threads=1)
python3 -B "$P/boundaries.py" build "$V/controls" "$V/compiler-early" "$V/compiler-owned" "$AFTER" "$T/day-08/run.mcfg"
python3 -B "$P/boundaries.py" observe "$V/controls"
cmp "$P/controls/errors.json" "$V/controls/errors.json"
~~~

The prior compiler has four known wrong error messages on the alias form. The `observe` command records all differences, including all exit codes and both streams. The comparison requires exactly the four prior failures and zero failures in the corrected pair. Run `check` in place of `observe` on a new directory to fail on *any* discrepancy, including the old version. For the original rejected compiler, apply the production changes in the candidate excluding the thin runtime fix to the baseline. Its archived mismatch ledger includes twelve errors.

For the classifier probes, use the project directories produced by [the diagnostic compiler experiment](../cuts/REPLAY.md) in a separate directory CUTS with direct and tiers subdirectories. HOST is the baseline build's `release/build/mech-*/out/thin-runtime` directory. CANDIDATE_HOST is its counterpart in the corrected build. The instrumented adapter copies a classifier to a directory called `08-short` for compatibility with the previous link tool. Both the untouched linked classifier and application object must match the classifier digest before the clock probe can run. The workload is generated in `transfer.py`.

~~~sh
# The release timing is a separate follow-up.
for stage in screen
do
  python3 -B "$P/transfer.py" "$stage" pin "$V/$stage" "$CUTS" "$HOST" "$CANDIDATE_HOST"
  python3 -B "$P/transfer.py" "$stage" run "$V/$stage" > "$V/$stage/profile.csv"
  python3 -B "$P/transfer.py" "$stage" report "$V/$stage" > "$V/$stage/profile-summary.csv"
done
~~~

## Private inputs

Use AUDIT, TRIAL and PRIVATE from the [reader instructions](../reader/REPLAY.md). Finish compilation before timing. Preserve fresh measurements separately.

~~~sh
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/owned"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/owned" "$PRIVATE/daily"
python3 -B "$P/layout/layout.py" "$V/early" "$(dirname "$HOST")" "$V/layout"
python3 -B "$T/concise/host-replay/linker/trial.py" "$V/layout" "$PRIVATE/daily/original" base entry imports runtime > "$V/layout/times.csv"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 8 early owned
~~~
