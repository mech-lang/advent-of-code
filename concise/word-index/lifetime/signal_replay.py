"""Same signal generator, oracle and schedule with two adjacent host revisions."""
import csv
import errno
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
for name in ("records", "stages", "reader"):
    sys.path.insert(0, str(HERE.parent / name))
import measure, programs
from paired import read, require

# Keep the shared list object used by both modules.
programs.ARMS[:] = ["scanned", "terminal"]
FAULTS = {"bad-input": errno.EBADF, "bad-output": errno.EBADF, "no-reader": errno.EPIPE}


def faults(root):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("program arm exe fault exit stderr".split())
    for arm in programs.ARMS:
        for name, meta in read(root / (arm + ".json")).items():
            exe = root / arm / name
            for fault, number in FAULTS.items():
                read_fd, write_fd = os.pipe()
                os.close(read_fd)
                try:
                    with open(os.devnull, "wb") as bad_in, open(os.devnull, "rb") as bad_out:
                        require(programs.digest(exe.read_bytes()) == meta["exe"], "image before fault")
                        r = subprocess.run([exe], env={}, timeout=10, stderr=subprocess.PIPE,
                            stdin=bad_in if fault == "bad-input" else None,
                            input=None if fault == "bad-input" else b"XYZ\n",
                            stdout={"no-reader": write_fd, "bad-input": subprocess.PIPE,
                                    "bad-output": bad_out}[fault])
                        require(programs.digest(exe.read_bytes()) == meta["exe"], "image after fault")
                finally:
                    os.close(write_fd)
                require(r.returncode == 1 and not r.stdout and
                        r.stderr == (os.strerror(number)+"\n").encode(),
                        str((arm, name, fault, r.returncode, r.stdout, r.stderr)))
                writer.writerow([name, arm, meta["exe"], fault, r.returncode, programs.digest(r.stderr)])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action, destination, *rest = sys.argv[1:]
    root = Path(destination).resolve()
    if action == "build":
        arm, *paths = rest
        require(arm in programs.ARMS and len(paths) == 3, "build arguments")
        programs.build(root, arm, *(Path(p).resolve() for p in paths))
    else:
        require(not rest, "unexpected arguments")
        {"check": programs.check, "faults": faults, "run": measure.run,
         "report": measure.report}[action](root)
