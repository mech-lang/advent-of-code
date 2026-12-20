# Twelve short Mech solutions

Each entry reads stdin and prints both answers, or one answer on Day 12.
Together they use **424 nonblank lines**, including all local dependencies. Counting the same way gives **1,201 lines** for the earlier programs. The median went from 51 to 39 lines. The original 968-line total and median of 42 counted only the entry files.

The [source inventory](footprint.csv) includes imports, constraints, comments and headings. The older [Day 9 entry](results/sources/day-09/compact.mec) used 30 lines plus 153 in [grid](results/sources/day-09/library/grid.mec) and 80 in [circuit search](results/sources/day-09/circuit.mec). The current [40-line program](../day-09/short.mec) includes its search and backtracking. The [build check](check.py) rejects local dependencies in the short programs. Both counts exclude the standard library. Source size fell from 61,874 to 26,262 bytes. Of 424 current lines, 74 exceed 100 characters, including 60 on Days 5, 9 and 12.

## Latest complete Advent timings on the M1

The [full 352-row timing table](word-index/bounds/TIMINGS.md) and [CSV](word-index/bounds/timings.csv) compare the 12 short programs with 22 specific submissions on four familiar inputs per day. All 352 median ratios favored Mech. Requiring both uncertainty checks separately in each order gave **345 clear wins, seven inconclusive comparisons and zero clear losses**. Launch cleared 170/176 and resident cleared 175/176. [Daily totals and margins](word-index/bounds/TABLES.md) identify the seven open comparisons on Days 1, 7 and 8.

[All timing tables by panel, including the 22 original-input pairs](word-index/timing-list/README.md) · [Download 2,816 labeled rows](word-index/timing-list/timings.csv)

The [December 20 replication](word-index/precision/README.md) stopped on a disk write in its eighth panel. All seven completed panels and the partial eighth panel are retained. The fixed plan requires the complete sample, so the replication has no combined score. The tables below describe previous runs.

## December 19 release replay on the M1

The [full comparison on compiler 1608ba0ed3](word-index/renewal/README.md) gave **341 clear wins, 11 inconclusive comparisons and zero clear losses**. Launch cleared 169/176 and resident cleared 172/176. Keeping both launch orders separate, Day 1 reached 28/32, Day 2 reached 27/32 and Day 8 reached 14/16. The other nine days cleared 272/272. All eleven unresolved comparisons were against C. The 12 Mech programs, 22 competing builds and four familiar inputs per day are unchanged.

Seven comparisons became clear wins and five earlier wins became inconclusive. Pooling the two orders gave 96/96 wins. The separate orders determine the score. The [compiler comparison](word-index/vector/README.md) found faster inner work on Day 8 and inconclusive end-to-end differences against the prior compiler. This field result cannot attribute the change in wins to one optimization.

[All days and timing margins](word-index/renewal/TABLES.md) · [Decision changes](word-index/renewal/changes.csv) · [First rejected preflight](word-index/renewal/initial/preflight.ndjson) · [Raw data](word-index/renewal/samples.ndjson.gz) · [Verification and replay](word-index/renewal/REPLAY.md)

## December 19 M1 follow-up

The [preceding full replay](word-index/field/README.md) gave **339 clear wins, 13 inconclusive comparisons and zero clear losses** against 22 retained programs. Both launch orders together gave 96/96 winning windows. Requiring both uncertainty checks in each order gave 169/176 launch and 170/176 resident wins. All 12 Mech sources stayed unchanged.

[Results by day and every open comparison](word-index/field/TABLES.md) · [Changes from the startup study](word-index/field/changes.csv) · [Raw measurements](word-index/field/samples.ndjson.gz) · [Reproduction](word-index/field/REPLAY.md)

Day 5 reached 32/32. Day 1 reached 30/32, including 6/8 launch and 8/8 resident comparisons against C. Day 8 rose to 10/16. Day 2 fell from 30/32 to 27/32. The other eight days kept all 240 wins. All 13 open comparisons were against C. The inputs were already known. This result covers these submissions on this M1.
The [process profile and storage comparison](word-index/stages/README.md) show a roughly 64 KiB reduction in stack reservation for the new Day 2 executable. All eight timing intervals against the previous Mech release included parity. These comparisons leave the peer results above unchanged.

**Resident timing correction.** The collector sends one untimed readiness byte, waits for consumption, then times the remaining input through the read that completes the answer. The original plan described the start as the first input byte. The same code ran on both sides.

