# Day 8 Part 1 shared AOT and JIT lowering

Thin AOT, the low-latency and throughput JIT, and the hosted text
interpreter all use the same Mech-derived control lowering. Its text
optimizations include borrowed spans and a bounded reverse-copy loop.
The shared emitter now references entry constants directly. Those
values are available on every control path, so Cranelift can skip
tracking them through block parameters.

Thin AOT compiles before launch. Both JIT modes compile from Mech
source on each launch. The low-latency mode uses single-pass register
allocation and minimal optimization. The throughput mode uses the
AOT optimization level and JIT relocation settings. Ratios below 1×
favor Mech over the corresponding LuaJIT mode.

## Preloaded input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 1.505 → 1.518 | 0.269× | 0.411 → 0.407 | 0.081× | 0.377 | 0.075× |
| Puzzle | 1.924 → 1.968 | 0.318× | 0.559 → 0.557 | 0.112× | 0.425 | 0.086× |
| Start 1,000,000 | 2.085 → 2.128 | 0.332× | 0.570 → 0.563 | 0.111× | 0.389 | 0.077× |
| Length 4,096 | 27.597 → 29.199 | 0.440× | 2.075 → 2.072 | 0.048× | 0.901 | 0.021× |

## Stdin to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 137.500 → 136.958 | 1.274× | 128.125 → 138.334 | 1.250× | 132.291 | 1.195× | 53.916 | 1315.042 |
| Puzzle | 147.750 → 144.000 | 1.273× | 138.667 → 140.834 | 1.235× | 142.709 | 1.251× | 59.208 | 1750.708 |
| Start 1,000,000 | 144.083 → 144.291 | 1.294× | 140.000 → 138.375 | 1.246× | 136.042 | 1.225× | 58.083 | 1935.375 |
| Length 4,096 | 183.667 → 182.750 | 0.935× | 155.042 → 155.834 | 0.615× | 153.750 | 0.607× | 63.500 | 7719.500 |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 20.032 → 19.913 | 8.952× | 20.877 → 20.742 | 9.511× | 22.094 | 10.131× | 1.783 | 25.243 |
| Puzzle | 20.037 → 19.928 | 9.050× | 20.686 → 20.663 | 9.396× | 21.996 | 10.002× | 1.757 | 25.520 |
| Start 1,000,000 | 20.011 → 19.973 | 9.007× | 20.882 → 20.727 | 9.360× | 22.044 | 9.955× | 1.758 | 25.762 |
| Length 4,096 | 20.138 → 19.943 | 8.712× | 20.825 → 20.724 | 8.818× | 22.044 | 9.379× | 1.755 | 31.552 |

## Example startup phases (ms)

| Phase | Interpreter before | Interpreter after | JIT before | JIT after | Throughput JIT |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Source admission and configuration | 8.086 | 8.091 | 8.079 | 8.074 | 8.089 |
| Compile source | 5.192 | 5.179 | 5.198 | 5.177 | 5.180 |
| Lower and prepare execution | 2.395 | 2.298 | 3.130 | 3.011 | 4.384 |

## Isolated preparation (ms)

| Preparation | Before | After |
| :--- | ---: | ---: |
| Interpreter | 1.917 | 1.778 |
| Low-latency JIT | 2.613 | 2.487 |
| Thin AOT object | 3.985 | 3.846 |

The preparation-only test starts with a previously validated artifact
and repeats 192 lowerings per process. It measures control lowering
through bytecode preparation, finalized native JIT code, or an emitted
thin AOT object. Each median uses nine processes after two warmups.

## Measurement and verification

The Apple M1 Mac mini ran all four inputs and verified each answer
against an independent integer implementation. Each process timing
uses 61 runs in randomized order after five warmups. Stdin to answer
starts after the process consumes one witness byte and ends at complete
answer publication. Launch to exit also includes process startup and
all applicable source compilation. Resident run measures `mech run`
separately. The preloaded test alternates two inputs and measures 31
batches in each of three processes, including parsing the puzzle input,
solving it, and producing a formatted result.

Both hosted modes passed 40 reference cases, four invalid-input
cases, the Part 2 example, and missing-capability checks. The two
hosted tests passed. The thin AOT object matched the previous build
byte for byte and the executable returned the example answer.

An additional branch fixture passed with integer thresholds in the
hosted interpreter and both JIT policies. Both builds ran the
floating-point comparison in the JIT, and both versions of the hosted
text interpreter declined that fixture.

[Raw measurements](aot-jit-lowering.json) · [Previous timings](clean-source-startup.md)
