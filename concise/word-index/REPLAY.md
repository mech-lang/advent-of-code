# Checking the December 19 Day 1 compiler experiment

Use the Advent checkout that contains this directory. The two panels share the checked-in [protocol](PLAN.md) and the prior [34-program experiment](../host-replay/README.md). The comparison programs, puzzle input, expected output and private driver stay on the M1. Public records contain hashes and identifiers.

## Verify the archived run

Run from the root of this Advent checkout with Python 3.14.6. The following commands use only public files.

```sh
P="$PWD/concise/word-index"
export PYTHONPATH="$PWD/concise:$PWD/concise/host-replay"
(cd "$P" && shasum -a 256 -c pinned.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_replay.py"
python3 -B "$P/replay.py" check "$P/pairs"
python3 -B "$P/replay.py" check "$P/daily"
python3 -B "$P/index/summary.py" "$P/index/release.csv" | cmp - "$P/index/release-summary.csv"
```

The verifier regenerates the ordered visits from the earlier pinned study. It checks the compiler and solver inventory, schedule seals, preflight records, cases, input and output digests, order balance, positive timings and complete sample sequence. It recomputes all published timing tables byte for byte. A matching digest binds data to a record. It cannot prove which physical machine executed the collector.

The [two-program controls](pairs/pairs.csv) use `left_first` relative to the first named arm. For `ab` the left side is the new compiler. The `mixed` and `grouped` labels describe when timing windows ran. The `group_*` columns in **both** modes use medians of consecutive groups of 32 paired ratios. In [daily/by-order.csv](daily/by-order.csv) count a win only when `outcome` and `group_outcome` both say `win`. A split between them remains unresolved.

## Build and check both versions on the M1

Use separate clean checkouts of mech-lang/mech, the same offline dependencies, Rust 1.98.0 and the same macOS 26B131 host toolchain as the preceding replay. Set `OLD` to the checkout of `e7a33a7b7629dab32670621339d19597a1ddd274` and `NEW` to `d6e66f7ba19a06e3a1c164b174c0d6ede42dd173`. The original review scripts are required only for the 811 additional cases. Set `AUDIT` to that review directory. Use absolute paths throughout.

```sh
umask 077
ROOT=$(mktemp -d /private/tmp/index-qualification.XXXXXXXX)
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
for v in old new
do
    if test "$v" = old; then checkout="$OLD"; else checkout="$NEW"; fi
    export CARGO_TARGET_DIR="$ROOT/target-$v"
    (cd "$checkout" && cargo build --release --offline --locked --features cranelift_build --bin mech -j5)
    python3 -B concise/check.py --work "$ROOT/$v" --workspace "$checkout" --mech "$CARGO_TARGET_DIR/release/mech"
done
cmp "$ROOT/old/builds.json" concise/host-replay/builds.json
cmp "$ROOT/new/builds.json" "$P/daily/builds.json"
python3 -B "$P/review_check.py" "$AUDIT" "$ROOT/new" > "$ROOT/additional.txt"
cmp "$ROOT/additional.txt" "$P/additional.txt"
python3 -B "$P/validate.py" "$PWD" "$CARGO_TARGET_DIR/release/mech" "$NEW" "$ROOT/probes" "$ROOT/new" 2026121977 > "$ROOT/queries.csv"
cmp "$ROOT/queries.csv" "$P/check-queries.csv"
(cd "$NEW" && cargo test -p mech-gpu --lib --features canonical-native-program-host --offline --locked --release -j5 word_index::tests -- --test-threads=1)
mkdir "$ROOT/kernel"
(cd "$ROOT/kernel" && bash "$P/index/build.sh" "$NEW")
python3 -B "$P/index/summary.py" "$ROOT/kernel/release.csv"
```

Check failures before continuing. In particular, a different executable or toolchain digest requires a separately identified experiment. The test build also provides the five Cranelift dependencies in [rlibs.sha256](index/rlibs.sha256). The isolated index harness checks these dependencies and extracts each module from Git. Its two tests exercise the emitter and index selection. It times generated code on unrelated keys. The harness does not include CLI parsing, I/O, ranking or process launch.

## Collect a new timing run

Use the original `TRIAL` directory containing private peer executables and protocol files. Set `PRIVATE` to the retained input root with `daily/<dataset>/input` and `daily/<dataset>/answers`. The supervisor builds a separate private scratch tree and invokes the original reader through macOS sandbox-exec. Run only on a host with those restrictions available. Let all builds finish first.

```sh
for panel in pairs daily
do
    python3 -B "$P/replay.py" "$panel" "$ROOT/$panel" --build "$ROOT/new" --old "$ROOT/old" --trial "$TRIAL" --private "$PRIVATE"
done
for panel in pairs daily
do
    python3 -B "$P/replay.py" run "$ROOT/$panel"
    python3 -B "$P/replay.py" check "$ROOT/$panel/results"
done
```

The supervisor uses a new run ID, preflights all participants and preserves all warmups. Existing raw files cannot be overwritten. Each panel checks its own results. Keep the first attempt and its partial data if execution breaks. The two-program panel has ten variants per visit. An adjustment derived from the controls is never applied to the primary comparison.

## Inspect the preliminary phase diagnostics

```sh
WORK=$(mktemp -d)
for arm in phases same-c same-mech
do
    mkdir "$WORK/$arm"
    cp "$P/controls/$arm/plan.json" "$WORK/$arm/"
    gzip -dc "$P/controls/$arm/events.ndjson.gz" > "$WORK/$arm/events.ndjson"
    python3 -B "$P/controls/phases.py" "$WORK/$arm"
done
python3 -B "$P/controls/profile.py" "$WORK" | cmp - "$P/controls/all-phases.csv"
```

These are earlier single visits using the previous compiler, one for each of the three pairings. The phase columns split an observed total into time through sending input, time to receive the answer and time remaining until completion. Their separate medians need not sum to the median total. The extra timestamps are checked for consistency with the timed window. Their separate integrity depends on the file hashes. The official panels keep the original collector.

## Diagnostic comparison of time spent in main

The two-program controls found different position effects across schedules. To put their size in context, a separate diagnostic relinks each solver object with the existing [instrumented host](../host-replay/startup/build.py). It brackets the same code inside main for both versions, including input and output. It writes the two-clock difference to stderr after that bracket. The old image must recreate the previous diagnostic executable. These binaries have a different timing boundary and extra instrumentation. They cannot enter either scored panel.

This follow-up was designed after the controls reported and before collecting any samples with this script. Use all four workloads, 1,024 rounds on each, four warmups, randomized order reversed in each adjacent round, seed 3177102. Check each answer byte for byte. Compute the paired sign intervals for four ratios. Keep all observations including the external elapsed time as a consistency check. Compare only the inside-main interval across the two instrumented versions. Hardware scheduling and instrumentation mean this gives a sense of scale, with no hard upper bound on the gain possible with another build.

```sh
# Public calculation
python3 -B "$P/main_cost.py" "$P/controls/main.csv" | cmp - "$P/controls/main-summary.csv"

# Private repetition using the instrumented small host from the prior startup experiment
python3 -B "$P/main_cost.py" "$ROOT/main" --collect "$ROOT/old" "$ROOT/new" "$INSTRUMENTED/01-short/host.o" "$PRIVATE"
python3 -B "$P/main_cost.py" "$ROOT/main/main.csv"
```
