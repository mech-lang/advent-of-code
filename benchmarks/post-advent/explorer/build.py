"""Build the offline Advent explorer from the public index, never from solution files."""
import csv
import hashlib
import json
import re
from statistics import median
from pathlib import Path
from urllib.parse import urlsplit

# Also support running this file directly from the study checkout.
if __package__ in (None, ""):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qualification.historical import check_inventory, frozen_join, labels
from qualification.admit import replay
from explorer.release import release
from explorer.survey import retiming_rows

HERE = Path(__file__).resolve().parent
BINARY_TARGETS = {"native", "JVM", ".NET", "RV64", "CPython", "PyPy", "Ruby VM",
                  "Lua", "LuaJIT", "SBCL", "Racket", "Emacs", "Lobster", "BEAM", "Chez", "Guile", "SWI-Prolog",
                  "R bytecode", "MoarVM", "Node SEA", "Clojure JVM", "PHP OPcache", "Julia image"}


def safe_link(url):
    if url and urlsplit(url).scheme == "https" and urlsplit(url).hostname:
        return url


RESIDENT_TIMER = "waiting-reader-v1"


def timing_windows(samples, measurement):
    """Join only the exact selected variant. Keep nanosecond samples out of the page."""
    if not measurement or samples["id"] != measurement["id"] or samples["variant"] != measurement["variant_index"]:
        raise ValueError("Remeasure changed submission " + samples["key"])
    if samples["resident"].get("timer") != RESIDENT_TIMER:
        raise ValueError("Missing or incompatible resident timer for " + samples["key"])
    durations = samples["resident"]["ns"]
    if len(durations) < 3 or any(type(n) is not int or n <= 0 for n in durations):
        raise ValueError("Invalid resident samples for " + samples["key"])
    resident = dict(ms=median(durations) / 1_000_000, runs=len(durations), timer=RESIDENT_TIMER)
    transport = samples["resident"].get("transport", "pipe")
    if transport not in ("pipe", "file"):
        raise ValueError("Unknown input method for " + samples["key"])
    if transport == "file":
        resident["transport"] = transport
    frozen_join(samples, measurement)
    return {"resident": resident}


def binary_measurement(sample, measurement):
    """Combine distinct final executables only after verifying the selected build."""
    key = sample["key"]
    if not measurement or (sample["id"], sample["variant"]) != (measurement["id"], measurement["variant_index"]):
        raise ValueError("Stale executable measurement for " + key)
    files = sample["files"]
    if sample.get("target", "native") not in BINARY_TARGETS:
        raise ValueError("Unknown binary target for " + key)
    if not files or sample["method"] not in ("archived", "rebuilt", "separate"):
        raise ValueError("Missing executable or method for " + key)
    for f in files:
        if type(f["bytes"]) is not int or f["bytes"] <= 0 or not re.fullmatch("[0-9a-f]{64}", f["sha256"]):
            raise ValueError("Invalid executable measurement for " + key)
    return dict(bytes=sum(f["bytes"] for f in files), executables=len(files), build=sample["method"])


def compile_measurement(sample, measurement, binary=None):
    """One wall-clock build of the selected program, including each required part."""
    key = sample["key"]
    if not measurement or (sample["id"], sample["variant"]) != (measurement["id"], measurement["variant_index"]):
        raise ValueError("Stale compilation for " + key)
    if (sample["target"] not in BINARY_TARGETS | {"JavaScript", "Uiua assembly"} or
            any(type(sample[name]) is not int or sample[name] <= 0 for name in ("ns", "steps"))):
        raise ValueError("Invalid compilation for " + key)
    if binary and binary.get("target", "native") != sample["target"]:
        raise ValueError("Mismatched build targets for " + key)
    if sample["target"] == "native" or (binary and binary["method"] == "rebuilt"):
        if (not binary or binary["method"] != "rebuilt" or
                sample.get("sha256") != [f["sha256"] for f in binary["files"]]):
            raise ValueError("Mismatched compilation and executable for " + key)
    elif "sha256" in sample:
        raise ValueError("Unexpected output hash for " + key)
    return dict(compileMs=sample["ns"] / 1_000_000, compileSteps=sample["steps"],
                compileTarget=sample["target"])


