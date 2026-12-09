# Day 8 Part 1 immutable text capture

The runtime now validates a canonical plain String against its retained
schema and keeps the immutable snapshot. The previous path constructed a
temporary mutable cell for every resource read. Provider selection, capability
checks, UTF-8 validation, transaction commit, and stdout delivery use the
same code in both builds.

The interpreter uses `--interpret`. Ratios compare it with LuaJIT `-joff` and
compare the low-latency JIT with LuaJIT `-jon`. Values below 1× favor Mech.

## Preloaded input (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.530 | 1.529 | 5.531 | 0.276× | 0.408 | 0.410 | 4.688 | 0.087× |
| Puzzle | 1.915 | 1.915 | 5.938 | 0.323× | 0.510 | 0.513 | 4.812 | 0.107× |
| Start 1,000,000 | 2.070 | 2.064 | 6.156 | 0.335× | 0.508 | 0.509 | 4.906 | 0.104× |
| Length 4,096 | 30.266 | 30.297 | 69.625 | 0.435× | 2.177 | 2.162 | 49.250 | 0.044× |

## Stdin to answer (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 180.667 | 140.416 | 111.000 | 1.265× | 178.042 | 141.625 | 110.833 | 1.278× |
| Puzzle | 174.625 | 141.750 | 112.833 | 1.256× | 169.667 | 135.000 | 110.417 | 1.223× |
| Start 1,000,000 | 177.916 | 150.083 | 115.500 | 1.299× | 167.417 | 140.708 | 115.083 | 1.223× |
| Length 4,096 | 208.625 | 178.917 | 189.917 | 0.942× | 179.584 | 152.167 | 241.667 | 0.630× |

## Launch to exit (ms)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 19.336 | 19.339 | 2.090 | 9.252× | 19.921 | 20.057 | 2.083 | 9.631× |
| Puzzle | 19.394 | 19.366 | 2.099 | 9.226× | 20.067 | 19.988 | 2.077 | 9.625× |
| Start 1,000,000 | 19.385 | 19.348 | 2.092 | 9.250× | 20.120 | 20.032 | 2.087 | 9.599× |
| Length 4,096 | 19.302 | 19.403 | 2.153 | 9.012× | 20.030 | 20.121 | 2.229 | 9.029× |

## Resource delivery trace (µs from stdin EOF)

The diagnostic used the Day 8 artifact and resource transaction with a
short String witness result to isolate host costs. The benchmark tables
above use the full Day 8 solver. Both runs used the same stdin and stdout
capabilities.

| Point after EOF | Before | After |
|---|---:|---:|
| Input captured and validated | 30.041 | 1.375 |
| Entry to stdout delivery | 54.458 | 24.291 |
| Delivery and audit finished | 64.292 | 32.917 |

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

Nine snapshot and provider-preflight tests passed, as did the two hosted
execution tests. Both hosted paths matched 40 independent reference cases
and the Part 2 example. Missing-capability and invalid-UTF-8 checks confirmed
that neither path publishes an answer on those failures. The thin AOT build
emitted a byte-for-byte identical Day 8 object.

[Raw paired samples](immutable-resource-snapshots.json) · [Previous Day 8 measurements](shared-control-analysis.md)
