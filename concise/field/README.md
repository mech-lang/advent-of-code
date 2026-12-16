# Advent 2026 after the graph search audit

**Follow-up.** The independent replay reproduced 24/24 on the original set
and gave 20/24 on the changed set. The open Day 10 case below became a
Nim win after startup on seed `2111382367245354537`. Mech took 3.6372 ms
and Nim 3.5228 ms, with a paired interval of 1.0095–1.0395. The
[balanced study](../balanced/README.md) includes this loss, a subsequent
library revision, two more daily inputs and the separate additional layouts.
The figures below retain the preceding build and original measurements.

The new build cleared **24/24 timing windows on the original inputs**
and **19/24 on one changed input per day**. Its medians were lower
in all 24 on both sets. On Day 10 it cleared **99/100** separate
comparisons against p88h’s Nim program. Results apply to these tuned
programs, these inputs and this Apple M1. They do not establish a
language ranking.

[Study plan](PLAN.md) · [Verification](REPLAY.md) · [Reading copies](reading/README.md)

## All twelve days

Each cell divides Mech's wall-time median by the **lowest individual peer
median** in that day and window. A value below 1 favors Mech. A lead
requires the upper bound on the paired ratio to fall below 1 against
**all** retained peers. An **open** result means the test could not
separate them. The ratios use raw observations. No batch adjustment
or startup subtraction enters the table.

| Day | Original launch | Original after startup | Changed launch | Changed after startup |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.9933× | 0.8585× | 0.9961× **open** | 0.7308× |
| 2 | 0.9895× | 0.9593× | 0.9900× **open** | 0.9487× |
| 3 | 0.8644× | 0.9417× | 0.8665× | 0.9535× |
| 4 | 0.9375× | 0.8972× | 0.9370× | 0.9368× |
| 5 | 0.9922× | 0.8888× | 0.9951× **open** | 0.8825× |
| 6 | 0.8899× | 0.9757× | 0.8957× | 0.9768× |
| 7 | 0.8421× | 0.9709× | 0.8490× | 0.9890× **open** |
| 8 | 0.9925× | 0.9802× | 0.9902× **open** | 0.9733× |
| 9 | 0.9020× | 0.9403× | 0.9066× | 0.9566× |
| 10 | 0.7535× | 0.6302× | 0.6588× | 0.5409× |
| 11 | 0.9005× | 0.8176× | 0.9180× | 0.6197× |
| 12 | 0.9552× | 0.9767× | 0.9546× | 0.9785× |

The [original inputs](original/comparisons.csv) gave **24/24 clear leads**.
The 32- and 64-round checks also cleared all 24 in this run. Day 1 launch
was close, 2.361 ms versus 2.377 ms for C. A change of only 16 µs could
erase that difference. That C entry passed the timed input but failed
the [two-digit example](../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up).

On the [changed inputs](changed/comparisons.csv), **19/24 were clear**.
The five unresolved cases were launch against C on Days 1, 2, 5 and 8,
and after startup against Go on Day 7. Grouping adjacent reversed
rounds left the counts unchanged. All 68 [preflight checks](changed/preflight.ndjson)
passed. This study had 192 rounds per window versus 2,048 in the
original replay. A smaller sample makes a small lead harder to resolve.
The gap in clear counts alone cannot quantify generalization.

The [generator](../changed_inputs.py) preserves byte length. It relabels
and shuffles the inventory, shuffles waypoint colors, moves trees at
fixed density, and creates a periodic stripe with erasures. It replaces
an append button, relabels the graph while keeping the three anchors,
swaps coordinate axes and reorders equations, and replaces the password seed.
It turns the circuit board by 180°, generates new mazes for every region,
shuffles the instructions and turns both diagrams of each workshop room
by 180°. The last transformation preserves the shortest crossing. Eleven
of twelve pairs of input versions have different output bytes.

## Day 10 across 50 layouts

The previous audit found 11 Nim leads in the 16 comparisons that
replaced **all five regions**. On those same eight inputs the revised
Mech build cleared all 16. For seed 69121605 the audit recorded
8.66 ms for Mech after startup. In this replay Mech took 2.609 ms
and Nim took 2.975 ms. These are different runs. The earlier
measurement motivated tuning and is not a paired before/after estimate.

