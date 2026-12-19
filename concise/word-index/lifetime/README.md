# Smaller one-shot hosts on the Apple M1

**Withdrawn after measurement.** All 48 Advent comparisons include parity. The public signal program has one clear slowdown and no clear gain in either time or memory. The [last peer result](../field/TABLES.md) remains 339/352. This December 19, 2026 experiment compares three versions of the same Mech submissions.

## What the linker could remove

The CLI lets the operating system reclaim its buffers at process exit on success. On some error paths it also linked destructors for every possible value kind, including matrices in programs that never create a matrix. The [experimental patch](source.patch) applied the success policy to the one-shot error returns after extracting any owned diagnostic. Reusable hosts and worker contexts kept their own cleanup. This changed 15 lines in and seven out of the host template. The 12 Mech application objects, sources, options and libraries were unchanged from the streaming version.

| Program | Machine code before | Candidate | Executable before | Candidate |
|---|---:|---:|---:|---:|
| Day 1 | 51,428 B | 47,640 B | 83,096 B | 83,080 B |
| Day 2 | 14,304 B | 10,644 B | 50,008 B | 33,464 B |
| Day 8 | 34,804 B | 34,100 B | 99,608 B | 99,592 B |
| All 12 | 783,744 B | 767,196 B | 1,461,808 B | 1,445,152 B |

The Day 2 executable's `__TEXT` segment fits in one 16 KiB page in the candidate. [Sizes for all 26 programs](sizes.csv) record the file, segment and sections separately. The size change alone does not explain the [previous peak RSS increase](../records/README.md).

## Timing results

Each cell is the range of four paired medians of candidate time divided by control time, using the four known inputs. Each row uses the same three builds in the same rounds. The field control includes all intervening changes since the last peer study. The streaming control isolates the host change. The [full comparison table](comparisons.csv) includes absolute medians, paired differences and the corrected intervals.

| Day | Window | Relative to field build | Relative to streaming build |
|---|---|---:|---:|
| 1 | Launch | 1.00188–1.00587× | 0.99909–1.00149× |
| 1 | Resident | 0.99810–1.01001× | 0.99840–1.01077× |
| 2 | Launch | 0.99636–0.99987× | 0.99813–1.00236× |
| 2 | Resident | 0.99320–1.00091× | 0.99722–1.01274× |
| 8 | Launch | 0.99717–1.00012× | 0.99912–1.00264× |
| 8 | Resident | 0.99635–1.00188× | 0.99030–1.00560× |

[Day 1](day-01) · [Day 2](day-02) · [Day 8](day-08) · [Preflight activity](activity.txt)

The collector retained 74,016 process observations, four warmups and 1,024 scored rounds per workload and window. Launch measures process creation through exit. Resident measures from sending the rest of the input after one untimed readiness byte through the validated answer. The development intervals pool execution orders and correct across 48 comparisons. The separate field test requires both orders to qualify individually. No peers were retimed here.

## Public memory and timing control

All nine median paired RSS differences were zero. In particular both versions used a median 1,687,552 B for the 1,024-symbol single-line signal. The earlier 16 KiB increase therefore remains unresolved. The 1,048,576-symbol signal at line width eight took 1.00911× as long as the streaming control, with a corrected interval of 1.00070–1.01889×. Its median paired increase was 38.38 µs. The eight other time intervals included parity. The measured loss is small and the machine was shared. These observations cannot establish its cause.

[2,376 raw samples](times.csv) · [All 18 comparisons](summary.csv) · [Plan](PLAN.md) · [Reproduction](REPLAY.md)

## Checks

The candidate passed [100 thin CLI tests](cli.txt), [736 repository cases](checks.txt), [811 additional cases](additional.txt) and [48 private checks](private.csv). Both builds passed [5,600 signal checks](cases.csv) and [84 descriptor failure checks](faults.csv) combined. The [expanded CLI test](https://github.com/mech-lang/mech/commit/8558b5b2685daa33c22e2afaec169f5c23dd21b7) also passed [on the original compiler](prior-cli.txt). It adds 20 lines and removes one. Only the tests were kept in the compiler branch. The candidate diff and every measurement remain available here.
