# M1 launch-order follow-up

The question is whether Day 1 wins against the retained ednl C executable with each program going first. Use the four known datasets, exact input and output digests, compiler and executable hashes, original platform, Darwin sandbox, reader, readiness rule and full process timing boundaries. Retain all trials, including preflights and warmups. The C program had a historical example failure. Every measured run must pass the retained exact-output checks. These are development workloads.

The compiler revision is d6e66f7ba19a06e3a1c164b174c0d6ede42dd173. Only the Day 1 executable and emitted program object changed. Keep each source file, build flags, host object and all 22 peers fixed. Separate the December 19 host replay from this run.

## Primary experiment

Repeat all 32 visits of the published mixed schedule with all 34 programs. Use 256 scored rounds per visit and four warmups. Keep the order seeds and all measurement rules. Run the published scoring function on the newly sealed records, including 352 simultaneous order comparisons and the 32-pair grouping sensitivity calculation. Report the eight C launch cells separately from the eight resident cells. A win in both orders requires both upper bounds below 1 against C on every input. Keep a count using individual pairs alone for comparison with the preceding run. Balanced wins, other schedules and controls cannot replace a missed cell.

## Two-program diagnostics

Independently use the same 32 seeds, inputs, answers, block order and round counts with Day 1 alone. Randomize ten visits within each block and dataset. Cross the original mixed and grouped timing windows with the following five pairs.

* Candidate vs C
* Previous Mech vs C
* Two copies of the candidate
* Two copies of C
* Candidate vs previous Mech

There are 1,024 scored ratios for each order, timing window, input, pair and schedule. Use the paired sign interval with family size 160 and the same correction for groups of 32 consecutive ratios. Require both intervals to favor the same side. For identical copies call a result inside only if both intervals lie inside [1/1.005, 1.005], outside only when both clear the same end of that band. Keep all other outcomes open. A claim independent of order effects requires both controls inside the band. Apply no bias correction. Treat direct changes versus the previous build as a separate result.

## Execution

Once compiler tests finish, run the two-program study followed by the full mixed study. Store every sample. Each measured timing runs once. If a technical failure interrupts collection, preserve that attempt and use a new run ID for its replacement. Never stop or extend a study because of its time ratios. Neither panel is a fresh holdout.