| Layouts | Count | Launch leads | After-startup leads | Open | Nim leads |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reordered originals | 18 | 18 | 18 | 0 | 0 |
| Earlier Kruskal replacements | 8 | 8 | 8 | 0 | 0 |
| Audit, region two only | 8 | 8 | 8 | 0 | 0 |
| Audit, all five regions | 8 | 8 | 8 | 0 | 0 |
| Fresh, all five regions | 8 | 8 | 7 | 1 | 0 |

The **one unresolved comparison** was after startup on fresh seed
2111382367245354537. The median was 3.524 ms for Mech and 3.505 ms
for Nim. The paired interval was 0.9935× to 1.0314×. We kept that
case and did not retune the build. The other 99 cleared the test.
The [full table](mazes/comparisons.csv) has all 100 intervals.
Each layout has 128 paired rounds per window, in four passes of 32.

### All five regions replaced

Times below are medians in milliseconds. The first eight layouts
were available during development. The final eight use seeds derived
from the frozen compiler commit and were first generated after it.
The size and number of rooms are fixed. These replacements are
spanning trees, so they do not cover every legal maze.

| Input | Mech launch | Nim launch | Ratio | Mech after startup | Nim after startup | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| every-69121600 | 5.106 | 5.592 | 0.9130× | 2.471 | 2.787 | 0.8864× |
| every-69121601 | 4.966 | 5.773 | 0.8603× | 2.245 | 2.965 | 0.7573× |
| every-69121602 | 4.665 | 5.411 | 0.8622× | 2.041 | 2.626 | 0.7771× |
| every-69121603 | 5.026 | 6.078 | 0.8268× | 2.378 | 3.272 | 0.7267× |
| every-69121604 | 5.263 | 6.209 | 0.8476× | 2.571 | 3.397 | 0.7570× |
| every-69121605 | 5.273 | 5.845 | 0.9021× | 2.609 | 2.975 | 0.8768× |
| every-69121606 | 7.046 | 10.621 | 0.6634× | 4.348 | 7.785 | 0.5585× |
| every-69121607 | 4.953 | 5.219 | 0.9491× | 2.293 | 2.437 | 0.9409× |
| new-13645664749878175479 | 4.806 | 5.302 | 0.9065× | 2.126 | 2.521 | 0.8434× |
| new-14190596507161329964 | 5.028 | 5.288 | 0.9508× | 2.390 | 2.496 | 0.9577× |
| new-14241085773734093759 | 6.773 | 10.812 | 0.6264× | 4.082 | 7.973 | 0.5120× |
| new-16659712553164860763 | 5.493 | 5.865 | 0.9365× | 2.841 | 3.071 | 0.9251× |
| new-2111382367245354537 | 6.231 | 6.310 | 0.9875× | 3.524 | 3.505 | 1.0055× **open** |
| new-3946528602753502425 | 5.925 | 6.258 | 0.9468× | 3.259 | 3.536 | 0.9216× |
| new-6600393481407690494 | 5.050 | 5.814 | 0.8685× | 2.405 | 3.048 | 0.7891× |
| new-9421233852426791020 | 4.904 | 5.593 | 0.8769× | 2.263 | 2.765 | 0.8184× |

The [independent projection check](projections.txt) agreed with both
answers on all 50 of these inputs plus the separately generated Day 10
input in the changed all-day study. It used the auditor’s external C++
reference on 115 distinct regions, then multiplied the five regional
answers for each part. The reference computes exact distances for
projections of up to three factors. It supplied no timings.

## Where Day 10 changed

