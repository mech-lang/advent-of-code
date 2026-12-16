# Reproducing the two-day study

## Check the published records

Use Python 3.11 or later from the root of the 2026 branch.

```sh
python3 -B concise/test_focus.py
python3 -B concise/focus_report.py
```

The [verifier](../focus_report.py) regenerates every plan from the [frozen
base](../balanced/plan.json), [new build manifest](builds.json), retained
fixture digests and [panel schedule](../focus_study.py). It checks the
two timing windows, positions, image identities, outputs, positive durations,
order, sample counts and every published comparison and pass. It checks the
separate interrupted prefix against the schedule and recalculates the
[profile medians](profile-summary.csv). The control tests include 210 input
and oracle substitutions covering all 105 distinct inputs, changed builds,
swapped identities, invalid times and incomplete records.

The preflight records contain one exact-output check per program, input
and window. Each subsequent observation contains an event, case digest,
elapsed nanoseconds, output digest and a digest of the preceding fields and
its visit plan. The first four rounds of each visit have negative indices
and do not enter any reported statistic. Hashes support verification of
the retained files. An offline check cannot prove what ran on a historical
machine.

## Inspect an individual observation

For example, use the following to recover the sealed plan and the exact
two case identities for the first visit to the previously lost layout.

```sh
cd concise
python3 -B - <<'PY'
from focus_study import FROZEN, WILSON, pt, validated, visits
for name, plan in visits('extra', validated(FROZEN)):
    if plan['layout'] == WILSON:
        print(name, pt.seal(plan))
        for key, case in plan['cases'].items():
            print(key, pt.seal(case), case['exe'], case['input'], case['stdout'])
        break
PY
```

## Fresh measurements on the same machine

Follow [the original build and fixture instructions](../balanced/REPLAY.md)
for the private baseline. Use the [new compiler](https://github.com/mech-lang/mech/commit/5e55032c12fded16e461f6a33a9eb8586848b061)
with the same offline dependencies, toolchain and build options. The compiler
check used Rust 1.98.0, the pinned prebuilt thin host toolchain, release mode,
Cranelift and the unchanged settings for each solver. The prebuilt hosts
are built as part of the compiler. The [new study](../focus_study.py)
requires exact compiler, program, host and executable hashes.

The commands below expect the following local paths.

* `MECH` points to the new compiler checkout. `PREVIOUS` is the prior CLI binary.
* `TRIAL` is the verified balanced trial directory with 34 images, stdin
  aliases, tools, meter and receipts.
* `PRIVATE` contains the original balanced fixture tree including the four
  daily input sets and original 50 layouts. The other 48 layouts regenerate
  from both audit generator versions. The Day 10 reference recomputes every
  answer before staging. All inputs and expected outputs must match their
  original hashes.
* Run from the Advent root on macOS with the pinned supervisor, system
  libraries and the original machine configuration. The collector uses
  sandbox-exec with a read-only filesystem and denies network access.

```sh
set -eu
WORK=$(mktemp -d /private/tmp/aoc-focus.XXXXXXXX)
CLI="$MECH/target/release/mech"
python3 -B concise/check.py --work "$WORK/build" --workspace "$MECH" --mech "$CLI"
python3 -B day-10/verify-compact.py "$WORK/build/10-short/solver"
python3 -B concise/check_layouts.py --solver "$WORK/build/10-short/solver" --fixtures "$PRIVATE"
python3 -B concise/focus_text.py "$TRIAL/08-short/solver" "$WORK/build/08-short/solver"
python3 -B concise/focus_study.py "$WORK/run" --stage "$TRIAL" "$WORK/build" "$PRIVATE"
python3 -B concise/focus_study.py "$WORK/run"
python3 -B concise/focus_report.py --replay "$WORK/run"
python3 -B concise/focus_profile.py "$MECH" "$PREVIOUS" "$CLI" "$TRIAL" "$WORK/profile"
```

Run the profile separately, after the comparison. It builds the same probe
sources under both compilers, including a temporary copy of the graph
library that returns its initial bound. Their incomplete outputs are checked
for agreement between builds. Only the full solver on the complete input
is scored against the frozen answer. No probe competes against C or Nim.
Keep the working directory private. It contains inputs, answers and
third-party executables.

The first diagnostic attempt stopped because the five isolated regions
shared one expected-output path. The next attempt logged a stale field
in place of each measured output digest, which the profile verifier
rejected. Both attempts were discarded. The published profile refreshes
the expected output per probe and records each actual output digest.
The paired competitions used separate folders per visit and the original
collector throughout.

## Storage interruption

The drive filled while the collector wrote the first attempt at the second
24-layout panel. The [12,492 complete records](interrupted-holdout.ndjson)
are separate from the scored files. All 96 visits of that panel were started
again from the beginning with the same plans. The completed first panel
and the Day 8 comparison remained intact. The restarted run then continued
through both controls, the earlier 50 layouts and the three other daily
layouts. The comparison includes one complete attempt per panel.
