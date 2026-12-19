# Reproduce the large-domain check

Use Python 3.14.6 and an Apple M1 with macOS build 26B131 for the original toolchain. Start in the Advent repository. The generated stress cases need no puzzle input. The timing comparisons below are diagnostic.

## Check the archive

```sh
set -eu
P="$PWD/concise/word-index/ordered"
export PYTHONPATH="$P/../host:$P/..:$PWD/concise:$PWD/concise/host-replay"
ROOT=$(mktemp -d /private/tmp/ordered-replay.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$ROOT/summary.txt"
cmp "$P/summary.txt" "$ROOT/summary.txt"
```

The script regenerates all 66 inputs and expected answers, verifies the earlier timeouts, reconstructs the order of the paired runs, checks output and build digests and recomputes the medians. It checks the 48 private results against the [precommitted daily study](../startup/PLAN.md). The public hashes support consistency checks. They cannot by themselves certify execution.

## Build and run

Set NEW to the absolute path of Mech [f9c7d1b](https://github.com/mech-lang/mech/commit/f9c7d1ba7ecc5c5fd968552bd7a85feb51d3c319). Use the [startup toolchains and dependencies](../startup/REPLAY.md). For the before measurements, set BEFORE and PROBES to the built and probes directories produced by that earlier recipe at cac16c2. Keep separate build directories. The scripts require matching executable digests.

```sh
umask 077
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$ROOT/target"
(cd "$NEW" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B concise/check.py --work "$ROOT/built" --workspace "$NEW" --mech "$MECH"
cmp "$P/builds.json" "$ROOT/built/builds.json"
python3 -B "$P/light_test.py" "$NEW" "$CARGO_TARGET_DIR"
python3 -B "$P/../validate.py" "$PWD" "$MECH" "$NEW" "$ROOT/probes" "$ROOT/built" 2026121977 > "$ROOT/check-queries.csv"
cmp "$P/check-queries.csv" "$ROOT/check-queries.csv"
python3 -B "$P/transfer.py" "$ROOT/probes" > "$ROOT/transfer.csv"
cmp "$P/transfer.csv" "$ROOT/transfer.csv"
python3 -B "$P/transfer.py" "$PROBES" --scoped > "$ROOT/before-transfer.csv"
cmp "$P/before-transfer.csv" "$ROOT/before-transfer.csv"
python3 -Bu "$P/stress.py" "$ROOT/built" > "$ROOT/candidate.csv"
python3 -Bu "$P/stress.py" "$ROOT/built" --scoped "$BEFORE" > "$ROOT/paired.csv"
```

The test driver compiles the compiler's actual dense.rs and dense_tests.rs modules with rustc against cached release Cranelift crates. It requires codegen, frontend, jit and module. If the build lacks those crates, use the package test below.

```sh
(cd "$NEW" && cargo test -p mech-gpu --lib --features canonical-native-program-host --offline --locked --release -j1 dense::tests -- --test-threads=1)
```

The independent checks require the December 17 reviewer directory as AUDIT. For the exact input replay set DAILY to the private directory containing original, changed, blind-a and blind-b. These commands validate answers without timing the competitors.

```sh
python3 -B "$P/review_check.py" "$AUDIT" "$ROOT/built" > "$ROOT/additional.txt"
cmp "$P/additional.txt" "$ROOT/additional.txt"
python3 -B "$P/private_checks.py" "$BEFORE" "$DAILY" --scoped > "$ROOT/before-private.csv"
cmp "$P/before-private.csv" "$ROOT/before-private.csv"
python3 -B "$P/private_checks.py" "$ROOT/built" "$DAILY" > "$ROOT/private.csv"
cmp "$P/private.csv" "$ROOT/private.csv"
```
