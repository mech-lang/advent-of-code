# Day 1 on the M1 with the shared host update

**4/8 launch wins, 4 inconclusive, 0 losses. Resident wins were 8/8.** The launch target requires a win against the retained ednl C program with either program starting first. This candidate still misses that target. No timing was adjusted for launch order.

[Compiler and host](https://github.com/mech-lang/mech/commit/38b929d6c65e6bde5f3302c3e591a8d6e6852946) · [Unchanged Mech source](../../../day-01/fast.mec) · [Plan before measurement](PLAN.md) · [Offline verification and replay](REPLAY.md) · [Previous index-only experiment](../README.md)

## Day 1 results

The table uses the median of the paired Mech/C ratios in each order, with 1,024 pairs per cell. Values below one favor Mech. The difference is the median of the paired differences in µs. Because each pair is kept together, these estimates can differ from dividing or subtracting the two separate process medians.

| Input | Launch, Mech first | Difference | Launch, C first | Difference | Resident, Mech first | Resident, C first |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0.99851× | −3.564 | 0.96904× | −75.980 | 0.91340× | 0.60485× |
| Changed | 1.00066× | +1.542 | 0.96998× | −73.250 | 0.91693× | 0.62997× |
| Reserved A | 1.00021× | +0.500 | 0.97004× | −73.188 | 0.91668× | 0.60407× |
| Reserved B | 0.99935× | −1.521 | 0.97167× | −68.334 | 0.89833× | 0.60611× |

All C-first launches cleared both bounds. Two Mech-first medians fell below one. **Every Mech-first launch interval included parity.** The original C program failed a historical example. It was retained because it passed the exact checks on each measured input.

| Mech-first launch | Index only | Updated host | Individual-pair interval | Grouped interval |
|---|---:|---:|---:|---:|
| Original | 1.00322× | 0.99851× | 0.99408–1.00247 | 0.98995–1.00814 |
| Changed | 1.00577× | 1.00066× | 0.99721–1.00475 | 0.99542–1.00727 |
| Reserved A | 1.00263× | 1.00021× | 0.99622–1.00438 | 0.99546–1.00675 |
| Reserved B | 1.00553× | 0.99935× | 0.99433–1.00409 | 0.99567–1.00514 |

The intervals are paired sign intervals corrected over 352 comparisons, evaluated on individual ratios and on medians of consecutive groups of 32. We required both upper bounds below one. The builds ran in separate sessions. Use the direct comparison below to assess the change itself. [Full precision results](day-one.csv) · [All 352 order splits](by-order.csv)

## What changed and how much it helped

The prebuilt Darwin arm64 small host previously bound three memory routines at launch. It now handles short copies, fills and zeroing locally and resolves platform routines on demand for transfers larger than a 16 KiB page. The same object serves five programs. It receives pointer and size arguments, with no access to puzzle identity or benchmark order. The loader still uses its ordinary protections. The signal and error handling paths are unchanged.

The [direct host comparison](../screen/follow-up/results.txt) alternated builds on the same reader and workloads before qualification. The chosen variant (`page`) took 0.993–0.996× the index build's launch time across the four inputs. All four launch intervals favored it. None of its four resident intervals excluded parity. The extra change in `together` was dropped after a resident regression. These were development measurements.

The [additional main diagnostic](inside-summary.csv) showed a cost inside the program. On all four inputs, the bracket from main entry to return, including I/O, grew by a paired median of 0.250–0.333 µs. This is consistent with trading less startup work for slightly more work in the program. The bracket uses instrumented builds of the same code and is excluded from the scores. [All 8,224 diagnostic observations](inside.csv)

The remaining constraint is launch time outside the measured calculation and its variation with position. The four grouped upper bounds sit 0.51–0.81% above parity. At the observed C medians that corresponds to roughly 12–20 µs, while the entire instrumented main took about 11.5–11.7 µs. This comparison gives a scale for the problem. It is neither a bound on future optimizations nor a correction to the data. The [earlier identical-copy tests](../controls/all-phases.csv) found a position effect on this schedule. This new build did not repeat those controls.

## Impact beyond Day 1

The 34 programs produced 565,760 measurements including warmups on one Apple M1 running macOS 26B131. The inventory contains 12 Mech programs and 22 peers. With orders balanced, the candidate cleared all 96 windows. Requiring both orders gave 73 wins and 23 open windows with individual pairs, 72 wins and 24 open with groups. Same-order conclusions for each application matter more than the pooled total.

Among the five programs using the modified host, Days 3, 4 and 11 retained all eight two-order wins. Day 2 had three clear resident windows in the index study and none here under the joint rule. A subsequent [direct Day 2 comparison](regression/results.txt) on those two Mech builds had all eight intervals crossing one, including resident point estimates of 0.998–1.002×. It did not establish either equivalence or a regression. No cases were removed. The seven other Mech images were byte identical to their previous versions. The programs, inputs and optimization choices were known during development.

[All 96 windows](by-window.csv) · [176 comparisons](by-peer.csv) · [Visit records](by-visit.csv) · [Preflight](preflight.ndjson) · [All raw observations](samples.ndjson.gz)

## Correctness and change accounting

All 12 application objects stayed byte identical to the index study. All five new executables matched the chosen development variant. Day 1 remains 26 nonblank lines. Its executable shrank from 83,224 to 83,096 bytes. The host change added 172 runtime-template lines including comments and assembly, plus 64 test lines. It added zero solver, shared-library or compiler-emitter lines. The preceding index change is [accounted for separately](../README.md).

[736 repository cases](checks.txt), [811 review cases](additional.txt), [640 independent generated-program checks](check-queries.csv) and [131,976 guarded-buffer checks](guards.txt) passed. A new offline inventory test initially mutated shared expected metadata between visits. Copying its expected value per visit fixed that test. The collector and scored records were untouched. [Build identities](builds.json) · [Audit tests](test_host.py)
