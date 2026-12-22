"""Independently reconcile raw posts, author counts, sample records and SVG marks."""

from collections import Counter, defaultdict
import csv
import json
import re
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys
from xml.etree import ElementTree as ET

from public_reports import public_bytes
from qualification.historical import check_inventory, frozen_join, labels
from qualification.admit import replay

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
CUMULATIVE = ROOT / "cumulative"


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def unique(rows, key):
    table = {key(r): r for r in rows}
    assert len(table) == len(rows), "Duplicate row"
    return table


def author(r):
    return r["author"].casefold(), r["language"].casefold()


def histogram(path, counts):
    tree = ET.parse(path)
    bars = unique(tree.findall(".//*[@data-language]"), lambda e: e.get("data-language"))
    assert {lang: int(bar.get("data-count")) for lang, bar in bars.items()} == dict(counts), path
    for lang, bar in bars.items():
        nodes = list(tree.getroot())
        i = nodes.index(bar)
        assert nodes[i-1].text == lang and nodes[i+1].text == str(counts[lang]), lang


def charts(folder, day, entries):
    for chart in ("launch-time", "peak-memory", "loc", "loc-vs-speed"):
        path = folder / f"day-{day:02}-{chart}.svg"
        svg = ET.parse(path)
        points = unique(svg.findall(".//*[@data-submission]"), lambda e: e.get("data-submission"))
        expected = {r["key"] for r in entries if r["timed"] and
                    (not chart.startswith("loc") or r["measurement"]["loc"])}
        assert points.keys() == expected, (path, points.keys() ^ expected)
        if chart != "loc-vs-speed":
            assert len(svg.findall(".//*[@id='overall-median']")) == 1, path
    histogram(folder / "language-frequency.svg", Counter(r["language"] for r in entries))