def payload(groups):
    colors = json.loads((HERE / "colors.json").read_text())
    reviews = json.loads((HERE / "golf.json").read_text())
    golf = {entry["key"]: entry for entry in reviews}
    if len(golf) != len(reviews):
        raise ValueError("Duplicate golf review")
    timings = json.loads((HERE / "timings.json").read_text())
    windows = {v["key"]: v for v in timings}
    if len(windows) != len(timings):
        raise ValueError("Duplicate speed measurements")
    check_inventory(HERE.parent, windows)
    sizes = json.loads((HERE / "binary-sizes.json").read_text())
    binaries = {v["key"]: v for v in sizes}
    if len(binaries) != len(sizes):
        raise ValueError("Duplicate executable measurements")
    builds = json.loads((HERE / "compile-times.json").read_text())
    compiles = {v["key"]: v for v in builds}
    if len(compiles) != len(builds):
        raise ValueError("Duplicate compile measurements")
    exclusions_path=HERE.parent/"refresh-2026-12-20/excluded-incomplete.csv"
    with exclusions_path.open() as stream:
        incomplete={row["key"]:row for row in csv.DictReader(stream)}
    entries = []
    for lang, rows in groups.items():
        for r in rows:
            assert r["language"] == lang
            m = r["measurement"]
            assert bool(m) == r["timed"] and (not m or r["eligible"])
            post = safe_link(r["url"])
            links = (m or {}).get("source_urls", r["source_urls"])
            source = next((u for u in links if u != post and safe_link(u)), None)
            entry = dict(key=r["key"], day=r["day"], author=r["author"], lang=lang,
                         url=post, source=source, eligible=r["eligible"], scope=r["scope"])
            if r["key"] in windows:
                entry["windows"] = timing_windows(windows.pop(r["key"]), m)
            if r["key"] in compiles:
                entry.update(compile_measurement(compiles.pop(r["key"]), m, binaries.get(r["key"])))
            if r["key"] in binaries:
                entry.update(binary_measurement(binaries.pop(r["key"]), m))
            review = golf.pop(r["key"], None)
            if review:
                # A regular solution and a golf entry can share a day, language and author.
                selected = m["comment_id"] if m else post.rstrip("/").split("/")[-1]
                if review["comment_id"] != selected or not review["reason"].strip():
                    raise ValueError(f'Recheck golf classification for {r["key"]}')
                entry["golf"] = review["reason"]
            if m:
                entry.update(ms=m["ms"], rss=m["rss_bytes"], loc=m["loc"], speed=m["time_times_fastest"],
                             memory=m["rss_times_smallest"], runs=m["timing_samples"], peaks=m["memory_samples"])
                entry["notes"] = labels(r["key"], m)
                if m.get("run_note"):
                    entry["runNote"] = m["run_note"]
                if "entry" in m:
                    entry["file"] = m["entry"]
                if "comparison" in m:
                    sample = m["comparison"]
                    entry["comparison"] = dict(runs=sample["runs"], builds=[
                        {key: b[key] for key in ("entry", "loc", "ms", "rss")} for b in sample["builds"]])
            if r["key"] in incomplete:
                if not r["eligible"]:
                    raise ValueError("Incomplete-source review conflicts with historical record")
                # Check any older measurement joins above, but never display
                # metrics for a source subsequently confirmed to be incomplete.
                entry = dict(key=r["key"], day=r["day"], author=r["author"], lang=lang,
                             url=post, source=source, eligible=False, scope="incomplete source",
                             notes=[incomplete[r["key"]]["reason"]])
            entries.append(entry)
    if compiles:
        raise ValueError(f"Unknown submissions in compile measurements {sorted(compiles)}")
    if binaries:
        raise ValueError(f"Unknown submissions in executable measurements {sorted(binaries)}")
    if windows:
        raise ValueError(f"Unknown submissions in speed measurements {sorted(windows)}")
    if golf:
        raise ValueError(f'Unmatched golf reviews {sorted(golf)}')
    archive = replay(HERE.parent, groups)
    current = release(HERE.parents[2] / "concise/word-index", archive)
    retiming=retiming_rows(HERE.parent,entries,current)
    all_languages=set(groups)|{e["lang"] for e in retiming}
    return dict(replay=archive, release=current, retiming=retiming, colors={lang: colors.get(lang, "#6a8192") for lang in sorted(all_languages)}, entries=entries)


def write_explorer(root, groups):
    # Inline all assets so the chart works over file:// and without a network connection.
    inline = json.dumps(payload(groups), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    page = (HERE / "template.html").read_text()
    assets = {"DATA": inline, "LICENSE": (HERE / "LICENSE").read_text(),
              "CSS": "\n".join((HERE / f).read_text() for f in ["mech-palette.css", "style.css"]),
              "JS": "\n".join((HERE / f).read_text() for f in
                              ["benchmark.js", "model.js", "language-groups.js", "release.js", "app.js", "scatter.js", "distributions.js", "rankings.js", "language-overview.js", "interact.js"])}
    assets["REVISION"] = hashlib.sha256((page + "".join(assets.values())).encode()).hexdigest()[:8]
    html = re.sub(r"@@([A-Z]+)@@", lambda m: assets[m[1]], page)
    target = root / "cumulative/explorer.html"
    target.write_text(html, encoding="utf-8")
    return target


if __name__ == "__main__":
    print(write_explorer(HERE.parent, json.loads((HERE.parent / "cumulative/submissions.json").read_text())))
