# Day 8 Part 1 overload resolution

The solver borrows closed kinds and callable schemes when their
dimension identities can be reused. It walks variadic inputs without
building a repeated vector of expected kinds. During overload search,
it formats structural mismatch details only when all candidates fail.
Call selection and the wording of reported diagnostics are preserved.

The interpreter was compared with LuaJIT `-joff` and the two JIT
policies were compared with LuaJIT `-jon`. Ratios below 1× favor Mech.

## Isolated solver (µs per call)

| Case | Before | Borrowing | Borrowing and deferred diagnostics | After / before |
| :--- | ---: | ---: | ---: | ---: |
| Fixed scalar scheme | 1.517 | 1.091 | 1.085 | 0.715× |
| Variadic number scheme | 2.854 | 1.977 | 1.978 | 0.693× |
| Four overloads with one match | 4.589 | 2.579 | 1.900 | 0.414× |

The solver comparison uses five shuffled processes per build. Each process
runs 16 measured batches after three warmups, with 20,000 resolutions per
batch. Successful bindings and diagnostics for rejected calls matched.

## Preloaded input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 1.546 → 1.554 | 0.278× | 0.412 → 0.411 | 0.080× | 0.383 | 0.074× |
| Puzzle | 1.962 → 1.952 | 0.327× | 0.514 → 0.516 | 0.107× | 0.418 | 0.087× |
| Start 1,000,000 | 2.053 → 2.096 | 0.337× | 0.514 → 0.519 | 0.104× | 0.386 | 0.078× |
| Length 4,096 | 28.006 → 28.733 | 0.439× | 2.004 → 2.003 | 0.047× | 0.866 | 0.020× |

## Stdin to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 124.958 → 122.708 | 1.224× | 121.208 → 119.417 | 1.198× | 120.875 | 1.212× | 50.959 | 1309.708 |
| Puzzle | 139.833 → 134.083 | 1.243× | 130.750 → 132.333 | 1.212× | 140.458 | 1.287× | 54.709 | 1666.958 |
| Start 1,000,000 | 144.667 → 144.667 | 1.337× | 129.875 → 136.917 | 1.269× | 139.125 | 1.289× | 59.666 | 1855.791 |
| Length 4,096 | 168.209 → 162.958 | 0.859× | 138.333 → 137.084 | 0.556× | 145.833 | 0.592× | 70.750 | 7448.750 |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 18.325 → 17.210 | 8.288× | 19.154 → 17.965 | 8.644× | 19.280 | 9.277× | 1.655 | 22.056 |
| Puzzle | 18.450 → 17.325 | 8.380× | 19.064 → 18.026 | 8.704× | 19.232 | 9.286× | 1.665 | 22.400 |
| Start 1,000,000 | 18.475 → 17.254 | 8.279× | 19.141 → 17.977 | 8.656× | 19.297 | 9.291× | 1.665 | 22.571 |
| Length 4,096 | 18.462 → 17.276 | 7.993× | 19.151 → 17.915 | 8.045× | 19.255 | 8.646× | 1.653 | 28.132 |

## Example startup phases (ms)

| Phase | Interpreter before | Interpreter after | JIT before | JIT after | Throughput JIT |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Source admission and configuration | 7.255 | 7.223 | 7.259 | 7.230 | 7.241 |
| Compile source | 4.951 | 3.857 | 4.952 | 3.860 | 3.861 |
| Lower and prepare execution | 2.184 | 2.186 | 2.870 | 2.867 | 4.174 |

## Measurement and verification

The Apple M1 Mac mini verified each answer for all four inputs
against an independent integer implementation. Each process timing
uses 61 runs in randomized order after five warmups. Stdin to answer
starts after the process consumes one witness byte and ends at complete
answer publication. Launch to exit also includes process startup and
all applicable source compilation. Resident run measures `mech run`
separately. The preloaded test alternates two inputs and measures 31
batches in each of three processes, including parsing the puzzle input,
solving it, and producing a formatted result.

All 112 type-system tests passed, including 35 solver checks. A
differential sweep matched full-call and prefix results and diagnostics
for 5,808 combinations. The compiled interpreter and JIT passed 40 independent reference cases,
four invalid-input checks, the Part 2 example, and the input and output
permission checks. Malformed syntax and an invalid overload produced
byte-identical diagnostics across the previous and current builds.

The standalone thin AOT object matched the previous release byte for byte.

[Raw measurements](overload-resolution.json) · [Previous timings](resolver-admission.md)
