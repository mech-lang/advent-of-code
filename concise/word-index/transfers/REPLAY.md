# Replaying direct text output on Apple Silicon

## Verify the saved observations

From the Advent repository with Python 3.14.6, run

```sh
set -eu
Q="$PWD/concise/word-index"
P="$Q/transfers"
L="$PWD/concise/host-replay"
AOC="$PWD"
export PYTHONPATH="$Q/dispatch/tools:$Q/host:$Q:$PWD/concise:$L:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/transfer.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$ROOT/recount.csv"
cmp "$ROOT/recount.csv" "$P/comparisons.csv"
python3 -B "$P/test_admission.py" -v
gzip -dc "$P/screens/digits.csv.gz" > "$ROOT/numeric.csv"
python3 -B "$Q/screen/summarize.py" "$ROOT/numeric.csv" > "$ROOT/numeric.txt"
cmp "$ROOT/numeric.txt" "$P/screens/digits.txt"
```

The verifier checks the daily fixture manifest and exact output digests, test log bindings, source, linked image, host and object identities, execution and visit plans, seals, duration signs, event order, record counts and paired intervals. It checks all three text-command schedules independently of the private data. A digest provides a way to compare a private file with a known record. It cannot recreate the file.

## Compile and check the three changes

Use clean disposable Mech worktrees at `a9d25b9aafdddcc8ae124354e6d9269b99556900` for FRAME, DIRECT and TAIL. Use the revision in [the report](README.md) for TEXTOUT. Set those four variables to absolute paths. Use the release environment from [the frame experiment](../frame/REPLAY.md), with Rust 1.98.0, the pinned nightly and cached dependencies. Each build gets a separate target below. A shared target plus saved copies of the generated runtime and CLI also works. The original development run used a shared target. Allow space for the extra builds.

```sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
(cd "$DIRECT" && python3 -B "$P/direct_policy.py")
(cd "$TAIL" && python3 -B "$P/direct_policy.py" && python3 -B "$P/local_tail.py")
cp "$P/transform.mec" "$ROOT/"
mkdir "$ROOT/streaming"
for variant in frame direct tail textout
do
  case "$variant" in
    frame) checkout="$FRAME" ;;
    direct) checkout="$DIRECT" ;;
    tail) checkout="$TAIL" ;;
    textout) checkout="$TEXTOUT" ;;
  esac
  export CARGO_TARGET_DIR="$ROOT/build-$variant"
  (cd "$checkout" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cli="$CARGO_TARGET_DIR/release/mech"
  python3 -B concise/check.py --work "$ROOT/$variant" --mech "$cli" --workspace "$checkout"
  "$cli" build --backend cranelift --host thin --keep-project --offline --workspace-root "$checkout" \
    --config "$PWD/day-01/run.mcfg" --out "$ROOT/streaming/$variant" "$ROOT/transform.mec"
  find "$CARGO_TARGET_DIR/release/build" -name thin-line_small.o -print
done
(cd "$ROOT" && python3 -B "$P/check_transform.py" streaming/frame streaming/direct streaming/tail streaming/textout)
```

For each build identify the directory holding `thin-line_small.o`. Set FRAME_OUT, DIRECT_OUT, TAIL_OUT and TEXTOUT_OUT to those directories. Confirm the runtime, application and executable hashes before comparing them. A different path can change the CLI digest. Each of the three objects must pass the inaccessible-page tests.

```sh
cd "$ROOT"
for host in "$TAIL_OUT" "$TEXTOUT_OUT"
do
  for name in small frame line_small
  do
    cc -std=c11 -O2 -Wall -Wextra -Werror -fno-builtin \
      -Wl,-e,_check_transfers,-dead_strip,-no_exported_symbols \
      "$TEXTOUT/tests/thin_transfers.c" "$host/thin-$name.o" -o check-transfer
    ./check-transfer
  done
done
python3 -B "$P/transform_trial.py" run streaming > fresh-transform.csv
python3 -B "$P/move_policy.py" build "$DIRECT_OUT/thin-runtime" "$FRAME_OUT/thin-runtime" moves
python3 -B "$P/move_policy.py" run moves > moves/times.csv
python3 -B "$P/move_policy.py" report moves
```

To isolate the host choices, reproduce the `line` and `line-policy` groups in the [guards](../guards/REPLAY.md) and [dispatch](../dispatch/REPLAY.md) instructions under ROOT. For the last group, the buffered variants keep the fallback printer. The typed diagnostic asserts the numeric ABI of every application object and omits mixed output. None of those numerical variants entered the compiler.

```sh
python3 -B "$P/text_arms.py" export text-arms "$DIRECT_OUT/thin-line_small.o"
python3 -B "$P/text_arms.py" run text-arms > text-arms/times.csv
python3 -B "$P/text_arms.py" report text-arms
python3 -B "$P/digits.py" frame "$FRAME_OUT/thin-runtime" digits small base buffered buffered-tight typed typed-tight
```

## Private visits

The private tests require the original reviewer files (AUDIT), daily corpus (PRIVATE) and signed collector (TRIAL). Keep the macOS sandbox enabled. Run from ROOT on a quiet M1 with fresh output directories.

```sh
for variant in direct tail textout
do
  python3 -B -c 'import audit_cases,sys; from pathlib import Path; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$ROOT/$variant"
  python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$ROOT/$variant" "$PRIVATE/daily"
done
python3 -B "$L/linker/trial.py" digits "$PRIVATE/daily/original" \
  base buffered buffered-tight typed typed-tight > fresh-digits.csv
pilot="$Q/dispatch/tools/build_pilot.py"
python3 -B "$pilot" release8 . "$TRIAL" "$PRIVATE" 8 frame direct
python3 -B "$pilot" tail8 . "$TRIAL" "$PRIVATE" 8 frame direct tail
for day in 1 2 3 4 5 11
do
  python3 -B "$pilot" "tail$day" . "$TRIAL" "$PRIVATE" "$day" frame tail
done
```

The collector assigns new run identifiers. The console prints contrasts against the first build in each visit. The archived verifier uses a single larger family, includes the direct versus tail pairing, and retains every warmup. No new 352-comparison field score is computed.
