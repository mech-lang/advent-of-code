# Day 1 startup on Apple M1

**4/8 launch wins and 8/8 resident wins against ednl's C program.** All eight launch medians favored Mech and each cleared the individual-pair test. The four Mech-first launches remain inconclusive using groups of 32. The [precommitted decision](PLAN.md) requires both tests.

[Compiler change](https://github.com/mech-lang/mech/commit/cac16c2ae4401cce88c5377a20296d68a60fa4a1) · [Unchanged Day 1 source](../../../day-01/fast.mec) · [Startup investigation](profile/README.md) · [Reproduction](REPLAY.md) · [Previous study](../host/README.md)

## Timing the same four inputs

Each entry is the median of 1,024 paired Mech/C ratios. Below one favors Mech. Launch includes startup through process exit. Resident measures the original input-to-answer window. Nothing is subtracted from either program. C passed the timed inputs but failed a historical example. This comparison concerns those specific builds and those four inputs.

| Input | Launch, Mech first | Launch, C first | Resident, Mech first | Resident, C first |
|---|---:|---:|---:|---:|
| Original | 0.99576× | 0.96550× | 0.60570× | 0.58777× |
| Changed | 0.99508× | 0.96613× | 0.61707× | 0.58355× |
| Reserved A | 0.99441× | 0.96582× | 0.61268× | 0.58593× |
| Reserved B | 0.99457× | 0.96557× | 0.65673× | 0.58835× |

The unresolved launches are all in the same order. The table shows paired differences and the upper bounds for the two analyses, each corrected over 352 comparisons. Both bounds must be below 1. The sign intervals for the grouped check use only 32 group medians per case. Grouping can expose variation between stretches of a run. It also reduces precision. A bound crossing one does not establish an actual loss or prove the presence of bias.

| Mech first | Median Mech minus C | Individual upper | Grouped upper |
|---|---:|---:|---:|
| Original | −10.125 µs | 0.999879 | 1.000008 |
| Changed | −12.000 µs | 0.999320 | 1.002769 |
| Reserved A | −13.792 µs | 0.998399 | 1.002294 |
| Reserved B | −13.063 µs | 0.999071 | 1.002847 |

[All Day 1 estimates and bounds](day-one.csv) · [All order splits](by-order.csv) · [Unresolved and changed decisions](changes.csv)

## Before main

The old inline host reserved a global buffer and cached function addresses in writable static storage. Linking a separate writable segment into an independent byte-count command delayed entry even when the reservation was only eight bytes. The revised host gives each invocation its own 64 KiB of scratch space. Word vectors use that space first. The last allocation can grow in place and larger requests spill to the system allocator. Worker contexts retain heap storage. The choice follows the host's I/O and storage contract. There is no check for puzzle, input contents, numeric distribution, peer or order.

The [quieter instrumented comparison](profile/quiet-summary.csv) measured a median paired saving of **15.938 µs before main** and 0.042 µs inside main. The [uninstrumented comparison](profile/comparisons.txt) showed launch savings of 8.480–16.334 µs with intervals overlapping parity. Its resident improvements cleared the direct comparison on each input. The earlier busy-machine measurement is also retained. The operating system, parent process, loader and scheduling all contribute to time before main. The entry probe cannot assign the entire interval to the loader.

## Other results and scope

On the 34-program daily panel the combined rule gave **334 wins, 18 inconclusive and zero losses**, up from 324 wins and 28 inconclusive. All previous wins stayed wins. Ten formerly inconclusive comparisons cleared both tests on Day 2. This is a comparison of decisions across sessions. The controlled old and new host experiment above measured Day 1 separately.

| Day | Unresolved order | Window | Inputs | Peer |
|---|---|---|---|---|
| 1 | Mech first | Launch | All four | ednl C |
| 2 | C first | Resident | Reserved A and B | ednl C |
| 5 | Mech first | Launch | All four | ednl C |
| 8 | Mech first | Launch | All four | ednl C |
| 8 | C first | Resident | All four | ednl C |

The panel ran on one shared Apple M1, macOS 26B131. All four inputs had been seen in development. It replays 12 Mech commands and 22 retained peers. It does not repeat separate tests on additional mazes, new machines or unseen data. Order-dependent results remain relevant even though all 96 balanced windows favored Mech.

## Checks and cost

The twelve application objects remained byte-identical. The prebuilt runtime object hashes changed for all twelve and eleven linked executable hashes changed. All five executables using the updated inline host matched the direct relinks. The [line accounting](lines.tsv) records additions and removals, including comments and whitespace. The solver stays at 26 nonblank lines. Shared Mech libraries and the compiler's application-code emitter changed by zero lines. The runtime templates added 294 lines and removed 93. Build integration added 8. Tests added 108 and removed 1.

[736 repository checks](checks.txt) · [811 independent checks](additional.txt) · [640 generated indexing cases](check-queries.csv) · [Storage and parser tests](unit.log) · [131,976 guarded memory calls](guards.txt) · [Replay tests](test_startup.py)

[Builds](builds.json) · [Preflight](preflight.ndjson) · [565,760 events including warmups](samples.ndjson.gz) · [Per-visit results](by-visit.csv) · [Per-peer results](by-peer.csv) · [Per-window results](by-window.csv) · [Checksums](SHA256SUMS)
