"""Check the full list of generated and stored results plus the paired Day 1 replay."""
import io
import json
from contextlib import redirect_stdout
from itertools import product
from statistics import median

from compare_results import ROOT, file_digest, replay, require


def read(name):
    return json.loads((ROOT / name).read_text())


def build(name):
    return read(name + ".build")


def rows(name):
    for line in (ROOT / (name + ".ndjson")).read_text().splitlines():
        row = json.loads(line)
        require(row[-2] == row[-1] and len(bytes.fromhex(row[-1])) == 32, "incorrect answer")
        yield row


def run():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, path = line.split("  ")
        require(file_digest(ROOT / path) == digest, "changed file " + path)
    report = io.StringIO()
    with redirect_stdout(report):
        timings = replay(ROOT, *read("pins.json"))
    require(report.getvalue() == (ROOT / "results.txt").read_text(), "different timing summary")
    print(report.getvalue(), end="")
    print("C resident trials at or below 25 us", sum(x <= 25000 for x in timings["resident", "p01"]))
    cases = read("daily.json")["cases"]
    for tag, stage in [("v05", "before"), ("v06", "after")]:
        require(cases[tag]["build"] == build(stage), "variant metadata mismatch")
    for n, digest in read("after.json").items():
        require(file_digest(ROOT / n.split("/")[-1]) == digest, "compiler source changed")
    for probe in ["probe-self", "probe-subset", "probe-inverse"]:
        changed = build("tested-" + probe)["exe"] != build("before-" + probe)["exe"]
        require(changed == (probe != "probe-inverse"), "unexpected proof use")
    require(build("equivalent1")["exe"] == build("after")["exe"], "rewrite differs")
    for name, expected in [
        ("cases", list(product(["probe-self", "probe-subset", "probe-inverse"], range(128)))),
        ("checks", [(i,) for i in range(512)]),
        ("extra", [(i,) for i in range(160)]),
        ("repeats", [(i,) for i in range(180)]),
        ("holdout", list(product(range(1, 23), [10, 100, 1000, 10000], ["uniform", "mismatch", "crlf"]))),
        ("season", list(product(range(1, 13), ["input", "audit"]))),
    ]:
        records = list(rows(name))
        ids = [tuple(row[:len(expected[0])]) for row in records]
        require(sorted(ids) == sorted(expected), "case partition mismatch in " + name)
        for row in records:
            if name == "cases":
                require(row[2] == build("tested-" + row[0])["exe"], "wrong probe")
            elif name == "checks":
                require(row[3] == build("after" if row[1] == "m1" else row[1])["exe"], "wrong build")
            elif name == "repeats":
                require(row[1] == build("probe-repeat")["exe"], "wrong repeated probe")
            elif name == "holdout":
                require(row[3] == cases["v06"]["exe"], "wrong holdout image")
            elif name == "season":
                b = read("season.json")["m" + str(row[0])]
                require(row[2:4] == [b["exe"], b["source"]], "wrong seasonal build")
        print(name, len(records), "checked")
    for name, samples in read("diagnostics.json").items():
        require(len(samples) == 240 and all(len(r) == 10 for r in samples), "bad trace")
        print(name, "count region (us)", round(median(r[4] for r in samples), 3))


if __name__ == "__main__":
    run()
