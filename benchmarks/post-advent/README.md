# Advent of Code 2026 community solution study

## Apple M1 · December 19, 2026

[Open the live explorer](https://mech-lang.org/benchmarks/advent-of-code-2026/?v=2e2d3253) · [12-day results](../../concise/word-index/bounds/README.md) · [All timings](../../concise/word-index/bounds/TIMINGS.md) · [Reproduce the measurements](../../concise/word-index/bounds/REPLAY.md)

The default compares 12 short Mech solutions and 22 retained programs across four familiar input sets. The charts show raw medians across both orders. **Compare timings** shows each order separately. Mech cleared both bounds in 170 of 176 launch and 175 of 176 resident comparisons. The remaining seven were inconclusive. The [December 20 test on Days 1 and 8](../../concise/word-index/reader-pairs/README.md) appears separately.

## Archived replay · December 15, 2026

[Open the archived replay](https://mech-lang.org/benchmarks/advent-of-code-2026/?series=paired) · [Check the replay evidence](qualification/README.md) · [Inspect the compiler revisions](qualification/README.md#review-the-compiler-and-reproduce-the-tables) · [Day 1 follow-up](qualification/day01/covered/README.md)

The December 15 replay compares 33 submissions with strict answer checks and paired timings. The broader [historical index](cumulative/submissions.csv) has 2,249 measured submissions out of 2,369 eligible. Those historical results came from different batches and include tuned implementations. See the [coverage table](coverage.csv) and [verification instructions](qualification/README.md#evidence-and-checks).

## Earlier collection snapshot

The collected days contain **2,318 tagged submissions across 101 languages**.

![Cumulative language frequency on a log scale](cumulative/language-frequency.png)

[Per-day and cumulative counts for every language](cumulative/language-counts.csv)

| Day | Tagged submissions | Languages | Submissions with source candidates | Timed programs |
| --- | ---: | ---: | ---: | ---: |
| [1](day-01/README.md) | 345 | 83 | 337 | 216 |
| [2](day-02/README.md) | 382 | 85 | 376 | — |
| [3](day-03/README.md) | 299 | 77 | 299 | — |
| [4](day-04/README.md) | 293 | 71 | 292 | — |
| [5](day-05/README.md) | 277 | 68 | 275 | — |
| [6](day-06/README.md) | 233 | 56 | 228 | — |
| [7](day-07/README.md) | 122 | 42 | 122 | — |
| [8](day-08/README.md) | 190 | 58 | 189 | — |
| [9](day-09/README.md) | 85 | 31 | 85 | — |
| [10](day-10/README.md) | 92 | 29 | 92 | — |

## Collection and measurement

A top-level post contributes one count per independently submitted language, even when a submission has several files or covers one part. Multi-language workflows are excluded. Case, version, and tooling variants share a language label. Excel includes Google Sheets and LibreOffice Calc. Lean tags use the Lean 4 label. The [review ledger](submission-reviews.json) records how multi-language tags and source-bearing author replies were handled. Replies can supply a missing part for the original submission. Timings cover programs that passed both answer checks.

## Collect another day

Run with Python 3.9 or later and Swift on macOS.

```sh
python3 benchmarks/post-advent/collect-day.py DAY --thread MEGATHREAD_URL_OR_ID
```

The command saves archive and source snapshots in `benchmarks/post-advent/.cache/day-NN/`, writes the day's reports, and rebuilds the cumulative static chart. It reuses the saved thread on later runs. `--refresh` downloads a newer archive snapshot and retries unresolved links. `--offline` rebuilds from the cache.

## Review sources

Open the day's `source-review.csv` for links that need attention. Place a recovered file inside the day cache and record its provenance in `manual-sources.json`.

```json
[
  {
    "url": "https://example.com/post-original-link",
    "source_url": "https://example.com/path/to/recovered-source",
    "file": "manual/solution.rs",
    "note": "Recovered from the author's linked repository"
  }
]
```

For recovered inline code, use the comment permalink as `url`. Rerun with `--offline` to incorporate the recovered files and update the reports. Source files and original archive bodies live in the local cache. The public reports carry links, file digests, and collection status. For self-contained pastes, the reports link to the Reddit comments that shared them.
