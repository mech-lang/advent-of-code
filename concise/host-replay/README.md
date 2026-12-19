# M1 replay of the twelve short programs

December 19, 2026 UTC. Apple M1 running macOS 26B131. Mech thin AOT at `e7a33a7b7629dab32670621339d19597a1ddd274`. The 12 Mech programs and 22 peer programs are the same submissions as in the December 17 review. All puzzle inputs were already known.

**Mech cleared 96 of 96 balanced windows against the retained programs. Requiring a win in each launch order gives 80 wins, 14 inconclusive results and two losses.** Both losses were Day 1 launches with Mech first. Among the 14 inconclusive results, 13 are launch comparisons and one is a Day 7 comparison after startup. These numbers describe this set of builds on this computer. They cannot rank languages in general.

[Timing by window](by-window.csv) · [All 176 comparisons](by-peer.csv) · [All 352 order splits](by-order.csv) · [By visit](by-visit.csv) · [Runtime changes and controlled measurements](CHANGES.md) · [Day 10 width study](../coordinate-maps/README.md) · [Verification](REPLAY.md)

## Daily results

Each day has four inputs and two timing windows per input. In the first four columns each cell shows the median paired Mech/peer ratio at launch followed by the resident ratio. Smaller is faster. For each window the displayed peer has the lowest median duration. The scoring columns require the interval to clear parity against **every** retained peer. Counts give wins / open / losses.

| Day | Original | Changed | Reserved A | Reserved B | Balanced | Each order | Each order grouped |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.987 / 0.898 | 0.988 / 0.866 | 0.989 / 0.872 | 0.988 / 0.858 | 8 / 0 / 0 | 4 / 2 / 2 | 4 / 3 / 1 |
| 2 | 0.984 / 0.924 | 0.984 / 0.927 | 0.982 / 0.929 | 0.983 / 0.929 | 8 / 0 / 0 | 4 / 4 / 0 | 4 / 4 / 0 |
| 3 | 0.865 / 0.938 | 0.866 / 0.951 | 0.867 / 0.946 | 0.867 / 0.946 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 4 | 0.925 / 0.806 | 0.929 / 0.844 | 0.926 / 0.874 | 0.924 / 0.900 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 5 | 0.987 / 0.884 | 0.987 / 0.881 | 0.989 / 0.881 | 0.988 / 0.881 | 8 / 0 / 0 | 4 / 4 / 0 | 4 / 4 / 0 |
| 6 | 0.887 / 0.976 | 0.885 / 0.976 | 0.889 / 0.980 | 0.886 / 0.976 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 7 | 0.838 / 0.975 | 0.840 / 0.991 | 0.839 / 0.973 | 0.838 / 0.977 | 8 / 0 / 0 | 7 / 1 / 0 | 7 / 1 / 0 |
| 8 | 0.984 / 0.943 | 0.982 / 0.941 | 0.984 / 0.938 | 0.983 / 0.953 | 8 / 0 / 0 | 5 / 3 / 0 | 4 / 4 / 0 |
| 9 | 0.901 / 0.938 | 0.905 / 0.955 | 0.904 / 0.954 | 0.904 / 0.953 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 10 | 0.696 / 0.545 | 0.607 / 0.471 | 0.660 / 0.528 | 0.699 / 0.506 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 11 | 0.898 / 0.809 | 0.916 / 0.617 | 0.905 / 0.634 | 0.914 / 0.610 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| 12 | 0.946 / 0.956 | 0.947 / 0.955 | 0.948 / 0.958 | 0.948 / 0.959 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 |
| **Total** | | | | | **96 / 0 / 0** | **80 / 14 / 2** | **79 / 16 / 1** |

