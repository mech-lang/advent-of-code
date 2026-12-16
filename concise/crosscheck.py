"""Arithmetic cross-check for the shared-frontier runs, independent of collector code.

Use alongside audit_pairs.py and maze_replay.py for identity and schedule checks.
This file reads only raw observations, the two manifests and the exported CSVs.
"""

from collections import defaultdict
import csv
from functools import lru_cache
import json
from math import sqrt
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def require(ok, context):
    if not ok:
        raise ValueError(context)


@lru_cache(None)
def rank(n, family):
    # Spend at most 1/(40 * family) in each tail. Count equiprobable
    # sign sequences with a recurrence, using integers throughout.
    remaining = (1 << n) // (40 * family)
    i, ways = 0, 1
    while ways <= remaining:
        remaining -= ways
        ways = ways * (n - i) // (i + 1)
        i += 1
    require(i > 0, "insufficient pairs")
    return i


def interval(row, values, family, columns):
    ordered = sorted(values)
    k = rank(len(values), family)
    actual = ordered[k - 1], median(ordered), ordered[-k]
    require(actual == tuple(float(row[col]) for col in columns), (columns, row))
    return actual[-1] < 1


def check(folder, replay):
    with (folder / "comparisons.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    if replay:
        blocks = list(json.loads((folder / "schedule.json").read_bytes()))
        require(len(blocks) == 256, "block count")
        pairs, family = 1024, 112
        expected = {(key.split("-", 1)[1], w, "p28") for key in blocks for w in ("launch", "resident")}
    else:
        cases = json.loads((folder / "plan.json").read_bytes())["cases"]
        codes = {case["key"]: code for code, case in cases.items()}
        pairs, family = 2048, 44
        expected = {(str(c["day"]), w, k) for k, c in cases.items()
                    if c["lang"] != "Mech" for w in ("launch", "resident")}
    require(len(rows) == len(expected) == (16 if replay else 44), "row count")
    series = defaultdict(dict)
    total = measured = 0
    with (folder / "samples.ndjson").open() as stream:
        for record in stream:
            event, _, ns, _, _ = json.loads(record)
            rnd, day, window, _, image = event
            require(type(ns) is int and ns > 0, event)
            if replay:
                # 36 rounds per block and input, two solvers and two windows.
                block, key = blocks[total // (36 * 2 * 2)].split("-", 1)
                require(day == 10, event)
            else:
                key = str(day)
            total += 1
            if rnd < 0:
                continue
            if replay:
                rnd += int(block) * 32
            bucket = series[key, window, image]
            require(rnd not in bucket, event)
            bucket[rnd] = ns
            measured += 1
    require((total, measured) == ((36864, 32768) if replay else (139536, 139264)), "observation count")
    results = defaultdict(list)
    for row in rows:
        key, w = row["layout" if replay else "day"], row["window"]
        ours, peer = ("10-short", "p28") if replay else (f"{int(key):02}-short", codes[row["peer"]])
        expected.remove((key, w, peer))
        a, b = series[key, w, ours], series[key, w, peer]
        require(set(a) == set(b) == set(range(pairs)), "unpaired rounds")
        x, y = median(a.values()), median(b.values())
        require(x == float(row["mech_ns"]) and y == float(row["nim_ns" if replay else "peer_ns"])
                and x / y == float(row["median_ratio"]), row)
        ratios = [a[j] / b[j] for j in range(pairs)]
        results[key, w].append(interval(row, ratios, family, ("low", "paired" if replay else "paired_ratio", "high")))
        mirrored = [sqrt(ratios[j] * ratios[j + 1]) for j in range(0, pairs, 2)]
        if replay:
            interval(row, mirrored, family, ("mirrored_low", "mirrored", "mirrored_high"))
            whole = [median(ratios[j:j+32]) for j in range(0, pairs, 32)]
            interval(row, whole, family, ("block_low", "block_median", "block_high"))
        else:
            interval(row, mirrored, family, ("block_low", "block_paired", "block_high"))
    require(not expected and len(results) == (16 if replay else 24), "incomplete comparisons")
    print(folder.name, measured, "measured,", len(rows), "comparisons,",
          sum(map(all, results.values())), "clear among", len(results), "windows")


if __name__ == "__main__":
    check(HERE / "paired/frontier", False)
    check(HERE / "frontier/replay", True)
