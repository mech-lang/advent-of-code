# Reproducing the focused comparison

## Public verification

Use Python 3.14 with assertions enabled. From the Advent checkout on `codex/thin-guard-reuse`, the following steps validate the published digests and preflight records, recalculate the paired estimates, check negative controls, and independently recount all comparisons. The machine-specific runs below need macOS. The offline check uses the repository and needs no private inputs.

~~~sh
set -eu
umask 077
T="$PWD"
Q="$T/concise/word-index"
P="$Q/reader-pairs"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_focused_pair.py" -v
python3 -B "$P/focused_pair.py" report "$P" | cmp - "$P/results.csv"
python3 -B "$P/audit_pairs.py" "$P" "$T/concise/balanced/inputs.json" | cmp - "$P/recount.txt"
python3 -B "$P/tables.py" "$P" | cmp - "$P/TIMINGS.md"
for i in 1 2 3
do
  python3 -B "$P/screen.py" "$i" report "$P/screen-$i" | cmp - "$P/screen-$i/comparisons.csv"
done
python3 -B "$P/trace_pairs.py" report "$P" | cmp - "$P/trace-summary.csv"
python3 -B "$P/ablate.py" report "$P/attribution" | cmp - "$P/attribution/results.csv"
~~~

The primary verifier reconstructs all schedules using the pinned identities. The independent recount groups observations by physical position, cross-checks output and record digests and recalculates the order statistics from binomial tails. It does not import the scheduler or primary report. The negative controls include substituted inputs, swapped case identities, negated answers, extra output, an altered duration type and missing records.

## Rebuild only the two Mech programs and the controls

Use the same macOS 26B131 M1, cached Cargo dependencies, Apple linker, Rust 1.98.0 and nightly-2026-03-03. Set STOCK and PATCHED to the two Mech checkouts. The release CLI is the one from [bounds](../bounds/REPLAY.md). The compiler change is confined to the Rust templates for the runtime. The Cranelift compiler for the Mech programs is identical. The recipe calls the actual build script for the prebuilt runtime and uses the same [release link commands](../../host-replay/dispatch/host.py) for both versions. The comparison rejects drift from the old CLI, application objects or complete original executables.

~~~sh
test "$(git -C "$STOCK" rev-parse HEAD)" = 29094f7deecd7af8b98452b38b82bd245be01aba
test "$(git -C "$PATCHED" rev-parse HEAD)" = a4147a71539bcce19f9554db243ea6b8fefa9bee
Z=$(mktemp -d /private/tmp/reader-pairs.XXXXXXXX)
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$Z/target"
(cd "$STOCK" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B "$P/build_hosts.py" produce "$STOCK" "$Z/stock"
python3 -B "$P/build_hosts.py" produce "$PATCHED" "$Z/current"
python3 -B "$P/build_hosts.py" prepare "$MECH" "$PATCHED" "$Z/stock" "$Z/current" "$Z/candidate"
cmp "$P/images.json" "$Z/candidate/images.json"
cmp "$P/controls.json" "$Z/candidate/controls.json"
python3 -B "$P/images.py" "$Z/candidate" | cmp - "$P/sizes.csv"
python3 -B "$P/exercise.py" "$Z/candidate" > "$Z/checks.csv"
gzip -dc "$P/checks.csv.gz" | cmp - "$Z/checks.csv"
git -C "$PATCHED" diff --numstat 29094f7dee a4147a7153 | cmp - "$P/lines.tsv"
~~~

The unrelated `fields` program comes from the public CLI regression test. The other control is the [symbol-tier classifier](../cuts/direct.mec). The submitted solutions, shared libraries and application object digests must remain unchanged. Different executable hashes need their own evidence.

## Recollect privately

Use the TRIAL directory with restored aliases from the [release replay](../bounds/REPLAY.md) and the same PRIVATE folder with four daily data trees. TRIAL holds the original collector and meter as well as p01 and p24. No puzzle inputs, answers, external programs or binaries are included in the report. The stage command checks the manifest before every copy is admitted. The collector runs with network and file writes denied, allows only the staged temporary tree under private temporary storage and denies reads under /Users.

~~~sh
python3 -B "$P/focused_pair.py" freeze "$Z/results"
python3 -B "$P/focused_pair.py" stage "$Z/candidate" "$TRIAL" "$PRIVATE" "$Z/trial" "$Z/results"
python3 -B "$P/focused_pair.py" run "$Z/trial" "$Z/results" > "$Z/results/run.log"
python3 -B "$P/focused_pair.py" report "$Z/results" > "$Z/results/results.csv"
python3 -B "$P/audit_pairs.py" "$Z/results" "$T/concise/balanced/inputs.json"
python3 -B "$P/tables.py" "$Z/results" > "$Z/results/TIMINGS.md"
~~~

A new identifier binds the replay's records separately. The schedules retain the same seeds. Launch timing and resident timing measure different invocations of the same executables. Neither difference of medians nor subtraction of resident from launch estimates startup reliably.

## Earlier development screens

The following commands recreate only the historical alternatives. They use private, generated copies of the original host and leave the compiler checkout untouched. The flat and lean versions are diagnostic builds for zero text slots only. The proposed general runtime does not assume zero text slots. The screening harness checks the frozen old build before staging any new runs.

~~~sh
cd "$Z"
cp "$Q/bounds/builds.json" "$Z/candidate/applications/builds.json"
python3 -B "$P/build_screen.py" "$Z/candidate/applications" "$Z/stock/thin-runtime" base split outline both sized cold flat lean scan boundary
for i in 1 2 3
do
  D="$Z/screen-$i"
  python3 -B "$P/screen.py" "$i" prepare "$Z/dev" "$TRIAL" "$PRIVATE" "$D"
  cmp "$D/images.json" "$P/screen-$i/images.json"
  python3 -B "$P/screen.py" "$i" collect "$D" > "$D/comparisons.csv"
done
~~~

## Secondary measurement of the runtime stages

Use the previous [trace wrappers](../stages/stages.c) with llvm-objcopy available. These are separate diagnostic executables. The probes change layout and add timestamp calls. They are excluded from the C comparisons. Use the original input only, with 512 balanced pairs and four warmup pairs in each window.

~~~sh
python3 -B "$P/trace_pairs.py" prepare "$Z/candidate/applications" "$Z/stock/thin-runtime" "$Z/current/thin-runtime" "$PRIVATE" "$Z/diag"
cp "$Z/diag/trace.json" "$Z/results/"
python3 -B "$P/trace_pairs.py" run "$TRIAL" "$Z/diag" > "$Z/traces.csv"
gzip -cn "$Z/traces.csv" > "$Z/results/traces.csv.gz"
python3 -B "$P/trace_pairs.py" report "$Z/results"
~~~

The separate attribution diagnostic takes all four builds from screen 3. It randomizes the starting order, rotates each image through all four positions, and checks the same interval endpoints with a family of 40 stage comparisons.

~~~sh
D="$Z/results/attribution"
mkdir "$D"
python3 -B "$P/ablate.py" prepare "$Z/candidate/applications" "$Z/dev" "$PRIVATE" "$Z/four"
cp "$Z/four/trace.json" "$D/"
python3 -B "$P/ablate.py" run "$TRIAL" "$Z/four" > "$Z/four.csv"
gzip -cn "$Z/four.csv" > "$D/traces.csv.gz"
python3 -B "$P/ablate.py" report "$D"
~~~
