# Reproduce the full M1 release comparison

## Verify the retained measurements

Run from the Advent repository with Python 3.14.6 and assertions enabled. The public verification uses no solver binaries or private inputs. Use this directory at the results commit. The [premeasurement commit](https://github.com/mech-lang/advent-of-code/commit/6f0800a35f73d293f10b196e29033dcfb89ff87a) pins the successful staging attempt, including tools, data, schedules, decision thresholds and the earlier failed preflight.

~~~sh
set -eu
umask 077
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/renewal"
export PYTHONPATH="$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/release-audit.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
python3 -B "$P/test_release.py" -v
python3 -B "$P/release_panel.py" check "$P"
python3 -B "$P/score.py" > "$ROOT/changes.csv"
cmp "$P/changes.csv" "$ROOT/changes.csv"
python3 -B "$P/tables.py" > "$ROOT/TABLES.md"
cmp "$P/TABLES.md" "$ROOT/TABLES.md"
python3 -B "$P/raw_check.py" > "$ROOT/raw-check.txt"
cmp "$P/raw-check.txt" "$ROOT/raw-check.txt"
~~~

The primary verifier reconstructs all 32 scheduled visits, checks the exact program and output identities, rejects changed event sequences and regenerates all four CSV tables byte for byte. The two report scripts compare all 352 decisions with the [earlier field](../field/README.md). The additional [recount](raw_check.py) uses the same frozen roster. It infers each pair's order from the physical order of raw events, recomputes both sets of rank bounds from binomial coefficients and compares all 2,112 numeric entries with the order table. This is an independent arithmetic check on the same samples. It cannot detect faults shared with the timing tool.

## Rebuild

Use macOS build 26B131 on Apple M1 with the cached Cargo dependencies, Rust 1.98.0 and nightly-2026-03-03 for the prebuilt runtime. Set NEW to a clean Mech checkout at `1608ba0ed354fef168ee3eca4c4b16c9017bffa3`. See the [release checks](../vector/REPLAY.md) for the compiler comparison, public transfer workloads and fresh generated cases.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$ROOT/target"
test "$(git -C "$NEW" rev-parse HEAD)" = 1608ba0ed354fef168ee3eca4c4b16c9017bffa3
(cd "$NEW" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B concise/check.py --work "$ROOT/built" --workspace "$NEW" --mech "$MECH"
cmp "$ROOT/built/builds.json" "$P/builds.json"
git -C "$NEW" diff --numstat 4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445 1608ba0ed354fef168ee3eca4c4b16c9017bffa3 > "$ROOT/lines.tsv"
cmp "$ROOT/lines.tsv" "$P/lines.tsv"
~~~

A different build environment can change the CLI hash. Preserve a different inventory as a separate experiment. Do not overwrite the seals to accept a new build.

## Collect on the original machine

TRIAL must contain the 22 retained solver executables in their declared subdirectories plus the original collection tools. PRIVATE must contain the four daily input and answer trees. Keep both outside Git. The restoration command copies and checks the pinned tools and images into a new directory. It recreates the names that the original programs open as links to /dev/stdin. This recovers the missing filenames responsible for the [failed preflight](initial/preflight.ndjson). It does not change any program bytes.

~~~sh
python3 -B "$P/restore_trial.py" "$TRIAL" "$ROOT/trial"
python3 -B "$P/release_panel.py" stage "$ROOT/timing" --build "$ROOT/built" --trial "$ROOT/trial" --private "$PRIVATE"
~~~

Check for competing compiler or benchmark jobs before launching. Keep the original sandbox and a distinct run ID. Record the schedule and identities before collecting any measurements. Retain failures and incomplete attempts separately.

~~~sh
python3 -B "$P/release_panel.py" run "$ROOT/timing"
python3 -B "$P/release_panel.py" check "$ROOT/timing/results"
python3 -B "$P/raw_check.py" "$ROOT/timing/results"
~~~

The new ID changes the visit digests. Replayed workloads, expected outputs, commands, build hashes, tool identities and orders must match. Real durations may differ. All warmups are retained in the compressed sample stream.
