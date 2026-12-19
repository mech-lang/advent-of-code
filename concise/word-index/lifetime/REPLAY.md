# Reproducing the lifetime experiment

## Check the retained study

From this Advent checkout on Python 3.14 with assertions enabled run

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/lifetime"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/lifetime.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c plan.sha256)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$V/comparisons.csv" "$P/comparisons.csv"
~~~

The [pre-measurement plan](https://github.com/mech-lang/advent-of-code/commit/f22dbee448c157eecfec33ca20849e9c55ebd7f5) pins the estimator, negative controls and collector adapter. The verifier checks raw samples against the input and expected-answer digests, program objects, executables, protocol, prescribed order, warmups and measurement counts. It computes two comparisons per input and window from the same rounds. The CLI test transcript and the Mach-O section report are saved observations. Reproducing them from scratch requires a compiler checkout and the actual executables.

## Build the three revisions

Use the [Apple Silicon build environment](../stages/REPLAY.md). Set FIELD and BEFORE to clean Mech worktrees at `4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445` and `0d2ca63c1192fdfd43a9b8713b89590930e4a6fd`. Set AFTER to another clean worktree at BEFORE and run `git -C "$AFTER" apply --unidiff-zero "$P/source.patch"`. When reusing a build, verify all identities against its manifest first. The three labels below correspond to the field, streaming and lifetime revisions respectively.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for build in borrow scanned terminal
do
  case "$build" in
    borrow) C="$FIELD" ;;
    scanned) C="$BEFORE" ;;
    terminal) C="$AFTER" ;;
  esac
  export CARGO_TARGET_DIR="$V/target-$build"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$build"
  python3 -B concise/check.py --work "$V/$build" --mech "$V/compiler-$build" --workspace "$C"
  if test "$build" != borrow
  then
    python3 -B "$P/signal_replay.py" build "$V/examples" "$build" "$V/compiler-$build" "$C" "$T/day-01/run.mcfg"
  fi
done
(cd "$AFTER" && cargo test --release --offline --locked --features cranelift_build --test canonical_native_build public_thin_host_ -- --ignored --test-threads=1)
python3 -B "$P/signal_replay.py" check "$V/examples" > "$V/cases.csv"
python3 -B "$P/signal_replay.py" faults "$V/examples" > "$V/faults.csv"
python3 -B "$P/sizes.py" "$V" "$V/examples" > "$V/sizes.csv"
~~~

The original integration test was compiled directly with rustc using the release dependencies. The Cargo command runs the same test filter. The scan and field controls used the retained builds. The fault checks require Darwin error strings in the C locale. Avoid concurrent builds while timing. Keep the new observations separate if compiler, object or executable identities change.

## Time the public and private workloads

The public workload uses the same program generator and schedule as the [streaming comparison](../records/PLAN.md). The private replay additionally requires AUDIT, TRIAL and PRIVATE as in the [reader instructions](../reader/REPLAY.md). Keep the original sandbox and environment. Staging must use a local directory under `/private/tmp`.

~~~sh
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/terminal"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/terminal" "$PRIVATE/daily"
python3 -B "$P/signal_replay.py" run "$V/examples" > "$V/examples/times.csv"
python3 -B "$P/signal_replay.py" report "$V/examples" > "$V/examples/summary.csv"
for day in 1 2 8
do
  python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/day-$day" "$V" "$TRIAL" "$PRIVATE" "$day" borrow scanned terminal
done
~~~

Use `verify.py` for the final intervals. The collector's immediate diagnostics use the first build as the sole control and a smaller interval family. The report includes both controls and corrects across 48 comparisons.
