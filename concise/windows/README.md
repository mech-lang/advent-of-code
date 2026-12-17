# Day 8 timing windows and launch order

**Mech won 4 of 8 launch comparisons under the original schedule. C won the four where C went first. The observed mixed-schedule difference with C first was 17–21 µs across these four inputs.** Grouping launches together put Mech ahead on 8 of 8, including all four C-first comparisons. The previous build did just as well under that schedule. The host changes alone have no statistically clear speed advantage in this test.

The [plan](https://github.com/mech-lang/advent-of-code/blob/6200257e3574da75511bdbbb5a19e7eb3b81f05f/concise/windows/PLAN.md) fixed the original schedule as the primary test. Both schedules ran in the same session on an Apple M1 with macOS build 26B131. This is a comparison of [one Mech source](../../day-08/compact.mec) and ednl's retained C implementation on four previously studied inputs. The study gives no general language ranking.

## Results

Counts are **Mech wins / unresolved / C wins**. Each row covers four inputs in both orders per timing window. The 64-round columns use groups of consecutive rounds as a sensitivity check.

| Host | Schedule | Launch | Launch, 64 rounds | Resident | Resident, 64 rounds |
|---|---|---:|---:|---:|---:|
| before | mixed | 4/0/4 | 4/0/4 | 8/0/0 | 7/1/0 |
| before | grouped | 8/0/0 | 8/0/0 | 8/0/0 | 8/0/0 |
| after | mixed | 4/0/4 | 4/0/4 | 8/0/0 | 8/0/0 |
| after | grouped | 8/0/0 | 8/0/0 | 8/0/0 | 8/0/0 |

The mixed schedule interleaves launch and resident pairs as in the [previous experiment](../launch/README.md). The grouped schedule keeps the same order of calls within each window, runs one window at a time and alternates which window goes first. Each observation still starts a new process. No times have been subtracted from either implementation to adjust for overhead.

Each ratio below is the median of 2,048 paired Mech / C times. Brackets give simultaneous 95% sign intervals across 32 comparisons per schedule. Smaller ratios favor Mech. Δ is the median paired difference in microseconds, Mech minus C. Use the [unrounded estimates and individual medians](comparisons.csv) for decisions. The revised host's classifications also hold using a single correction across all 80 comparisons, including the controls.

### Launch through exit

The timer covers process creation, input delivery, execution, output and waiting for exit.

| Input | First | Mixed | Δ µs | Grouped | Δ µs |
|---|---|---:|---:|---:|---:|
| original | C | 1.00794× [1.00632, 1.00947] | +18.666 | 0.98637× [0.98505, 0.98781] | -32.228 |
| original | Mech | 0.95946× [0.95774, 0.96104] | -97.624 | 0.98042× [0.97906, 0.98185] | -46.522 |
| changed | C | 1.00715× [1.00515, 1.00862] | +16.625 | 0.98554× [0.98430, 0.98704] | -34.166 |
| changed | Mech | 0.95864× [0.95727, 0.96050] | -99.291 | 0.98057× [0.97933, 0.98192] | -46.083 |
| blind-a | C | 1.00900× [1.00732, 1.01104] | +21.041 | 0.98559× [0.98429, 0.98713] | -34.187 |
| blind-a | Mech | 0.95846× [0.95678, 0.96027] | -100.166 | 0.98039× [0.97904, 0.98161] | -46.687 |
| blind-b | C | 1.00818× [1.00617, 1.00984] | +19.084 | 0.98613× [0.98484, 0.98735] | -32.937 |
| blind-b | Mech | 0.95839× [0.95681, 0.95969] | -100.250 | 0.98017× [0.97889, 0.98161] | -47.229 |

### After startup

For this window the supervisor waits until the process has read one readiness byte. Timing runs from sending the remaining input until the last answer byte reaches the reader. The collector verifies complete output and exit status in both windows.

| Input | First | Mixed | Δ µs | Grouped | Δ µs |
|---|---|---:|---:|---:|---:|
| original | C | 0.98346× [0.97207, 0.99161] | -0.376 | 0.98073× [0.97317, 0.98930] | -0.499 |
| original | Mech | 0.96768× [0.95914, 0.97519] | -0.750 | 0.97570× [0.96506, 0.98390] | -0.625 |
| changed | C | 0.98510× [0.97375, 0.99267] | -0.334 | 0.97790× [0.96894, 0.98684] | -0.562 |
| changed | Mech | 0.96322× [0.95437, 0.97125] | -0.834 | 0.97379× [0.96287, 0.98357] | -0.666 |
| blind-a | C | 0.98373× [0.97433, 0.99245] | -0.375 | 0.97723× [0.96719, 0.98651] | -0.542 |
| blind-a | Mech | 0.96332× [0.95394, 0.97008] | -0.834 | 0.97268× [0.96226, 0.98198] | -0.667 |
| blind-b | C | 0.98197× [0.96933, 0.98923] | -0.416 | 0.97275× [0.96424, 0.98196] | -0.667 |
| blind-b | Mech | 0.96404× [0.95535, 0.97219] | -0.834 | 0.97189× [0.95861, 0.98051] | -0.749 |

## Why the order matters

Two copies of the same executable, with the same input, took different times depending on position. Each control ratio divides the left copy's time by the right copy's time. The intervals use a separate correction over 16 control cells.

| Identical copies | Schedule | Left ran first | Right ran first |
|---|---|---:|---:|
| C-self | mixed | 0.97545× [0.97394, 0.97729] | 1.02569× [1.02428, 1.02731] |
| C-self | grouped | 0.99908× [0.99761, 1.00007] | 1.00076× [0.99953, 1.00185] |
| Mech-self | mixed | 0.97568× [0.97395, 0.97730] | 1.02743× [1.02564, 1.02901] |
| Mech-self | grouped | 0.99857× [0.99727, 1.00004] | 1.00261× [1.00165, 1.00414] |

On the original input the second C copy took a median **60.06 µs longer** with the mixed schedule when the right copy ran first. The corresponding penalty fell to **1.79 µs** with grouped launches. The grouped Mech copies still showed a smaller but detectable difference of **6.12 µs** in that order. Grouping reduced the imbalance without eliminating every position effect.

The [preceding-window breakdown](predecessors.csv) uses the actual order, including warmups, to identify which kind of process preceded each launch pair. When C ran first on the original input with mixed windows, Mech took 28.71 µs longer after a resident pair and 15.96 µs less after a launch pair. A resident run includes a readiness wait. The next pair's first program experiences that history while its second program always follows a launch. This observation does not isolate the OS scheduler, the wait or the supervisor as the cause.

## What changed in Mech

The [new host](https://github.com/mech-lang/mech/commit/2b73aed8c4cba55a3af56f956302f53f8154f8b1) reuses spare space for the newline when a final output span ends at the initialized buffer boundary. It shares a libSystem allocator entry for fresh and growing storage on the Darwin stack host. The linked Day 8 image lost one import and shrank from 83,272 to 83,240 bytes. All twelve generated program objects stayed identical, and the other eleven executable hashes stayed identical. The selection uses the existing direct-output ABI. It examines no puzzle identifiers, data or answers.

All [32 matched after/before intervals](changes.csv) include parity. The two schedules were counterbalanced over 16 passes. Grouped results can help describe performance under equal preceding workloads, while the primary target remains unmet. The sign intervals assume independence at the indicated sampling level. Serial effects can persist beyond a group.

## Evidence

* [Build manifest](builds.json), [image layout](layout.csv), [Day 8 checks](text.txt), [unrelated line transformations](lines.txt), [cross-day checks](checks.txt), [CLI tests](cli-check.txt), [artifact tests](bits-check.txt) and [maze checks](layouts.txt).
* [Preflight](preflight.ndjson), [per-visit medians](visits.csv), [same-image controls](controls.csv) and raw records for passes [1–4](samples-0.ndjson), [5–8](samples-1.ndjson), [9–12](samples-2.ndjson) and [13–16](samples-3.ndjson).
* [Replay and validation](REPLAY.md) cover the 327,680 timed observations and 5,120 warmups. Private inputs, third-party sources and executables stay outside this repository.
