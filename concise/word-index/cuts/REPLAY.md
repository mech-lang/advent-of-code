# Replaying the Day 8 scheduling study

Run the archive checks from the Advent repository root with Python 3.14.6 and assertions enabled.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/cuts"
export V=$(mktemp -d /private/tmp/scheduling.XXXXXXXX)
export PYTHONPATH="$Q/stages:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/replay.csv"
cmp "$V/replay.csv" "$P/comparisons.csv"
~~~

This reconstructs the comparison plans, schedules and intervals, validates linked identities against the baseline and profiles, and checks the independent tier oracle digests. Recalculating the recorded evidence does not execute binaries.

## Build the diagnostic variants

Set C to a separate clean Mech checkout at `455c95774795e5007ac629c3270239412be06dde`. Use the locked offline dependencies and M1 environment in the [host guide](../stages/REPLAY.md). The Cargo override changes how the diagnostic compiler itself is built. The generated applications use the original Cranelift configuration. Record fresh compiler hashes for a new build.

~~~sh
export CARGO_TARGET_DIR="$V/target" RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
mkdir "$V/cuts" "$V/early"
cp "$Q/first/builds.json" "$V/early/"
python3 -B "$P/experiment.py" "$C" > "$V/options.patch"
(cd "$C"
 git apply "$V/options.patch"
 trap 'git apply -R "$V/options.patch"' EXIT
 cargo build --release --config 'profile.release.package.mech-gpu.opt-level=0' --offline --locked --features cranelift_build --bin mech -j1)
cp "$CARGO_TARGET_DIR/release/mech" "$V/cuts/compiler"
python3 -B "$P/build.py" "$V/cuts" "$C" > "$V/cuts/images.csv" 2> "$V/cuts/checks.txt"
for name in direct tiers
do
  python3 -B "$P/transfer_cases.py" "$V/$name" "$V/cuts/compiler" "$C" "$T/day-08/run.mcfg" "$P/$name.mec" > "$V/$name.csv"
  cmp "$V/$name.csv" "$P/$name.csv"
done
~~~

## Private workloads and diagnostic probes

Use TRIAL and PRIVATE from the [reader replay](../reader/REPLAY.md). HOST points to the matching release build's `release/build/mech-*/out/thin-runtime` with prebuilt host objects in its parent. Binding requires the same uninstrumented solver and object digests. Keep timings from a new visit separate.

~~~sh
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/cuts/visit" "$V/cuts" "$TRIAL" "$PRIVATE" 8 stock select lane pair split halves
python3 -B "$P/trace_positions.py" bind "$V/cuts" "$HOST"
python3 -B "$P/trace_positions.py" run "$V/cuts" "$PRIVATE" > "$V/cuts/profile.csv"
python3 -B "$P/trace_positions.py" report "$V/cuts" > "$V/cuts/profile-summary.csv"
~~~
