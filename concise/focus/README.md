# Day 8 and Day 10 after two changes to the thin host

16 December 2026 · Apple M1 · macOS 26B131 · [Compiler 5e55032](https://github.com/mech-lang/mech/commit/5e55032c12fded16e461f6a33a9eb8586848b061) · [Frozen plan](https://github.com/mech-lang/advent-of-code/blob/1a66cb2089f5441cf4d4c8560ad812e9437e537d/concise/focus/PLAN.md) · [Verification](REPLAY.md)

**Day 10 cleared 48/48 against Nim on the first audit panel**, including
the Wilson layout where Nim had won after startup twice. The second panel
also cleared 48/48. **Day 8 cleared 8/8 against C**, including 8/8 using
64-round groups. Its launch results still depended on order.

The [23-line Day 8 solver](../../day-08/compact.mec) and [36-line Day 10
solver](../../day-10/fast.mec) are unchanged. All 12 program objects, sources,
dependencies, compilation options and configurations matched the previous
[balanced build](../balanced/plan.json). The [runtime images](builds.json)
changed. Only the two days below were timed again. All these inputs were
already known. This study measures these particular builds on this machine.

## Which results cleared the test?

Each cell in the main count reports wins, inconclusive results and losses.
A pair consists of one invocation of each executable. Each input has two
windows, launch to exit and after startup. The latter starts with delivery
of the remaining input after the first byte is consumed and ends at the
last output read. It includes transport and scheduling. The two windows
come from separate invocations.

| Panel | Inputs | Pairs per window | Win / open / loss | Mirrored wins | Joint wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| [extra](extra/comparisons.csv) | 24 | 128 | 48 / 0 / 0 | 48 | 48 |
| [holdout](holdout/comparisons.csv) | 24 | 128 | 48 / 0 / 0 | 48 | 48 |
| [mazes](mazes/comparisons.csv) | 50 | 128 | 100 / 0 / 0 | 100 | 100 |
| [variants](variants/comparisons.csv) | 3 | 128 | 6 / 0 / 0 | 6 | 6 |
| [day8](day8/comparisons.csv) | 4 | 2048 | 8 / 0 / 0 | 8 | 8 |
| [control](control/comparisons.csv) | 1 | 128 | 2 / 0 / 0 | 2 | 2 |
| [text](text/comparisons.csv) | 4 | 2048 | 3 / 5 / 0 | 4 | 3 |

* **extra** and **holdout** are the first and second auditor panels.
  **mazes** includes the original input. **variants** adds the three
  other daily inputs. These four panels cover 101 distinct Day 10 layouts
  against [p88h's Nim entry](../balanced/plan.json).
* **day8** compares four inputs against ednl's C entry. **control** and
  **text** directly compare the new and previous Mech executables on the
  Wilson layout and the four Day 8 inputs. These controls revisit the same
  inputs and do not count as additional wins against Nim or C.
* The [planned analysis](PLAN.md) uses a two-sided 95% sign interval for
  paired time ratios with a Bonferroni adjustment. A win requires the
  upper endpoint below 1. Mirrored results combine adjacent rounds with
  opposite orders using a geometric mean. The joint column applies a
  single 220-comparison adjustment to the full study, including controls.

## What changed on the Wilson layout?

On `wilson-9318045225968458554`, the [independent replay](../replication/replay/extra/comparisons.csv)
found a 1.050× paired ratio after startup. The new run and the direct
control below use the same workload and oracle. Times are medians in µs.
The ratios are medians of paired ratios, so dividing the two time columns
can give slightly different numbers. Lower ratios favor the new build.

| Panel | Window | New Mech µs | Comparison µs | Paired ratio [interval] |
| --- | --- | ---: | ---: | --- |
| [extra](extra/comparisons.csv) | launch | 4,691.042 | 5,161.958 | 0.906× [0.898, 0.919] |
| [extra](extra/comparisons.csv) | resident | 1,973.979 | 2,250.250 | 0.883× [0.866, 0.891] |
| [control](control/comparisons.csv) | launch | 4,596.374 | 5,108.312 | 0.903× [0.897, 0.906] |
| [control](control/comparisons.csv) | resident | 1,976.375 | 2,468.084 | 0.801× [0.798, 0.804] |
| [day8](day8/comparisons.csv) | launch | 2,346.854 | 2,384.583 | 0.985× [0.980, 0.991] |
| [day8](day8/comparisons.csv) | resident | 22.541 | 22.834 | 0.980× [0.973, 0.987] |
| [text](text/comparisons.csv) | launch | 2,356.312 | 2,368.584 | 0.995× [0.990, 0.999] |
| [text](text/comparisons.csv) | resident | 22.459 | 22.708 | 0.987× [0.980, 0.996] |

The **shared graph index** explained most of the improvement. The five
regions together contain 3,166 walkable cells in a span of 9,111 keys.
The previous policy selected direct lookup for spans no larger than
twice the entry count. Each region qualified individually. The combined
map fell back to binary search over sorted triples. Constructing graph
edges checks four candidate moves per cell, or 12,664 probes.

The [new representation rule](https://github.com/mech-lang/mech/blob/5e55032c12fded16e461f6a33a9eb8586848b061/src/cli/commands/templates/thin_flow.rs.in#L3613-L3647)
compares actual payload sizes for any scalar coordinate map. The two
headers have equal size. A direct map needs one word per position and
one presence bit per position if it has holes. Here that costs
9,111 + 143 = **9,254 words**, below the **9,498 words** for sorted
triples. Larger sparse spans still use sorted entries. No seed, maze
shape or solver operation appears in the decision.

| Diagnostic stop | Previous ms | New ms |
| --- | ---: | ---: |
| Read rows and identify regions | 0.016 | 0.017 |
| Build floor map and locate robots and shelters | 0.275 | 0.298 |
| Construct the reversible graph and distances | 1.198 | 0.713 |
| Partition work across regions | 1.203 | 0.716 |
| Compute initial search bounds | 1.865 | 1.371 |
| Solve all five regions | 2.513 | 2.016 |
| Region 1 alone, complete solver | 0.305 | 0.305 |
| Region 2 alone, complete solver | 1.186 | 1.184 |
| Region 3 alone, complete solver | 0.448 | 0.448 |
| Region 4 alone, complete solver | 0.627 | 0.626 |
| Region 5 alone, complete solver | 0.942 | 0.949 |

Building the floor map alone cost about 23 µs more. By the time the
graph was indexed, the cumulative saving was 485 µs, close to the
497 µs saved by the complete solver in this diagnostic. Region 2 still
took about 1.18 ms in isolation. It was the longest individual search
and changed by only about 2 µs.

These [diagnostic medians](profile-summary.csv) use 32 rounds after two
warmups. The first six rows are cumulative cut points in separately
compiled probes. Differences approximate stage costs because removing
consumers can change generated code. The last five rows run each region
alone. Their times include setup, and the full solver runs independent
regions concurrently. Adding these rows would overstate total latency.
[Probe generator](../focus_profile.py) · [Identities](probes.json) · [Observations](profile.csv)

## Day 8

The inline host now [seals its input after EOF](https://github.com/mech-lang/mech/blob/5e55032c12fded16e461f6a33a9eb8586848b061/src/cli/commands/templates/thin_main.rs.in#L359-L380)
and can [append immutable concatenations](https://github.com/mech-lang/mech/blob/5e55032c12fded16e461f6a33a9eb8586848b061/src/cli/commands/templates/thin_flow.rs.in#L270-L297)
in the unused suffix of that buffer. The input and previously published
strings retain their own bytes. Larger results and hosts without such
space still use owned strings. This changes storage for text operations,
leaving the password algorithm intact.

### Against C

| Input | Launch [interval] | After startup [interval] |
| --- | ---: | ---: |
| original | 0.985× [0.980, 0.991] | 0.980× [0.973, 0.987] |
| changed | 0.985× [0.980, 0.990] | 0.977× [0.968, 0.987] |
| blind-a | 0.985× [0.980, 0.990] | 0.983× [0.977, 0.989] |
| blind-b | 0.985× [0.981, 0.990] | 0.974× [0.965, 0.985] |

### Against previous Mech

| Input | Launch [interval] | After startup [interval] |
| --- | ---: | ---: |
| original | 0.995× [0.990, 0.999] | 0.987× [0.980, 0.996] |
| changed | 0.998× [0.993, 1.002] | 0.987× [0.981, 0.995] |
| blind-a | 0.997× [0.992, 1.001] | 0.996× [0.987, 1.002] |
| blind-b | 0.997× [0.993, 1.002] | 0.992× [0.984, 1.000] |

Only three direct improvements were clear. They were launch and
after startup on the original input, and after startup on the changed
input. Five were inconclusive. Grouping 64 rounds leaves only the
changed input after startup clear against the previous host. The
8/8 result against C and the change from the old host therefore
answer different questions.

### How much does order matter?

Each column counts results out of four. Grouping tests the interval on
32 medians of 64 consecutive ratios. The two order columns count point
estimates below 1 within that order, without a significance test.

| Panel | Window | 64-round wins | New Mech first | Other first |
| --- | --- | ---: | ---: | ---: |
| [day8](day8/comparisons.csv) | launch | 4 | 4 | 0 |
| [day8](day8/comparisons.csv) | resident | 4 | 4 | 4 |
| [text](text/comparisons.csv) | launch | 0 | 4 | 0 |
| [text](text/comparisons.csv) | resident | 1 | 4 | 1 |

The order split changes the direction of the Day 8 launch comparison
against C. The balanced result describes the specified mix of orders.
The four inputs have the same length. Longer passwords and different
machines need separate measurements.

## Evidence

The [new builds](builds.json) passed the [12-day suite](checks.txt),
[17 native CLI checks](cli-check.txt), [three lower-level checks](bits-check.txt)
and [Day 10 validation](tests10.txt). [Day 8 boundary cases](text-checks.txt)
cover Unicode, malformed input, longer outputs and storage transitions.
All 440 preflight checks passed. The archive includes 125,312 process
records with warmups. The [storage interruption](REPLAY.md#storage-interruption)
is recorded separately. Private puzzle inputs, source code from other
entrants and executables stay outside the repository.
