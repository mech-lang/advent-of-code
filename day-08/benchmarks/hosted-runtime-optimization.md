# Day 8 Part 1 runtime optimization

[Shared AOT and JIT text lowering](shared-text-jit.md)

The preloaded puzzle JIT fell from 785.05 to 679.70 µs
(162.08× to 140.33× LuaJIT `-jon`) in a paired rerun.
The same Mech source and comparison programs ran on the M1 Mac mini.
Both JIT builds used the low-latency Cranelift strategy.
[Baseline and measurement protocol](hosted-runtime.md) · [Raw paired samples](hosted-runtime-optimization.json)

The memory planner collects reuse-group sizes during its initial allocation
scan and computes transaction staging demand without a temporary index vector.
The JIT reuses validated binding geometry in invocations with unlimited work
and memory, including the enclosing call's work policy. Actual inputs, output
footprints and reservations are still checked on every visit. ASCII strings
without CRLF use byte offsets for their grapheme index.

## Preloaded raw text to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | JIT before → after | JIT / LuaJIT -jon |
|---|---:|---:|---:|---:|
| Example | 1032.607 → 1015.057 | 186.69× → 183.51× | 797.055 → 665.035 | 171.18× → 142.83× |
| Puzzle | 1397.391 → 1347.275 | 234.12× → 225.72× | 785.053 → 679.704 | 162.08× → 140.33× |
| Start 1,000,000 | 1573.874 → 1519.598 | 255.65× → 246.84× | 841.398 → 718.404 | 172.59× → 147.36× |
| Length 4,096 | 10547.766 → 7222.011 | 163.21× → 111.75× | 9366.536 → 4775.604 | 208.73× → 106.42× |

## First stdin byte to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | JIT before → after | JIT / LuaJIT -jon |
|---|---:|---:|---:|---:|
| Example | 1345.583 → 1325.584 | 12.10× → 11.92× | 1176.250 → 1048.917 | 10.57× → 9.42× |
| Puzzle | 1710.333 → 1677.666 | 15.36× → 15.06× | 1192.959 → 1059.959 | 10.73× → 9.53× |
| Start 1,000,000 | 1889.625 → 1847.375 | 17.00× → 16.62× | 1225.709 → 1089.875 | 10.81× → 9.61× |
| Length 4,096 | 10989.083 → 7479.916 | 58.63× → 39.91× | 9855.792 → 5221.875 | 40.96× → 21.70× |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | JIT before → after | JIT / LuaJIT -jon |
|---|---:|---:|---:|---:|
| Example | 23.763 → 23.957 | 11.51× → 11.61× | 25.395 → 25.313 | 12.43× → 12.39× |
| Puzzle | 24.292 → 24.467 | 11.56× → 11.64× | 25.622 → 25.429 | 12.21× → 12.11× |
| Start 1,000,000 | 24.541 → 24.614 | 11.63× → 11.66× | 25.620 → 25.475 | 12.22× → 12.16× |
| Length 4,096 | 33.373 → 30.195 | 15.33× → 13.87× | 34.108 → 29.480 | 15.37× → 13.29× |

Each process window used 61 shuffled measurements per executable
following five warmups. The preloaded comparison used three fresh
processes with 31 batches of 32 solves, or eight solves on the 4,096-letter
window. The inputs alternated between two seeds of identical length, and
both full answers were verified in each process. Both Mech paths kept
unlimited work for these timings.

Correctness checks covered 40 independent answers, malformed inputs,
and finite work and memory settings. The separate binding probe also
verified fresh results and released reservations when the cache retired.
