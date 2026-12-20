# Check the archive

Start at the Advent repository root with Python 3.14 and assertions enabled. Replay uses only published hashes, case generators and measurements.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/packs"
V=$(mktemp -d /private/tmp/two-lane.XXXXXXXX)
export PYTHONPATH="$Q/lifetime:$Q/records:$Q/reader:$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_verify.py"
python3 -B "$P/verify.py" > "$V/compared.csv"
cmp "$V/compared.csv" "$P/comparisons.csv"
~~~

The [plan commit](https://github.com/mech-lang/advent-of-code/commit/5587e8a4447469729632416b585ea652e53ec108) fixes the scripts, outputs and build identities. The negative controls challenge the two instrumented streams with wrong arms, positions, inputs, outputs, images and probes, zero intervals, missing records and duplicates. The ordinary process comparison uses the existing [paired verifier](../stages/paired.py).

## Build both configurations

Use a clean separate Mech checkout at the revision below in C, the locked offline dependencies and the [M1 environment](../stages/REPLAY.md). The Cargo override affects the diagnostic compiler build. Application compilation uses the existing Cranelift settings. Compiler hashes can change with the checkout path. Verify the published object and executable identities before claiming an exact reproduction.

~~~sh
test "$(git -C "$C" rev-parse HEAD)" = 8558b5b2685daa33c22e2afaec169f5c23dd21b7
test -z "$(git -C "$C" status --porcelain)"
export CARGO_TARGET_DIR="$V/target" RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
mkdir "$V/packs"
cd "$V/packs"
python3 -B "$P/experiment.py" "$C" > test.patch
shasum -a 256 test.patch | cut -d' ' -f1 | cmp - "$P/patch.sha256"
(cd "$C"
 git apply "$V/packs/test.patch"
 trap 'git apply -R "$V/packs/test.patch"' EXIT
 cargo build --release --config 'profile.release.package.mech-gpu.opt-level=0' --offline --locked --features cranelift_build --bin mech -j1)
cp "$CARGO_TARGET_DIR/release/mech" compiler
python3 -B "$P/build.py" "$PWD" "$C" > images.csv 2> checks.log
grep '^{"day":' checks.log > checks.txt
cmp checks.txt "$P/checks.txt"
cmp images.csv "$P/images.csv"
~~~

## New measurement

Set HOST to the corresponding `release/build/mech-*/out/thin-runtime` directory. PRIVATE and TRIAL are the original [reader study](../reader/REPLAY.md) inputs and tools. When only a retained pilot is available, `python3 -B "$P/restore.py" "$PRIOR/private" "$V/recovered"` creates both under `$V/recovered/private` and `$V/recovered/trial` and checks their identities. Use the Day 8 cuts visit for PRIOR. Keep the private files outside version control.

Run on an idle M1 with no concurrent compilers or paired compression jobs. Run once per fresh directory and preserve all attempts. The pilot validates the input and answer hashes, protocol and executable identities. Keep new samples separate from the original visit.

~~~sh
python3 -B "$P/profile.py" build "$PWD" "$HOST"
cmp probes.json "$P/probes.json"
cmp transfer/ids.json "$P/transfer/ids.json"
cmp transfer/checks.csv "$P/transfer/checks.csv"
python3 -B "$P/profile.py" transfer "$PWD/transfer" > transfer/raw.csv
python3 -B "$P/profile.py" transfer-report "$PWD/transfer" > transfer/summary.csv
python3 -B "$P/profile.py" day "$PWD" "$PRIVATE" > profile.csv
python3 -B "$P/profile.py" report "$PWD" > summary.csv
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$PWD/paired" "$PWD" "$TRIAL" "$PRIVATE" 8 stock packed
~~~
