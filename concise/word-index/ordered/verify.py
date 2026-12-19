"""Reconstruct the generated workloads and recompute diagnostic summaries."""
import csv
import json
from random import Random
from statistics import median
from pathlib import Path
from private_checks import plans
from stress import inputs, SEED, digest

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def builds(where):
    return json.loads((HERE / where / "builds.json").read_bytes())["cases"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    scoped, new = builds("../startup"), builds(".")
    require(new.keys() == scoped.keys() and len(new) == 12, "inventory")
    for key, original in scoped.items():
        current = new[key]
        for field in original.keys() - {"exe", "obj", "object_sha256"}:
            require(current[field] == original[field], (key, field))
        require(current["obj"] == current["object_sha256"], "object")
    print("Different objects", sorted(k for k in new if new[k]["obj"] != scoped[k]["obj"]))
    print("Different executables", sorted(k for k in new if new[k]["exe"] != scoped[k]["exe"]))
    after, before, old = [b["01-short"]["exe"] for b in (new, scoped, builds("../host"))]
    require(len({after, before, old}) == 3, "aliased builds")
    workload = {}
    for n, bound, size, raw, answer in inputs():
        workload[n, bound] = dict(seed=str(SEED), count=str(n), spread=str(bound),
                                  unique=str(size), bytes=str(len(raw)),
                                  input=digest(raw), expected=digest(answer))
    require(len(workload) == 66, "case count")

    def verify(name, schedule):
        rows = read(name)
        for r, (case, image, limit, timed_out) in zip(rows, schedule, strict=True):
            ref = dict(workload[case])
            if image is None:
                del ref["unique"]
            else:
                ref.update(image=image, timeout=str(limit), result="timeout" if timed_out else "completed")
                require(int(r["ns"]) > 0, (name, case, "invalid time"))
                if timed_out:
                    require(int(r["ns"]) >= limit * 10**9, "early timeout")
                ref["ns"] = r["ns"]
            ref["output"] = "" if timed_out else ref["expected"]
            require(r == ref, (name, case, "invalid run"))
        return rows

    verify("spill", [(k, None, None, False) for k in list(workload)[:-1]])
    candidate = verify("candidate", [(k, after, 30, False) for k in workload])
    sizes = (16385, 65536, 1000000)
    for label, image in (("old", old), ("new", before)):
        verify("wide-" + label, [((n, 999983), image, 30, n == sizes[-1]) for n in sizes])
    extended = verify("wide-extended", [((sizes[-1], 999983), before, 600, False)])
    schedule, order, rng = [], [after, before], Random(8149326)
    for n in sizes[:2]:
        for _ in range(5):
            rng.shuffle(order)
            schedule.extend(((n, 999983), image, 30, False) for image in order)
    paired = verify("paired", schedule)
    for n in sizes[:2]:
        times = [median(int(r["ns"]) for r in paired if r["image"] == image
                        and int(r["count"]) == n) for image in (before, after)]
        print(n, "median ns before, after", *times)
    print(1000000, "single runs ns before, after", extended[0]["ns"], candidate[-1]["ns"])
    print("Generated candidate answers", len(candidate))
    previous = read("before-transfer")
    current = read("transfer")
    for label, sample, prefix in [("old", previous, "../startup/"), ("new", current, "")]:
        queries = read(prefix + "check-queries")
        images = {row["program"]:row["exe"] for row in queries}
        require(len(queries) == 640 and all(row["expected"] == row["received"] for row in queries),
                (label, "indexing"))
        require(len(sample) == 200 and len({(r["program"], r["case"]) for r in sample}) == 200,
                (label, "transfer coverage"))
        for r in sample:
            require(r["expected"] == r["output"] and r["image"] == images[r["program"]],
                    (label, "transfer result"))
    for a, b in zip(previous, current, strict=True):
        require(dict(a, image=b["image"]) == b, "different query")
    print("Extra query answers per build", len(current))
    checks = read("private")
    seen = {(r["dataset"], r["key"]) for r in checks}
    require(len(seen) == len(checks) == 48, "panel size")
    require(seen == {(d, k) for d in ("original", "changed", "blind-a", "blind-b")
                     for k in new}, "panel inventory")
    pinned = plans()
    for row, previous in zip(checks, read("before-private"), strict=True):
        require(dict(row, image=scoped[row["key"]]["exe"]) == previous, "before result")
        saved = pinned[row["dataset"]][row["key"]]
        require(row["input"] == saved["input"] and row["expected"] == saved["stdout"],
                "different input or answer")
        require(row["image"] == new[row["key"]]["exe"] and row["expected"] == row["output"],
                "private result")
    print("Panel answers", len(checks))


if __name__ == "__main__":
    main()
