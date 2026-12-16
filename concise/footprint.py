"""Count entry files and all local imports from the two sealed build inventories."""
import csv
import json
from statistics import median
import sys

from check import ROOT, describe
from parity import RECORDED
from timing import pt, ORIGINAL

HERE = ROOT / "concise"


def sizes(folder, record):
    def read(name, expected):
        saved = folder / "sources" / name
        data = (saved if saved.exists() else ROOT / name).read_bytes()
        pt.require(describe(data) == expected, f"source changed for {name}")
        return data

    b = record["build"]
    entry = read(b["path"], dict(sha256=record["source"], lines=b["loc"]))
    local = [read(k, v) for k, v in b["dependencies"].items() if not k.startswith("mech:std/")]
    lines = [line for text in [entry, *local] for line in text.decode().splitlines() if line.strip()]
    return (b["loc"], len(lines), len(entry), len(entry) + sum(map(len, local)),
            sum(len(line) > 100 for line in lines), max(map(len, lines)))


def inventory(folder, pin):
    plan = json.loads((folder / "plan.json").read_bytes())
    pt.require(pt.seal(plan) == pin, "changed build inventory")
    return plan["cases"]


def main():
    earlier = HERE / "results"
    current = HERE / "paired/second"
    old = inventory(earlier, ORIGINAL)
    new = inventory(current, RECORDED["second"][0])
    rows = []
    for day in range(1, 13):
        key = f"{day:02}-short"
        before = sizes(earlier, old.get(f"{day:02}-audit", old[key]))
        after = sizes(current, new[key])
        rows.append((*before[:4], after[1], *after[3:]))
    pt.require(all(r[0] <= r[1] and r[2] <= r[3] for r in rows), "invalid local count")
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(["day", "old_entry_loc", "old_all_loc", "old_entry_bytes", "old_all_bytes",
                     "current_all_loc", "current_all_bytes", "current_over_100", "current_max_width"])
    for i, row in enumerate(rows, 1):
        output.writerow([i, *row])
    columns = list(zip(*rows))
    output.writerow(["total", *(sum(c) for c in columns[:-1]), ""])
    output.writerow(["median", *(median(c) for c in columns)])


if __name__ == "__main__":
    main()
