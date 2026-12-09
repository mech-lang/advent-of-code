# Day 8 shared AOT and JIT text lowering

The preloaded puzzle JIT fell from 666.392 µs
to 0.488 µs, or
0.101× LuaJIT `-jon`.
The shared JIT outpaced LuaJIT on each of the four preloaded fixtures.
[Previous runtime results](hosted-runtime-optimization.md) · [Raw paired samples](shared-text-jit.json)

The new JIT uses the same Cranelift control lowering and String helpers
as thin AOT, including borrowed line projections and bounded reverse
append loops. It compiles the Mech artifact in each fresh launch. The
resource transaction supplies the captured text and publishes the
validated answer. Finite settings select the existing managed JIT.
The interpreter computes offsets directly for admitted ASCII without
allocating a per-character index vector.

## Preloaded input to answer (µs)

| Input | JIT before → after | JIT / LuaJIT -jon | Interpreter before → after | Interpreter / LuaJIT -joff |
|---|---:|---:|---:|---:|
| Example | 666.615 → 0.405 | 140.340× → 0.085× | 1032.534 → 1012.884 | 184.587× → 181.074× |
| Puzzle | 666.392 → 0.488 | 138.471× → 0.101× | 1371.707 → 1350.910 | 231.024× → 227.522× |
| Start 1,000,000 | 715.767 → 0.479 | 147.771× → 0.099× | 1549.247 → 1540.637 | 251.654× → 250.256× |
| Length 4,096 | 4810.838 → 1.990 | 106.024× → 0.044× | 7143.505 → 7053.469 | 110.967× → 109.568× |

## First stdin byte to answer (µs)

| Input | JIT before → after | JIT / LuaJIT -jon | Interpreter before → after | Interpreter / LuaJIT -joff |
|---|---:|---:|---:|---:|
| Example | 1040.500 → 179.833 | 9.335× → 1.613× | 1321.875 → 1333.042 | 11.927× → 12.027× |
| Puzzle | 1047.458 → 175.708 | 9.387× → 1.575× | 1679.250 → 1699.208 | 15.180× → 15.360× |
| Start 1,000,000 | 1095.334 → 178.750 | 9.762× → 1.593× | 1859.541 → 1879.500 | 17.238× → 17.423× |
| Length 4,096 | 5213.833 → 187.417 | 21.101× → 0.759× | 7485.625 → 7509.916 | 38.886× → 39.013× |

## Launch to exit (ms)

| Input | JIT before → after | JIT / LuaJIT -jon | Interpreter before → after | Interpreter / LuaJIT -joff |
|---|---:|---:|---:|---:|
| Example | 25.425 → 21.276 | 12.095× → 10.121× | 24.053 → 23.980 | 11.467× → 11.432× |
| Puzzle | 25.395 → 21.241 | 12.091× → 10.113× | 24.361 → 24.441 | 11.602× → 11.639× |
| Start 1,000,000 | 25.481 → 21.243 | 12.165× → 10.142× | 24.558 → 24.612 | 11.672× → 11.698× |
| Length 4,096 | 29.636 → 21.320 | 13.226× → 9.515× | 30.164 → 30.260 | 13.903× → 13.947× |

The preloaded comparison excludes compilation and activation and
includes parsing, computing, and forming the final answer snapshot.
The measured calls used the same artifact source and alternated two inputs.
Each mode ran three processes with 31 sampled batches after five warmups.
The process timings used 61 shuffled measurements after five warmups.
All timing runs used unlimited work on the same M1 Mac mini.

Checks covered 40 independent answers, invalid inputs, finite settings,
and the Part 2 example. The rebuilt Day 8 thin AOT object matched the
baseline byte for byte.
