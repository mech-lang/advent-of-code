"""Replay the public classifier diagnostics and the separate uninstrumented study."""
from contextlib import redirect_stdout
import csv
import io
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
for folder in ("stages", "cuts", "joins"):
    sys.path.append(str(HERE.parent / folder))

from paired import checks, compare, inventory, pt, read, require
import probes


def verify_pins(panel):
    directory = HERE / panel
    for line in (directory / "pinned.txt").read_text().splitlines():
        digest, source = line.split("  ")
        name = Path(source).name
        if name in ("ids.json", "checks.csv") or (panel != "next" and name == "probes.py") or (panel != "next" and name == "storage.py"):
            src = (HERE / "missed" if name == "storage.py" else directory) / name
        else:
            src = HERE / name
        require(pt.file_digest(src) == digest, "pre-timing digest " + source)


def diagnostics():
    orig = read(HERE.parent / "joins/release/ids.json")["owned"]
    missed, vector, nxt = (read(HERE / d / "ids.json") for d in ("missed", "vector", "next"))
    require(orig == missed["base"], "unrecognized baseline")
    require(set(missed) == set(vector) == {"base","reserve","tail"}, "three arms")
    for arm in vector:
        for key in ("app/program.o", "host.o", "solver"):
            require(missed[arm][key] == vector[arm][key], "changed host or executable")
        if arm in ("base", "tail"):
            require(vector[arm] == nxt[arm], "changed common arm")
    for panel in ("missed","vector","next"):
        verify_pins(panel)
        folder = HERE / panel
        if panel == "missed":
            # A missed write cannot be turned into a timing, even when the
            # answer is right. Check the original rejection and retain all rows.
            work = dict(probes.tests())
            absent = 0
            with (folder / "raw.csv").open() as f:
                rows = csv.DictReader(f)
                require(rows.fieldnames == probes.FIELDS, "missed row schema")
                for (r,pos,label,arm), row in zip(probes.schedule(work), rows, strict=True):
                    require((str(r),str(pos),label,arm) ==
                            (row["round"],row["position"],row["dataset"],row["arm"]), "missed schedule")
                    require(row["exe"]==missed[arm]["solver"] and row["probe"]==missed[arm]["trace"]
                            and row["input"]==pt.digest(work[label][0]) and row["output"]==pt.digest(work[label][1]),
                            "missed identities")
                    absent += int(row["writes"]) == 0
            require(absent == 1148, "unexpected number of unresolved writes")
            try:
                with redirect_stdout(io.StringIO()):
                    probes.report(folder)
            except (ValueError, AssertionError, RuntimeError) as err:
                require("timestamps" in str(err), "different failure")
            else:
                raise ValueError("incomplete instrumentation passed")
        else:
            if panel == "next":
                probes.extend()
            out = io.StringIO()
            with redirect_stdout(out):
                probes.report(folder)
            require(out.getvalue() == (folder/"summary.csv").read_text(), "diagnostic mismatch")
    return nxt


def verify():
    if not __debug__:
        raise RuntimeError("assertions required")
    prior = inventory(HERE.parent / "joins")
    release = inventory(HERE)
    checks(HERE, release)
    for key, old in prior.items():
        new = release[key]
        require(dict(old, exe=new["exe"], prebuilt_host_sha256=new["prebuilt_host_sha256"]) == new,
                "application object, source or config changed")
    nxt = diagnostics()
    expected = dict(compiler=read(HERE/"builds.json")["compiler"],
                    host=release["08-short"]["prebuilt_host_sha256"],
                    exe=nxt["both"]["solver"],
                    source=pt.file_digest(HERE.parent/"cuts/direct.mec"),
                    obj=nxt["both"]["app/program.o"])
    require(expected["host"] == nxt["both"]["host.o"]
            and expected == read(HERE/"confirmed.json"), "unmatched release")
    require([k for k,old in prior.items() if old["exe"]!=release[k]["exe"]]
            == [f"{i:02}-short" for i in (1,2,3,4,5,8,11)], "unexpected linked program")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    writer.writerows(compare(HERE/"paired", 8, {"base":prior["08-short"],"arena":release["08-short"]}))


if __name__ == "__main__":
    verify()