def check_day(day, entries, csv_rows, total, reviews):
    folder = ROOT / f"day-{day:02}"
    tags = read(folder / "submission-ledger.csv")
    attempts = json.loads((folder / ("expanded-timings.json" if day == 1 else "measurements.json")).read_text())
    posts = unique(tags, lambda r: (r["comment_id"], r["language"]))
    standalone = unique([r for r in json.loads((ROOT / "standalone-posts.json").read_text())
                         if day in r["days"]], author)
    by_author = defaultdict(set)
    for k, r in posts.items():
        if reviews.get(k) != "mixed languages":
            by_author[author(r)].add(k)
    candidates = defaultdict(list)
    checks = defaultdict(set)
    for name, b in attempts["measurement_batches"].items():
        assert len(b["samples_ms"]) == b.get("rounds", attempts["rounds"])
        assert all(0 < x and isfinite(x) for x in b["samples_ms"]), name
    control = next(v for v in attempts["variants"] if v["id"] == "local-mech")
    refresh = attempts.get("control_refresh")
    if refresh:
        current = attempts["measurement_batches"][refresh["batch"]]
        paired = refresh["previous_control"]
        archived = next(v for v in refresh["previous_finalists"] if v["id"] == "local-mech")
        assert paired["binary_sha256"] == archived["binary_sha256"] != control["binary_sha256"]
        assert current["samples_ms"] == control["samples_ms"]["puzzle"]
        assert current["peak_rss_samples_bytes"] == control["peak_rss_samples_bytes"]["puzzle"]
        assert paired["verified"] == control["verified"]
        assert len(paired["samples_ms"]) == current["rounds"] and min(paired["samples_ms"]) > 0
        assert len(paired["peak_rss_samples_bytes"]) == current["memory_rounds"]
        assert {v["id"] for v in refresh["previous_finalists"]} == {
            v["id"] for v in attempts["variants"] if v.get("measurement_batch") == refresh["batch"]}
        assert refresh["batch"] not in refresh["previous_batches"]
        assert set(refresh["previous_batches"]) <= attempts["measurement_batches"].keys()
    for i, v in enumerate(attempts["variants"]):
        if day == 1 and v["id"] == "local-mech":
            continue
        if v.get("supplemental"):
            a = author(v)
            post = standalone[a]
            assert post["url"].startswith("https://www.reddit.com/r/adventofcode/comments/" + post["post_id"] + "/")
            assert v["post_url"].startswith(post["repository"].rstrip("/") + "/")
            assert any(s.get("url") == v["post_url"] for s in v["sources"])
            by_author.setdefault(a, set())
            assert v["status"] == "verified" and v.get("sources")
        else:
            k = v.get("community_comment_id") or v["id"], v["language"]
            a = author(posts[k])
            assert a in by_author or reviews[k] == "mixed languages"
        candidates[a].append(i)
        if v["status"] != "verified":
            continue
        if day == 1:
            assert v["validation"] == {"example": "pass", "puzzle": "pass"}
        else:
            for label, fixture in attempts["inputs"].items():
                if label == "audit" and v.get("audit_fixture"):
                    fixture = attempts["alternate_audits"][v["audit_fixture"]]
                expected = fixture["answers"]
                got = v["verified"][label]
                assert got == expected or (v.get("reverse") and got[::-1] == expected), (day, a)
        batch = attempts["measurement_batches"].get(v.get("measurement_batch"), {})
        for samples, field, count in (("samples_ms", "median_ms", "rounds"),
                                      ("peak_rss_samples_bytes", "median_peak_rss_bytes", "memory_rounds")):
            values = v[samples]["puzzle"]
            assert len(values) == batch.get(count, attempts[count]) and min(values) > 0
            assert median(values) == v[field]["puzzle"], (day, a)
        checks[a].add(i)
    rows = unique(entries, author)
    assert standalone.keys() <= rows.keys()
    assert int(total["standalone_posts"]) == sum(not keys for keys in by_author.values())
    assert int(total["tagged_posts"]) == sum(map(len, by_author.values()))
    assert rows.keys() == by_author.keys(), (day, rows.keys() ^ by_author.keys())
    daily_csv = unique(read(folder / "submission-index.csv"), author)
    assert daily_csv.keys() == rows.keys()
    eligible = set(checks) | {a for a, ks in by_author.items() if ks - reviews.keys()}
    assert {a for a, r in rows.items() if r["eligible"]} == eligible
    assert {a for a, r in rows.items() if r["timed"]} == checks.keys()
    assert len(eligible) == int(total["eligible"]) and len(checks) == int(total["timed"])
    assert len(rows) == int(total["submissions"]) and len(eligible)-len(checks) == int(total["missing"])
    assert len({l for _, l in eligible}) == int(total["eligible_languages"])
    assert len({l for _, l in checks}) == int(total["timed_languages"])
    assert total["coverage"] == f"{len(checks)/len(eligible):.2%}"
    assert int(total["needed"]) == max(0, (9 * len(eligible) + 9)//10 - len(checks))
    for a, r in rows.items():
        c = csv_rows[r["key"]]
        assert c == daily_csv[a] and c["url"] == r["url"] and c["day"] == str(day)
        assert (c["timed"], c["eligible"]) == (str(r["timed"]), str(r["eligible"]))
        urls = {posts[k]["post_url"] for k in by_author[a]} or {standalone[a]["url"]}
        assert r["origin"] == "reddit" and r["url"] in urls
        assert {p["url"] for p in r["posts"]} == set(c["post_urls"].split(" | ")) == urls
        assert all(re.fullmatch(r"https://www\.reddit\.com/r/adventofcode/comments/[a-z0-9]+/[^/]+/(?:[a-z0-9]+/)?", url)
                   for url in urls)
        assert r["variant_indices"] == candidates[a]
        assert set(r["verified_indices"]) == checks.get(a, set())
        m = r["measurement"]
        if not r["timed"]:
            assert m is None and not c["ms"] and not c["rss_bytes"]
            continue
        assert m["variant_index"] in checks[a] and r["source_urls"]
        v = attempts["variants"][m["variant_index"]]
        if v.get("supplemental"):
            assert m["comment_id"] is None and r["url"] == standalone[a]["url"]
            assert v["post_url"] in r["source_urls"]
        else:
            assert r["url"] == posts[m["comment_id"], r["language"]]["post_url"]
        assert m.get("run_note") == v.get("run_note")
        assert m["id"] == v["id"] and m["loc"] == (v.get("loc") or None)
        if v["id"] == "local-mech":
            assert m["entry"] == Path(v["post_url"]).name
            if "source_comparison" in attempts:
                comparison = attempts["source_comparison"]
                builds = []
                for p in comparison["programs"].values():
                    assert p["verified"] == v["verified"]
                    assert len(p["samples_ms"]) == comparison["rounds"] and min(p["samples_ms"]) > 0
                    assert len(p["peak_rss_samples_bytes"]) == comparison["memory_rounds"]
                    if "entry" in p:
                        builds.append(dict(entry=p["entry"], loc=p["loc"], ms=median(p["samples_ms"]),
                                           rss=median(p["peak_rss_samples_bytes"])))
                assert m["comparison"] == dict(runs=comparison["rounds"], builds=builds)
        assert m["ms"] == float(c["ms"]) == median(v["samples_ms"]["puzzle"])
        assert m["rss_bytes"] == int(c["rss_bytes"]) == median(v["peak_rss_samples_bytes"]["puzzle"])
        b = attempts["measurement_batches"].get(v.get("measurement_batch"), {})
        base = median(b.get("samples_ms", control["samples_ms"]["puzzle"]))
        ratio = m["ms"] / base
        if refresh and v.get("measurement_batch") in refresh["previous_batches"]:
            ratio *= median(paired["samples_ms"]) / median(current["samples_ms"])
        assert isclose(m["time_times_mech"], ratio)
    measured = [r["measurement"] for r in rows.values() if r["timed"]]
    fastest = min(m["time_times_mech"] for m in measured)
    smallest = min(m["rss_bytes"] for m in measured)
    assert all(isclose(m["time_times_fastest"], m["time_times_mech"]/fastest)
               and isclose(m["rss_times_smallest"], m["rss_bytes"]/smallest) for m in measured)
    charts(folder, day, entries)
    for filename in ("language-counts.csv", "measurement-by-language.csv"):
        table = unique(read(folder / filename), lambda r: r["language"])
        assert set(table) == {r["language"] for r in entries}
        for k, stat in table.items():
            lang = [r for r in entries if r["language"] == k]
            assert int(stat["submissions"]) == len(lang)
            assert int(stat["eligible"]) == sum(r["eligible"] for r in lang)
            assert int(stat["timed"]) == sum(r["timed"] for r in lang)


def check_boxes(timed, day_medians, time):
    svg = ET.parse(CUMULATIVE / "speed-boxplot.svg")
    boxes = unique(svg.findall(".//*[@data-box]"),
                   lambda e: (e.get("data-box"), e.get("data-language")))
    dots = defaultdict(list)
    for e in svg.findall(".//*[@data-observation]"):
        dots[e.get("data-observation"), e.get("data-language")].append(e)
    table = unique(read(CUMULATIVE / "speed-boxplot.csv"), lambda r: (r["observation"], r["language"]))
    outliers = defaultdict(list)
    for e in svg.findall(".//*[@data-outlier]"):
        outliers[e.get("data-outlier"), e.get("data-language")].append(float(e.get("data-value")))
    samples = defaultdict(list)
    for r in timed.values():
        samples["submission", r["language"]].append(r["measurement"][time])
    for (metric, lang), values in day_medians.items():
        if metric == time:
            samples["day", lang] = values
    assert boxes.keys() == {k for k, v in samples.items() if len(v) >= 5}
    assert dots.keys() == {k for k, v in samples.items() if len(v) < 5}
    assert samples.keys() == table.keys()
    assert outliers.keys() <= boxes.keys()
    for k, series in samples.items():
        xs = sorted(series)
        if len(xs) < 5:
            assert sorted(float(e.get("data-value")) for e in dots[k]) == xs
            assert len({(e.get("cx"), e.get("cy")) for e in dots[k]}) == len(xs)
            assert int(table[k]["n"]) == len(xs) and float(table[k]["median"]) == median(xs)
            assert all(not table[k][name] for name in ("lower_whisker", "q1", "q3", "upper_whisker", "outliers"))
            continue

        def percentile(q):
            i, rem = divmod(q*(len(xs)-1), 4)
            return xs[i] if not rem else xs[i]+rem*(xs[i+1]-xs[i])/4

        q1, q3 = percentile(1), percentile(3)
        lo, hi = q1-1.5*(q3-q1), q3+1.5*(q3-q1)
        inside = [v for v in xs if lo <= v <= hi]
        outside = [v for v in xs if v < lo or v > hi]
        assert sorted(outliers[k]) == outside, k
        assert int(table[k]["outliers"]) == len(outside)
        assert int(boxes[k].get("data-n")) == int(table[k]["n"]) == len(xs)
        stats = [min(q1, min(inside)), q1, median(xs), q3, max(q3, max(inside))]
        names = ["lower_whisker", "q1", "median", "q3", "upper_whisker"]
        values = list(map(float, boxes[k].get("data-values").split()))
        assert values == [float(table[k][f]) for f in names]
        assert all(isclose(a, b) for a, b in zip(stats, values)), k
    refs = svg.findall(".//*[@data-box-reference]")
    assert {e.get("data-box-reference") for e in refs} == {"day", "submission"}
    for e in refs:
        baseline = median(median(v) for (mode, _), v in samples.items() if mode == e.get("data-box-reference"))
        assert isclose(float(e.get("data-value")), baseline)


def check_aggregates(rows):
    """Recompute each level of the medians from the audited submission records."""
    time, rss, loc = "time_times_fastest", "rss_times_smallest", "loc"
    metrics = (time, rss, loc)
    timed = {r["key"]: r for r in rows if r["timed"]}
    samples = defaultdict(list)
    expected = {}
    for key, r in timed.items():
        assert r["eligible"]
        for metric in metrics:
            value = r["measurement"][metric]
            if value is None:
                assert metric == loc
                continue
            expected[metric, key] = value
            samples[metric, r["language"], r["day"]].append(value)
    daily = {k: median(v) for k, v in samples.items()}
    by_language = defaultdict(list)
    for (metric, lang, _), value in daily.items():
        by_language[metric, lang].append(value)
    summary = {k: median(v) for k, v in by_language.items()}
    reference = {m: median(v for (metric, _), v in summary.items() if m == metric) for m in metrics}

    for level, medians in (("daily", daily), ("language", summary)):
        table = read(CUMULATIVE / f"{level}-medians.csv")
        cells = unique(table, lambda r: (r["language"], int(r["day"])) if "day" in r else (r["language"],))
        assert cells.keys() == {k[1:] for k in medians}
        for key, row in cells.items():
            for metric in metrics:
                value = medians.get((metric, *key))
                assert (float(row[metric]) if row[metric] else None) == value, (metric, key)
            for metric, prefix in ((time, ""), (loc, "loc_")):
                if level == "daily":
                    count = len(samples.get((metric, *key), []))
                else:
                    assert int(row[prefix + "days"]) == len(by_language.get((metric, *key), []))
                    count = sum(len(samples.get((metric, *key, d), [])) for d in range(1, 13))
                assert int(row[prefix + "submissions"]) == count, key

    def values(nodes, key):
        return {k: float(e.get("data-value")) for k, e in unique(nodes, key).items()}

    for name, selected in (("all-days", metrics), ("launch-time", (time,)),
                           ("peak-memory", (rss,)), ("loc", (loc,))):
        svg = ET.parse(CUMULATIVE / f"{name}.svg")
        marks = values(svg.findall(".//*[@data-submission]"),
                       lambda e: (e.get("data-metric"), e.get("data-submission")))
        assert marks == {k: v for k, v in expected.items() if k[0] in selected}, name
        ticks = values(svg.findall(".//*[@data-median]"),
                       lambda e: (e.get("data-median"), e.get("data-language")))
        assert ticks == {k: v for k, v in summary.items() if k[0] in selected}, name
        labels = svg.findall(".//*[@data-reference]")
        assert {e.get("data-reference") for e in labels} == set(selected)
        assert all(float(e.get("data-value")) == reference[e.get("data-reference")] for e in labels)
        assert len(labels) == len(svg.findall(".//*[@data-reference-line]"))
        if len(selected) == 1:
            cells = values(svg.findall(".//*[@data-day]"),
                           lambda e: (selected[0], e.get("data-language"), int(e.get("data-day"))))
            assert cells == {k: v for k, v in daily.items() if k[0] in selected}, name

    scatter = ET.parse(CUMULATIVE / "loc-vs-speed.svg")
    points = unique(scatter.findall(".//*[@data-submission]"),
                    lambda e: (e.get("data-submission"), e.get("data-panel")))
    assert points.keys() == {(k, panel) for k, r in timed.items() if (loc, k) in expected
                             for panel in ("all", str(r["day"]))}
    for (key, _), point in points.items():
        assert float(point.get("data-loc")) == expected[loc, key]
        assert float(point.get("data-value")) == expected[time, key]
        assert float(point.get("fill-opacity")) <= .25
    expected_marks = {(lang, "all"): (val, summary[time, lang])
                      for (metric, lang), val in summary.items() if metric == loc}
    expected_marks.update({(lang, str(d)): (val, daily[time, lang, d])
                           for (metric, lang, d), val in daily.items() if metric == loc})
    marks = unique(scatter.findall(".//*[@data-language-median]"),
                   lambda e: (e.get("data-language-median"), e.get("data-panel")))
    assert marks.keys() == expected_marks.keys()
    for key, (length, ratio) in expected_marks.items():
        assert float(marks[key].get("data-loc")) == length, key
        assert float(marks[key].get("data-value")) == ratio, key
    labels = unique(scatter.findall(".//*[@data-label]"), lambda e: e.get("data-label"))
    assert labels.keys() == {lang for lang, panel in expected_marks if panel == "all"}
    assert all(e.text == lang for lang, e in labels.items())
    check_boxes(timed, by_language, time)


def refresh_reviews(rows):
    refresh = ROOT / "refresh-2026-12-20"
    historical = unique(rows, lambda r: r["key"])
    intake = unique(read(refresh / "new-submissions.csv"), lambda r: r["key"])
    removed = unique(read(refresh / "excluded-incomplete.csv"), lambda r: r["key"])
    for key, review in removed.items():
        original = historical.get(key) or intake[key]
        assert int(review["day"]) == int(original["day"]) and author(review) == author(original), key
        assert review["post_url"] == original.get("url", original.get("post_url")), key
        assert review["reason"].strip(), key
        if key in historical:
            assert original["eligible"], key
        else:
            assert original["status"] == "single part", key
    return intake, removed


def check_final_survey(rows, intake, removed, entries):
    # A later complete post can replace a single-part one under the same key.
    roster = {r["key"]: r for r in rows if r["eligible"] and r["key"] not in removed}
    for key, r in intake.items():
        assert r["status"] in {"single part", "pending validation"}, key
        if r["status"] == "pending validation":
            roster.setdefault(key, r)
    survey = unique(entries, lambda r: r["key"])
    assert survey.keys() == roster.keys() and not survey.keys() & removed.keys()
    unique(entries, lambda r: (r["day"], r["author"].casefold(), r["lang"].casefold()))
    directory = ROOT / "retiming/survey-v1"
    missing = unique(read(directory / "outstanding.csv"), lambda r: r["key"])
    assert missing.keys() == {key for key, r in survey.items() if "ms" not in r}
    counts = defaultdict(Counter)
    for key, row in survey.items():
        source = roster[key]
        day = row["day"]
        assert row["eligible"] and day == int(source["day"]) and row["lang"] == source["language"], key
        assert row["author"].casefold() == source["author"].casefold(), key
        assert row["url"] == source.get("url", source.get("post_url")), key
        counts[day]["Eligible"] += 1
        counts[day]["LOC"] += int((row.get("loc") or 0) > 0)
        counts[day]["Compile time (all targets)"] += int(row.get("compileMs", 0) > 0)
        counts[day]["Binary size (all targets)"] += int(row.get("bytes", 0) > 0)
        if key in missing:
            assert not {"windows", "runs", "rss", "runtimeIdentity"} & row.keys(), key
            counts[day]["Untimed"] += 1
            continue
        resident = row["windows"]["resident"]
        assert row["runtimeIdentity"] == resident["identity"] and row["rss"] > 0, key
        for window in (row, resident):
            assert 0 < window["ms"] < float("inf") and window["runs"] > 0, key
            if window["ms"] < 1:
                assert window["runs"] >= 256, key
                counts[day]["Under 1 ms windows"] += 1
        counts[day]["Both with required rounds"] += 1
    coverage = unique(read(directory / "coverage.csv"), lambda r: r["Day"])
    assert set(counts) == set(range(1, 13)) and coverage.keys() == {str(d) for d in counts} | {"All"}
    counts["All"] = sum(counts.values(), Counter())
    for day, count in counts.items():
        record = coverage[str(day)]
        for name in ("Eligible", "Untimed", "Both with required rounds", "Under 1 ms windows",
                     "LOC", "Compile time (all targets)", "Binary size (all targets)"):
            assert int(record[name]) == count[name], (day, name)
        assert int(record["Under 1 ms windows below 256 rounds"]) == 0, day
        timed = count["Both with required rounds"]
        assert int(record["Launch and RSS"]) == int(record["Resident"]) == timed, day
        assert float(record["Complete %"]) == round(100 * timed / count["Eligible"], 1), day
    print(f"Final survey: {len(survey)-len(missing):,}/{len(survey):,} timed in both windows, {len(missing)} untimed.")


def check_explorer(rows):
    html = (CUMULATIVE / "explorer.html").read_text(encoding="utf-8")
    data = json.loads(html.split('<script id="aoc-data" type="application/json">', 1)[1].split('</script>', 1)[0])
    assert set(data["colors"]) == {r["language"] for r in rows}
    published = unique(data["entries"], lambda x: x["key"])
    assert published.keys() == {r["key"] for r in rows}
    profiles = unique(json.loads((ROOT / "explorer/timings.json").read_text()), lambda x: x["key"])
    check_inventory(ROOT, profiles)
    assert data["replay"] == replay(ROOT, json.loads((CUMULATIVE / "submissions.json").read_text()))
    assert profiles.keys() == {r["key"] for r in rows if r["timed"]}
    builds = unique(json.loads((ROOT / "explorer/compile-times.json").read_text()), lambda x: x["key"])
    assert builds.keys() <= published.keys()
    binaries = unique(json.loads((ROOT / "explorer/binary-sizes.json").read_text()), lambda x: x["key"])
    assert binaries.keys() <= published.keys()
    golf = unique(json.loads((ROOT / "explorer/golf.json").read_text()), lambda x: x["key"])
    assert golf.keys() <= published.keys()
    intake, removed = refresh_reviews(rows)
    for r in rows:
        item = published[r["key"]]
        expected = {k: r[k] for k in ("key", "day", "author", "url", "eligible", "scope")}
        expected.update(lang=r["language"], source=item["source"])
        if r["key"] in golf:
            review = golf[r["key"]]
            assert review["comment_id"] in {p["comment_id"] for p in r["posts"]}
            assert r["url"].rstrip("/").endswith("/" + review["comment_id"])
            if r["timed"]:
                assert review["comment_id"] == r["measurement"]["comment_id"]
            expected["golf"] = review["reason"]
        assert not item["source"] or item["source"] in r["source_urls"]
        if r["timed"]:
            m = r["measurement"]
            assert not item["source"] or item["source"] in m.get("source_urls", r["source_urls"])
            expected.update(ms=m["ms"], loc=m["loc"], rss=m["rss_bytes"],
                            speed=m["time_times_fastest"], memory=m["rss_times_smallest"],
                            runs=m["timing_samples"], peaks=m["memory_samples"])
            if m.get("run_note"):
                expected["runNote"] = m["run_note"]
            if "entry" in m:
                expected["file"] = m["entry"]
            if "comparison" in m:
                expected["comparison"] = m["comparison"]
        if r["key"] in builds:
            sample = builds[r["key"]]
            assert r["timed"] and (sample["id"], sample["variant"]) == (m["id"], m["variant_index"])
            fields = {"key", "id", "variant", "target", "ns", "steps"}
            binary = binaries.get(r["key"])
            if binary:
                assert binary.get("target", "native") == sample["target"]
            if sample["target"] == "native" or (binary and binary["method"] == "rebuilt"):
                fields.add("sha256")
                assert binaries[r["key"]]["method"] == "rebuilt"
                assert sample["sha256"] == [f["sha256"] for f in binaries[r["key"]]["files"]]
            assert set(sample) == fields
            assert sample["target"] in {"native", "JVM", ".NET", "JavaScript", "RV64", "CPython", "PyPy",
                                        "Ruby VM", "Lua", "LuaJIT", "SBCL", "Racket", "Emacs",
                                        "Lobster", "BEAM", "Chez", "Guile", "SWI-Prolog",
                                        "R bytecode", "MoarVM", "Node SEA", "Clojure JVM", "PHP OPcache", "Julia image", "Uiua assembly"}
            assert all(type(sample[f]) is int and sample[f] > 0 for f in ("ns", "steps"))
            expected.update(compileMs=sample["ns"] / 1_000_000, compileSteps=sample["steps"],
                            compileTarget=sample["target"])
        if r["key"] in binaries:
            sample = binaries[r["key"]]
            assert r["timed"] and (sample["id"], sample["variant"]) == (m["id"], m["variant_index"])
            required = {"key", "id", "variant", "method", "files"}
            if "target" in sample:
                required.add("target")
                assert sample["target"] not in {"JavaScript", "Uiua assembly"}
                assert builds[r["key"]]["target"] == sample["target"]
            assert set(sample) == required
            assert sample["method"] in {"archived", "rebuilt", "separate"} and sample["files"]
            for artifact in sample["files"]:
                assert set(artifact) == {"bytes", "sha256"}
                assert type(artifact["bytes"]) is int and artifact["bytes"] > 0
                assert re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"])
            expected.update(bytes=sum(f["bytes"] for f in sample["files"]),
                            executables=len(sample["files"]), build=sample["method"])
        if r["key"] in profiles:
            profile = profiles[r["key"]]
            frozen_join(profile, m)
            expected["notes"] = labels(r["key"], m)
            assert r["timed"] and (profile["id"], profile["variant"]) == (m["id"], m["variant_index"])
            assert profile["resident"]["timer"] == "waiting-reader-v1", r["key"]
            ns = profile["resident"]["ns"]
            assert len(ns) >= 3 and all(type(n) is int and n > 0 for n in ns)
            expected["windows"] = {"resident": dict(runs=len(ns), ms=median(ns) / 1_000_000, timer="waiting-reader-v1")}
            if "transport" in profile["resident"]:
                assert profile["resident"]["transport"] == "file"
                expected["windows"]["resident"]["transport"] = "file"
        # Validate every historical measurement above even when the later source
        # review requires its removal from the displayed record.
        if r["key"] in removed:
            expected = {k: expected[k] for k in ("key", "day", "author", "lang", "url", "source")}
            expected.update(eligible=False, scope="incomplete source", notes=[removed[r["key"]]["reason"]])
        assert item == expected, r["key"]
    check_final_survey(rows, intake, removed, data["retiming"])


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so all audit checks execute")
    groups = json.loads((CUMULATIVE / "submissions.json").read_text())
    rows = [r for label, records in groups.items() for r in records]
    csv_rows = unique(read(CUMULATIVE / "submissions.csv"), lambda r: r["key"])
    assert csv_rows.keys() == unique(rows, lambda r: r["key"]).keys()
    totals = unique(read(ROOT / "coverage.csv"), lambda r: int(r["day"]))
    assert totals.keys() == set(range(1, 13)) == {r["day"] for r in rows}
    scope = read(ROOT / "submission-scope.csv")
    print("Archived daily coverage before source review and retiming")
    for day, total in totals.items():
        reviews = {(r["comment_id"], r["language"]): r["scope"] for r in scope if int(r["day"]) == day}
        check_day(day, [r for r in rows if r["day"] == day], csv_rows, total, reviews)
        print(f"Day {day:2}   {total['timed']}/{total['eligible']}   {total['coverage']}")
    counts = unique(read(CUMULATIVE / "language-counts.csv"), lambda r: r["language"])
    assert counts.keys() == groups.keys()
    for label, records in groups.items():
        assert all(r["language"] == label for r in records)
        assert int(counts[label]["submissions"]) == len(records)
        for status in ("eligible", "timed"):
            assert int(counts[label][status]) == sum(r[status] for r in records)
        for d in totals:
            assert int(counts[label][f"day_{d}"]) == sum(r["day"] == d for r in records)
    histogram(CUMULATIVE / "language-frequency.svg", Counter(r["language"] for r in rows))
    histogram(CUMULATIVE / "eligible-languages.svg", Counter(r["language"] for r in rows if r["eligible"]))
    check_aggregates(rows)
    check_explorer(rows)
    queue = unique(read(ROOT / "recovery-queue.csv"), lambda r: r["key"])
    assert set(queue) == {r["key"] for r in rows if r["eligible"] and not r["timed"]}
    for path in [*CUMULATIVE.glob("*.json"), *CUMULATIVE.glob("*.csv"), *ROOT.glob("day-*/submission-index.csv")]:
        assert public_bytes(path) == path.read_bytes(), path
    print(f"Historical survey: verified {len(rows):,} keys in {len(groups)} languages, {len(queue)} outstanding, 68 SVG charts and the interactive explorer.")


if __name__ == "__main__":
    main()
