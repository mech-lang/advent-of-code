# Replay the shared reader experiment

## Verify the archive offline

Start at the root of the Advent checkout with Python 3.14.6. Keep Python assertions enabled.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/reader"
export PYTHONPATH="$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/reader.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

This checks both build records, fixture and expected answer identities, checksums, visit schedules, event counts, measured command identities and paired intervals. For the private correctness checks the records contain hashes. Re-execution requires the original data.

## Reproduce the compiler tests and public signal

The original machine was an Apple M1 with macOS 26B131. Set BEFORE and AFTER to clean Mech checkouts at 8dc4ecfcb6b6789df5086b28154b87fff9f6b647 and 4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445. Use the cached dependencies, Rust 1.98.0 and the pinned runtime nightly from the [release environment](../frame/REPLAY.md). Use two separate targets or retain the first build before rebuilding in a shared target.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
cp "$P/peaks.mec" "$V/"
mkdir "$V/signal"
for arm in textout borrow
do
  if test "$arm" = textout; then export C="$BEFORE"; else export C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/build-$arm"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$arm"
  python3 -B concise/check.py --work "$V/$arm" --mech "$CARGO_TARGET_DIR/release/mech" --workspace "$C"
  sh "$P/read_signals.sh" "$arm"
done
cmp "$P/literal.mec" "$V/literal.mec"
python3 -B "$P/proof_inputs.py" "$AFTER" "$CARGO_TARGET_DIR"
python3 -B "$P/signal_tests.py" "$V/signal" > "$V/signal/checks.ndjson"
python3 -Bu "$P/signal_trial.py" run "$V/signal" > "$V/signal/times.csv"
python3 -B "$P/signal_trial.py" report "$V/signal"
~~~

## Replay the private comparisons

Set AUDIT, PRIVATE and TRIAL to the corresponding original audit cases, four input groups and collector directory described in the [earlier instructions](../transfers/REPLAY.md). Verify build identities first. A new build path can change the compiler hash. Treat differences as new experiments. Keep the tools and original sandbox in place.

~~~sh
cmp "$V/textout/builds.json" "$Q/transfers/textout/builds.json"
cmp "$V/borrow/builds.json" "$P/builds.json"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/borrow"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/borrow" "$PRIVATE/daily"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/borrow2" "$V" "$TRIAL" "$PRIVATE" 2 textout borrow
~~~

Do not publish the private working directory. The archived Day 2 sample stream is losslessly compressed. The fresh run will have its own ID and timings.
