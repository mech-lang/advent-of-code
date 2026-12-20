# Test the memory cost of short-key compaction on Apple M1

Keep the [three public program objects and the Day 7 object](links.txt) fixed across builds. Compare the [previous control and prototype](../stages-seven/PLAN.md) to a version that writes directly into spare vector capacity. The latter reserves the same number of elements as the control. A duplicate can overwrite only the next uncommitted position. The new visible length covers exactly the words that were written and accepted. Retain the long-key fallback, cache function, final sort, shape checks and exact output requirement. No algorithm is selected by workload identity.

## Checks before measurement

The three public Mech programs use distinct keys, duplicate column broadcasts and both operations together. Generate one new random seed after all builds. Check each against [independent expectations](program_check.py) on 17 boundary and 128 generated inputs. Require exactly 1,305 successful comparisons including expected failures. Recheck all four private Day 7 inputs on all three images. Require the two common Day 7 binaries to be byte-identical to the first comparison.

## Fixed measurement

* Public transfer test on [tag-set.mec](tag-set.mec). Use constant, shuffled unique, mixed, colliding and late wide keys at 4,096 and 65,536 rows. For each workload schedule all six launch orders once as warmups and 16 times each for scoring. Include input processing, output and exit. Report peak RSS in bytes. Retain 3,060 processes and evaluate both comparisons to base on ten workloads and two metrics as a family of 40.
* Day 7 development check. Use the [unchanged paired runner](../dispatch/tools/build_pilot.py) with all four inputs, each with four warmups and 1,024 scored rounds. Check both timing windows for both candidates against the baseline, family size 16. Retain all 24,672 processes. Do not pool the previous study.

Run each schedule once. Use the existing simultaneous sign bounds. Upper below one means improvement, lower above one means regression. Other intervals are inconclusive. A candidate for production must pass every answer check, improve resident time on all four Advent inputs and improve at least one public timing without a clear time or memory regression. Prefer the version without bulk initialization if both qualify. Preserve slower results. These trials compare builds of Mech only.
