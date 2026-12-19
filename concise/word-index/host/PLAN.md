# Follow-up to the December 19 index study

Test the release build at `38b929d6c65e6bde5f3302c3e591a8d6e6852946`. The only new production changes are to the common prebuilt small host for Darwin arm64. Reuse the exact twelve application objects and 22 peers from the [preceding study](../README.md). All five affected host and executable digests must match the selected page variant in the [development comparison](../screen/README.md). Carry the seven other builds forward byte for byte. Inputs, expected answers, measurement windows, machine and order seeds remain unchanged. The four inputs were seen in development.

## Decision before collecting

Run the 34-program panel once, with 32 visits, 256 scored rounds and four warmups per visit. Repeat the published order calculation with 1,024 ratios per order per input for the ednl C comparison. Require both the 352-comparison individual-pair upper bound and the corresponding bound for groups of 32 to fall below one. Report each of the eight launch and eight resident outcomes. A miss stays unresolved unless both bounds show a loss. Retain all prior evidence. Never choose a build per input, timing window or launch order. Do not adjust for order bias. The grouped two-program schedule from the index experiment cannot substitute for this score.

No extra visits or changes to the protocol after inspecting results. A technical interruption requires archiving the partial session and a separate run ID. This follow-up uses the daily schedule. It does not repeat the two-program controls. The day-specific and same-image controls for the previous builds still matter for interpretation. A win on this schedule alone could not establish a result independent of order effects on arbitrary schedules.
