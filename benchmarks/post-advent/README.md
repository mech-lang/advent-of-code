# Advent of Code 2026 community solution study

The collected days contain **2,156 single-language posts across 100 languages**.

![Cumulative language frequency on a log scale](cumulative/language-frequency.png)

[Per-day and cumulative counts for every language](cumulative/language-counts.csv)

| Day | Tagged posts | Languages | Posts with source candidates | Timed programs |
| --- | ---: | ---: | ---: | ---: |
| [1](day-01/README.md) | 330 | 82 | 314 | 69 |
| [2](day-02/README.md) | 372 | 83 | 367 | — |
| [3](day-03/README.md) | 295 | 77 | 295 | — |
| [4](day-04/README.md) | 289 | 71 | 288 | — |
| [5](day-05/README.md) | 269 | 68 | 267 | — |
| [6](day-06/README.md) | 227 | 54 | 221 | — |
| [7](day-07/README.md) | 114 | 41 | 114 | — |
| [8](day-08/README.md) | 181 | 55 | 181 | — |
| [9](day-09/README.md) | 79 | 29 | 79 | — |

## Collection and measurement

Each top-level post tagged with one language counts once, regardless of how many parts or source files it includes. Case, version, and tooling variants share a language label. Excel includes Google Sheets and LibreOffice Calc. Lean tags use the Lean 4 label. Each day's ledger records multi-language posts, part indications, and source availability. Timings cover programs that passed both answer checks.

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
