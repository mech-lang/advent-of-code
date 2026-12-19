# Advent of Code 2026 on Apple M1 · December 19 follow-up

**339 wins, 13 inconclusive comparisons and no clear losses out of 352.** The [previous replay](../startup/README.md) recorded 334 wins. All 352 paired medians now favor Mech, but 13 comparisons still admit parity under the [decision fixed before timing](PLAN.md). This measures these 34 builds and four known inputs per day on one shared M1.

[All 12 days, outstanding comparisons and times](TABLES.md) · [Every changed or unresolved decision](changes.csv) · [Replay](REPLAY.md)

## What moved

| Day | Previous | Current | Result |
|---|---:|---:|---|
| 1 | 28/32 | 30/32 | Against ednl's C program, 6/8 launches and 8/8 resident comparisons cleared both tests. Mech-first launches on A and B remain open. Both orders and windows cleared against Nim. |
| 2 | 30/32 | 27/32 | Three previous wins became inconclusive. Two Mech-first launches against extractedtarball's C program and three C-first resident comparisons against ednl remain open. |
| 5 | 28/32 | 32/32 | All four previously open Mech-first launch comparisons against C cleared both tests. |
| 8 | 8/16 | 10/16 | Mech-first launch cleared on B and C-first resident cleared on the original. Three launches and three resident comparisons are still open. |
| Other eight days | 240/240 | 240/240 | All prior wins remained clear. |
| **Total** | **334/352** | **339/352** | **Eight wins gained, three previous wins now inconclusive.** |

The seven unresolved launches all occurred with Mech first. The six unresolved resident comparisons all occurred with C first. Eight of these 13 passed the individual check alone. The remaining five were inconclusive under both checks. Grouping reduces precision and can reveal changes over time. These data alone cannot separate that uncertainty from a systematic order effect.

**Day 1** has two particularly narrow margins. Its paired launch medians with Mech first on A and B were 0.995585× and 0.994415× C. The grouped upper bounds were 1.000556 and 1.000441. Both are above one. The Day 1 C program passed the four timed inputs and failed a historical example. The comparison is limited to those timed inputs.

**Day 2** is a regression in the count of clear wins. The [controlled comparison of the shared reader](../reader/README.md) found no clear improvement on these short inputs and showed a possible launch cost. The full replay cannot establish that any single edit caused the change. The next investigation should isolate startup and first-read costs on small commands.

## Method and scope

There are 12 Mech programs and 22 retained peers, with 1–3 peers per day. The table counts a separate comparison for each peer, dataset, timing window and launch order. Launch spans process startup through exit. Resident measures the original pipe input-to-answer window. All 96 windows combining both orders favored Mech against the retained field. Separating orders gave 169/176 clear wins at launch and 170/176 resident. The combined windows answer a different question.

Each order split has 1,024 pairs. Wins require the individual upper bound and the upper bound for 32 consecutive group medians to be below one, each with family size 352. The analysis uses raw times. We kept every scored observation, all four warmups per visit, and every comparison that worsened. The [precommitted schedule](schedule.json) ran once on macOS 26B131, approximately 16:04–16:42 UTC. A process check found no active compiler before launch. Background services, brief status checks and documentation work were present. The machine was not isolated. This replay does not update the separate Day 10 maze suites or establish general language performance.

## Attribution

The [compiler revision](https://github.com/mech-lang/mech/commit/4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445) includes [ordered counting for wide key ranges](../ordered/README.md), [reuse of proven integer comparisons](../guards/README.md), [storage selection at link time](../frame/README.md), [direct text output](../transfers/README.md) and [shared input validation](../reader/README.md). Those separate experiments compare changes directly. This replay compares the resulting build with the same peer programs. Changes in the score between sessions cannot be attributed entirely to code changes.

All twelve Mech programs, dependencies and options are unchanged at **424 nonblank lines** total. Nine application objects, all twelve prebuilt host object hashes and ten linked executables changed relative to the startup study. Days 6 and 11 retained the same linked bytes. The [source diff counts](lines.tsv) from cac16c2 to 4ffdf7f include comments and whitespace. Splitting the 74 test lines in the optimizer file from production gives +147/−9 compiler logic, +97/−15 build and link integration, +46/−18 runtime and +130/−9 tests. Mech library and submitted source changes were both zero.

## Evidence

* [Compiler and application identities](builds.json), [736 repository checks](checks.txt), [811 additional checks on these same builds](../reader/additional.txt), [48 exact private output checks by digest](../reader/private.csv) and [submission and fixture protection tests](test_panel.py).
* [272 preflights](preflight.ndjson), [565,760 process records](samples.ndjson.gz), [1,408 visit comparisons](by-visit.csv), [176 pairs pooled across orders](by-peer.csv), [96 windows](by-window.csv) and [352 order splits](by-order.csv).
* [Plan checksums](PLAN.sha256), [archive checksums](SHA256SUMS) and [reproduction instructions](REPLAY.md).
