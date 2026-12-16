# How to check the replay

## Offline verification

Use Python 3.11 or newer from the Advent repository root. No downloaded
submissions or puzzle inputs are required to verify the recorded evidence.

```sh
python3 -B concise/field_report.py
python3 -B concise/test_field.py
python3 -B concise/audit_pairs.py | cmp - concise/paired/validation.txt
(cd benchmarks/post-advent && python3 -B -m unittest qualification.test_admission)
```

The [reporter](../field_report.py) checks the frozen manifest, the
[build log](original/checks.txt), the preflight, the plans for all four
Day 10 passes, the order and identity digest of every raw event, its
positive duration, its exact output digest, the complete set of expected
events, and the CSV arithmetic. The log is a record of checks run at
build time. Offline verification cannot repeat a process execution.
The [rejection tests](../test_field.py) also cover forged or missing
records, a substituted image, missing or duplicated layouts and an
altered previously audited answer.

## Rebuilding and generating inputs

The published timings used an Apple M1 running macOS 26B131. Both
solvers on Day 10 may use multiple cores. Use a clean checkout of
[the measured revision](https://github.com/mech-lang/mech/tree/5425a1e623b12153bd51f38e2dcc961c63c92406)
for `MECH_SOURCE`. The [input package and exact peer executables](../paired/README.md#reproduction)
are private. Set `FIXTURES` to this directory on the original host.
The prebuilt host, compiler, settings, system cache and supervisor must
match the ones specified in the archived plan. A rebuild that differs
requires its own evidence.

```sh
set -eu
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
(cd "$MECH_SOURCE" && cargo build --release --offline --locked --features cranelift_build --bin mech -j 5)
MECH="$MECH_SOURCE/target/release/mech"
work=$(mktemp -d /private/tmp/mech-field.XXXXXX)
python3 -B concise/check.py --mech "$MECH" --workspace "$MECH_SOURCE" --work "$work/build"
cmp "$work/build/checks.txt" concise/field/original/checks.txt
python3 -B concise/check_listing.py --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/field/reading/check.csv
python3 -B concise/graph_cases.py --trees --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/field/graph-cases.txt
python3 -B concise/check_anchors.py --squared --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/field/pairs.txt
python3 -B day-10/verify-compact.py "$work/build/10-short/solver"
python3 -B concise/parity.py "$work/build" --fixtures "$FIXTURES" --rounds 2048 --seed 2026121627
python3 -B concise/field_study.py --replay --stage "$work/build/trial" "$work/run"
cmp "$work/run/mazes/inputs.json" concise/field/mazes/inputs.json
cp concise/field_preflight.py "$work/run/changed/"
ln -s "$work/build/trial" "$work/run/original"
```

The replay command admits a different run identifier only. It checks
every other plan field against the original before preparing the
perturbations. Staging and reporting independently check the frozen
input and expected output hashes for all 34 changed cases and all 50
maze layouts, including the eight derived from the compiler revision.
A different input or answer requires a separate study. Each new layout
uses the locked image of the same Nim submission. A separate check
of the Day 10 oracle is available using the auditor's independent
single-region C++ executable. Its SHA-256 and source digest appear in
[the log](projections.txt). The executable and third-party source are
excluded. The [driver](../verify_projections.py) accepts the generated
run directory and the path to that executable.

## Collecting again

Run only on a machine approved for these third-party executables.
The original supervisor required the macOS profile that denies
network access, reads of home directories, and writes except to
`/dev/null`. It verifies the staged executables and their paths in
the running processes. This profile narrows access without offering
the isolation of a dedicated machine.

```sh
set -eu
for trial in original changed
do
  (
    cd "$work/run/$trial"
    if [ "$trial" = changed ]
    then
      sandbox-exec -f case.sb "$(command -v python3)" -B field_preflight.py "$(cat pin)" > preflight.ndjson
    fi
    sandbox-exec -f case.sb "$(command -v python3)" -B collect.py "$(cat pin)" > samples.ndjson
  )
done
(cd "$work/run/mazes" && sandbox-exec -f case.sb "$(command -v python3)" -B run.py > samples.ndjson)
python3 -B concise/field_report.py --replay --save "$work/run"
```

The archive is pinned separately from these fresh trials. The 200 maze
subplans are regenerated deterministically from the archived all-day plan,
[layout digests](mazes/inputs.json) and [block schedule](mazes/schedule.json).
All 50 layouts in each pass use fresh shuffled visit order and mirrored
rounds. The public records contain identifiers, checksums and measurements.
Input text, answer text, private staging directories and peer programs
are excluded.
