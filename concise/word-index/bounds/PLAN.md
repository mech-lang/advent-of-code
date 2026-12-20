# Apple M1 Advent comparison after the three compiler changes

Compare [compiler 29094f7dee](https://github.com/mech-lang/mech/commit/29094f7deecd7af8b98452b38b82bd245be01aba) against all 22 peer executables in the [previous release](../renewal/README.md) on macOS 26B131. The same 424 nonblank source lines, dependencies, runtime host objects, flags, collector, sandbox and four familiar inputs per day are required. Only the application objects and executables for Days 1, 2 and 8 differ. [Source accounting](lines.tsv) shows +524/−139 compiler lines, +147 test lines and zero changes to the Advent solutions, runtime and libraries.

The three development comparisons separately tested [redundant sort keys](../sort-keys/README.md), [vector multiplication](../scales/README.md) and [bounds](../linear/README.md). They demonstrated improvements on other workloads. All three sets of direct comparisons with the preceding compiler on the Advent inputs were inconclusive. This run measures the resulting release against the retained submissions. It cannot isolate the contribution of any single change or establish a language ranking.

## Fixed method

Run the complete schedule once. Check for competing compiler and compression benchmark processes first. Preserve preflight failures, interruption, warmups, slow observations, losses and regressions. Never pool these times with a different release or choose the better result. The Day 1 C entry by ednl failed the historical example. Retain it here subject to the same preflight and output checks on all timed inputs.

Require 272 valid preflight records and 565,760 process observations. Each of 32 visits covers 34 programs in two windows with four warmups and 256 scored rounds. Keep all warmups outside the estimates. Launch begins with process creation and ends after exit. Resident starts when the parent sends the remaining input after one consumed readiness byte. It ends when the parent reads the last output byte. Check complete output, stderr and process status for both windows. Reject mismatched executables, tools, workloads, answers, order, counts and nonpositive times.

The decision covers 22 pairs × four inputs × two windows × two relative orders. For each of 352 comparisons compute the exact rank interval on 1,024 paired Mech/peer ratios, then on 32 medians from consecutive groups of 32. Each test uses family size 352. Both upper bounds must be below 1 before rounding for a win. Both lower bounds must be above 1 for a loss. Everything else is inconclusive. Retain the 96 pooled windows as descriptive information. Record every transition since the previous comparison. Recount all decisions from the raw event order.

## Pinned identifiers

| Item | SHA-256 or run ID |
|---|---|
| Run | `250cacfb9abd80af51df16599311edf1` |
| Mech CLI | `278824ad8a46bbf7fda52474d93bfcdd0fa86698938979181533fb6459b32a69` |
| [Builds](builds.json) | `69c016e03f54dd99ad4df8978ecb0aba77308c00a9d951e61ddfb52a0bebf362` |
| [Schedule](schedule.json) | `0083e44a9c8caef8a17359a145cd296d5712d49c52e97aa0d5be51fc30473f4b` |
| [Input and answer manifest](../../balanced/inputs.json) | `3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861` |

[Reproduction instructions](REPLAY.md) · [Rejection tests](test_release.py) · [Independent recount](raw_check.py)
