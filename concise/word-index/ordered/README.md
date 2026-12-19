# Counting widely spaced keys on the M1

The [general compiler change](https://github.com/mech-lang/mech/commit/f9c7d1ba7ecc5c5fd968552bd7a85feb51d3c319) fixes a scale problem exposed by an additional test after the [startup study](../startup/README.md). The [Day 1 source](../../../day-01/fast.mec) is unchanged. The million-ID case with 631,893 distinct IDs now produces both exact answers in **134.411 ms** in one diagnostic run. Both earlier builds exceeded the 30-second limit.

**The score against C remains 4/8 launches and 8/8 resident on the previous build.** This follow-up used a different executable. It measured only the effect on generated large-domain inputs. It does not qualify a new score against C.

## What changed

Given a sequence of keys and a list of values to count, the compiler already emits a direct or bounded counter table when the range permits. When the table would be too large or scratch memory is unavailable, the old code scanned the stream once for each value. With one million keys and 631,893 probes that could require 631,893,000,000 equality comparisons.

The new code checks that the requested values are strictly increasing before updating any counters. In that case it searches those values directly for each key and increments the output only on a match. This costs O(m + n log m) time for m probes and n keys with constant extra space. Duplicate and unordered probes keep independent counts using the original scan. The check uses the ordering of the data, with no dependence on the benchmark, source name or input size. No solver, shared library or runtime changes were made. [Compiler changes](lines.tsv) added 86 lines and removed one. Tests added 24 and removed three.

## Measurements

These [paired runs](paired.csv) used the old and new Mech executable five times each per size in shuffled order on one Apple M1. Values are medians of whole-process wall time including standard input, output and exit. Input generation, reference counting, executable hashing and answer validation are outside the timer. The comparisons are exploratory. Neither size has a formal confidence claim.

| Keys | Distinct | Startup build | Ordered counting |
|---:|---:|---:|---:|
| 16,385 | 16,257 | 170.349 ms | 4.054 ms |
| 65,536 | 63,396 | 2,609.976 ms | 9.855 ms |

The [initial run](spill.csv) wrote 65 successful cases before timing out on the last case. Both the [earlier host](wide-old.csv) and the [startup build](wide-new.csv) timed out again on one million widely spaced IDs. Extending the diagnostic timeout to 600 seconds for the startup build confirmed [the correct answer after 430.305 seconds](wide-extended.csv). Compilation overlapped part of that run. The [candidate](candidate.csv) completed all 66 cases with the original 30-second limit. The two million-ID runs were separate observations under different load. They are excluded from the paired table.

## Correctness and evidence

Only the Day 1 object and executable changed across the 12 [builds](builds.json). All [48 original input and answer pairs](private.csv) matched the [previous release](before-private.csv) and the pinned schedule. The new build passed [736 repository checks](checks.txt), [811 reviewer checks](additional.txt) and [640 generated indexing checks](check-queries.csv). An additional 200 frequency queries per build included full-width unsigned keys, repeated values, misses, reverse order and an inversion at the end of an otherwise sorted list. Both [before](before-transfer.csv) and [after](transfer.csv) matched Python counts exactly. These are development cases.

The initial four-job Cargo test build stopped with SIGKILL while compiling mech-math, before any tests executed. The single-job release build completed. The two [native tests](dense-tests.txt) ran directly against the compiler's dense counting module with the release Cranelift crates. This was a targeted test run. The full GPU package suite was not run.

[Reproduction instructions](REPLAY.md) · [Summary](summary.txt) · [Diagnostic generator](stress.py) · [Independent checks of archived results](verify.py) · [File hashes](SHA256SUMS)
