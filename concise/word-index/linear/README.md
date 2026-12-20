# Bounds in linear programs on Apple M1

**Day 2 remains inconclusive in all eight timing comparisons with the prior compiler.** Six of the nine independent stream workloads improved. None of the 26 comparisons showed a clear regression in elapsed time or peak RSS. The change therefore qualified for a full comparison with the retained submissions under the [decision recorded before timing](https://github.com/mech-lang/advent-of-code/blob/6ba4afdc8546cb1b3004ef9da4c2f697e1caf53c/concise/word-index/linear/PLAN.md).

[Compiler diff](https://github.com/mech-lang/mech/commit/29094f7deecd7af8b98452b38b82bd245be01aba) · [Replay](REPLAY.md) · [All Day 2 intervals](comparisons.csv) · [All elapsed and memory intervals](public/summary.csv)

## Day 2

The two builds used identical sources, host objects, libraries and options. Only Day 2 changed its application object and executable. When the generator and its ordinal have a proven range, the compiler can remove redundant checks on derived expressions. The Day 2 object has [two fewer unsigned high multiplies](objects.txt) and 380 disassembly entries instead of 424. Those counts include literal data. The reduction does not establish that the executable finishes sooner.

| Familiar input | Launch before → after, µs | Paired ratio and interval | Resident before → after, µs | Paired ratio and interval |
|---|---:|---:|---:|---:|
| Original | 2257.354 → 2251.459 | 0.9984 [0.9920, 1.0046] | 22.916 → 22.958 | 0.9982 [0.9873, 1.0129] |
| Changed | 2268.042 → 2262.292 | 0.9961 [0.9896, 1.0024] | 22.917 → 22.875 | 1.0000 [0.9899, 1.0106] |
| A | 2273.917 → 2268.375 | 0.9988 [0.9930, 1.0044] | 23.000 → 23.000 | 1.0018 [0.9926, 1.0108] |
| B | 2246.938 → 2247.042 | 0.9989 [0.9941, 1.0049] | 22.833 → 22.875 | 1.0037 [0.9943, 1.0165] |

The time columns are separate medians. The ratios are medians of within-pair new/old times. Each comparison uses 1,024 scored pairs after four warmup pairs. The [complete stream](paired/samples.ndjson.gz) includes all 16,448 executions. Launch covers process creation through exit. Resident covers remaining input delivery after one readiness byte through the final output read. Both require correct output and successful exit. The measurements on this shared M1 compare two Mech builds. The [last complete peer comparison](../renewal/README.md) used an earlier compiler.

## Independent workload

The [stream filter](rates.mec) counts transitions, weights the total and uses a predicate on each ordinal. The largest three cases improved by 5.6–8.5% in launch-to-exit time. All nine paired peak RSS medians were 1.000×. The [2,376 observations](public/times.csv) include every warmup. The family covers both metrics and all nine cases.

| Samples | Single line | 79 per line | 8 per line |
|---:|---:|---:|---:|
| 1,024 | 1.0017× | 1.0006× | 0.9982× |
| 65,536 | 0.9875× | 0.9930× | 0.9891× |
| 1,048,576 | 0.9152× | 0.9437× | 0.9397× |

All three intervals at 1,024 include parity. All six intervals at the larger sizes are below parity.

## Checks and line accounting

The [CLI tests](cli.txt) passed all 100 selected cases. The new compiler passed the [repository suite](proof/checks.txt), [811 additional checks](proof/additional.txt) and [48 private cases](proof/private.csv). Across both builds, all [4,720 executions of ten public programs](public/cases.csv) matched independent expectations, including 2,134 successes and 2,586 expected errors. The [development directory](development/) records two additional source forms that both builds rejected before execution. Neither contributes any timing or correctness count.

The [diff](lines.tsv) adds 247 and removes 138 compiler lines. It adds 79 test lines. The Advent solutions, runtime and libraries changed by zero lines.
