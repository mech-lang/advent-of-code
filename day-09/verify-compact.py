"""Check a built Day 9 compact solver against the examples and search regressions."""

from pathlib import Path
from subprocess import run
import sys


def verify(executable):
    example = Path(__file__).with_name("example.txt").read_bytes()
    cases = [
        ("puzzle example", example, b"290521\n662985\n"),
        ("last legal edge", b"F..7\nL..J\n", b"60060\n78078\n"),
        ("backtrack after first guess", b"##F-7\nF....\n|.7..\nL...J\n", b"113148\n319393\n"),
    ]
    for name, board, expected in cases:
        result = run([executable], input=board, capture_output=True, timeout=10)
        assert (result.returncode, result.stdout, result.stderr) == (0, expected, b""), (name, result)

    disconnected = b"F7#F7\nLJ#LJ\n"
    result = run([executable], input=disconnected, capture_output=True, timeout=10)
    assert result.returncode and not result.stdout, result
    print("Four Day 9 cases passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 verify-compact.py PATH_TO_COMPILED_PROGRAM")
    verify(Path(sys.argv[1]).resolve())