## December 19 startup results on the M1

The [startup study](word-index/startup/README.md) measured 12 Mech programs against 22 retained competitors on four inputs, in two timing windows and both launch orders. Requiring both the individual and grouped bounds to favor Mech gave **334 wins, 18 inconclusive comparisons and zero confirmed losses**. Each entry below counts comparisons against a specific C program by ednl. [All 352 comparisons](word-index/startup/by-order.csv) · [Changes since the previous host](word-index/startup/changes.csv)

| Day | Window | Who ran first | Unresolved inputs |
|---|---|---|---|
| 1 | Launch | Mech | All four |
| 2 | Resident | C | Reserved A and B |
| 5 | Launch | Mech | All four |
| 8 | Launch | Mech | All four |
| 8 | Resident | C | All four |

Day 1 cleared 4/8 launches and 8/8 resident comparisons against C. The [follow-up on widely spaced keys](word-index/ordered/README.md) uses a separate compiler build. Its stress tests do not change these scores.

## Earlier December 19 M1 replay

[Day 10 cleared 28/28 comparisons against Nim](coordinate-maps/WIDTH.md) across 14 width variants, plus [202/202 on the earlier 101 layouts](coordinate-maps/README.md#earlier-layouts-on-the-final-build). The general runtime changes kept all twelve sources, dependencies and generated program objects unchanged.

The [daily replay](host-replay/README.md) cleared all 96 balanced windows across 22 retained competitors. Requiring a win in both orders left 80 wins, 14 inconclusive results and two Day 1 launch losses. [Runtime costs and direct controls](host-replay/CHANGES.md) · [Verification and replay](host-replay/REPLAY.md)

## Day 8 host edits and position bias

The [four-build M1 study](host-effects/README.md) reproduced the 4/8 mixed launch split with each combination of the two runtime edits. All 128 intervals for their effects included parity. For the current host, four of eight grouped launch comparisons favored Mech and cleared the prespecified 0.5% control checks. None of the mixed launch or after-startup comparisons cleared those checks. [Verification and second-machine replay](host-effects/REPLAY.md)

## Day 8 timing windows

In the [matched timing study](windows/README.md), Mech won **4/8** launch comparisons under the original schedule and **8/8** when launches ran together. Both host revisions showed that split. Identical C copies differed by about 60 µs in the original schedule, more than the observed 17–21 µs mixed-schedule difference when C went first. The revised host won **8/8** resident comparisons under each schedule.

## Earlier Day 8 launch order study

In the [matched replay against ednl's C submission](launch/README.md), the program that ran first was faster on all four inputs. The new Mech executable is 16% smaller. The host change did not produce a statistically clear speedup over its predecessor. [Separate controls](launch/joint/summary.csv) show that even identical copies can be sensitive to launch position.

## Day 8 and Day 10 follow-up

The [two-day study](focus/README.md) keeps all 12 solver objects unchanged and measures the new host on Days 8 and 10. Day 10 cleared **48/48** on each auditor panel against Nim, including the Wilson loss below, and **100/100** on the earlier layouts. The old map representation slowed down graph construction when all regions shared one index. Day 8 cleared **8/8** against C, including 8/8 with 64-round grouping. Its launch lead depended on execution order. [Checks and replay](focus/REPLAY.md)

## Earlier independent replay

The [independent replay](replication/README.md) reproduced the [balanced study](balanced/README.md) on the same M1 with the same images. Mech cleared all 96 daily windows against 22 retained programs under the planned rule. Grouping 64 rounds at a time left 91 wins clear in both sessions. Day 8 accounts for all five exceptions. The launch result depended on execution order on Days 1, 2, 5 and 8. Day 8 after startup also changed direction with order.

[Day 10](replication/README.md#where-the-graph-library-helped) cleared 100/100 on the earlier layouts and 47/48 on the first auditor layouts against Nim in each run. Nim won the same Wilson layout after startup. A separate set of 24 new layouts gave Mech 48/48. The [graph library revision](https://github.com/mech-lang/mech/commit/097f77d577c2b1a92e3cd14e9a028cb6c023b95a) preserves pending states when the two-tree queue fills. Only the Day 10 image changed from the field study. [Raw records and verification](replication/README.md#verify-the-evidence)

## Previous field study

The [December 16 follow-up](field/README.md) used one frozen build for both windows and all inputs. Mech cleared **24/24** windows against the 22 retained programs on the original inputs and **19/24** on the changed inputs. Five comparisons remained inconclusive. A separate Day 10 challenge cleared **99/100** windows against Nim, with one unresolved after-startup comparison on a fresh layout.

See [all twelve days](field/README.md#all-twelve-days), [all 50 Day 10 layouts](field/mazes/comparisons.csv), [the graph and compiler changes](https://github.com/mech-lang/mech/commit/5425a1e623b12153bd51f38e2dcc961c63c92406) and [how to verify the measurements](field/REPLAY.md). The [reading copies](field/reading/README.md) of Days 5, 9 and 12 show the cost of formatting long lines. All three compiled to the same program objects as their timed sources.

## Earlier performance measurements

The Mech median was lower than every retained peer in 24/24 windows. **24/24 cleared the simultaneous interval test** against all competitors for their day. Grouping adjacent reversed rounds gave 24/24. This is one run on the original inputs. Previous runs had unresolved margins. See the [2,048-round all-day report](paired/frontier/README.md) and the [52-window Day 10 challenge](frontier/README.md). The sources were tuned on known inputs. The results compare these programs and builds on one Apple M1.

The [earlier all-day replay](paired/README.md#graph-search-replay) found lower Mech medians in both windows on the original inputs. **18 of 24 comparisons were clear** against all retained peers. The [Day 10 study](order/README.md) shows why performance on one input needs qualification. In that earlier build Mech led Nim on all 18 arrangements of the original rooms. Nim led on all four sets of new rooms, which prompted the [shared queue and revised pair selection](frontier/README.md#where-the-speedup-came-from). The new build cleared 51/52 comparisons in the first study. A [blocked confirmation](frontier/replay/README.md) on all eight generated sets cleared 16/16 with the same binaries. The historical Reddit survey and its timings are unchanged.

## Earlier comparison with longer Mech programs

The December 15 table preserves the original timings and includes local dependencies in the source counts. Links point to the measured sources. Later improvements on Days 3, 5, 9 and 12 are recorded separately in the [latest report](paired/README.md).

Click a day for its Mech source. Times are medians in milliseconds. Each arrow goes from the audited source to the shorter self-contained selection, measured again together. One number means the same program serves both columns. The last column divides the short resident median by the audited resident median. A larger ratio means the short program took longer.

| Day | Nonblank lines | Launch to exit (ms) | Resident (ms) | Resident ratio |
|---:|---:|---:|---:|---:|
| [1](../day-01/fast.mec) | 26 | 2.4516 | 0.0299 | same source |
| [2](../day-02/both.mec) | 25 | 2.4114 | 0.0233 | same source |
| [3](results/sources/day-03/short.mec) | 83 → 40 | 2.8218 → 2.9550 | 0.3779 → 0.5096 | 1.35× |
| [4](../day-04/short.mec) | 95 → 40 | 2.5783 → 2.5753 | 0.1863 → 0.2040 | 1.09× |
| [5](results/sources/day-05/short.mec) | 223 → 40 | 2.5702 → 3.3858 | 0.1613 → 0.9588 | 5.94× |
| [6](../day-06/short.mec) | 41 → 38 | 2.5964 → 2.5856 | 0.1205 → 0.1191 | 0.99× |
| [7](../day-07/short.mec) | 43 → 40 | 2.6676 → 2.6629 | 0.2286 → 0.2251 | 0.98× |
| [8](../day-08/compact.mec) | 23 | 2.4180 | 0.0289 | same source |
| [9](results/sources/day-09/short.mec) | 263 → 40 | 3.5002 → 14.7219 | 0.9994 → 12.2740 | 12.28× |
| [10](../day-10/fast.mec) | 36 | 7.0542 | 4.6211 | same source |
| [11](../day-11/short.mec) | 59 → 36 | 2.4801 → 2.4545 | 0.0975 → 0.0977 | 1.00× |
| [12](results/sources/day-12/short.mec) | 284 → 40 | 3.7134 → 11.0856 | 1.2200 → 8.7576 | 7.18× |

Days 6 and 11 produced byte-identical executables for both versions. The small timing differences there illustrate run-to-run variation. For Day 1 the baseline is the audit’s 26-line follow-up. The archived Day 9 entry has SHA-256 beginning `fa3c3f6c`. The entry in commit `3d44d45` has 24 lines. [Build identities and dependencies](results/plan.json) record the exact comparison.

### How the earlier programs worked

- **[Day 3](results/sources/day-03/short.mec#L19)** packs three rays from each cell into unsigned words. For a fixed tree and vertical displacement, each bit represents a different horizontal displacement. The [word intersection](results/sources/day-03/short.mec#L35) checks the other three corners at once. The [range step](results/sources/day-03/short.mec#L42) advances by 64, so longer sides use additional blocks. The compiler only needs ordinary integer shifts and bitwise operations for this optimization. Reading the three rays before updating the array also lets it reuse the storage.
- **[Day 4](../day-04/short.mec)** tracks disagreements between known colors. For a line of at most eight symbols, the seven possible distances fit in seven bits. The masks 42 and 36 represent multiples of two and three. Longer lines and the joined barcode use the same period search over eight slots at a time.
- **[Day 5](results/sources/day-05/short.mec)** parses each button once. Octal display and single-digit replacement share a radix conversion loop. Every round visits only newly reached values. The four-digit limit applies to Part 2. The [longer source](../day-05/fast.mec) has a much faster specialized queue for common buttons.
- **[Days 6](../day-06/short.mec) and [7](../day-07/short.mec)** keep the graph traversal and the matrix solve. Day 7 multiplies the subject indicators by the coefficients directly and retains the residual checks.
- **[Day 9](results/sources/day-09/short.mec)** keeps reciprocal directions, forces pairs, and rejects early cycles. It stacks alternative boards when a guess is necessary. The first occupied tile in row order can only connect east and south. The final walk must cover every tile. The library version avoids many repeated walks by caching path endpoints.
- **[Day 11](../day-11/short.mec)** keeps the forward fold and the inverse count using jumps. [The longer explanation](../day-11/both.mec) derives the reflection and split rules.
- **[Day 12](results/sources/day-12/short.mec)** represents a floor cell as six pairs of faces at unit cost. Adjacent faces share a vertex only when the openings line up. Each level keeps the shortest paths between outer doors and compresses matching offsets consistently across room types. At the root all west entrances share one vertex and all east exits another. The weights count cells visited, so the answer subtracts one for the starting cell. The program recomputes paths at each level. The [longer version](../day-12/fast.mec) can reuse paths after checking the topology. The size of the boundary graph can grow rapidly when many doors stay connected.

### Verification of the earlier comparison

[All 736 checks](results/checks.txt) passed on the short programs, including 68 circuit cases and 32 workshop cases. Additional [source variants](variants.py) rebuilt Day 3 using 1, 17 and 31 bits per block. Each passed the same 71 tests as the 64-bit version. For Day 12, 300 generated maps at smaller depths were expanded completely and checked by breadth-first search. They included 90 unreachable maps. [Variant results](results/variants.txt)

The [earlier Day 3 source](results/sources/day-03/short.mec) uses explicit `and` and `or` calls and builds with the [recorded v0.4 snapshot](https://github.com/mech-lang/mech/tree/1a317d47ea116b64145ec6d41f3cbbd189f85188). The [first infix rewrite](paired/initial/sources/day-03/short.mec) reproduced its object and executable byte for byte. The current program uses population count and has its own measurements. The [build and replay instructions](paired/README.md#reproduction) apply to the current sources.

### Timing evidence

The December 15, 2026 run used one Apple M1, macOS build 26B131, Cranelift thin AOT, and the same compiler binary for all entries. Launch timing includes process creation, input, output and exit. Resident timing starts when the rest of the input is sent after the process consumes one readiness byte. It ends with the last answer byte. Both windows include pipe and scheduling costs. Each program uses one executable for both windows. The [collector](../benchmarks/post-advent/qualification/seven-days/confirmation/collect.py) checks the running image, the complete ordered stdout, empty stderr and successful exit.

Each of 20 builds ran in 128 measured rounds and four warmups per window. Adjacent rounds reverse the randomized order. The [5,280 observations](results/samples.ndjson) include warmups. The [medians](results/medians.csv) exclude them. No batch adjustment is applied. The numbers describe these builds on these inputs, which also informed development. They do not establish a language ranking.

Recalculate medians without puzzle inputs or binaries using Python 3.11 or newer.

```sh
python3 -B concise/footprint.py | cmp - concise/footprint.csv
python3 -B concise/timing.py concise/results | cmp - concise/results/medians.csv
```
