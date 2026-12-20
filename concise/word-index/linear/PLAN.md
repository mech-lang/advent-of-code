# Unsigned bounds in linear programs on Apple M1

Compare the [previous release](https://github.com/mech-lang/mech/commit/9a780581ce05fde80af3b40955c38a17e20ce8a7) to the single compiler diff in this directory. Keep the 12 Advent submissions, configuration, host objects and libraries fixed. Require that every change in an application image comes from a changed application object. Pin both builds, the observations under test and all checks before timing.

The proof follows the successful result of each operation. A validated byte projection bounds its extent, comparison count and last value. A selected ordinal must lie within the admitted generator bounds. An arithmetic check can disappear only when the unsigned interval proves the result fits. Static admission must include the final item of an inclusive range. A one-based indexed read can skip its position checks only when every visited position is within its particular packed row. Do not change failure precedence or skip later checked operations.

## Checks

Require the CLI regression suite, the repository cases, the additional audit and all four private datasets. Compare both releases to independent exact oracles on the ten public programs here. Generate the additional seed after building both sets of public executables. Include late arithmetic overflow, underflow, empty filtered selections, missing map entries and malformed UTF-8. Retain stdout and stderr hashes and exit statuses for every test.

## Measurements

* Use [rates.mec](rates.mec) to measure the same proof inside a loop on synthetic streams with 1,024, 65,536 and 1,048,576 samples, in a single line and at line widths 79 and 8. Use [measure.py](../records/measure.py) with 128 scored pairs and four warmups per workload. Record elapsed time from process launch through exit and peak RSS for both processes. Require 2,376 observations. Use family size 18 across the nine workloads and two measures.
* Run [build_pilot.py](../dispatch/tools/build_pilot.py) with both release executables for Day 2. Use all four familiar inputs, each with four warmups followed by 1,024 scored pairs in both windows. Keep all 16,448 observations. Use family size eight. Launch covers process creation through exit. Resident covers delivery of the remaining input after one readiness byte through the read completing the output. Check the complete output and process status in both.

Report all paired candidate/control ratios with the existing simultaneous sign intervals. A time improvement needs the upper bound below one. A regression needs the lower bound above one. All remaining intervals are inconclusive. Advance the change only with a demonstrated time benefit and no clear regression in either time or memory. These are development tests on the shared M1. The last [complete comparison with competing submissions](../renewal/TABLES.md) remains separate.
