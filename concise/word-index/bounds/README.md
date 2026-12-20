# Apple M1 Advent results after the three compiler changes

**345 clear wins, seven inconclusive comparisons and zero clear losses out of 352.** All 352 paired time medians favored Mech. Seven uncertainty intervals still reach parity. The launch result is 170/176 and the resident result is 175/176. This comparison covers 12 specific Mech submissions and 22 retained peer programs on four familiar datasets per day. It cannot establish a general ranking of languages.

[All timings](TIMINGS.md) · [Unrounded CSV](timings.csv) · [Daily counts and closest competitors](TABLES.md) · [Changed decisions](changes.csv) · [Plan published before collection](https://github.com/mech-lang/advent-of-code/blob/018565b6b1024509b61fda46ac5eefaabf01d741/concise/word-index/bounds/PLAN.md) · [Reproduce](REPLAY.md)

## What changed

| Day | Previous wins | Launch | Resident | Current wins | Remaining uncertainty |
|---|---:|---:|---:|---:|---|
| 1 | 28/32 | 12/16 | 16/16 | 28/32 | All four Mech-first launches against ednl's C |
| 2 | 27/32 | 16/16 | 16/16 | 32/32 | None |
| 7 | 32/32 | 16/16 | 15/16 | 31/32 | Mech-first resident on the changed input against erikade's Go |
| 8 | 14/16 | 6/8 | 8/8 | 14/16 | Mech-first launches on the changed input and A against ednl's C |
| Other eight days | 240/240 | 120/120 | 120/120 | 240/240 | None |
| All | 341/352 | 170/176 | 175/176 | 345/352 | Seven |

Of the [previous 341 wins](../renewal/README.md), 338 stayed wins. Seven inconclusive results became wins and four remained inconclusive. Three wins became inconclusive. On Day 8 both previously open resident comparisons passed and two launches moved the other way. The Day 7 executable was byte-identical between runs. Its changed-input Mech-first resident ratio moved from 0.985206 to 0.994589. Such variation limits any attribution of score changes to the compiler.

The new [compiler](https://github.com/mech-lang/mech/commit/29094f7deecd7af8b98452b38b82bd245be01aba) changed only the Day 1, 2 and 8 application objects and executables. The [controlled comparisons](PLAN.md) measured benefits on independent workloads. The direct Advent timings against each preceding compiler were inconclusive. Source accounting since [1608ba0ed3](https://github.com/mech-lang/mech/commit/1608ba0ed354fef168ee3eca4c4b16c9017bffa3) is [524 compiler lines added, 139 removed and 147 test lines added](lines.tsv). All 424 nonblank Mech lines, runtime host objects and libraries are unchanged.

## Launch order matters

All seven open comparisons occurred when Mech ran first. In an exploratory [check of visit medians](position.csv), the Mech/C launch ratio was higher with Mech first in all 64 visits across Days 1 and 8 against ednl. Median within-visit gaps ranged from 2.94 to 3.01 percentage points across the four Day 1 inputs and 2.53 to 2.76 points on Day 8. The Day 7 resident gap had the same direction on six of eight visits for the changed input. This diagnostic describes the observed order sensitivity. It cannot assign the cause to a program, the scheduler or the test harness. No time or score was adjusted.

Pooling orders gives 96/96 winning day, input and window combinations. The separate-order analysis gives 348/352 clear wins on observations and 345/352 on groups. The declared decision requires both. The Day 1 C comparator passed all four timed inputs and failed a historical example.

## Evidence

The run used the shared Apple M1 on macOS 26B131 from 22:52:20 to 23:30:48 Eastern on December 19, 2026. No active compilers or compression workers were detected at launch. Cores were not isolated. All [272 preflight checks](preflight.ndjson) passed. All [565,760 process observations](samples.ndjson.gz) were retained, including 8,704 warmups and 557,056 scored executions. Launch covers creation through exit. Resident starts when the parent sends the remaining input after a single readiness byte was consumed and ends at the read completing the answer. Full output, stderr and process exit are checked in both windows.

The [independent recount](raw-check.txt) inferred order from raw event positions. It matched all 2,112 bounds and medians across both tests. Each split has 1,024 scored ratios. The family size is 352 for each test, with one-based ranks 451 and 574 on the individual ratios and 6 and 27 on 32 group medians. Both upper bounds must be strictly below 1 before rounding to count a win. The [complete seven-row list](TABLES.md) includes every open case.
