# Verify the M1 Advent follow-up

## Review the public data

Use Python 3.14.6 with assertions enabled from the root of the Advent repository. The archived records contain the cryptographic digests and outcomes. No submitted peer source, private puzzle data, reviewer cases or executables are distributed with them.

~~~sh
set -eu
umask 077
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/field"
export PYTHONPATH="$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/field-audit.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
python3 -B "$P/test_panel.py" -v
python3 -B "$P/panel.py" check "$P"
python3 -B "$P/score.py" > "$ROOT/changes.csv"
cmp "$P/changes.csv" "$ROOT/changes.csv"
python3 -B "$P/tables.py" > "$ROOT/TABLES.md"
cmp "$P/TABLES.md" "$ROOT/TABLES.md"
cmp "$P/builds.json" "$Q/reader/builds.json"
cmp "$P/checks.txt" "$Q/reader/checks.txt"
~~~

The first manifest covers this release and its evidence. The plan manifest was published separately in Advent commit `f4cb4108a5d8c7907c8a1846a87b09dd4d4db7bb` before timing. The report reconstructs the fixed experiment, checks all preflights and samples against it, and verifies all four CSV tables byte for byte. The score comparison checks the status of every order split against its two intervals, then lists every split where either decision was not a win. Both wins and regressions matter.

## Rebuild the commands

Use macOS build 26B131 on Apple M1 with the cached Cargo dependencies, Rust 1.98.0 and nightly-2026-03-03 for the prebuilt runtime. Set NEW to a clean Mech checkout at `4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445`. The [preceding experiment](../reader/REPLAY.md) also describes the isolated optimizer tests, independent controls, and private reference checks.

~~~sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$ROOT/target"
(cd "$NEW" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B concise/check.py --work "$ROOT/built" --workspace "$NEW" --mech "$MECH"
cmp "$ROOT/built/builds.json" "$P/builds.json"
git -C "$NEW" diff --numstat cac16c2ae4401cce88c5377a20296d68a60fa4a1..4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445 > "$ROOT/lines.tsv"
cmp "$ROOT/lines.tsv" "$P/lines.tsv"
~~~

An independent build path may change the CLI hash. A different build inventory describes a different experiment. Do not replace hashes in the plan to make a new build count as an exact replay.

## Collect another run

Set TRIAL to the unchanged private trial containing the approved competing builds and collection tools. Set PRIVATE to the private input and answer tree. Keep both outside Git. Use an unused scratch directory and the original macOS sandbox. Check for competing builds before launch. The run takes 32 visits. The runner saves preflight and process records locally, checks for exact output, compresses the sample log without loss and derives the four CSV files.

~~~sh
python3 -B "$P/panel.py" stage "$ROOT/timing" --build "$ROOT/built" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$P/panel.py" run "$ROOT/timing"
python3 -B "$P/panel.py" check "$ROOT/timing/results"
~~~

A fresh run ID changes the schedule seals. Inputs, expected answers, programs, seeds, relative order, tool digests and timing boundaries must stay fixed. Stage and report both validate the fixture manifest and the inputs and answers for each visit. Retain interrupted runs separately.