[The solution](../../day-10/fast.mec) remains 36 nonblank lines. The
[compiler and library commit](https://github.com/mech-lang/mech/commit/5425a1e623b12153bd51f38e2dcc961c63c92406)
makes two changes that affect the comparison.

* **Compiler and thin host.** A materialized row of records can be
  partitioned when the compiler verifies an independent loop body
  with private work buffers. Workers share read-only row snapshots
  and concatenate results in source order. Failed speculation falls
  back to serial execution before publication. The macOS host uses
  libdispatch. On this input that lets the five separate regions run
  concurrently. The [regression](https://github.com/mech-lang/mech/blob/5425a1e623b12153bd51f38e2dcc961c63c92406/tests/canonical_native_build.rs#L6780)
  uses arithmetic on numbered records, including an invalid record.
* **Mech graph library.** In a tree, moving to a root requires following
  the labels of the unique path in order. A sequence that solves two
  factors has to contain both words as subsequences. Their shortest common
  supersequence is a lower bound. The [library](https://github.com/mech-lang/mech/blob/5425a1e623b12153bd51f38e2dcc961c63c92406/src/stdlib/source/graph/search/product.mec#L574)
  tabulates that bound for all vertex pairs when the product has at least
  three eligible tree factors and the tables fit a one-MiB budget.
  It uses exact pair distances for small components, all pairs up to a
  budget of 16, and a distance-based selection above that. The initial
  queue size also changed. These budgets were tuned on known examples.
  The new compiler pass checks properties of the loop and its data.
  The pair selection and route bounds are expressed in Mech.

These effects were measured together. The comparison cannot assign a
particular share of the gain to either change. Both entries may use
more than one core. A wall-time advantage says little about CPU time,
memory or energy.

## What the trials cover

The [published plan](https://github.com/mech-lang/advent-of-code/blob/89024c7c6bd2774b372d5bb224cc2431cc6f229f/concise/field/PLAN.md)
fixes the three analyses. The original trial had already started when
that document was committed. Before generating the changed inputs, we
[corrected blank-line handling](https://github.com/mech-lang/advent-of-code/commit/cae698a)
for the Day 12 half-turn. No new seed or solver was selected in response
to a result.

The machine was an Apple M1 running macOS 26B131. All twelve entries
used the standard Cranelift thin AOT build. Launch includes process
creation, input, output and exit. After-startup timing starts with the
remaining input after a single readiness byte and ends when the full
answer arrives. Each sample starts a fresh process and includes
scheduling and pipe overhead. Every measured run checks the executable
identity, expected output bytes, stderr and exit status.

* [Original plan](original/plan.json) and [139,536 process records](original/samples.ndjson).
* [Changed plan](changed/plan.json) and [13,328 process records](changed/samples.ndjson).
* [Maze inventory](mazes/inputs.json), [schedule](mazes/schedule.json)
  and [28,800 process records](mazes/samples.ndjson).

Each record count includes four warmups per program per window per
trial or maze pass. Warmups are excluded from the estimates.
The CSVs report both the ratio of medians and the median paired ratio.
The interval applies to the **paired** statistic. Two-sided sign
intervals use a Bonferroni correction over 44, 44 and 100 comparisons
respectively. The `all_*` columns use 188 for a separate sensitivity
check. The `mirror_*` columns first take the geometric mean in each
pair of reversed rounds. The 32- and 64-round columns use the median
ratio within each contiguous group. Order balancing and grouping
cannot remove all dependence on a shared machine.

The [736 checks](original/checks.txt) were run with the same Mech builds.
The [graph controls](graph-cases.txt) compare 235 reversible graph
products, including 75 tree cases and 34 unreachable outcomes, with
exhaustive breadth-first search under two queue sizes. The [selection
probe](pairs.txt) includes 54 orderings under each of two budgets.
See also [13 focused compiler tests](compiler-tests.txt) and the
[reproduction instructions](REPLAY.md).

## Source cost

The [source inventory](../footprint.csv) counts 424 nonblank lines and
26,262 bytes across the timed programs, including local dependencies.
The three most densely written entries contribute 60 of the 74 lines
over 100 characters. The [reading copies](reading/README.md) of Days 5,
9 and 12 yield identical program objects and raise the total to 540
lines if substituted. The graph search module grew from 659 to 704
nonblank lines including documentation. The seven distinct standard-library
files named in the current build plans contain 1,045 lines in total,
including unused code. Those libraries are excluded from entry LOC.

The changed cases were chosen after seeing earlier results. They
exercise the same families of problems and cannot serve as a blind
test on future puzzles. The historical Reddit explorer uses other
builds, validation rules and participants. This study leaves it unchanged.