- **Day 10** cleared all eight daily windows across both orders. The [separate width replay](../coordinate-maps/release/results.csv) cleared 28/28, including the three earlier Wilson losses. The [four earlier panels](../coordinate-maps/README.md#earlier-layouts-on-the-final-build) also cleared 202/202. The host chooses a map representation by storage cost.
- **Day 4** on B went from an unresolved resident comparison in the December 17 review to 204.50 µs versus 226.83 µs for Go, with a paired ratio of 0.899×. **Day 12** cleared both orders even with grouping. The [direct experiments](CHANGES.md) use the old Mech executable alongside the new one to distinguish runtime effects from changes in machine conditions.
- **Day 1** lost at launch to ednl's C submission when Mech ran first on Changed (1.00406×, interval 1.00012–1.00786) and A (1.00433×, 1.00052–1.00860). The other two inputs were inconclusive in that order. Only the Changed loss remains clear in 32-round groups. The C program passed every timed answer check and has a [known failure on a separate example](../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up).
- **Days 2 and 5** had four unresolved launches each. **Day 8** had three. Its launch on Changed cleared both orders on individual observations and became inconclusive with grouping. The [longer two-program controls](../host-effects/README.md) use a different schedule. Keep those results separate.
- **Day 7** on Changed was inconclusive after startup versus Go with Mech first (0.99594×, interval 0.98946–1.00148). Its Mech binary, like those for Days 1, 2, 5 and 8, is byte-identical to the previous release. A difference between sessions on these days cannot be attributed to the new compiler.

## Scope and checks

The [plan](PLAN.md) preserves eight visits per input, 256 measured rounds and four warmups per visit. Each round has 34 images and two timers. The first collection therefore contains 272 preflights and 565,760 timing records, including 8,704 warmups. The median of the paired ratios can differ from the ratio of the two program medians. Both are exported. Each launch includes creation of a new process, delivery of input, output collection and waiting for exit. Each resident measurement also uses a fresh process. It starts on delivery of the remaining input after one readiness byte was consumed and ends at receipt of the full answer. It includes pipe and scheduling costs. Both paths require exact stdout, empty stderr, successful exit and the pinned image.

All 96 balanced results also cleared the separate checks using adjacent reversed pairs, groups of 64 rounds, and the broader 176- and 324-comparison adjustments. The primary rule uses simultaneous two-sided 95% sign intervals over 44 peer/window comparisons per input set. The order analysis uses 352 comparisons with 1,024 ratios per position. The grouped split sensitivity uses 32 groups of 32 in each position. These analyses use the same underlying measurements. Independence of samples cannot be guaranteed. System load and drift can still affect the estimates. The machine was shared. Timed studies ran sequentially, with light inspection and editing during collection.

The reviewer and repository scoring programs [agree](crosscheck.txt) on all 1,408 visit rows, 176 pooled peer rows, 352 splits and 96 window summaries for this run. That checks the arithmetic on the same raw records. The SHA-256 of the uncompressed timing stream is `ed2ac59df1ce5efb5cedfb082a769cb2c97c708a13b54cf2b4e10d92443dbc6d`. [Compressed records](samples.ndjson.gz) · [Preflight](preflight.ndjson) · [Images and source hashes](builds.json) · [Original plan with the new image inventory](plan.json) · [Schedule digests](schedule.json)

## Launch order diagnostic

[Design](POSITION.md) · [All 96 position rows](position/positions.csv) · [Collector and checker](position.py)

The shorter diagnostic kept the original inputs and all eleven program slots for Days 1, 2, 5 and 8. It compared the two executables directly and also ran two copies of each in the same slots. In the identical-copy tests, **all 64 order-specific checks remained unresolved** at the 0.5% tolerance when requiring agreement between individual and grouped intervals. This run cannot certify negligible bias or establish a bias exceeding that tolerance. Changing which other programs ran also changed the position effects. The older, longer Day 8 head-to-head experiment measured a clear effect in its own mixed schedule.

The numbers below are median paired differences in µs in the mixed schedule. The left program occupies the Mech slot. Positive means it took longer. Each cell gives left first / left second, with 256 pairs per order. These are descriptive estimates only. No correction was applied to any timing.

| Day | Mech vs identical Mech | C vs identical C | Mech vs C |
|---:|---:|---:|---:|
| 1 | +1.4 / -0.7 | -3.5 / -3.7 | -15.9 / -16.2 |
| 2 | -1.3 / -5.9 | +1.9 / +6.6 | -26.4 / -20.9 |
| 5 | -24.4 / +17.2 | -24.3 / +37.3 | -40.5 / +13.4 |
| 8 | -21.3 / +23.2 | -31.5 / +17.0 | -51.0 / -6.0 |

## Correctness and remaining limits

The release passed [736 standard cases](checks.txt) and [811 additional cases](additional.txt) using the December 17 review generators. The latter matched the reviewer's input and output digests. Day 10 also passed [independent graph checks and the new generated layouts](../coordinate-maps/VERIFYING.md). The [new return verifier](../host-effects/REPLAY.md) accepted the reviewer's saved Day 8 ZIP with its externally recorded digests and refused a second acceptance of the same challenge. This was verification of an existing return on the M1. A new physical worker and a genuinely independent holdout remain untested.

The [linker and host size experiments](CHANGES.md#launch-experiments) found no clear launch improvement. The two Day 1 losses and fourteen open results remain in the order-sensitive score. The daily collection and diagnostics leave the previously published sessions intact.
