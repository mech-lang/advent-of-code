# Operator prediction in hosted source startup

The parser now applies its existing operator rejection proof to each
nested alternative. An operator family can match while several of its
earlier alternatives are already known to fail. The parser skips those
attempts and preserves the logical work, parser fuel, diagnostic behavior,
and resource checks of the original continuation. Operator prediction
also applies to native AOT source compilation.

## Parsing alone

| Mech source | Previous | Current | Change |
| --- | ---: | ---: | ---: |
| `day-01/both.mec` | 3.322 ms | 3.312 ms | -0.3% |
| `day-02/part1.mec` | 1.532 ms | 1.519 ms | -0.8% |
| `day-02/part2.mec` | 1.463 ms | 1.463 ms | +0.0% |
| `day-03/part1.mec` | 1.292 ms | 1.245 ms | -3.6% |
| `day-03/part2.mec` | 2.007 ms | 1.932 ms | -3.8% |
| `day-04/part1.mec` | 3.225 ms | 3.054 ms | -5.3% |
| `day-04/part2.mec` | 3.716 ms | 3.623 ms | -2.5% |
| `day-05/both.mec` | 5.693 ms | 5.565 ms | -2.3% |
| `day-06/part1.mec` | 1.927 ms | 1.880 ms | -2.4% |
| `day-07/part2.mec` | 4.564 ms | 4.519 ms | -1.0% |
| `day-08/compact.mec` | 2.405 ms | 2.340 ms | -2.7% |

## Fresh process launch

Each Mech column shows the previous and current launch medians in
milliseconds and the current ratio to the corresponding LuaJIT mode.
The interpreter uses `-joff`. Both JIT policies use `-jon`.
Launch includes source work, complete stdin and stdout, and process exit.

| Input | Interpreter | JIT | JIT throughput |
| --- | ---: | ---: | ---: |
| 2.1-10 | 7.159 → 7.277 (2.715×) | 7.540 → 7.516 (2.786×) | 7.864 → 7.868 (2.917×) |
| 4.1-10 | 10.218 → 10.004 (3.624×) | 11.064 → 10.793 (3.930×) | 12.428 → 12.191 (4.440×) |
| 2.1-100 | 7.197 → 7.227 (2.664×) | 7.557 → 7.551 (2.726×) | 7.878 → 7.960 (2.873×) |
| 4.1-100 | 10.164 → 10.060 (3.608×) | 11.082 → 10.872 (3.504×) | 12.456 → 12.273 (3.955×) |
| 2.1-1000 | 7.332 → 7.193 (2.607×) | 7.572 → 7.492 (2.675×) | 7.890 → 7.904 (2.822×) |
| 4.1-1000 | 10.229 → 10.120 (3.320×) | 11.050 → 10.916 (2.941×) | 12.415 → 12.259 (3.303×) |
| 2.1-100000 | 10.518 → 10.476 (1.300×) | 7.702 → 7.659 (1.856×) | 7.907 → 7.928 (1.921×) |
| 4.1-100000 | 12.319 → 12.145 (0.441×) | 11.467 → 11.256 (0.650×) | 12.652 → 12.395 (0.716×) |
| 2.2-10 | 6.944 → 6.804 (2.525×) | 6.980 → 6.966 (2.547×) | 6.985 → 7.088 (2.592×) |
| 4.2-10 | 12.616 → 12.576 (4.490×) | 13.239 → 13.111 (4.698×) | 14.371 → 14.347 (5.141×) |
| 2.2-100 | 6.850 → 6.871 (2.521×) | 7.026 → 7.054 (2.607×) | 7.056 → 7.061 (2.610×) |
| 4.2-100 | 12.667 → 12.581 (4.477×) | 13.290 → 13.179 (4.568×) | 14.426 → 14.364 (4.979×) |
| 2.2-1000 | 6.849 → 6.959 (2.550×) | 6.941 → 7.119 (2.598×) | 7.145 → 7.021 (2.562×) |
| 4.2-1000 | 12.618 → 12.526 (4.268×) | 13.307 → 13.194 (4.373×) | 14.442 → 14.331 (4.750×) |
| 2.2-100000 | 7.039 → 6.978 (2.467×) | 7.062 → 7.107 (2.525×) | 7.222 → 7.144 (2.538×) |
| 4.2-100000 | 13.808 → 13.702 (0.734×) | 13.462 → 13.414 (0.982×) | 14.533 → 14.482 (1.060×) |
| 8-example | 11.382 → 11.436 (4.057×) | 11.948 → 12.006 (4.180×) | 13.049 → 12.968 (4.515×) |
| 8-long | 15.633 → 15.533 (1.810×) | 12.953 → 12.894 (3.117×) | 13.214 → 13.234 (3.199×) |

## Stdin to answer

These ratios start after the child consumes the witness byte and end at
the complete answer. They use the same inputs and LuaJIT modes.

| Input | Interpreter | JIT | JIT throughput |
| --- | ---: | ---: | ---: |
| 2.1-10 | 1.155× | 1.178× | 1.182× |
| 4.1-10 | 1.142× | 1.329× | 1.251× |
| 2.1-100 | 1.209× | 0.768× | 0.699× |
| 4.1-100 | 0.983× | 0.290× | 0.287× |
| 2.1-1000 | 1.076× | 0.639× | 0.656× |
| 4.1-1000 | 0.421× | 0.135× | 0.128× |
| 2.1-100000 | 0.619× | 0.129× | 0.123× |
| 4.1-100000 | 0.088× | 0.033× | 0.024× |
| 2.2-10 | 1.214× | 1.254× | 1.274× |
| 4.2-10 | 1.223× | 1.228× | 1.294× |
| 2.2-100 | 1.255× | 1.283× | 1.270× |
| 4.2-100 | 1.108× | 0.644× | 0.691× |
| 2.2-1000 | 1.192× | 1.182× | 1.175× |
| 4.2-1000 | 0.618× | 0.428× | 0.470× |
| 2.2-100000 | 1.191× | 1.191× | 1.227× |
| 4.2-100000 | 0.080× | 0.025× | 0.021× |
| 8-example | 1.352× | 0.794× | 0.894× |
| 8-long | 0.732× | 0.725× | 0.322× |

## Verification

Runs used the Apple M1 Mac mini. Parsing samples came from three
processes per build and source. Each recorded 31 batches of five complete
parses. Source structures and byte ranges were checked across builds.
Launch and stdin measurements used 31 shuffled rounds after three
warmups on identical input and configuration. The benchmark checked
complete output against independent answers before retaining each sample.

The baseline and revised syntax suites each passed 554 tests. Both
returned the same failure in
`map_comprehensions_use_the_map_and_qualifier_grammar`. The operator
prediction and streaming tests passed. Rebuilding Day 4 Part 2
produced the same thin AOT object byte for byte.

Example runs also identified remaining execution gaps. The hosted
interpreter declined both Day 1 variants and Day 5 Part 1. The JIT
ran those examples. The Day 5 plan contains a recursive scalar function,
which the hosted interpreter currently declines. Day 7 Part 2 reached
JIT execution and returned `unsupported optional generator payload`.

[Raw parser and process samples](operator-startup.json)
