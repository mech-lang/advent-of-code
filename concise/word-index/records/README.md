# Streaming adjacent comparisons on Apple M1

**The eight Day 2 comparisons are inconclusive.** None of the intervals in [the development replay](comparisons.csv) excludes parity, including one that ends at exactly 1. The [last full comparison against the field](../field/TABLES.md) remains at 339/352. These are measurements of two compiler versions on December 19, 2026.

## What changed

The [compiler and runtime](https://github.com/mech-lang/mech/commit/0d2ca63c1192fdfd43a9b8713b89590930e4a6fd) now use the same streaming scan for adjacent comparisons with multiple published results as for a borrowed single result. The compiler must prove the existing single-prefix and ASCII lookup conditions. On input with internal line endings the scan carries the previous mapped value across records. It skips LF and CRLF separators, retains standalone carriage returns, and checks for missing keys. A late invalid UTF-8 sequence must still take precedence over a missing map key. The single-line vector path stays available.

Across all 12 [builds](builds.json) only Day 2 changed its application object and linked image. All submitted sources, options and standard library code stayed fixed. The Day 2 executable's text section fell from 16,624 to 14,304 bytes. The compiler diff has 28 insertions and 33 deletions, the runtime adds eight lines and the regression test adds 77. See the [per-file counts](lines.tsv) and [patch](source.patch).

## Where the change helps

The [public signal program](transitions.mec) counts increases and returns the last level. The table reports median paired ratios of the streaming build to the preceding build. Each cell uses 128 pairs. Wall time runs from launch through process exit with regular files. Memory is the Darwin process high-water RSS. The two columns use the same runs.

| Symbols | Line width | Elapsed | Peak RSS |
|---:|---:|---:|---:|
| 1,024 | Single | 1.005× | 1.010× |
| 1,024 | 79 | 0.996× | 1.000× |
| 1,024 | 8 | 0.998× | 1.000× |
| 65,536 | Single | 1.002× | 1.000× |
| 65,536 | 79 | 0.984× | 0.771× |
| 65,536 | 8 | 0.974× | 0.766× |
| 1,048,576 | Single | 1.001× | 0.994× |
| 1,048,576 | 79 | 0.829× | 0.251× |
| 1,048,576 | 8 | 0.776× | 0.265× |

The four longer multiline time intervals exclude parity. All three single-line time intervals include it. **The 1,024-symbol single line regressed by 16,384 bytes of peak RSS**, from 1,671,168 to 1,687,552. The RSS measurement alone cannot locate the extra page. The larger multiline savings come from eliminating the mapped array. All four Day 2 inputs are single-line. No end-to-end speedup was established there.

[Plan fixed before timing](PLAN.md) · [Raw time and memory](times.csv) · [All sign intervals](summary.csv) · [Day 2 raw records](paired) · [Reproduce the experiment](REPLAY.md)

## Checks and limitations

All 14 independent programs lost the materialized mapped-line import. Twelve cover both map layouts and all six comparisons. The other two read the original input as well. The [5,600 checks](cases.csv) compare exit code, stdout and stderr on 200 inputs per program and build. An initial recording stopped with [a full disk](partial.txt). The original [1,800 completed checks](partial.csv) match the start of the full rerun byte for byte. No timing was collected in that failed attempt.

The candidate also passed the [repository checks](checks.txt), [811 additional cases](additional.txt), [48 retained input checks](private.csv), [join tests](green.txt) and [adjacent tests](adjacent.txt). The new regression test occurs in both test filters and counts once. The two timing studies used different input transports and different interval families. Both ran on a shared machine. The known programs and inputs were used during development.
