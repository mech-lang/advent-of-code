# Reproducing the scale measurements

## Verify the archive

From the Advent repository root on Python 3.14.6, leave assertions enabled. This recomputes the paired results from all three archives, verifies the independent program oracles and checks the published identities. Private checks use their recorded digests.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/scales"
V=$(mktemp -d /private/tmp/scale.XXXXXXXX)
export PYTHONPATH="$Q/cuts:$Q/dispatch/tools:$Q/stages:$Q/records:$Q/reader:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

## Build and check

Use the [original M1 toolchain](../vector/REPLAY.md) with OLD and NEW pointing to clean Mech checkouts. Compare hashes before attributing a rerun to these binaries. Target directories and cached dependencies can affect identity. The new compiler binary used the production diff before addition of the test-only module. The isolated proof runner imports the actual type, helper and tests. Run the CLI suite separately.

~~~sh
test "$(git -C "$OLD" rev-parse HEAD)" = 6a4960b285771b0b513d89336c6211eac92572c7
test "$(git -C "$NEW" rev-parse HEAD)" = "$(cat "$P/compiler.txt")"
git -C "$NEW" diff --no-color --unified=0 HEAD^ HEAD | cmp - "$P/scale.patch"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
export CARGO_TARGET_DIR="$V/target" CARGO_NET_OFFLINE=true
for arm in stock scale
do
  C="$OLD"
  if test "$arm" = scale; then C="$NEW"; fi
  (cd "$C" && cargo build --release --locked --offline --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/$arm-cli"
  python3 -B concise/check.py --work "$V/$arm" --workspace "$C" --mech "$V/$arm-cli"
done
sh "$P/proof-test.sh" "$NEW" "$V"
(cd "$V" && sh "$Q/vector/build-cli.sh" "$NEW" && ./test-cli --ignored --test-threads=1 public_thin_host_)
python3 -B "$P/probe.py" build "$V" "$V/stock-cli" "$V/scale-cli" "$NEW" "$T/day-08/run.mcfg" > "$V/objects.txt"
cmp "$P/objects.txt" "$V/objects.txt"
cp "$P/public/seed.txt" "$V/public/"
python3 -B "$P/probe.py" check "$V/public" > "$V/public/cases.csv"
cmp "$P/public/cases.csv" "$V/public/cases.csv"
~~~

## Private checks and timing

Use [the private setup](../reader/REPLAY.md) for AUDIT, PRIVATE and TRIAL. Set HOST to the thin-runtime directory in the release build containing the matching host. Always use a new output directory. Avoid other compilers or timing jobs during measurement.

~~~sh
export INPUTS_SHA=3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]);private_checks.check(a,b,a)' "$V/scale" "$PRIVATE/daily" > "$V/scale/private.csv"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]);audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json");audit_cases.run(a,b)' "$AUDIT" "$V/scale" > "$V/scale/additional.txt"
python3 -B "$P/probe.py" bind "$V" "$HOST"
for f in probes.json public/seed.txt public/scale.json public/stock.json scale/builds.json stock/builds.json scale/private.csv scale/additional.txt
do
  cmp "$P/$f" "$V/$f"
done
python3 -B "$P/probe.py" measure "$V/public" > "$V/public/times.csv"
python3 -B "$P/probe.py" profile "$V" "$PRIVATE" > "$V/profile.csv"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 8 stock scale
python3 -B "$P/probe.py" summarize "$V"
python3 -B "$P/probe.py" report "$V/public"
~~~
