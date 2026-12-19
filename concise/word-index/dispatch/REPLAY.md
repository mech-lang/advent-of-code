# Replaying the development trials

## Public checks

From the Advent repository, run the following with Python 3.14.6.

```sh
set -eu
Q="$PWD/concise/word-index"
P="$Q/dispatch"
L="$PWD/concise/host-replay"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$L:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/dispatch.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$ROOT/comparisons.csv"
cmp "$P/comparisons.csv" "$ROOT/comparisons.csv"
for trial in call-screen line-policy residency
do
  gzip -dc "$P/screens/$trial.csv.gz" > "$ROOT/$trial.csv"
  python3 -B "$Q/screen/summarize.py" "$ROOT/$trial.csv" > "$ROOT/$trial.txt"
  cmp "$P/screens/$trial.txt" "$ROOT/$trial.txt"
done
```

The verifier checks each screen's workload, image and trial coverage. It verifies each follow-up's visit seals, object, host, application, inputs, expected answers, schedule and raw samples. The controls in the other columns are Mech binaries. The estimates exclude four warmups in each visit. A public replay can check internal consistency. It cannot retest private inputs from hashes alone.

## Rebuild on the M1

Follow [the baseline build](../frame/REPLAY.md) to create `$ROOT/frame` and save its `thin-runtime` path in FRAME_HOST before building diagnostic compilers. Keep the neighboring prebuilt object files. The two experiments below use separate clean disposable checkouts of Mech at `a9d25b9aafdddcc8ae124354e6d9269b99556900`. Set NEAR and LANES to their absolute paths. Only these checkouts receive diagnostic patches. The application backend remains Cranelift. Rust optimization level 0 applies only to the compiler's mech-gpu crate in these diagnostic builds.

```sh
export CARGO_TARGET_DIR="$ROOT/target"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for arm in near lanes
do
  if [ "$arm" = near ]
  then
    checkout=$NEAR
    change=local_calls.py
  else
    checkout=$LANES
    change=gather_pilot.py
  fi
  (cd "$checkout" && python3 -B "$P/tools/$change" &&
    cargo build --release --config 'profile.release.package.mech-gpu.opt-level=0' \
      --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$ROOT/compiler-$arm"
  python3 -B concise/check.py --work "$ROOT/$arm" --workspace "$checkout" \
    --mech "$ROOT/compiler-$arm"
done
python3 -B "$P/tools/gather_build.py" "$ROOT" "$LANES" > "$ROOT/gather.csv"
cmp "$P/gather.csv" "$ROOT/gather.csv"
```

The default variant in the gather experiment must reproduce the previous Day 8 executable byte for byte. The additional variants use ENV settings from `gather_build.py` to vary just the interleave count or alignment. The [40 cases per variant](generated.txt) use the independent generator in the qualification suite. For the static call count, run `otool -tv` on the application object under each build's `NN-short/solver.project/program.o` and count `blr` instructions.

## Repeat the host experiments

Use the pre-frame host tree matching [the earlier screen](../guards/REPLAY.md) for OLD_HOST and the matching `$ROOT/bytes` build. Its Day 8 application and host are identical to the baseline. PREPARED_HOST below is the separate, untouched FRAME_HOST tree built using the baseline instructions. Do not use a modified host tree left by a different experiment.

```sh
cd "$ROOT"
python3 -B "$P/tools/size.py" bytes "$OLD_HOST" line-policy line_small \
  base heap-copy-smaller heap-copy-speed heap-copy-normal heap-copy-compact heap-copy-cold heap-speed
python3 -B "$P/tools/residency.py" frame "$PREPARED_HOST" residency small \
  base cursor prefix rank cursor-rank
```

The routines assert each baseline relink is identical. The local prebuilt host paths and the compiler binary can differ if you move the checkout. Check the final host, application and executable digests against the published records before interpreting differences.

## Repeat the private timing visits

PRIVATE contains the retained daily files. TRIAL contains the original signed collector. The following commands use the same macOS read-only sandbox and check exact stdout. Use a quiet machine and fresh output paths.

```sh
cd "$ROOT"
mkdir -p call-screen/base call-screen/near
for image in frame/*-short
do
  name=$(basename "$image")
  ln -s "$ROOT/$image" "call-screen/base/$name"
  ln -s "$ROOT/near/$name" "call-screen/near/$name"
done
python3 -B "$L/linker/trial.py" call-screen "$PRIVATE/daily/original" base near > fresh-calls.csv
python3 -B "$L/linker/trial.py" line-policy "$PRIVATE/daily/original" \
  base heap-copy-smaller heap-copy-speed heap-copy-normal heap-copy-compact heap-copy-cold heap-speed > fresh-policy.csv
python3 -B "$L/linker/trial.py" residency "$PRIVATE/daily/original" \
  base cursor prefix rank cursor-rank > fresh-residency.csv
for day in 1 2 8
do
  python3 -B "$P/tools/build_pilot.py" "calls$day" . "$TRIAL" "$PRIVATE" "$day" frame near
done
python3 -B "$P/tools/build_pilot.py" gather8 . "$TRIAL" "$PRIVATE" 8 frame scalar twowide octet row page
PILOT="$Q/screen/follow-up/pilot.py"
python3 -B "$PILOT" policy8 line-policy "$TRIAL" "$PRIVATE" 8 base heap-copy-smaller heap-copy-speed heap-copy-cold
python3 -B "$PILOT" location2 residency "$TRIAL" "$PRIVATE" 2 base cursor prefix
```

Fresh timing IDs and observations will differ. The direct-call CLI summary uses eight comparisons per invocation. The published combined verification uses 24 for the three days. None of these commands updates a scored result.
