"""Publish the checked M1 exports. Keep raw program medians separate from paired tests."""
import csv
import hashlib
import json
from itertools import product
from math import isfinite

REVISION = "ddc653e5d11898d9f723b2b0b4177eb37bff5eee"
# Public artifacts at REVISION. Verify the raw records with bounds/REPLAY.md.
PINS = {
    "bounds/builds.json": "69c016e03f54dd99ad4df8978ecb0aba77308c00a9d951e61ddfb52a0bebf362",
    "bounds/by-peer.csv": "74398e58798d109d465229be653abbdfdf68c188e2f924dd2ff39989c9218f9e",
    "bounds/timings.csv": "41fea13b9b504a911d63868ae8c4ddea3380945316c61be33e6eb38dce2339fd",
    "reader-pairs/results.csv": "a258a01434fc1e3c37c5b9bbf40321872b949d5fb11c7e58efcbb53d458ec3bc",
}
# SHA-256 of sorted peer key -> executable SHA-256 from the sealed bounds roster.
PEERS = "3a0d1948627d90552c644866052598fa5e675c0a13fc09e046a15d7bec5d6e6f"
INPUTS = ("original", "changed", "blind-a", "blind-b")
WINDOWS = ("launch", "resident")


def checked(root, name):
    data = (root / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError(f"Changed M1 evidence in {name}")
    return data.decode("utf-8")


def positive(value):
    x = float(value)
    if not isfinite(x) or x <= 0:
        raise ValueError("Invalid M1 timing or ratio")
    return x


def decision(row, focus=False):
    fields = ("lower", "ratio", "upper", "grouped_lower", "grouped_ratio", "grouped_upper") if focus else (
        "low", "ratio", "high", "group_low", "group_ratio", "group_high")
    lo, mid, hi, gl, gm, gh = (positive(row[k]) for k in fields)
    outcome = "win" if max(hi, gh) < 1 else "loss" if min(lo, gl) > 1 else "open"
    label = {"faster": "win", "slower": "loss"}.get(row["decision"], row["decision"])
    if not (lo <= mid <= hi and gl <= gm <= gh and label == outcome):
        raise ValueError("Inconsistent M1 confidence bounds")
    return dict(ratio=mid, interval=[lo, hi], grouped=[gl, gm, gh], result=outcome)


def release(root, archive):
    def rows(name):
        return csv.DictReader(checked(root, name).splitlines())

    peers = {r["key"]: r["executable"] for r in archive["rows"] if r["profile"] == "retained-native"}
    if hashlib.sha256(json.dumps(peers, sort_keys=True).encode()).hexdigest() != PEERS:
        raise ValueError("M1 peer executables differ from the retained roster")
    roster = {k: dict(key=k, profile="retained-native", executable=h, timer="m1-bounds") for k, h in peers.items()}
    roster["01/ednl/c"]["caveat"] = "Passed all timed inputs. Failed the original example."
    builds = json.loads(checked(root, "bounds/builds.json"))["cases"]
    for day in range(1, 13):
        b = builds[f"{day:02}-short"]
        key = f"{day:02}/cmontella/mech"
        if b["day"] != day or b["variant"] != "short" or b["profile"] != "standard":
            raise ValueError("Unexpected Mech build")
        roster[key] = dict(key=key, profile="short-standard", timer="m1-bounds", executable=b["exe"], loc=b["loc"],
                           file=b["path"], source=f"https://github.com/mech-lang/advent-of-code/blob/{REVISION}/{b['path']}")

    # Mech appears once per peer in the export, once per day in each plot.
    inputs = {name: {k: dict(v) for k, v in roster.items()} for name in INPUTS}
    expected = set(product(INPUTS, peers, WINDOWS))
    for row in rows("bounds/by-peer.csv"):
        dataset, peer, window = row["dataset"], row["peer"], row["window"]
        expected.remove((dataset, peer, window))
        if int(row["day"]) != int(peer[:2]) or int(row["rounds"]) != 2048:
            raise ValueError("M1 day or round count mismatch")
        for key, field in [(peer, "peer_ns"), (peer[:2] + "/cmontella/mech", "mech_ns")]:
            sample = dict(ns=positive(row[field]), runs=2048)
            if inputs[dataset][key].setdefault(window, sample) != sample:
                raise ValueError("Conflicting daily medians for " + key)
    if expected:
        raise ValueError("Missing M1 program times")

    splits = []
    expected = set(product(INPUTS, peers, WINDOWS, ("mech_first", "peer_first")))
    for r in rows("bounds/timings.csv"):
        expected.remove((r["input"], r["peer"], r["window"], r["first"]))
        if int(r["day"]) != int(r["peer"][:2]):
            raise ValueError("M1 split day mismatch")
        splits.append(dict(day=int(r["day"]), input=r["input"], peer=r["peer"], window=r["window"],
                           first=r["first"], mech=positive(r["mech_us"]), other=positive(r["peer_us"]),
                           **decision(r)))
    if expected:
        raise ValueError("Missing M1 order splits")

    # The adjacent pairs have their own C runs and must never enter the charts.
    focus = []
    expected = set(product((1, 8), INPUTS, WINDOWS, ("Mech first", "C first"),
                           ("before/C", "after/C", "after/before", "C-repeat")))
    for r in rows("reader-pairs/results.csv"):
        expected.remove((int(r["day"]), r["dataset"], r["window"], r["order"], r["comparison"]))
        focus.append(dict(day=int(r["day"]), input=r["dataset"], window=r["window"], order=r["order"],
                          comparison=r["comparison"], x=positive(r["x_us"]), y=positive(r["y_us"]),
                          **decision(r, focus=True)))
    if expected:
        raise ValueError("Missing reader comparison")
    return dict(revision=REVISION, inputs={k: list(v.values()) for k, v in inputs.items()}, splits=splits, focus=focus)
