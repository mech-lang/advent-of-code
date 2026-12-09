# Day 8 Part 1 source indexing

The resolver now checks syntax kinds before cloning typed views. It
reuses the pending traversal storage to visit children in physical
order and gathers byte boundaries directly from the green tree before
projecting resolver locations. Import, capability, and address
occurrences use the same byte ranges and Unicode grapheme columns.

The interpreter was compared with LuaJIT `-joff` and the two JIT
policies were compared with LuaJIT `-jon`. Ratios below 1× favor Mech.

## Resolver indexing alone (ms)

| Source | Bytes | Before | After | After / before |
| :--- | ---: | ---: | ---: | ---: |
| Day 8 | 3848 | 1.171 | 0.635 | 0.542× |
| ASCII declarations | 2363 | 0.686 | 0.300 | 0.437× |
| Unicode declarations with CRLF | 5504 | 0.828 | 0.498 | 0.601× |

The isolated measurement starts after parsing the source and includes
canonical indexing and publication of resolver facts. Each result uses
nine paired processes after two warmups, with 48 admissions per process.

## Preloaded input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 1.574 → 1.565 | 0.272× | 0.421 → 0.425 | 0.082× | 0.384 | 0.074× |
| Puzzle | 1.995 → 1.981 | 0.322× | 0.531 → 0.532 | 0.107× | 0.427 | 0.085× |
| Start 1,000,000 | 2.129 → 2.122 | 0.332× | 0.525 → 0.529 | 0.105× | 0.387 | 0.077× |
| Length 4,096 | 29.199 → 28.959 | 0.432× | 2.076 → 2.073 | 0.047× | 0.901 | 0.021× |

## Stdin to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 143.500 → 142.333 | 1.304× | 139.791 → 139.417 | 1.290× | 141.291 | 1.308× | 55.667 | 1365.500 |
| Puzzle | 149.125 → 149.834 | 1.329× | 144.833 → 142.959 | 1.273× | 144.500 | 1.287× | 60.084 | 1755.667 |
| Start 1,000,000 | 154.375 → 153.833 | 1.334× | 152.041 → 149.792 | 1.304× | 151.291 | 1.317× | 60.792 | 1944.500 |
| Length 4,096 | 176.792 → 176.459 | 0.910× | 149.958 → 145.917 | 0.584× | 149.833 | 0.600× | 60.209 | 7697.875 |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | Low-latency / LuaJIT -jon | Throughput JIT | Throughput / LuaJIT -jon | Thin AOT | Resident run |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 19.820 → 19.289 | 8.702× | 20.535 → 19.990 | 9.159× | 21.399 | 9.804× | 1.750 | 24.135 |
| Puzzle | 19.925 → 19.421 | 8.833× | 20.620 → 20.137 | 9.082× | 21.527 | 9.708× | 1.742 | 24.693 |
| Start 1,000,000 | 19.944 → 19.432 | 8.814× | 20.696 → 20.184 | 9.116× | 21.528 | 9.722× | 1.765 | 24.855 |
| Length 4,096 | 19.879 → 19.385 | 8.504× | 20.572 → 20.005 | 8.575× | 21.403 | 9.174× | 1.730 | 30.523 |

## Example startup phases (ms)

| Phase | Interpreter before | Interpreter after | JIT before | JIT after | Throughput JIT |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Source admission and configuration | 8.082 | 7.545 | 8.071 | 7.544 | 7.546 |
| Compile source | 5.175 | 5.175 | 5.176 | 5.170 | 5.170 |
| Lower and prepare execution | 2.282 | 2.278 | 2.995 | 2.993 | 4.323 |

## Measurement and verification

The Mac mini ran the confirmation after concurrent CPU activity fell.
It verified each answer for all four inputs
against an independent integer implementation. Each process timing
uses 61 runs in randomized order after five warmups. Stdin to answer
starts after the process consumes one witness byte and ends at complete
answer publication. Launch to exit also includes process startup and
all applicable source compilation. Resident run measures `mech run`
separately. The preloaded test alternates two inputs and measures 31
batches in each of three processes, including parsing the puzzle input,
solving it, and producing a formatted result.

Both hosted modes passed 40 reference cases, four invalid-input checks,
the Part 2 example, and missing-capability checks. A malformed-source
diagnostic matched the previous binary. The two hosted tests passed and
thin AOT produced a byte-identical object.

All 25 resolver-index tests and 17 retained-source tests passed in both
builds. The same 13 call-visibility tests passed in both builds. The
two catalog census failures reproduced on the previous release feature
set with counts of 83 versus 120 and 17 versus 18.

[Raw measurements](resolver-admission.json) · [Previous timings](aot-jit-lowering.md)
