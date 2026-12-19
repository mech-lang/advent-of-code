# Thin host storage and process costs on Apple M1

An inline text program can now avoid reserving a word pool when no emitted call could use it. **The stack reservation dropped by about 64 KiB. We did not establish a timing win.** The [last full comparison](../field/README.md) is unchanged at 339/352. These are separate development runs on December 19, 2026.

## Where the time goes

The [probe](stages.c) wraps the real read and write operations and records the start of the application entry. The [release application objects](traces.json) are unchanged. Instrumentation changes the executables and adds work to process exit. The figures below describe the instrumented copies on the original input, with 384 measured processes per cell and four warmups.

| Program | Launch through exit | Launch to entry | Resident | EOF to start of output |
|---|---:|---:|---:|---:|
| Day 1 | 2,302.88 µs | 2,004.40 µs | 22.60 µs | 5.58 µs |
| Day 2 | 2,306.35 µs | 2,010.65 µs | 23.13 µs | 0.71 µs |
| Day 8 | 2,300.50 µs | 2,006.83 µs | 22.71 µs | 1.58 µs |

The last two columns come from resident runs. EOF to output includes validation, computation and formatting performed in that interval. Code can also do work before EOF. The reader, pipe and process scheduling account for much of the measured time. Separate medians need not add up. [Raw timestamps](raw.csv) · [All stages](summary.csv)

**Timing boundary correction.** The [field plan](../field/PLAN.md) describes the resident interval as starting at the first input byte. The collector sends one untimed byte, waits for consumption, checks for early output and then times the remaining input through the read that completes the answer. That was the implemented protocol for both sides. We retained the original plan, readings and decision rule.

## Compiler change

The [emitter and linker](https://github.com/mech-lang/mech/commit/0e5e1216667c4b4632ad810e743ac0e449da7aa4) track helper demands, including fallbacks. Calls that can request word storage retain their existing host, as do control regions. The new prebuilt variant retains the same 16 KiB input prefix, queue capacity, allocator for spills, validation and failure handling. The selection uses only emitted operations. [Previous prologue](small-entry.txt) · [New prologue](stream-entry.txt)

All twelve application objects match the [prior build](../reader/builds.json). One linked executable changed, on Day 2. The inputs, answers and measured programs are identified in the [run plans](release/pilot.json). [Line accounting](lines.tsv) gives +18/−3 compiler, +6/−2 build and link, +5/−4 runtime and +48 CLI tests. The submitted programs and libraries changed by zero lines.

## What the controls show

* Removing every pool made the original Day 1, 3 and 11 launches slower by 34.9, 48.5 and 24.4 µs. The [launch screen](sizes.csv) also includes the shorter read prefix and the combined change. The [separate inline host](stream-select.csv) saved 4.1 µs on Day 2 with an interval including parity.
* A [diagnostic process entry](stop.c) compared normal return, explicit exit and immediate exit. Immediate exit lost 9.4 µs on Day 1 and 11.2 µs on Day 2. These [controls](exits.csv) never entered the compiler.
* The three-arm [follow-up](trial/pilot.json) and the [release comparison](release/pilot.json) used 1,024 paired rounds per input and window plus four warmups per arm. All 24 intervals include parity. The diagnostic and released hosts differ before linking, and produce the same final stream executable. Both data sets are retained separately. For the release comparison, launch ratios ranged from 0.9967 to 1.0007 and resident ratios from 0.9908 to 0.9973. Resident baselines moved from about 10 to 23 µs over the session. Compare only contemporaneous pairs.
* [All paired results](comparisons.csv) use the candidate time divided by the earlier Mech time. Each screen or comparison controls for its own family of tests and combines both orders. This work cannot replace the order-specific peer study.

The [736 repository checks](checks.txt), [811 other checks](additional.txt), [48 private checks](private.csv), [800 independent signal executions](controls.ndjson), [CLI regression](unit.txt), [optimizer](proof.txt), [heap](heap.txt) and [scoped storage](small.txt) tests passed. A first diagnostic compile could not create a temporary file, so the command now uses its private build directory. No measurements came from that attempt. [Replay instructions](REPLAY.md)
