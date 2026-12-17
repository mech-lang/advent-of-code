# Verifying the matched timing windows

## Public checks

From the repository root on branch `2026`, use Python 3.11 or later.

```sh
python3 -B concise/test_launch.py
python3 -B concise/test_windows.py
python3 -B concise/window_report.py
```

The [collection plan](https://github.com/mech-lang/advent-of-code/blob/6200257e3574da75511bdbbb5a19e7eb3b81f05f/concise/windows/PLAN.md) and [schedule](../window_study.py) were published before timing. The [report](../window_report.py) regenerates all 320 visits using the [previous trial](../launch/README.md), the [current manifest](builds.json), recorded solver hashes, fixture digests and system identifiers. It verifies exact preflights, ordered event identities, cases, positive integer times, complete output digests, the stream digest and all five regenerated measurement tables. The four files named `samples-0.ndjson` through `samples-3.ndjson` contain the unchanged records in order, four consecutive passes per file. Each includes warmups.

Each visit measures one input and one pair of programs. The left program uses the `08-short` slot, the right program uses `p24`. The corresponding case digests identify the actual executables. The earlier C case retains its internal submission key `08/ednl/c`. New pairings use the slot name `p24` as the internal key. The tests verify every other field, including the executable, source hash, command, input and output. For the controls both slots hold copies of the same program. Look up the programs behind any event like this.

```sh
cd concise
python3 -B - <<'PY'
from window_study import ARCHIVE, plans, pt
name, p = plans(ARCHIVE)[0]
print(name, p['mode'], p['study'], p['layout'], pt.seal(p))
for slot, case in p['cases'].items():
    print(slot, case['lang'], pt.seal(case), case['exe'], case['input'], case['stdout'])
PY
```

A record contains the event (round, day, timing window, position and slot), case digest, elapsed nanoseconds, stdout digest and a hash binding the record to its plan. Hash consistency does not independently attest to machine state, scheduling or execution.

## Private replay on the original Apple Silicon machine

Follow the [earlier replay instructions](../launch/REPLAY.md) to prepare the base trial, private inputs and the [prior host](https://github.com/mech-lang/mech/commit/bc98d2743064b1735a406ef5d2c210c7c998d584). Use the same workspace configuration to build the [new host](https://github.com/mech-lang/mech/commit/2b73aed8c4cba55a3af56f956302f53f8154f8b1). The build requires the pinned Rust toolchains, Cranelift and the original macOS SDK. Use byte-identical images. Keep private data and third-party executables outside Git.

Set `TRIAL` to the base trial, `PRIVATE` to the fixture directory, `BEFORE` to the prior build directory and `OLD_CLI` to the prior compiler binary. Set `M` to the new Mech checkout. From the repository root run the following.

```sh
set -eu
export M
CLI="$M/target/release/mech"
WORK=$(mktemp -d /private/tmp/day8-windows.XXXXXXXX)
python3 -B concise/check.py --work "$WORK/build" --workspace "$M" --mech "$CLI"
python3 -B concise/verify_lines.py "$OLD_CLI" "$CLI" "$WORK/examples"
python3 -B concise/window_study.py "$WORK/trial" --stage "$TRIAL" "$BEFORE" "$WORK/build" "$PRIVATE"
PYTHONPATH=concise python3 -B - "$WORK/trial" "$BEFORE/08-short/solver" "$WORK/build/08-short/solver" <<'PY'
from pathlib import Path
from sys import argv
from launch_text import check
from window_study import plans
check(*map(Path, argv[1:]), visits=plans)
PY
python3 -B concise/window_study.py "$WORK/trial"
python3 -B concise/window_report.py --replay "$WORK/trial" --save
```

Run the reporter without `--replay` to verify the archive. Staging and collection require a separate directory, and the reporter rejects the archive and its subdirectories as replay destinations. The published run identifier is reserved. Giving a copied stream a different identifier also fails because the preflight and timing records bind the original identifier.

These checks catch accidental reuse. A locally generated identifier alone cannot prove fresh execution to an outside party. For that assurance, have an independent observer issue a one-time challenge before collection and retain the resulting stream digest.

The schedule digest pins the two build identities, workloads, expected answers, worker, protocols and seeds. Only the run identifier and the new measurements may vary. Staging checks every private input, expected output, solver and tool. The collector runs each visit in a read-only macOS sandbox with networking disabled. Each event requires the live process path, matching executable before and after, exact stdout, no stderr and a clean exit. Any discrepancy stops the trial. A fresh replay remains in the private directory.
