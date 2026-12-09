# Day 8 Part 1 source startup and code preparation

The Mech source and runtime permissions are identical for both builds. The parser
borrows contiguous source bytes, materializes complete tokens without issuing a
separate scanner step, and reassigns cached syntax identities without recomputing
child metadata. The interpreter prepares its instruction stream from legalized
control flow and runs the full optimizer if the decoder needs additional rewrites.
The low-latency JIT uses the shared lowering, Cranelift legalization, and
single-pass register allocation. The throughput strategy also runs the e-graph
optimizer.

The interpreter here is the hosted bytecode mode invoked with `--interpret`.
The ratios compare Mech bytecode with LuaJIT `-joff` and Mech JIT with LuaJIT
`-jon`. Values below 1× favor Mech.

## Preloaded input (µs)

| Input | Bytecode before | Bytecode after | LuaJIT `-joff` | Bytecode / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.467 | 1.530 | 5.562 | 0.275× | 0.401 | 0.410 | 4.656 | 0.088× |
| Puzzle | 1.781 | 1.911 | 5.938 | 0.322× | 0.488 | 0.508 | 4.844 | 0.105× |
| Start 1,000,000 | 1.935 | 2.061 | 6.156 | 0.335× | 0.474 | 0.505 | 4.875 | 0.104× |
| Length 4,096 | 25.490 | 27.854 | 64.000 | 0.435× | 1.990 | 2.005 | 44.625 | 0.045× |

## Stdin to answer (µs)

| Input | Bytecode before | Bytecode after | LuaJIT `-joff` | Bytecode / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 176.458 | 163.958 | 112.667 | 1.455× | 173.458 | 173.291 | 109.709 | 1.580× |
| Puzzle | 156.292 | 153.250 | 104.042 | 1.473× | 153.334 | 151.292 | 102.667 | 1.474× |
| Start 1,000,000 | 176.958 | 162.959 | 111.834 | 1.457× | 176.125 | 168.541 | 110.500 | 1.525× |
| Length 4,096 | 207.416 | 201.458 | 193.208 | 1.043× | 176.667 | 177.875 | 249.750 | 0.712× |

## Launch to exit (ms)

| Input | Bytecode before | Bytecode after | LuaJIT `-joff` | Bytecode / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 20.529 | 19.461 | 2.080 | 9.355× | 21.109 | 20.227 | 2.081 | 9.718× |
| Puzzle | 20.581 | 19.547 | 2.080 | 9.400× | 21.246 | 20.260 | 2.087 | 9.708× |
| Start 1,000,000 | 20.545 | 19.537 | 2.097 | 9.316× | 21.240 | 20.196 | 2.094 | 9.644× |
| Length 4,096 | 20.538 | 19.593 | 2.173 | 9.015× | 21.118 | 20.292 | 2.227 | 9.110× |

## Example startup phases (ms)

| Phase | Bytecode before | Bytecode after | JIT before | JIT after |
|---|---:|---:|---:|---:|
| Source admission and configuration | 8.147 | 7.757 | 8.157 | 7.749 |
| Compile Mech source | 5.243 | 5.253 | 5.244 | 5.264 |
| Lower and prepare execution | 3.049 | 2.450 | 3.715 | 3.155 |

A separate 41-round parser benchmark measured 6.893 to 6.481 ms on the Day 8
source, 1.925 to 1.884 ms on Day 2 Part 1, and 7.489 to 6.986 ms on the
compact Day 7 source.

## Measurement

The Apple M1 Mac mini ran both builds and both LuaJIT modes in randomized order.
Preloaded measurements use 31 batches from each of three processes. They include
puzzle parsing, execution, and result formatting. The stdin window starts after
the process consumes one witness byte and includes the rest of stdin through
publication. Launch-to-exit includes loading and compiling source for both Mech
builds. Each process test uses 61 measured rounds with five warmups and verifies
the full output. The raw samples also include the resident Mech process runs.

The syntax integration run passed 71 tests. Both hosted execution modes matched
40 independent reference cases and the Day 8 Part 2 example. Permission tests
checked denied stdin and stdout and finite work settings. The thin AOT object
matched the previous build byte for byte.

[Raw paired samples](startup-comparison.json) · [Previous interpreter and JIT report](shared-text-interpreter.md)
