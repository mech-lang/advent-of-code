# Day 8 shared AOT and JIT optimization

Thin AOT and both hosted text JIT policies use the same Cranelift lowering.
The hosted interpreter lowers that control into bytecode. The shared
emitter now reuses an already checked grapheme count when every path to the
loop passes through that count and the string is immutable. Day 8 measures
the seed once. The earlier AOT jump-forwarding pass also runs in hosted
text preparation, followed by merging adjacent blocks with one
predecessor.

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` | Thin AOT before → after |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.717 → 11.758 | 5.447× | 12.677 → 12.598 | 5.728× | 13.587 → 13.454 | 6.116× | 1.731 → 1.678 |
| Puzzle | 11.752 → 11.788 | 5.414× | 12.593 → 12.609 | 5.620× | 13.534 → 13.397 | 5.971× | 1.749 → 1.704 |
| Start 1,000,000 | 12.435 → 12.534 | 5.697× | 13.315 → 13.179 | 5.762× | 14.403 → 14.145 | 6.184× | 1.776 → 1.772 |
| Length 4,096 | 16.208 → 15.806 | 2.215× | 13.768 → 13.506 | 3.975× | 13.976 → 13.758 | 4.049× | 2.142 → 2.016 |

## Stdin to both answers (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` | Thin AOT before → after |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 160.459 → 160.041 | 1.355× | 154.459 → 152.625 | 0.848× | 152.917 → 153.125 | 0.851× | 62.709 → 67.875 |
| Puzzle | 170.667 → 169.083 | 1.296× | 156.583 → 156.625 | 0.796× | 157.291 → 153.750 | 0.781× | 70.708 → 61.583 |
| Start 1,000,000 | 163.334 → 162.833 | 1.294× | 146.250 → 145.375 | 0.711× | 145.208 → 143.125 | 0.700× | 64.125 → 64.458 |
| Length 4,096 | 4551.625 → 4152.917 | 0.815× | 1188.125 → 1144.500 | 0.850× | 561.333 → 429.583 | 0.319× | 473.166 → 352.000 |

## Preloaded input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 10.681 → 9.999 | 0.685× | 2.891 → 2.807 | 0.458× | 1.405 → 1.232 | 0.201× |
| Puzzle | 18.589 → 17.688 | 0.753× | 4.710 → 4.578 | 0.602× | 2.009 → 1.619 | 0.213× |
| Start 1,000,000 | 19.376 → 18.216 | 0.738× | 5.144 → 4.961 | 0.627× | 2.349 → 1.751 | 0.221× |
| Length 4,096 | 4337.370 → 4052.146 | 0.849× | 1016.005 → 969.359 | 1.190× | 377.297 → 240.802 | 0.296× |

## Compilation and execution probes

The earlier CFG cleanup reduced the optimized JIT control from
310 blocks to 152. On the release rebuild,
low-latency preparation measured 2.566 → 2.431 ms.
Source admission, configuration, and source compilation together took
about 5.90 ms in the example's instrumented launch.

In the separate probe below, the length optimization removes two
remaining hot calls. The thin AOT object contains
4 → 2 calls to the grapheme-count helper.
The low-latency JIT uses single-pass register allocation. The throughput
JIT uses AOT's backtracking allocator and keeps many more live loop values
in registers.

| Policy | Preparation before → after (ms) | Frame before → after (bytes) | Preloaded 4,096 letters before → after (µs) |
| :--- | ---: | ---: | ---: |
| Low-latency JIT | 2.474 → 2.473 | 1888 → 1888 | 1019.333 → 970.276 |
| Throughput JIT | 3.284 → 3.275 | 272 → 256 | 380.328 → 234.885 |

A separate trace from the original host measured 26.2 µs from
staging the puzzle output through the transaction commit. The release
borrows previously allocated strings for simple capability resource
paths and allocates the CLI output buffer once. Each request still goes
through grant validation.

## Measurement and verification

All runs used the same compact solution and grant configuration on the
Apple M1 Mac mini. LuaJIT uses the same indexed recurrence for the four
ASCII test inputs. Each process comparison uses 61 randomized trials
after five warmups. The stdin window starts after consumption of one
witness byte and ends at complete stdout. Launch to exit includes the
source compiler and execution preparation for the hosted modes. The
preloaded test alternates two inputs and measures puzzle-input parsing,
both answers, and output formatting. It uses 31 batches in each of three
fresh measured processes.

Every measurement checked both answers against an independent integer
reference. The release passed 43 additional oracle cases plus
invalid-input and denied-capability checks, five hosted tests, three
control-flow tests, five terminal tests, and 260 differential resource
checks. The targeted runtime suites passed 67 capability
and 15 native-resource tests. That test build skipped
one existing F32-only fixture because the benchmark profile enables F64.
Standalone thin AOT and the hosted modes also agreed on the guarded
grapheme-count cases, including Unicode and CRLF. The separate Part 1 object matched its previous build byte for byte.

[Compact Mech source](../compact.mec) · [Process LuaJIT reference](compact-indexed.lua) · [Preloaded LuaJIT reference](compact-preloaded.lua) · [Raw measurements](compact-aot-informed.json) · [Previous measurements](compact-dispatch.md)
