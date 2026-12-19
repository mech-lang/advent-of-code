# Replay the thin storage change

## Check the archived results

Use the Advent repository root with Python 3.14.6. Keep assertions enabled.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/stages"
L="$T/concise/host-replay"
export V=$(mktemp -d /private/tmp/thin-host.XXXXXXXX)
export PYTHONPATH="$Q/host:$Q:$T/concise:$L:$Q/startup:$Q/ordered:$Q/dispatch/tools"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_checks.py"
python3 -B "$P/verify.py" > "$V/rebuilt.csv"
cmp "$P/comparisons.csv" "$V/rebuilt.csv"
~~~

The verifier regenerates the schedules, workload identity, visit plans, seals, case and image checks, event counts and intervals. It verifies the exact linked images used for each reader control. The earlier launch screens record an image digest before launch and check complete output, with fewer controls than the sealed paired visits. Recalculation checks retained evidence. A new execution on the protected inputs requires the original private case files.

## Build public programs

Use the M1 release environment in [the earlier guide](../frame/REPLAY.md). Set BEFORE and AFTER to separate clean Mech checkouts at `4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445` and `0e5e1216667c4b4632ad810e743ac0e449da7aa4`. A different build path can change the compiler hash. Retain the identities of the new builds.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
mkdir "$V/signal"
cp "$Q/reader/peaks.mec" "$V/"
for arm in borrow stream
do
  if test "$arm" = borrow; then export C="$BEFORE"; else export C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/build-$arm"
  (cd "$C" && cargo build --offline --locked --release --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$arm"
  python3 -B concise/check.py --work "$V/$arm" --mech "$CARGO_TARGET_DIR/release/mech" --workspace "$C"
  sh "$Q/reader/read_signals.sh" "$arm"
done
python3 -B "$P/controls.py" "$V/signal" borrow stream > "$V/controls.ndjson"
python3 -B "$Q/reader/proof_inputs.py" "$C" "$CARGO_TARGET_DIR"
rustc --edition 2024 -Dwarnings --test "$C/tests/thin_storage.rs" -o "$V/heap-test"
rustup run nightly-2026-03-03 rustc --edition 2024 --cfg mech_thin_scoped -Dwarnings -O --test "$C/tests/thin_storage.rs" -o "$V/small-test"
"$V/heap-test"
"$V/small-test"
(cd "$C" && cargo test --release --offline --locked --features cranelift_build --test canonical_native_build public_thin_host_selects_word_storage_by_demand -- --ignored --exact)
~~~

The original run compiled the CLI integration test with rustc against the cached release dependencies and packaged objects, then selected the single named test. Check that exactly one test ran. The Cargo command above builds the same integration test via the workspace.

## Rerun the private and diagnostic experiments

Set AUDIT, TRIAL and PRIVATE as in the [shared reader guide](../reader/REPLAY.md). Set HOST to the baseline build's `release/build/mech-*/out/thin-runtime` directory with the thin object files in its parent. The probes require Apple Silicon macOS, the LLVM object-copy utility and the system linker. They instrument the host solely to measure stages. The Mech application object stays intact. Finish all builds before timing.

~~~sh
cd "$V"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/stream"
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/stream" "$PRIVATE/daily"
python3 -B "$P/trace_build.py" borrow "$HOST" observed 02-short 08-short 01-short
python3 -B "$P/exit_control.py" observed/base exits
python3 -B "$P/reserve.py" borrow "$HOST" sizes small base bare prefix bare-prefix
python3 -B "$P/stream.py" borrow "$HOST" temp
mkdir -p stream-select/base stream-select/stream follow
for name in base stream; do ln -s "$V/temp/$name/02-short" "stream-select/$name/02-short"; done
ln -s "$V/borrow" bytes
ln -s "$V/sizes/base" follow/base
ln -s "$V/sizes/bare" follow/bare
ln -s "$V/temp/stream" follow/stream
python3 -B "$P/trace_run.py" run "$TRIAL" "$PRIVATE/daily/original" observed > raw.csv
python3 -B "$P/trace_run.py" report raw.csv borrow/builds.json > summary.csv
python3 -B "$L/linker/trial.py" exits "$PRIVATE/daily/original" base call libc quick > exits.csv
python3 -B "$L/linker/trial.py" sizes "$PRIVATE/daily/original" base bare prefix bare-prefix > sizes.csv
python3 -B "$L/linker/trial.py" stream-select "$PRIVATE/daily/original" base stream > stream-select.csv
python3 -B "$Q/screen/follow-up/pilot.py" "$V/trial" "$V/follow" "$TRIAL" "$PRIVATE" 2 base bare stream
python3 -B "$Q/dispatch/tools/build_pilot.py" "$V/release" "$V" "$TRIAL" "$PRIVATE" 2 borrow stream
~~~
