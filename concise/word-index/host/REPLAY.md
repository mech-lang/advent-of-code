# Reproduce the common-host study

Use macOS 26B131 on the M1 for timing. Use Python 3.14.6 from the Advent checkout root for both verification and collection. Full verification of the public archive requires no private puzzle data or submission code. The second study uses the same stage, collector, report and order estimators as [the index study](../REPLAY.md). It reconstructs its plan from those sealed visits and verifies every build before substituting the new compiler inventory.

## Offline verification

```sh
P="$PWD/concise/word-index/host"
export PYTHONPATH="$PWD/concise:$PWD/concise/host-replay"
(cd "$P/.." && shasum -a 256 -c SHA256SUMS)
(cd "$P" && shasum -a 256 -c pinned.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_host.py"
python3 -B "$P/host_replay.py" check "$P"
python3 -B "$P/host_replay.py" day-one "$P" | cmp - "$P/day-one.csv"
```

The checks require the complete set of old objects, the same 22 peer identities and the exact five small-host executables measured in the preceding screen. Each visit seal includes the executable, input, expected output and protocol identities. The verifier reads warmups as well as scored observations. It compares every generated CSV with the archive. The digest manifest covers the supporting files. A checksum cannot prove a collector ran on a particular computer.

## Build and test

Set NEW to a clean Mech checkout at `38b929d6c65e6bde5f3302c3e591a8d6e6852946`. Provide the same locked dependencies and offline host toolchains as for the [index study](../REPLAY.md). Use absolute paths. AUDIT refers to the December 17 independent review with the original check generators.

```sh
set -eu
umask 077
ROOT=$(mktemp -d /private/tmp/host-qualification.XXXXXXXX)
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$ROOT/target"
(cd "$NEW" && cargo build --release --offline --locked --features cranelift_build --bin mech -j5)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B concise/check.py --work "$ROOT/built" --workspace "$NEW" --mech "$MECH"
cmp "$ROOT/built/builds.json" "$P/builds.json"
python3 -B "$P/review_check.py" "$AUDIT" "$ROOT/built" > "$ROOT/additional.txt"
cmp "$ROOT/additional.txt" "$P/additional.txt"
python3 -B "$P/../validate.py" "$PWD" "$MECH" "$NEW" "$ROOT/probes" "$ROOT/built" 2026121977 > "$ROOT/queries.csv"
cmp "$ROOT/queries.csv" "$P/check-queries.csv"
```

Test the actual host object, using an alternate entry point to exercise private copy, fill and zero symbols. The test does not link a solver. Check both sides of the 16 KiB threshold, misaligned starts, high and negative fill values, zero-length and multi-megabyte transfers. The reference uses volatile stores. Guard pages bound both buffers. The source is read-only.

```sh
OBJ=$(find "$CARGO_TARGET_DIR/release/build" -name thin-small.o -type f | head -1)
test "$(shasum -a 256 "$OBJ" | cut -d ' ' -f1)" = 32096b4dc227d5daa11479223fc32378b53b3ca6c1b586127ed4f5a356d401bd
/usr/bin/cc -std=c11 -Wall -Wextra -Werror -O2 -fno-builtin \
  -Wl,-e,_check_transfers,-dead_strip,-no_exported_symbols \
  "$NEW/tests/thin_transfers.c" "$OBJ" -o "$ROOT/check-transfers"
nm -m "$ROOT/check-transfers" | grep -E '(_bzero|_memcpy|_memset)$'
"$ROOT/check-transfers"
```

The three symbols must be local definitions in the test executable. Compare with [the retained test](guards.txt). The checks are empirical. They are limited to this operating system, ABI and the exercised ranges.

## Fresh private timing

Use the original trial directory TRIAL with the retained executables, reader, meter and protocol, and PRIVATE with the four retained datasets. Do not run the third-party executables directly. The supervisor uses the pinned reader and macOS read-only sandbox. Preserve the output in fresh scratch, including any failed attempts. Only the run ID and observations should change.

```sh
python3 -B "$P/host_replay.py" stage "$ROOT/timing" --build "$ROOT/built" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$P/host_replay.py" run "$ROOT/timing"
python3 -B "$P/host_replay.py" check "$ROOT/timing/results"
python3 -B "$P/host_replay.py" day-one "$ROOT/timing/results" > "$ROOT/day-one.csv"
```

Report the individual and grouped intervals regardless of which favors Mech. The schedule uses the same known inputs and peers as the earlier test. The additional host was selected after exploratory comparisons. The result cannot establish transfer to unseen workloads.

## Additional diagnostics

The controls below were designed after the main results were available. They do not modify a timing or an acceptance rule.

The main-cost driver reuses the preceding study's timer, workload digests, 1,024 mirrored rounds per input and timing boundaries. It checks the prior instrumented executable against its recorded digest. It recompiles a separately instrumented copy of the new host. The two application objects must match their original identities. The driver compares the four paired ratios with a four-way interval correction. The two-program Day 2 study uses the same sandboxed reader as the index study's [host comparison](../screen/README.md). Its correction covers eight input and timing combinations.

```sh
python3 -B "$P/inside.py" "$P/inside.csv" | cmp - "$P/inside-summary.csv"
python3 -B "$P/check_regression.py" | cmp - "$P/regression/results.txt"
```

For private collection use the earlier index compiler's build directory INDEX, the prior instrumented host directory INSTRUMENTED and the six-arm directory LOADER from [the follow-up](../screen/README.md). The main-cost compiler uses the new thin-runtime template next to thin-small.o.

```sh
python3 -B "$P/inside.py" "$ROOT/bracket" "$(dirname "$OBJ")/thin-runtime" "$INSTRUMENTED/01-short/host.o" "$INDEX" "$ROOT/built" "$PRIVATE"
python3 -B "$P/inside.py" "$ROOT/bracket/inside.csv"
mkdir "$ROOT/day2"
(cd "$ROOT/day2" && ln -s "$INDEX" bytes && python3 -B "$P/../screen/follow-up/pilot.py" "$ROOT/day2/pilot" "$LOADER" "$TRIAL" "$PRIVATE" 2 base page)
```
