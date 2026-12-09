# Day 8 Part 1 fresh source compilation

The compiler reuses recovery status from the canonical parser when it checks
source, discovers nominal declarations, and lowers the program. Syntax
constructed by a caller still receives the ordinary recovery check. Ordered
roots reuse the syntax units already collected for declarations, and the
first root uses the callable environment installed by the builder.

The interpreter uses `--interpret`. Ratios compare it with LuaJIT `-joff` and
compare the low-latency JIT with LuaJIT `-jon`. Values below 1× favor Mech.

## Preloaded input (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.585 | 1.586 | 5.750 | 0.276× | 0.428 | 0.424 | 4.875 | 0.087× |
| Puzzle | 1.977 | 1.991 | 6.156 | 0.323× | 0.533 | 0.526 | 4.969 | 0.106× |
| Start 1,000,000 | 2.142 | 2.141 | 6.375 | 0.336× | 0.527 | 0.525 | 5.062 | 0.104× |
| Length 4,096 | 29.385 | 29.396 | 66.500 | 0.442× | 2.083 | 2.094 | 46.375 | 0.045× |

## Stdin to answer (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 148.667 | 147.292 | 111.750 | 1.318× | 145.625 | 144.917 | 113.625 | 1.275× |
| Puzzle | 154.250 | 155.541 | 113.750 | 1.367× | 155.000 | 149.958 | 113.375 | 1.323× |
| Start 1,000,000 | 152.000 | 155.166 | 117.250 | 1.323× | 151.250 | 147.625 | 115.500 | 1.278× |
| Length 4,096 | 189.458 | 187.208 | 198.667 | 0.942× | 159.125 | 157.583 | 256.416 | 0.615× |

## Launch to exit (ms)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 20.227 | 19.892 | 2.209 | 9.004× | 20.948 | 20.646 | 2.198 | 9.393× |
| Puzzle | 20.286 | 19.980 | 2.197 | 9.095× | 21.029 | 20.646 | 2.204 | 9.367× |
| Start 1,000,000 | 20.231 | 19.888 | 2.174 | 9.148× | 21.004 | 20.648 | 2.158 | 9.570× |
| Length 4,096 | 20.386 | 20.070 | 2.292 | 8.756× | 21.048 | 20.784 | 2.346 | 8.858× |

## Example startup phases (ms)

| Phase | Interpreter before | Interpreter after | JIT before | JIT after |
|---|---:|---:|---:|---:|
| Source admission and configuration | 8.033 | 8.040 | 8.029 | 8.065 |
| Compile Mech source | 5.501 | 5.151 | 5.514 | 5.166 |
| Lower and prepare execution | 2.373 | 2.378 | 3.107 | 3.112 |

## Measurement

The Apple M1 Mac mini ran both builds and LuaJIT modes in randomized order
with the same source, inputs, and Mech capability configuration. The
preloaded rows contain 31 batches from each of three measured processes.
They include puzzle input parsing, computation, and result formatting. The
stdin window starts after the process consumes one witness byte and ends
when it publishes the answer. Launch-to-exit includes source compilation,
stdin, and stdout. Each process test used 61 measured rounds with five
warmups and checked the complete answer. The raw samples include the
separately measured resident Mech command.

Both hosted paths passed 40 independent reference cases, the Part 2
example, and missing-capability checks. Malformed source produced the same
diagnostic in both builds. The hosted interpreter declined
finite work settings. The compiled thin AOT executable returned the
example answer.

Thirty-one syntax checks covered provenance, streaming, incremental parsing,
scoping, and executable syntax. Two engine streaming tests and 13 call-visibility
checks passed with the standalone feature set. The two catalog census tests
expect the full-feature catalog and were outside that run. The Day 8 thin AOT
object matched byte for byte.

[Raw paired samples](clean-source-startup.json) · [Previous Day 8 measurements](immutable-resource-snapshots.md)
