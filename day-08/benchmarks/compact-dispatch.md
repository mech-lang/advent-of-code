# Day 8 text bytecode and parser dispatch

The interpreter borrows each bytecode instruction for dispatch. Branch targets
and host-call details live in separate tables, which keeps the instruction
records small. Common unsigned arithmetic and floating-point conversions
dispatch directly at 64 bits.

The parser keeps a pending operator child outside the ordinary frame stack.
The separate scanner stores the same suspended rule, comment guard, or literal
until it resumes.

## Stdin to both answers (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT | Throughput / LuaJIT `-jon` | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 168.125 → 163.167 | 1.377× | 159.750 → 160.250 | 0.898× | 159.667 | 0.895× | 63.084 |
| Puzzle | 177.792 → 175.125 | 1.389× | 160.417 → 159.917 | 0.839× | 159.250 | 0.836× | 55.750 |
| Start 1,000,000 | 181.167 → 178.583 | 1.411× | 162.125 → 162.625 | 0.797× | 159.500 | 0.781× | 60.625 |
| Length 4,096 | 5894.167 → 4698.459 | 0.895× | 1200.166 → 1201.250 | 0.875× | 561.625 | 0.409× | 475.500 |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT | Throughput / LuaJIT `-jon` | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.712 → 11.708 | 5.405× | 12.580 → 12.595 | 5.677× | 13.442 | 6.059× | 1.744 |
| Puzzle | 11.776 → 11.693 | 5.378× | 12.594 → 12.617 | 5.615× | 13.470 | 5.995× | 1.733 |
| Start 1,000,000 | 11.876 → 11.719 | 5.387× | 12.783 → 12.690 | 5.588× | 13.520 | 5.954× | 1.718 |
| Length 4,096 | 17.336 → 16.107 | 2.261× | 13.719 → 13.686 | 4.039× | 13.816 | 4.077× | 2.133 |

## Preloaded input

| Input | Interpreter before → after (µs) | LuaJIT `-joff` (µs) | Interpreter / LuaJIT `-joff` | JIT / LuaJIT `-jon` | Throughput JIT / LuaJIT `-jon` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Example | 12.467 → 10.338 | 14.137 | 0.731× | 0.460× | 0.226× |
| Puzzle | 23.129 → 18.711 | 23.488 | 0.797× | 0.620× | 0.265× |
| Start 1,000,000 | 24.495 → 19.473 | 24.914 | 0.782× | 0.659× | 0.307× |
| Length 4,096 | 5536.213 → 4339.188 | 4795.375 | 0.905× | 1.287× | 0.477× |

Each preloaded test alternates two inputs after the solver is ready. It
includes parsing the puzzle input, computing both answers, and formatting
them. Medians use 31 batches from each of three measured processes.

## Parser probe

| Source | Previous parser (ms) | Smaller operator frames (ms) | After / before |
| :--- | ---: | ---: | ---: |
| Day 8 compact | 2.528 | 2.489 | 0.984× |
| Day 8 Part 1 | 6.318 | 6.274 | 0.993× |
| Day 7 compact | 6.800 | 6.764 | 0.995× |

The parser probe covers five processes per variant and 31 batches per
process. The tree fingerprints and source positions matched across the
three sources. A separate operator test covers streaming cuts and finite
parser limits.

## Example startup phases

| Phase | Interpreter before → after (ms) | Low-latency JIT before → after (ms) |
| :--- | ---: | ---: |
| Admit source and prepare configuration | 3.269 → 3.221 | 3.269 → 3.216 |
| Compile Mech source | 2.672 → 2.664 | 2.676 → 2.670 |
| Prepare execution | 1.668 → 1.665 | 2.571 → 2.564 |

These phase medians use 31 instrumented launches. The launch-to-exit
table also measures process startup and teardown.

## Measurement and verification

The Apple M1 Mac mini ran 61 paired trials after five warmups.
All modes received identical puzzle input. Each Mech build used the
same source and capability configuration. LuaJIT used the same
per-character recurrence on the four ASCII inputs. Both timing
windows verified complete stdout against an integer oracle. The stdin
window starts after consumption of one witness byte. Ratios below 1×
favor Mech.

All three hosted modes passed 43 reference cases and the invalid-input
and denied-capability checks. Four hosted tests and two direct VM fixtures
passed. The syntax suite reported 554 passes and the same pre-existing
map-comprehension failure in both builds. The compact thin AOT executable
and the separate Part 1 object matched their prior builds byte for byte.

[Mech source](../compact.mec) · [Process LuaJIT reference](compact-indexed.lua) · [Preloaded LuaJIT reference](compact-preloaded.lua) · [Raw samples](compact-dispatch.json) · [Previous timings](compact-execution.md)
