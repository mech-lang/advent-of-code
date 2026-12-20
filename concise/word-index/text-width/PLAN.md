# Screen stored cell widths before packing

The [previous variant](../text-capacity/README.md) reserved a span vector after discovering a long key. This candidate checks the stored cell ends first. If any cell contains more than seven bytes, it skips the temporary packed representation for the whole operation. Seven bytes plus the length tag fit in one 64-bit word. The existing check on each key and the ordinary span fallback remain. No capacity comes from a puzzle input.

Use the same [base and spare builds](../text-keys/README.md) as controls and reproduce their digests. Keep the previous public programs, independent answers, familiar inputs, [protocol](../text-keys/PLAN.md), test seed, counts and decision thresholds. No new input claim applies here.

After 1,305 public comparisons and 12 Day 7 checks, collect one schedule of 3,060 public and 24,672 private observations. Require the candidate to improve all four resident comparisons, at least one public time comparison and incur no clear time or memory regression against the release. Use the original two families of 16 and 40. In the direct comparison against spare, require a clear peak memory improvement on at least one wide input and no clear regression across the 20 public comparisons. A win requires the upper interval bound below one. A regression requires the lower bound above one. Retain all inconclusive and failed observations. Never merge earlier times into this comparison.

[Program and build identities](controls.json) · [Source transformation and checks](extent.py) · [Additional paired analysis](recount.py)
