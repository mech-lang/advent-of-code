"""Check Day 11 with backward interval sets over the signed integers."""

import argparse
from pathlib import Path
import re

ITEM = 2026
RULE = re.compile(r"acc = (?:acc \+ ([+-]?\d+)|([+-]?\d+) - acc)(?: if acc ([<>]) ([+-]?\d+))?")


def parse(text):
    for line in text.splitlines():
        if not line.strip():
            continue
        add, subtract, condition, threshold = RULE.fullmatch(" ".join(line.split())).groups()
        sign = 1 if add is not None else -1
        offset = int(add if add is not None else subtract)
        cut = None if condition is None else int(threshold) + (condition == ">")
        yield sign, offset, condition, cut


def push(dst, low, high, condition, cut):
    if condition == "<":
        high = min(high, cut - 1)
    elif condition == ">":
        low = max(low, cut)
    if low <= high:
        dst.append((low, high))


def union(intervals):
    merged = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + 1:
            start, end = merged.pop()
            merged.append((start, max(end, high)))
        else:
            merged.append((low, high))
    return merged


def solve(raw):
    rules = list(parse(raw.decode("utf-8-sig")))
    value = ITEM
    for sign, offset, condition, cut in rules:
        if condition is None or (value < cut if condition == "<" else value >= cut):
            value = sign * value + offset

    valid = [(ITEM, ITEM)]
    for sign, offset, condition, cut in reversed(rules):
        candidates = []
        for lo, hi in valid:
            if condition is not None:
                skip = ">" if condition == "<" else "<"
                push(candidates, lo, hi, skip, cut)
            low, high = (lo - offset, hi - offset) if sign > 0 else (offset - hi, offset - lo)
            push(candidates, low, high, condition, cut)
        valid = union(candidates)
    return value, sum(hi - lo + 1 for lo, hi in valid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(*solve(args.input.read_bytes()), sep="\n")
