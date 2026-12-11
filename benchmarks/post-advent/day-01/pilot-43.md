# Advent of Code 2026 Day 1 study

The pilot recovered **43 top-level comments** in **21 language categories** and timed **26 community variants** plus **2 comparison entries**. Python appeared in **17** recovered posts. The archive exposed 305 additional comment IDs without bodies and advertised 523 further comments, which can include replies. Reddit returned a block page and the archive's follow-up endpoints returned HTTP 403. These are sample statistics for the recovered posts. [Day 1 megathread](https://www.reddit.com/r/adventofcode/comments/1y9uelt/)

## Results

The [paired Nim follow-up](nim-parity.md) measures the faster compiler-generated Mech entry.

- Fastest on the puzzle by median was **p88h (Nim) at 3.248 ms**.
- Slowest by median was **Mikey_Loboto (TypeScript) at 154.654 ms**.
- Smallest by nonblank source lines was **SU_Locker (Shell) at 2 LOC** and 153 source bytes.
- Across the timed entries the median was **25.691 ms** and **17.5 LOC**. Means were **29.723 ms** and **22.00 LOC**.

[Language frequency](languages.svg) · [LOC vs launch time](loc-vs-speed.svg) · [All classifications and medians](submissions.csv) · [Raw samples and validation](timings.json) · [Source inventory](inventory.json)

The **speed–size frontier** contains SU_Locker (2 LOC, 16.190 ms), Rush_Independent (8 LOC, 3.400 ms), Mech (16 LOC, 3.343 ms), p88h (51 LOC, 3.248 ms). Each entry improves on the launch time of every verified submission with fewer lines.

**Tracked exclusions.** 1 dependency missing, 1 input specific, 12 runtime missing, 1 source missing, 5 unfinished, 1 unverified, 1 validation failed. The archive placeholders are counted separately.

## Results by language

| Language | Posts recovered | Posts timed | Variants timed incl. controls | Mean LOC | Smallest LOC | Mean ms | Fastest ms | Slowest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Python | 17 | 15 | 17 | 17.4 | 3 | 30.225 | 24.826 | 58.947 |
| Rust | 4 | 3 | 3 | 33.3 | 20 | 3.446 | 3.388 | 3.487 |
| C# | 2 | 0 | 0 | — | — | — | — | — |
| Clojure | 2 | 0 | 0 | — | — | — | — | — |
| TypeScript | 2 | 2 | 2 | 30.5 | 21 | 114.768 | 74.882 | 154.654 |
| Andy C++ | 1 | 0 | 0 | — | — | — | — | — |
| C | 1 | 1 | 1 | 56.0 | 56 | 6.531 | 6.531 | 6.531 |
| Excel | 1 | 0 | 0 | — | — | — | — | — |
| F# | 1 | 0 | 0 | — | — | — | — | — |
| Java | 1 | 0 | 0 | — | — | — | — | — |
| JavaScript | 1 | 1 | 1 | 26.0 | 26 | 45.849 | 45.849 | 45.849 |
| Julia | 1 | 0 | 0 | — | — | — | — | — |
| Kotlin | 1 | 0 | 0 | — | — | — | — | — |
| Nim | 1 | 1 | 2 | 29.5 | 8 | 3.324 | 3.248 | 3.400 |
| PHP | 1 | 0 | 0 | — | — | — | — | — |
| Perl | 1 | 0 | 0 | — | — | — | — | — |
| PowerShell | 1 | 0 | 0 | — | — | — | — | — |
| Ruby | 1 | 0 | 0 | — | — | — | — | — |
| Scala | 1 | 0 | 0 | — | — | — | — | — |
| Scheme | 1 | 0 | 0 | — | — | — | — | — |
| Shell | 1 | 1 | 1 | 2.0 | 2 | 16.190 | 16.190 | 16.190 |
| Mech | 0 | 0 | 1 | 16.0 | 16 | 3.343 | 3.343 | 3.343 |

## Puzzle and algorithm categories

Day 1 is a frequency aggregation and rank-selection task over integer labels. It produces two products, one from each end of the frequency ranking. Algorithm labels describe the submitted code, including hashing followed by sorting, sorting the raw input followed by run counting, direct histograms, and repeated scans. Both a language's available abstractions and the author's algorithm and scaffolding affect LOC.

| Algorithm | Timed variants | Median LOC | Median puzzle ms |
| --- | ---: | ---: | ---: |
| dense histogram + scan | 1 | 51 | 3.248 |
| dense histogram + select | 1 | 56 | 6.531 |
| hash + repeated scan | 1 | 21 | 26.278 |
| hash + sort | 21 | 16 | 25.807 |
| repeated scan | 2 | 21.5 | 95.858 |
| sort + run counts | 2 | 14.5 | 9.839 |

The cross-day study can also track distinct authors per language, source bytes alongside LOC, median absolute deviation, and performance as input size grows. Cross-day claims about which language expresses a puzzle family well need several puzzles and enough submissions per group.

## Measurement

- A post can supply multiple variants or both parts in separate files. A timed variant must produce both answers for the same 21-line example and 2,012-line puzzle input. The reference histogram checks ties at selection boundaries before timing.
- Each cell is a median of 21 shuffled runs after two warmups. Launch-to-exit includes startup, reading input, solving, printing and exit. Separate-part executables incur both launches. Builds are outside the measurement. Runtime startup and adapter costs contribute to these results.
- LOC counts nonblank lines in the original solution files, including comments and tests contained in those files. Adapters and external dependencies have zero weight in LOC. The source manifest records file hashes, URLs and available Git blob IDs.
- Incomplete submissions, unavailable runtimes, input-specific programs and failed validations have explicit statuses. Prior comparison entries and Mech contribute timing points and are excluded from the Reddit language-frequency counts.
- Puzzle input is private. The timing file records input fingerprints and expected outputs. Downloaded source snapshots are kept in the local corpus directory.

### Reproduce locally

Copy the source snapshots and supporting files into a scratch directory
along with `measure.py` and `report.py`. The corpus contains no puzzle
input. Point the runner at your private input file and the checked-in
example. Use the Day 1 `library-thin.mec` build for the local Mech control,
named `mech-day1`. The recorded compiler revision was `8b794d82bd`.

```sh
python3 measure.py /path/to/private/input.txt /path/to/day-01/example.txt --nim /path/to/nim --rounds 21
python3 report.py
```

The frozen inputs to the collection script are in the local source cache.
`collect.py` re-extracts the inline and paste versions and combines them
with the fetched repository files. Starting this process on another day
requires a new archive, input validator, and reviewed launch adapters.
