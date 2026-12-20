# Stable sort keys on M1

Test one compiler change against 1608ba0ed3, with unchanged thin hosts and Mech sources. The compiler may drop repeated sort columns, stop after a provably distinct key and use the original position for an ascending key it can prove is strictly increasing. Producers, gathers and all table checks must still run. Deleting a tie breaker without proving its order is incorrect. Compiler, executable and object hashes are pinned in the inventories. The original 12 builds are in [vector](../vector/builds.json).

## Checks before timing

Require exact results for all repository and existing private cases. Build three unrelated programs on both compilers. Compare their status, stdout and stderr to a separate Python stable-order calculation for every row of [cases.csv](cases.csv). Include equal keys, descending order, duplicate observations, unequal column lengths, missing positions, maximum unsigned values and keys from sparse and dense domains. The public seed was generated after building both versions. This is a development check.

## Schedule and decision

1. On the public station log, shuffle 127, 4,093 and 65,539 distinct observations at spacings 1, 257 and 2^32. The inherited column `width` is the numeric spacing. Use [measure.py](../records/measure.py) for launch to exit and peak process RSS. In each of nine cells use four retained warmups and 128 scored pairs, alternating the order within each adjacent pair of rounds. Include input and output. Retain all 2,376 records. Use one family of 18 paired sign intervals.
2. Of the 12 Advent applications, only Day 1 changed executable identity. For that program use [build_pilot.py](../dispatch/tools/build_pilot.py), all four existing inputs, and launch and resident windows. Launch includes process creation through exit. Resident begins after the initial readiness byte and ends at the final answer read. Require 1,024 scored pairs and four warmups for each input and window, 16,448 records total. Use one family of eight paired sign intervals. Keep all records including failed attempts.

Report the new time or RSS divided by the old value. An upper bound below 1 favors the change, a lower bound above 1 favors the control, and other comparisons are inconclusive. Require a time improvement in at least one public or private cell and no clear time or memory regression to recommend advancing the change without further investigation. These comparisons cannot change the [published result against peers](../renewal/README.md).
