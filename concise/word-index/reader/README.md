# Sharing a validated input on Apple M1

**All eight Day 2 comparisons were inconclusive.** The new compiler removed a separate text scan. The effect at the original 1,087 bytes was too small to resolve. This is a comparison of two Mech builds on known data. It leaves the [last scored field](../startup/README.md) unchanged.

| Input | Launch difference | New / old launch | Resident difference | New / old resident |
|---|---:|---:|---:|---:|
| Original | +8.10 µs | 1.00356× | +0.042 µs | 1.00179× |
| Changed | +5.42 µs | 1.00236× | +0.083 µs | 1.00359× |
| Reserved A | +6.06 µs | 1.00265× | +0.001 µs | 1.00004× |
| Reserved B | +8.35 µs | 1.00371× | −0.001 µs | 0.99996× |

The differences and ratios are separate medians over 1,024 pairs per input and window, pooling launch orders. Positive differences mean slower. The [intervals](comparisons.csv) use the existing correction across all eight comparisons. The [16,448 events](trial/samples.ndjson.gz) include four warmups per build, input and window. Launch point estimates increased on all four inputs. The evidence allows a small regression.

## What changed

The [compiler and runtime](https://github.com/mech-lang/mech/commit/4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445) now reuse the check performed while mapping a joined sequence of lines. The projection must immediately follow the read. Each operand of that read must be accounted for, even when one operation has several operands. Later compatible length and ASCII membership queries can use the validated bytes. A consumer that still needs the original string keeps the text reader. The mapping fallback retains the UTF-8 and missing-key errors.

Against [the preceding compiler](../transfers/textout/builds.json), only Day 2 changed its application object and executable. All twelve sources, dependencies, options and line counts stayed fixed. The [line changes](lines.tsv) are +16/−1 in production compiler logic, +74 tests and +18/−6 runtime lines. Shared libraries and application sources changed by zero lines.

## Independent check

[Peaks](peaks.mec) uses a three-level signal with different symbols, nonzero weights, a strict comparison and a separate priority order. [Literal](literal.mec) also prints the original input. Only Peaks switched to the byte reader. Literal kept an identical application object. Each command on each build passed 141 valid and 59 invalid inputs, 800 executions in total, with exact stdout, stderr and exit status. The controls include bad UTF-8, unknown keys, CRLF, blank lines and boundary sizes.

[Signal timings](signal/summary.txt) include process creation through exit for 128 scored pairs and four warmup pairs at each of six sizes. At 1 MiB the median paired saving was 40.40 µs, giving 0.99500× with interval 0.99006–0.99942. The other five intervals included parity. This is a related workload chosen during development. The six-size correction does not account for selecting the optimization.

[Two focused compiler tests](proof.log), [736 repository checks](checks.txt), [811 additional checks](additional.txt) and [48 private input/output digest checks](private.csv) passed. The focused harness compiled the production optimization and its types against the release engine in isolation. It did not run the entire compiler workspace test suite.

[Reproduction instructions](REPLAY.md) · [Build identities](builds.json) · [Release change](https://github.com/mech-lang/mech/compare/8dc4ecfcb6b6789df5086b28154b87fff9f6b647...4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445)
