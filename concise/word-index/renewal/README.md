# Advent on Apple M1 with compiler 1608ba0ed3

**341 clear wins, 11 inconclusive comparisons and no clear losses in 352 tests.** Mech had a lower paired median in every test. The uncertainty bounds still include parity in 11. Nine days cleared all their comparisons. This result applies to 12 Mech programs and 22 retained competitors on four familiar inputs per day on a single shared M1.

[Full table and margins](TABLES.md) · [All changed and unresolved comparisons](changes.csv) · [Method fixed before timing](PLAN.md) · [Reproduce the result](REPLAY.md)

## What changed

| Day | Previous wins | Launch | Resident | New wins | Still inconclusive |
|---|---:|---:|---:|---:|---|
| 1 | 30/32 | 12/16 | 16/16 | 28/32 | Four launches against ednl's C with Mech first |
| 2 | 27/32 | 13/16 | 14/16 | 27/32 | Three launches against extractedtarball's C with Mech first and two resident comparisons with ednl's C first |
| 8 | 10/16 | 8/8 | 6/8 | 14/16 | Two resident comparisons with ednl's C first |
| Other nine days | 272/272 | 136/136 | 136/136 | 272/272 | None |
| All | 339/352 | 169/176 | 172/176 | 341/352 | 11 |

Of the [previous 339 wins](../field/README.md), 334 remained wins. Seven previous inconclusive comparisons became wins. Six stayed inconclusive. **Five wins became inconclusive**. They were the original and changed Day 1 launches, Day 2 launch B, and the original resident measurements for Days 2 and 8. A and B refer to the two previously reserved inputs.

* Day 1 cleared all 16 comparisons against Nim. Against C it cleared all eight resident comparisons and the four C-first launches. The four Mech-first launch medians were 0.9941–0.9978× C. The grouped upper bounds were 1.0012–1.0034× C. This C submission passed the four timed inputs and failed the historical example.
* Day 2 exchanged two open resident comparisons for wins on the changed input and B. Two prior wins became inconclusive. The total remained unchanged.
* Day 8 cleared all launches. Five previously open comparisons became wins and one went in the other direction. The two remaining C-first resident comparisons are on the original input and A.

Pooling both orders gives 96/96 winning day, input and window combinations. Splitting by order and peer gives 347/352 wins on individual pairs and 341/352 on groups. The decision requires both. The seven unresolved launches all have Mech first. The four unresolved resident tests all have C first. These patterns warrant investigation. They do not establish the cause of the difference.

## What ran

The [compiler](https://github.com/mech-lang/mech/commit/1608ba0ed354fef168ee3eca4c4b16c9017bffa3) and runtime changed since [4ffdf7f55c](https://github.com/mech-lang/mech/commit/4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445). The same 424 nonblank lines of Mech and the same build options produced different solver objects on Days 2 and 8 and different linked executables on Days 1, 2, 3, 4, 5, 8 and 11. [Line accounting](lines.tsv) covers compiler and linker +524/−124, host +99/−21 and tests +438/−1. Programs and standard library changed by zero lines. The [controlled two-lane experiment](../packs/README.md) found faster inner work on Day 8. All eight direct end-to-end intervals against the prior compiler included parity. This replay against peers cannot isolate the effect of that change.

The run on macOS 26B131 began at 20:48:52 Eastern on December 19 and finished verification at 21:27:15. No competing compiler or paired compression process was visible at launch. The machine was shared and its cores were not isolated. No adjustment for background load or startup cost was applied.

The [initial preflight](initial/preflight.ndjson) stopped after 10 failures in 68 checks. Recovered executables lacked their declared input filenames. No timing rounds began. We [restored all 315 stdin links](restore_trial.py) from the earlier sealed plan, retained the failed records and [pinned a new ID](https://github.com/mech-lang/advent-of-code/commit/6f0800a35f73d293f10b196e29033dcfb89ff87a). The tests compare all fields in all 32 visits after accounting for the ID.

Launch covers process creation through exit. Resident begins when sending the remaining input after the solver has consumed one readiness byte and ends at the final output read. The collector checks the entire output, stderr, process exit and image identity. Each order split contains 1,024 paired observations. The exact sign-test bounds use order statistics 451 and 574 on the individual ratios and 6 and 27 on the medians of 32 consecutive groups, with family size 352 for each test.

## Evidence

* [Build inventory](builds.json), [736 repository checks](checks.txt), [811 additional checks](../vector/additional.txt) and [48 private cases](../vector/private.csv)
* [272 successful preflights](preflight.ndjson), [565,760 process records including 8,704 warmups](samples.ndjson.gz) and [recount from raw event positions](raw-check.txt)
* [1,408 visit rows](by-visit.csv), [176 peer comparisons](by-peer.csv), [96 pooled windows](by-window.csv) and [352 order splits](by-order.csv)
* [Frozen hashes](PLAN.sha256) and [archive hashes](SHA256SUMS)
