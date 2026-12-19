# Replay streaming comparisons

Check the published records from the Advent repository root using Python 3.14 with assertions enabled. This requires no private inputs.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/records"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/records.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

The verifier checks the plan, generated programs, mapped-array imports, expected streams, partial results and full public schedule. It also checks the retained Advent inputs and outputs by digest, verifies the two sets of twelve build identities and reconstructs the paired Day 2 comparisons. The negative controls mutate the public observations on temporary copies.

## Run the public examples

Use the [Apple Silicon toolchain](../stages/REPLAY.md). Set BEFORE and AFTER to clean Mech worktrees at `f0b69383626bb6cf2b8b0cd1871ae70f8e1f025b` and `0d2ca63c1192fdfd43a9b8713b89590930e4a6fd`. Compare the [planned patch](source.patch) to `git diff --unified=0 --no-color` between those commits. Keep the same working directory for the compiler when comparing binary hashes, or record the changed identities. Each independent signal program uses the same capability configuration file.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for build in arena scanned
do
  if test "$build" = arena; then C="$BEFORE"; else C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/target-$build"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$build"
  python3 -B concise/check.py --work "$V/$build" --mech "$V/compiler-$build" --workspace "$C"
  python3 -B "$P/programs.py" build "$V/examples" "$build" "$V/compiler-$build" "$C" "$T/day-01/run.mcfg"
done
(cd "$AFTER" && cargo test --release --offline --locked --features cranelift_build --test canonical_native_build -- --ignored --test-threads=1 join adjacent)
python3 -B "$P/programs.py" check "$V/examples" > "$V/examples/cases.csv"
python3 -B "$P/measure.py" run "$V/examples" > "$V/examples/times.csv"
python3 -B "$P/measure.py" report "$V/examples" > "$V/examples/summary.csv"
~~~

The original run used the integration test built directly with rustc and the release dependency set and ran its two filters separately. Avoid other builds during timing. Keep fresh observations and the recorded study separate. Timings and RSS can vary across runs.

## Repeat the private comparisons

Set AUDIT, TRIAL and PRIVATE as in the [private replay instructions](../reader/REPLAY.md).

~~~sh
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/scanned"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/scanned" "$PRIVATE/daily"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 2 arena scanned
~~~
