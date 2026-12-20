# M1 release replay after checked cursor vectorization

Compare [compiler 1608ba0ed3](https://github.com/mech-lang/mech/commit/1608ba0ed354fef168ee3eca4c4b16c9017bffa3) with the 22 previously selected builds on the same shared Apple M1, macOS 26B131. This is one follow-up to the [339/352 result](../field/README.md). All 12 program sources, dependencies, flags, competitors, known datasets and answers are unchanged. Days 2 and 8 have different application objects. The linked executables differ for Days 1, 2, 3, 4, 5, 8 and 11. Include every day, even where all executed bytes are unchanged. The new run is a measurement of the release as a whole. The [separate experiment](../packs/README.md) estimates the contribution of the compiler change.

## Decision before collection

Reuse the [sealed visits](../field/PLAN.md), relative order, random seeds, sandbox policy, timing code and [two tests](../../balanced_report.py). Before starting check for other compiler or compression benchmark processes. Retain observable interference, preflight failures, interruptions, slow observations, losses and regressions. Run once. No additional rounds, time adjustments, splicing earlier results or selecting the better run.

Every image, timing tool, input and expected answer must match the plan. Require exact output, positive durations and the complete set of 272 preflights and 565,760 timing records from 32 visits of 34 programs in two windows, each with four warmup and 256 scored rounds. Keep all warmups outside the estimates. Launch covers process creation through exit. Resident starts with delivery of the remaining input after the program consumes one untimed readiness byte. It ends at the read that completes the output. Validate the entire output and exit status for both.

Evaluate 22 pairs × four datasets × two windows × two relative launch orders. For each of 352 splits use 1,024 paired ratios and the medians of 32 consecutive groups of 32 ratios. Apply the existing rank interval with family size 352 in each analysis. Both upper bounds strictly below 1 qualify a win. Both lower bounds strictly above 1 indicate a loss. All other splits are inconclusive. Report the 96 pooled windows separately. Account for transitions from every previous decision, including regressions. Preserve the Day 1 C control's historical example failure when describing the comparison.

The inputs are familiar, including sets A and B. This run cannot qualify new inputs or rank languages. Other work on this machine may affect the result.

## Rejected preflight

The [initial plan](https://github.com/mech-lang/advent-of-code/blob/36b3e6b48029d0b6fd40134a70d6cca60a197c9e/concise/word-index/renewal/PLAN.md) stopped in the first preflight. Five programs (p08, p15, p17, p18 and p26) failed in both windows. The recovered copies had the expected executable hashes but lacked the filenames mapped to stdin. The first run collected zero timing rounds. Keep its [ID](initial/id.json), [schedule](initial/schedule.json) and [all 68 preflight records](initial/preflight.ndjson) separately.

Start a fresh run only after [restoring the private trial](restore_trial.py) from the existing schedule. Recreate all 315 previously declared links to /dev/stdin for the 22 competitors. Require all 32 visits to match in every field except the run ID. No changes to programs, input data, expected answers, timing or scoring are permitted.

## Frozen identities

| Item | Identifier |
|---|---|
| Run | `f4f6bced5d8251afa140a5d366ad5bba` |
| CLI | `f3de976b6cb70e8385ab2886f09a12de6565b9114322f30a56cde65462713510` |
| [Build inventory](builds.json) | `c9d0c3befc61e3d638c7d5ad5c67e3c92fd77d724046aa56ba9cb60c4633e291` |
| [Schedule](schedule.json) | `90f4f137aa74778e8eab3f1cd022b3d600b8d792368b80302fe4dc5fc3d4c891` |
| [Inputs and expected answers](../../balanced/inputs.json) | `3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861` |

[Source accounting](lines.tsv) from 4ffdf7f55c through 1608ba0ed3 includes compiler and linker +524/−124, host templates +99/−21 and regression tests +438/−1, including whitespace. Program sources and standard library changed by zero lines. See [release validation](../vector/README.md) for the isolated two-lane change.
