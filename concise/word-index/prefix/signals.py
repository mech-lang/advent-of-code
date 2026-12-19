"""Test fixed and variable records on either side of each capture limit."""
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in ("records", "lifetime", "reader", "stages"):
    sys.path.insert(0, str(HERE.parent / folder))
from signal_replay import FAULTS, faults, measure, programs
from paired import require

programs.ARMS[:] = ["base", "buffer"]
standard = measure.workload
BORDERS = [n+d for n in (8192,16384) for d in (-1,0,1)] + [12288]


def workload():
    yield from standard()
    rng = random.Random(9849917)
    for n in BORDERS:
        # The measurement key is the number of letters, excluding final LF.
        data = rng.randbytes(n-1).translate(bytes(b"ZYX"[i%3] for i in range(256))) + b"\n"
        code, out, err = programs.reference(measure.PROGRAM, data)
        require(len(data) == n and not code and out and not err, "transition input")
        yield (n-1, 0), (data, out)


def schedule():
    keys = [key for key, _ in workload()]
    require(len(keys) == len(set(keys)) == 16, "boundary grid")
    rng = random.Random(1882019)
    for r in range(-4, measure.N, 2):
        for n,w in rng.sample(keys, len(keys)):
            first = rng.sample(programs.ARMS, 2)
            for offset in (0, 1):
                for slot, arm in enumerate(first[::1-2*offset]):
                    yield n,w,r+offset,slot,arm


measure.workload = workload
measure.schedule = schedule

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    mode, dest = sys.argv[1:]
    {"check": programs.check, "faults": faults, "run": measure.run,
     "report": measure.report}[mode](Path(dest).resolve())
