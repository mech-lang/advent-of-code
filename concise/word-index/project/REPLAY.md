# Replay ordered key projection

From the Advent checkout root, use Python 3.14 with assertions on. The archived verification needs no private inputs, benchmark executables or network.

~~~sh
set -eu
export T="$PWD"
Q="$T/concise/word-index"
P="$Q/project"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
export V=$(mktemp -d /private/tmp/projection.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/comparisons.csv"
cmp "$P/comparisons.csv" "$V/comparisons.csv"
~~~

This verifies the pinned protocol and artifacts, rebuilds the query inputs and oracle, checks the trace order and digests, validates index sizes and block schedules, and reconstructs the results of the uninstrumented study. Isolated timings have positive block times. The probe report includes subintervals too short to resolve individually. Timing logs alone cannot prove hardware isolation or program identity at execution.

## Rebuild on Apple Silicon

Use BEFORE and AFTER for the clean compiler checkouts at `8558b5b2685daa33c22e2afaec169f5c23dd21b7` and `dd8a865a8a1564c15a459cb8e5fabb51df7c6ff6`. Use the [same toolchain](../stages/REPLAY.md). Both commits should be present in the latter repository. The Rust compiler binary itself can change hash if built under a different path. Preserve distinct records for any such build.

~~~sh
git -C "$AFTER" diff --unified=0 --no-color 8558b5b268 dd8a865a8a | cmp - "$P/source.patch"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
for arm in scanned project
do
  if test "$arm" = scanned; then C="$BEFORE"; else C="$AFTER"; fi
  export CARGO_TARGET_DIR="$V/target-$arm"
  (cd "$C" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
  cp "$CARGO_TARGET_DIR/release/mech" "$V/compiler-$arm"
  python3 -B concise/check.py --work "$V/$arm" --mech "$V/compiler-$arm" --workspace "$C"
done
python3 -B "$P/transfer.py" build "$V/samples" "$V/compiler-scanned" "$V/compiler-project" "$AFTER" "$T/day-01/run.mcfg"
python3 -B "$P/transfer.py" run "$V/samples" "$(cat "$P/seed.txt")" > "$V/independent.csv"
~~~

## Rebuild the isolated measurements

Use the release dependencies from the preceding build. Check [the dependency hashes](../index/rlibs.sha256) and the actual compiler sources. Avoid running compiler tasks during timing. The three commands below measure [exploratory candidates](index_variants.py) and the actual module-data implementation. The exploratory screen uses a process-local constant only within its JIT test. The candidate loads a relocatable symbol.

~~~sh
mkdir "$V/scan" "$V/exact"
(
  cd "$V/scan"
  cp "$BEFORE/hosts/gpu/src/native_artifact/program/thin/word_index.rs" baseline.rs
  cp "$BEFORE/hosts/gpu/src/native_artifact/program/thin/word_index_tests.rs" .
  bash "$P/bench.sh" "$Q/index" screen before bits4 bits8 wide1 wide4 eight1 eight2 eight4
  bash "$P/bench.sh" "$Q/index" density before hybrid8 hybrid16 pairs8 pairs16
)
(
  cd "$V/exact"
  bash "$P/production.sh" "$Q/index" "$AFTER"
  ./bench > raw.csv
  gzip -nc raw.csv > exact.csv.gz
  python3 -B "$P/check_index.py" "$PWD" exact > summary.csv
)
~~~

The tests exercise the emitted code on deterministic inputs. The CSV count includes four warmups in addition to 48 scored blocks in each arm. The first screen used eight arms, the second five, and the final comparison two. Keep the corresponding 19,968, 12,480 and 4,992 raw observations.

## Private data

Use the original AUDIT, TRIAL and PRIVATE directories [described here](../reader/REPLAY.md). STOCK points at the corresponding thin-runtime host directory [used for the probes](../boundaries/README.md). Keep the four original workload and expected-output digests, compilers, host objects, application objects and executables fixed for a direct replay. Verify the two build manifests and traces before measuring. Retain a fresh run identifier, with separate raw files.

~~~sh
cd "$V"
cmp scanned/builds.json "$Q/records/builds.json"
cmp project/builds.json "$P/builds.json"
python3 -B -c 'from pathlib import Path; import audit_cases,sys; a,b=map(Path,sys.argv[1:]); audit_cases.BUILD=audit_cases.pt.file_digest(b/"builds.json"); audit_cases.run(a,b)' "$AUDIT" "$V/project" > additional.txt
python3 -B -c 'from pathlib import Path; import private_checks,sys; a,b=map(Path,sys.argv[1:]); private_checks.check(a,b,a)' "$V/project" "$PRIVATE/daily" > private.csv
python3 -B "$P/trace.py" build diag scanned project "$STOCK"
cmp diag/traces.json "$P/traces.json"
python3 -B "$P/trace.py" run diag "$PRIVATE/daily" > diag/raw.csv
gzip -nc diag/raw.csv > diag/stamps.csv.gz
cp project/builds.json diag/
python3 -B "$P/trace.py" report diag > diagnostics.csv
python3 -Bu "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V" "$TRIAL" "$PRIVATE" 1 scanned project
~~~

The [activity record](activity.txt) describes preflight checks. The [private launch protocol](../dispatch/tools/build_pilot.py) checks and sandboxes both arms. Keep all warmups and timings. The stored files contain digests for private inputs, expected outputs and executable identities.
