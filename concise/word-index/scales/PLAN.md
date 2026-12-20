# Checked multiplication on ARM64

Compare the [stable key compiler](https://github.com/mech-lang/mech/commit/6a4960b285771b0b513d89336c6211eac92572c7) and one new compiler change. For a checked two-lane unsigned product, an exactly known power of two permits a shift. A factor bounded from zero to one permits a mask. Require operand bounds, the existing arithmetic proof, identical hosts and unchanged application sources. The multiplication remains for other operands. Keep scalar recovery for a failed check in a selected arm. Use the unchanged four familiar inputs, release flags and M1.

Before timing, require the repository and private checks. Compare the six standalone grouping programs with an independent Python evaluation for 100 cases per program and compiler. Include both operand orders and a wider remainder. The simple groupings omit the square root and stay scalar under the prior batching rule. Require those executables and the wider radial grouping to stay byte-identical. Require the other two programs to change on this target.

## Schedule

* For the public radial grouping, use the same 128 balanced scored pairs, four warmups, launch and RSS measures from [the previous method](../sort-keys/PLAN.md). Use 257, 16,381 and 131,071 positions and 5, 16 and 33 labels. Time the identical data and retain all 2,376 records. Compute sign intervals with family size 18. Input and output are included.
* For Day 8 measure the interval between EOF and writing on instrumented copies using [trace_positions.py](../cuts/trace_positions.py). Each of four inputs gets 384 balanced scored pairs after four warmups. Retain all 3,104 records, validate identities, ordering and answers. Use intervals with family size four. This diagnostic cannot replace the public timing windows.
* Run the [unaltered pilot collector](../dispatch/tools/build_pilot.py) on both release executables with 1,024 pairs in each window and four warmups. Retain 16,448 records. Apply the same sign intervals with family size eight. Launch covers process creation through exit. Resident covers sending the input after the readiness byte through the final output read.

Every ratio divides the new time or RSS by the old. Require upper bounds below one for improvement, lower bounds above one for regression, and label everything else inconclusive. Require evidence of a time gain and no clear time or RSS regression before advancing the change to a release comparison. Keep every failure. The existing 341/352 score stays separate.
