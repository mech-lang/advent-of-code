# Two-lane arithmetic on Apple M1

**The smaller loop helped inside the application. All eight uninstrumented intervals include parity.** The [peer result](../field/TABLES.md) remains 339 of 352 clear wins, including 10 of 16 on Day 8. This comparison uses two compilations of the same Mech sources on familiar inputs. It does not time C.

## Measured intervals

[Original paired observations](paired/samples.ndjson.gz) · [Raw process medians and interval endpoints](comparisons.csv) · [Instrumented results](summary.csv) · [Transfer to other code](transfer/summary.csv)

| Input | EOF to first output attempt | Paired change | Launch through exit | Resident input to answer |
|---|---:|---:|---:|---:|
| Original | 0.939× | −83 ns | 0.9993× | 1.0075× |
| Changed | 0.941× | −84 ns | 0.9996× | 1.0018× |
| A | 0.943× | −83 ns | 0.9997× | 1.0055× |
| B | 0.939× | −83 ns | 1.0022× | 1.0056× |

Each ratio is the median of within-pair packed time divided by stock time. The instrumented interval spans roughly 1.4 μs out of a typical 22.6 μs resident measurement and 2.3 ms launch. All four instrumented intervals exclude equal speed. All four uninstrumented resident point estimates were **worse**, with paired median changes from +41 to +167 ns. The probe relinks the application with an I/O monitor, so subtracting its result from another timing window would not isolate startup or transport.

On the [public tier classifier](../cuts/direct.mec), the 14 ASCII cases improved by 6.6% to 18.8% in the instrumented interval. For 32,768 labels the median fell from 318.2 to 267.7 μs. The Unicode control was inconclusive at 1.002×. Two spellings compiled identically, so only one counted. The [precommitted screen](PLAN.md) allows further testing. It establishes no change in the peer score.

## What changed

The [prototype](pairs.rs) uses Cranelift to execute each adjacent pair of independent cursors with 128-bit arithmetic. A condition selects the error mask along with the result. A failed checked operation replays the uncommitted group in scalar order. This uses the existing eligibility proof, work limits, index validation and output path. The experiment changes only the compiler, +172/−2 lines including the test switch. Submitted sources, libraries and runtime changed by zero lines.

The Day 8 [object](images.csv) went from 1,212 to 1,116 instructions and 365 to 244 stack references. Its executable stayed at 99,608 bytes. The public classifier went from 445 to 440 instructions and **increased** stack references from 127 to 137. Instruction and stack counts describe the static code.

## Checks and interruptions

Each build passed 40 generated Day 8 cases. The classifier passed 96 checks per spelling per arm and 331 boundary checks per arm. The [replay](REPLAY.md) validates all 24,472 process records including warmups. The [activity log](activity.txt) records the initial wait for another benchmark. That preflight ended before any measurement. On resuming, the public stage completed once. The next stage stopped before launching any private program because the temporary input directory was incomplete. The empty CSV had zero observations. [Recovery](restore.py) checked the four exact inputs, expected answers and three tools against frozen digests from a prior visit. Only the remaining stages ran. No input was regenerated and no measured round was replaced.

The machine was shared. Preflight checks for active compiler and compression jobs do not guarantee isolation. Results were recorded Dec 19, 2026 local time. The UTC log crosses midnight.
