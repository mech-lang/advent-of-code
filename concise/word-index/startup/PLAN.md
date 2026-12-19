# Day 1 startup study on the M1

This is a single replay of the [previous panel](../host/PLAN.md) using [Mech cac16c2](https://github.com/mech-lang/mech/commit/cac16c2ae4401cce88c5377a20296d68a60fa4a1). The [inventory](builds.json) fixes all twelve release builds. Every program object, source, dependency and configuration is unchanged. The prebuilt host object hashes changed across the board. Eleven linked executables changed. The scoped allocator is enabled for the existing inline host with queued output, used here by Days 1, 2, 3, 4 and 11.

## Decision before timing

Keep all 34 programs, datasets, answers, measurement windows, warmups, schedules and comparisons from the previous panel. Start when no other compilation is apparent. Run the 32 visits once. Each has four warmups and 256 scored rounds. Record other activity where observable. Keep results even if the machine gets busy. In case of a technical interruption retain the partial records separately. No tuning, extra rounds or dropping outliers in response to these observations.

The target is all eight launch comparisons with the retained ednl C executable on Day 1. Also check all eight resident comparisons. For each of four known inputs and each launch order, use the existing 1,024 paired observations and the 32 consecutive groups of 32 ratios. Require both upper bounds to be below one using the existing family of 352 comparisons. Two lower bounds above one establish a loss. Everything else is inconclusive. Use raw times without adjustments. Keep the C program's historical example failure visible. Report other changes in the panel, including regressions.

The staged visit schedule has SHA-256 `8fd73eb503707c1fb7d8c49e5cb2475162d92df5f4feece3d16c45285d061230`. An independent replay must use a fresh run ID with the same pinned builds, inputs, answers and protocol.

## Diagnostics

Investigate time before main in separate instrumented programs. Keep those probes out of the scored runs. Measure the previous and new release builds directly as a separate diagnostic. A build was running during the initial release comparison, so repeat that diagnostic once under quieter conditions and retain both. Development and qualification use familiar inputs. No held-out performance or general language ranking is inferred.
