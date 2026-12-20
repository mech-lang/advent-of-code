# Replay the bounds experiment

## Verify the recorded comparisons

Use the Advent checkout containing this report, Python 3.14.6 and enabled assertions. The verifier reads the executable hashes, sources, configuration, schedules, observations and answer digests. No private executable is run when checking the archives.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/linear"
V=$(mktemp -d /private/tmp/bounds.XXXXXXXX)
export PYTHONPATH="$Q/stages:$Q/records:$Q/reader:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

## Rebuild both compilers

Use OLD and NEW for the control and proof compiler checkouts respectively. Match the [release toolchain](../vector/REPLAY.md) and cached dependencies on an M1. The paths of working directories can affect compiled identities.

~~~sh
test "$(git -C "$OLD" rev-parse HEAD)" = 9a780581ce05fde80af3b40955c38a17e20ce8a7
test "$(git -C "$NEW" rev-parse HEAD)" = "$(cat "$P/compiler.txt")"
git -C "$NEW" diff --no-color --unified=0 HEAD^ HEAD | cmp - "$P/compiler.patch"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
export CARGO_TARGET_DIR="$V/target" CARGO_NET_OFFLINE=true
for arm in base proof
do
  C="$OLD"
  if test "$arm" = proof; then C="$NEW"; fi
  (cd "$C" && cargo build --release --locked --offline --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/$arm-cli"
  python3 -B concise/check.py --work "$V/$arm" --workspace "$C" --mech "$V/$arm-cli"
  python3 -B "$P/study.py" build "$V/public" "$arm" "$V/$arm-cli" "$NEW" "$T/day-02/run.mcfg"
  for name in ceil interval
  do
    code=0
    "$V/$arm-cli" build --backend cranelift --host thin --keep-project --offline --workspace-root "$NEW" --config "$T/day-02/run.mcfg" --out "$V/$arm-$name" "$P/development/$name.mec" > "$V/$arm-$name.txt" 2>&1 || code=$?
    test "$code" = 1
    cmp "$V/$arm-$name.txt" "$P/development/$arm-$name.txt"
  done
done
(cd "$V" && sh "$Q/vector/build-cli.sh" "$NEW" && ./test-cli --ignored --test-threads=1 public_thin_host_)
python3 -B "$P/study.py" day "$V" > "$V/objects.txt"
cp "$P/public/seed.txt" "$V/public/"
python3 -B "$P/study.py" check "$V/public" > "$V/public/cases.csv"
~~~

## Private comparisons

Set AUDIT, PRIVATE and TRIAL as described in the [private setup](../reader/REPLAY.md). Compare all identities before timing. A new compiler binary can differ if paths or cached build products differ. Preserve any mismatch separately. Keep all fresh observations in a new directory.

~~~sh
export INPUTS_SHA=3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]);private_checks.check(a,b,a)' "$V/proof" "$PRIVATE/daily" > "$V/proof/private.csv"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]);audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json");audit_cases.run(a,b)' "$AUDIT" "$V/proof" > "$V/proof/additional.txt"
for f in objects.txt public/base.json public/proof.json public/cases.csv base/builds.json proof/builds.json proof/private.csv proof/additional.txt
do
  cmp "$V/$f" "$P/$f"
done
python3 -B "$P/study.py" measure "$V/public" > "$V/public/times.csv"
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 2 base proof
python3 -B "$P/study.py" report "$V/public"
~~~
