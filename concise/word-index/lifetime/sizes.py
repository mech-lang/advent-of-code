"""Read Mach-O section sizes from exact, retained executable files."""
import csv
from pathlib import Path
import re
import subprocess
import sys

from signal_replay import programs
from paired import read, require


def sections(exe, digest):
    require(programs.digest(exe.read_bytes()) == digest, "unexpected executable")
    out = subprocess.check_output(["/usr/bin/size", "-m", exe], text=True)
    sizes = [int(re.search(label + r": (\d+)", out)[1]) for label in
             ["Segment __TEXT", "Section __text", "Section __const"]]
    require(programs.digest(exe.read_bytes()) == digest, "executable changed")
    return (digest, exe.stat().st_size, *sizes)


def main(root, examples):
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("name arm exe file_bytes segment_text code constants".split())
    for arm in programs.ARMS:
        app = root / arm
        for k, meta in sorted(read(app / "builds.json")["cases"].items()):
            w.writerow([k, arm, *sections(app / k / "solver", meta["exe"])])
        for k, meta in read(examples / (arm + ".json")).items():
            w.writerow([k, arm, *sections(examples / arm / k, meta["exe"])])


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
