# Day 8 launch order test

Keep the 23-line solution, its generated object, all four previously measured inputs,
expected outputs, the ednl C executable and the two timing boundaries fixed. Use the
same macOS sandbox and collector. This is a repeat on known workloads.

Run the previous and revised hosts against C in adjacent visits. In each of 16 passes,
shuffle the four inputs and alternate which compiler goes first for each input. Use the
same mirrored round schedule for both visits in a pair, four warmups and 256 measured
rounds per visit, with both windows in each round. Use a separate process for each
measurement. Preserve every sample. Make no baseline adjustment.

Score the median of the individual Mech / C time ratios separately for each input,
window and execution order. This gives 2,048 ratios per cell. Use the exact two-sided
paired sign interval with Bonferroni correction across all 32 cells, including the prior
host. A win requires an upper bound strictly below 1. A lower bound above 1 is a
loss. Report everything else as unresolved. The target is eight launch wins for the
new host. Report the eight after-startup cells separately.

Also report sensitivity to grouping 64 consecutive rounds before taking each median.
This leaves 32 observations in each order for each group, and 64 groups in the study
for each cell. Compare the two hosts by their ratios to C within each matched visit.
These checks assess stability and attribution. They do not replace the primary test.
The intervals assume independent observations at their respective levels.

During development, short runs on the original input explored linker layout,
allocation strategy, process exit and signal handling. The exploratory measurements
are separate from this schedule. The C binary and its inputs stay private.
