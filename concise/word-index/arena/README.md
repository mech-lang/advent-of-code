# Reusing input storage for indexed string joins on Apple M1

**The [Day 8 comparison](comparisons.csv) did not establish an end-to-end improvement.** All eight intervals include parity. The [last scored comparison against other programs](../field/TABLES.md) stays at 339/352. This December 19 development study compares Mech builds, with a separate experiment on a public rank-to-label program.

## What changed

The [runtime change](https://github.com/mech-lang/mech/commit/f0b69383626bb6cf2b8b0cd1871ae70f8e1f025b) builds on [the previous release](../joins/README.md). That release regressed on a public 512-character selection. A growable join could allocate repeatedly, then copy its completed prefix during concatenation.

* `tail` reserves unused space in the existing stdin buffer after EOF. The generator bounds the number of ASCII bytes. If that entire bound fits, the writer reserves the interval privately. Only initialized bytes become a string. A filtered join can release unused space if no later reservation intervened. A larger bound keeps the checked growth path.
* `extend` shares an immutable left operand only when its last byte is immediately before the next free byte. The runtime then copies just the separator and right operand. It never overwrites the left operand.
* `both` enables both changes. A [fresh release build](confirmed.json) of the [public classifier](../cuts/direct.mec) reproduced this arm's uninstrumented executable, host and application object byte for byte. The final source spells out the checked integer conversion and unsafe borrowing contract.

## Independent measurements

Times in microseconds are separate medians from end of input to first output call in instrumented copies. The ratio is the median of paired ratios, which can differ from the quotient of the medians. It compares both changes with the previous release. These timings exclude launch and transport.

| Characters | Previous | Both changes | Paired ratio | Adjusted interval |
|---:|---:|---:|---:|---:|
| 32 | 1.375 | 1.375 | 1.044× | 1.000–1.093 |
| 64 | 1.667 | 1.709 | 1.047× | 0.977–1.077 |
| 65 | 6.667 | 1.959 | 0.291× | 0.284–0.307 |
| 512 | 15.083 | 5.834 | 0.386× | 0.380–0.394 |
| 9,001 | 105.855 | 79.791 | 0.753× | 0.750–0.757 |

The [four-arm experiment](next/summary.csv) holds the generated application object fixed. Both changes together beat the previous build on 12 of 15 inputs. The 32- and 64-character cases and the Unicode case were inconclusive. At 512 characters, storage reuse alone took 5.833 µs. At 9,001 characters, adding prefix sharing lowered the median from 91.750 to 79.791 µs, a paired ratio of 0.869×. On inputs longer than the buffer the timing difference cannot be attributed to use of that storage.

The earlier [three-arm experiment](vector/summary.csv) included a larger speculative heap reservation as a control. That control was slower on short inputs and did not enter the runtime. Each experiment uses 160 measured rounds after four warmups per input. The schedule reverses each random permutation in the next round. Sign intervals account for all 45 and 75 comparisons in the respective experiments.

**Rejected observation run.** All 7,380 [original readings](missed/raw.csv) remain available. The first observer missed 1,148 writes because it did not intercept dynamically resolved `writev`. We rejected the entire run, added [vector write observation](vectors.c) to the diagnostic copy and collected [all 7,380 readings again](vector/raw.csv). The [four-arm run](next/raw.csv) contains 9,840 readings. The instrumented binaries are different from the release binaries. The wrappers execute only in the diagnostic runs.

## Application checks and limits

On the four known Day 8 inputs, separate launch ratios were 1.0004–1.0017×. Resident ratios were 0.9968–1.0038×. The [16,448 events](paired/samples.ndjson.gz) include 1,024 pairs and four warmup pairs per input and window. The eight comparisons combine both launch orders and use the same input, oracle and observer as the [previous study](../joins/README.md). The resident window starts after one untimed readiness byte and ends on receipt of the exact answer. The M1 was shared. The start check waited for other compilers to exit and does not establish isolation throughout the run.

All twelve program objects and sources matched the prior release. Seven linked images changed on Days 1–5, 8 and 11. We timed Day 8 only in this comparison. The [repository checks](checks.txt), [811 additional cases](additional.txt), [48 private checks](private.csv) and 12 CLI join tests on [both](controls.log) [builds](green.log) passed. The new tests exercise spill, late failure and the continued use of shared prefixes. Each classifier variant passed 331 cases with exact stdout, stderr and exit status checks.

[Line accounting](lines.tsv) gives +80/−17 runtime and +61 tests, including whitespace. The compiler, submitted Mech and shared library sources changed by zero lines. [Replay and verification](REPLAY.md)
