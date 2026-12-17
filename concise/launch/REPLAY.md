# Checking the Day 8 launch comparison

## Offline

From the root of the 2026 Advent checkout, use Python 3.11 or newer.

```sh
python3 -B concise/test_launch.py
python3 -B concise/launch_report.py
```

The [schedule](../launch_study.py) identifies each visit by a three-digit folder
number. It fixes both compiler manifests, the previous C image, both windows,
the input hashes, expected output hashes, supervisor and the order of the
visits. Only the run ID and measurements may change in a replay.
The schedule digest omits the run ID. Each observation also binds its visit
including the run ID. The [report](../launch_report.py) validates the published
stream digest, preflights, ordered events, sample values and comparison tables.
Historical records can establish internal consistency. They cannot attest to
the original machine independently.

Each [timing record](samples.ndjson) contains the event, case digest, elapsed
nanoseconds, exact stdout digest and record digest. To inspect a particular
event and its identities, run the following from the repository root.

```sh
cd concise
python3 -B - <<'PY'
from launch_study import ARCHIVE, plans, pt
for name, p in plans(ARCHIVE):
    if name == '000':
        print(name, p['layout'], p['study'], pt.seal(p))
        for key, c in p['cases'].items():
            print(key, pt.seal(c), c['exe'], c['input'], c['stdout'])
PY
```

## Rerun on the original machine

Follow the [prior replay](../focus/REPLAY.md) to prepare the base trial, private
inputs and older build. Use the [previous compiler](https://github.com/mech-lang/mech/commit/5e55032c12fded16e461f6a33a9eb8586848b061)
and [new compiler](https://github.com/mech-lang/mech/commit/bc98d2743064b1735a406ef5d2c210c7c998d584)
with the same native Cranelift configuration and pinned host toolchain. The
hash checks require both retained images or byte-identical rebuilds. Private
inputs, expected answers and third-party executables are excluded from Git.

Set `TRIAL` to the base trial, `PRIVATE` to the private fixtures,
`BEFORE` to the previous twelve-day build directory and `MECH` to the
new compiler checkout. From the Advent repository root, run the following.

```sh
set -eu
WORK=$(mktemp -d /private/tmp/day8-order.XXXXXXXX)
python3 -B concise/check.py --work "$WORK/build" --workspace "$MECH" --mech "$MECH/target/release/mech"
python3 -B concise/launch_study.py "$WORK/trial" --stage "$TRIAL" "$BEFORE" "$WORK/build" "$PRIVATE"
python3 -B concise/launch_text.py "$WORK/trial" "$BEFORE/08-short/solver" "$WORK/build/08-short/solver"
python3 -B concise/launch_layout.py "$WORK/trial" "$BEFORE/08-short/solver" "$WORK/build/08-short/solver"
python3 -B concise/launch_study.py "$WORK/trial"
python3 -B concise/launch_report.py --replay "$WORK/trial" --save
```

Each visit runs in a read-only macOS sandbox with networking disabled.
Staging checks the input and answer before either is handed to a solver.
The collector checks the image before and after each process, checks
the live image path and requires agreement with the entire expected stdout,
empty stderr and successful exit. A mismatch stops the study.
Each window starts a new process.
Both windows use the same executable and input bytes.
Keep the trial directory private.

The [original plan](https://github.com/mech-lang/advent-of-code/blob/505302445bb949ad170237a46b325d37b0739b15/concise/launch/PLAN.md)
was published before collection. The development runs informed the host
choice. The fixed comparison uses all four previously studied inputs.

## Order diagnostics

Use these two checks to regenerate the diagnostic plans and tables offline.

```sh
python3 -B concise/launch_controls.py
python3 -B concise/launch_controls.py --joint
python3 -B concise/launch_plot.py | cmp - concise/launch/joint/order.svg
```

The first control run used eight passes and four pairs. The second run
interleaved the same pairs with the full comparison over 16 passes. Both
runs used the same original input, mirrored schedule, four warmups, 256
rounds per visit and the unmodified collector. The checks include exact
echo output for the two small C programs in this folder. Only the normal
solvers were required to return the puzzle answers. The sign intervals
use separate families of 16 and 20 comparisons. The diagnostics were
designed after the primary study.

To reproduce these with a fresh staged trial, use separate new directories.

```sh
python3 -B concise/launch_controls.py --rerun "$WORK/controls" "$WORK/trial"
python3 -B concise/launch_controls.py --joint --rerun "$WORK/joint" "$WORK/trial"
```

An earlier diagnostic attempt stopped at the first echo program because
it immediately echoed the readiness byte, before the resident window.
The collector rejected that execution correctly. Both echo programs were
changed to wait for EOF. The short diagnostic was restarted from the
beginning. The primary study was already complete at the time. No data
from the interrupted diagnostic entered any table.
