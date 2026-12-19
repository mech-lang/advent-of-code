# Reproduce the checks and development experiments

Use Python 3.14.6 on the M1, from the root of this Advent checkout. Compiler and host prerequisites match the [previous release](../startup/REPLAY.md). The two source revisions are [before](https://github.com/mech-lang/mech/commit/f9c7d1ba7ecc5c5fd968552bd7a85feb51d3c319) and [after](https://github.com/mech-lang/mech/commit/9ce51f1ab7c93fdc9c1952eae0c0a3fc03b76943). Run in a fresh working directory. Keep private inputs outside the checkout.

## Verify the public archive

```sh
set -eu
P="$PWD/concise/word-index/guards"
Q="$P/.."
L="$PWD/concise/host-replay"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$L:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/guard-check.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$ROOT/pilots.csv"
cmp "$P/pilots.csv" "$ROOT/pilots.csv"
for name in calls flags flat guard-pairs imports inline line locality size stack
do
  gzip -dc "$P/screens/$name.csv.gz" > "$ROOT/$name.csv"
  python3 -B "$Q/screen/summarize.py" "$ROOT/$name.csv" > "$ROOT/$name.txt"
  cmp "$P/screens/$name.txt" "$ROOT/$name.txt"
done
for name in caps phases
do
  gzip -dc "$P/screens/$name.csv.gz" > "$ROOT/$name.csv"
  script=$name
  if [ "$name" = caps ]; then script=cap; fi
  python3 -B "$P/tools/$script.py" report "$ROOT/$name.csv" > "$ROOT/$name.txt"
  cmp "$P/screens/$name.txt" "$ROOT/$name.txt"
done
```

The public verifier requires each pilot's exact visits, prior input and answer digests, expected object and executable identity and complete warmup and scored sequences. It checks the raw observations against the matching visit seal. These checks establish consistency of archived observations. They cannot reconstruct historical machine load.

## Build and check

Set NEW to the after checkout and OLD to the before checkout. Generate `$ROOT/bytes` from OLD using the [ordered build recipe](../ordered/REPLAY.md). Keep its prebuilt runtime directory as TEMPLATE. Use separate Cargo targets.

```sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$ROOT/target"
(cd "$NEW" && cargo build --release --config 'profile.release.package.mech-gpu.opt-level=0' --offline --locked --features cranelift_build --bin mech -j1)
python3 -B concise/check.py --work "$ROOT/guard" --workspace "$NEW" --mech "$CARGO_TARGET_DIR/release/mech"
python3 -B "$P/proof_test.py" "$NEW" "$CARGO_TARGET_DIR"
python3 -B "$P/review_check.py" "$AUDIT" "$ROOT/guard"
python3 -B -c 'from pathlib import Path; import sys,private_checks; private_checks.check(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))' "$ROOT/guard" "$PRIVATE/daily" "$P"
```

The last two commands require the prior private reviewer fixtures and full inputs. The reviewer script requires the recorded build manifest. Compare rebuilt compiler and executable digests before timing. Compiler hashes may differ when the absolute build path changes. To run the package tests instead of extracting just the proof, use `cargo test --offline --locked --release -j1 -p mech-gpu --lib --features canonical-native-program-host current_predicates:: -- --test-threads=1` with sufficient temporary space.

## Repeat the direct comparisons

Set TRIAL to the frozen daily collector directory and PRIVATE to the corresponding fixture directory. The host scripts reuse the original runtime template. A reference relink must be byte-identical before variants run. The private sandbox runner uses fresh visit identifiers. The following commands are for a new experiment and write outside the repository.

```sh
cd "$ROOT"
python3 -B "$P/tools/inline.py" bytes "$TEMPLATE" inline stack base heap inline-direct-system inline-pool-direct-system inline-pool-direct inline-pool
python3 -B "$P/tools/guard_compare.py" bytes guard . inline
python3 -B "$P/tools/stack.py" guard "$TEMPLATE" stack stack base local reader buffer reader-buffer reader-buffer-mem
python3 -B "$P/tools/project.py" bytes "$TEMPLATE" projection base local batch local-batch
python3 -B "$P/tools/variants.py" bytes "$TEMPLATE" line line_small base heap copy heap-copy
python3 -B "$L/linker/trial.py" guard-pairs "$PRIVATE/daily/original" base checks > guard-pairs.csv
PILOT="$Q/screen/follow-up/pilot.py"
python3 -B "$PILOT" p2 projection "$TRIAL" "$PRIVATE" 2 base local batch local-batch
python3 -B "$PILOT" p5 inline "$TRIAL" "$PRIVATE" 5 base heap inline-pool-direct
python3 -B "$PILOT" p8 line "$TRIAL" "$PRIVATE" 8 base heap copy heap-copy
python3 -B "$P/tools/guard_pilot.py" g5 guard-pairs "$TRIAL" "$PRIVATE" 5 base checks local pool
mkdir stack-panel
ln -s "$ROOT/guard" stack-panel/bytes
(cd stack-panel && python3 -B "$PILOT" s7 "$ROOT/stack" "$TRIAL" "$PRIVATE" 7 base local reader reader-buffer)
```

All arms execute the submitted Mech program. Each timing includes strict stdout validation outside the timed interval. The development tools produce alternative images only in the private workspace. They are not the production compiler or a replacement for the 352-comparison panel.
