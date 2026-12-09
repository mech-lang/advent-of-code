# Hosted source parsing and launch

Parser checkpoints now store bounded event, diagnostic, and marker counts as 32-bit values. Expression parsing keeps the active delegated parser in its continuation. These changes reduce state copies and leaf allocations in the shared source parser. The hosted interpreter and the low-latency JIT each compile the same Mech source on every launch.

## Source parsing

The parser probe constructs the syntax tree from an already loaded source snapshot. The medians below are milliseconds per parse from two shuffled runs per source and build, with 31 measured batches of five parses per run.

| Source | Before (ms) | After (ms) | After / before |
| --- | ---: | ---: | ---: |
| `day-01/both.mec` | 3.520 | 3.334 | 0.947× |
| `day-02/part1.mec` | 1.615 | 1.533 | 0.949× |
| `day-03/part2.mec` | 2.063 | 1.960 | 0.950× |
| `day-04/part2.mec` | 3.878 | 3.680 | 0.949× |
| `day-05/both.mec` | 6.067 | 5.778 | 0.952× |
| `day-05/fast.mec` | 18.356 | 17.481 | 0.952× |
| `day-06/part1.mec` | 1.909 | 1.815 | 0.951× |
| `day-07/part2.mec` | 4.580 | 4.330 | 0.945× |
| `day-08/compact.mec` | 2.382 | 2.246 | 0.943× |

## Fresh processes

The Apple Silicon host ran 31 shuffled trials per command in each window. Each trial checked every answer line. The launch window includes source parsing, compilation, stdin, stdout, and process exit. Ratios divide the Mech median by the matching LuaJIT median.

| Input | Interpreter before (ms) | Interpreter after (ms) | Interpreter / `-joff` | JIT before (ms) | JIT after (ms) | JIT / `-jon` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day 1 both, example | 9.113 | 9.393 | 3.31× | 9.439 | 9.650 | 3.42× |
| Day 2 Part 1, 10 | 6.802 | 7.130 | 2.56× | 7.208 | 7.481 | 2.69× |
| Day 2 Part 1, 100,000 | 10.196 | 10.532 | 1.28× | 7.365 | 7.707 | 1.82× |
| Day 2 Part 1, 1,000,000 | 39.440 | 39.695 | 0.69× | 7.999 | 8.275 | 0.51× |
| Day 2 Part 2, 10 | 6.504 | 6.897 | 2.47× | 6.652 | 7.019 | 2.51× |
| Day 3 Part 2, example | 8.573 | 8.829 | 3.05× | 8.787 | 9.000 | 3.18× |
| Day 4 Part 2, example | 12.226 | 12.421 | 4.38× | 12.975 | 12.931 | 4.39× |
| Day 5 both, puzzle | 49.800 | 49.424 | 5.73× | 46.740 | 46.187 | 6.83× |
| Day 8 both, example | 11.053 | 11.212 | 3.94× | 11.571 | 11.875 | 4.08× |

## Stdin to answer

The timer starts after the child consumes the first input byte and stops after the complete answer. Times are median milliseconds.

| Input | Interpreter before | Interpreter after | Interpreter / `-joff` | JIT before | JIT after | JIT / `-jon` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day 1 both, example | 0.143 | 0.139 | 1.29× | 0.145 | 0.136 | 1.38× |
| Day 2 Part 1, 10 | 0.117 | 0.128 | 1.24× | 0.130 | 0.131 | 1.24× |
| Day 2 Part 1, 100,000 | 3.383 | 3.323 | 0.60× | 0.203 | 0.197 | 0.13× |
| Day 2 Part 1, 1,000,000 | 32.526 | 32.424 | 0.59× | 0.777 | 0.784 | 0.06× |
| Day 2 Part 2, 10 | 0.126 | 0.127 | 1.21× | 0.129 | 0.129 | 1.18× |
| Day 3 Part 2, example | 0.186 | 0.196 | 1.45× | 0.129 | 0.134 | 1.00× |
| Day 4 Part 2, example | 0.150 | 0.147 | 1.23× | 0.152 | 0.147 | 0.77× |
| Day 5 both, puzzle | 6.450 | 6.473 | 1.11× | 0.815 | 0.815 | 0.21× |
| Day 8 both, example | 0.158 | 0.157 | 1.28× | 0.150 | 0.156 | 0.88× |

## Process startup control

The small-source launch medians rose even though source admission got faster. The paired early-exit control also rose before source parsing. Argument rejection took 2.686 ms before and 2.972 ms after. Missing file took 2.553 ms before and 2.778 ms after. The startup gap persisted with a fresh link, system allocation, classic fixups, narrowed exports, and reordered startup functions.

The before and after parser builds produced matching syntax identity fingerprints, diagnostics, and work counters across 208 cases. Both parser unit suites passed 554 tests and had the same map-comprehension grammar failure. The revised parser passed all 31 integration tests across application streaming, function arrows, multiline comprehensions, streaming equivalence, and streaming complexity. The Day 2 Part 1 and Day 8 thin AOT objects matched byte for byte.

[Raw process and parser samples](hosted-parser-state.json)
