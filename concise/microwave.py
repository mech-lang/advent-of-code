"""Compare a Day 5 executable to a direct search with unrestricted Python integers."""
import argparse
from pathlib import Path
import runpy
import subprocess

from check import QUAL, sha


EXTRA = [
    "73 *19 5 7->89", "1234 *2 /123 1->8", "9999 13->5 /7",
    "9 *9 /2 1->9 oct bksp", "0->8 /3", "8 9 5->3 bksp oct",
    "*12 1->7 8 /8", "12->22 2 3 5 /7", "9 *0 /99 9->0 8->1", "12 3 02 4",
    "1 9 *5 /7", "1 9 *4 /7", "1 9 *10 /7", "1 9 *11 /7",
    "1 *9999 /7", "1 *10000 /7", "1 0 2 3 4 5 6 7 8 9", "oct bksp", "",
]


def press(n, key):
    if key.startswith("*"):
        return n * int(key[1:])
    if key.startswith("/"):
        return n // int(key[1:])
    if key == "oct":
        return int(format(n, "o"))
    if key == "bksp":
        return n // 10
    if "->" in key:
        return int(str(n).replace(*key.split("->")))
    return int(str(n) + key)


def answers(keys):
    values = {0}
    for _ in range(3):
        values |= {press(n, k) for n in values for k in keys}
    seen, todo = {0}, {0}
    while todo:
        todo = {v for n in todo for k in keys if (v := press(n, k)) < 10000} - seen
        seen |= todo
    return f"{sum(values)}\n{sum(seen)}\n".encode()


def check(exe):
    digest = sha(exe.read_bytes())
    suite = runpy.run_path(str(QUAL / "seven-days/check.py"))
    suite["run"](exe, 5, suite["microwave"], 100)
    for entry in EXTRA:
        keys = entry.split()
        data = " ".join(f"[{key}]" for key in keys) + "\n"
        result = subprocess.run([exe], input=data.encode(), timeout=5, capture_output=True, check=True)
        expected = answers(keys)
        if result.stderr or result.stdout != expected:
            raise ValueError((entry, result.stdout, result.stderr, expected))
    if digest != sha(exe.read_bytes()):
        raise ValueError("Day 5 executable changed")
    print(len(EXTRA), "additional button sets passed", digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=lambda p: Path(p).resolve())
    check(parser.parse_args().solver)
