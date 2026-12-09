# Day 8 Part 1 managed transaction commits

For batches of up to sixteen events, the in-memory store validates the
retained event IDs directly. This avoids allocating temporary indexes
for duplicate detection. Commit preparation copies transaction record
metadata and materializes staged payloads once. Event retention,
capability checks, rollback, and output publication use the existing
transaction protocol.

## In-memory store commit (µs per transaction)

| Batch | Before | After | After / before |
| :--- | ---: | ---: | ---: |
| One event | 0.369 | 0.309 | 0.837× |
| Eight events | 1.198 | 0.962 | 0.803× |
| Eight events with retention pruning | 1.173 | 0.819 | 0.698× |
| 64 events | 10.149 | 10.130 | 0.998× |

Each store measurement uses nine shuffled processes per build, twenty
batches per process, and 2,048 commits per batch. It starts with the
prepared transaction records in memory and includes store validation and
application. The 64-event case exercises the existing large-batch path.

## Stdin to answer (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 133.750 → 137.083 | 1.266× | 141.125 → 140.875 | 1.307× | 141.250 → 141.958 | 1.317× |
| Puzzle | 133.000 → 141.333 | 1.314× | 136.583 → 141.917 | 1.351× | 130.500 → 144.834 | 1.378× |
| Start 1,000,000 | 134.750 → 131.666 | 1.258× | 135.042 → 139.084 | 1.264× | 142.333 → 137.083 | 1.246× |
| Length 4,096 | 164.417 → 165.416 | 0.873× | 147.167 → 149.250 | 0.601× | 151.166 → 145.666 | 0.586× |

The outer stdin timings include pipe scheduling. The puzzle medians in
this window increased in the paired run.

## EOF to stdout write (µs)

| Input | Interpreter before → after | Low-latency JIT before → after | Throughput JIT before → after |
| :--- | ---: | ---: | ---: |
| Example | 39.917 → 38.542 | 36.291 → 35.250 | 37.458 → 35.500 |
| Puzzle | 41.125 → 39.875 | 36.541 → 35.458 | 36.917 → 35.292 |
| Start 1,000,000 | 40.709 → 39.667 | 36.708 → 35.417 | 37.917 → 35.708 |

A separate I/O trace starts when the actual hosted executable receives
EOF and stops when it begins the stdout write. Each mode used 61
randomized runs. This measurement includes evaluation and managed
delivery. The puzzle's interpreter and low-latency JIT lowered this
interval by 1.250 µs and 1.083 µs, respectively.

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 17.281 → 17.220 | 8.274× | 17.980 → 18.043 | 8.731× | 19.285 → 19.212 | 9.297× |
| Puzzle | 17.201 → 17.320 | 8.340× | 17.891 → 18.062 | 8.741× | 19.213 → 19.293 | 9.336× |
| Start 1,000,000 | 17.209 → 17.210 | 8.252× | 17.950 → 18.022 | 8.673× | 19.239 → 19.272 | 9.275× |
| Length 4,096 | 17.278 → 17.387 | 8.104× | 18.041 → 17.933 | 8.218× | 19.217 → 19.242 | 8.818× |

## Preloaded puzzle input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 1.519 → 1.519 | 0.273× | 0.411 → 0.417 | 0.088× | 0.375 → 0.373 | 0.079× |
| Puzzle | 1.915 → 1.910 | 0.321× | 0.515 → 0.519 | 0.108× | 0.418 → 0.415 | 0.086× |
| Start 1,000,000 | 2.058 → 2.056 | 0.332× | 0.509 → 0.511 | 0.105× | 0.379 → 0.379 | 0.078× |
| Length 4,096 | 27.977 → 27.989 | 0.436× | 2.004 → 1.999 | 0.048× | 0.868 → 0.866 | 0.021× |

## Measurement and verification

All process timings used the same Day 8 Part 1 source, runtime configuration,
and inputs on the Apple M1 Mac mini. Each mode ran 61 measured launches in
shuffled order after five warmups. Stdin to answer starts after the process
consumes a witness byte and ends when the full answer arrives. The
preloaded window includes parsing the puzzle input, solving it, and
formatting the answer. It uses 31 measured batches in each of three
processes. Each mode checked the full answer. Raw samples also include thin
AOT and the resident command.

Six store tests, 28 transaction tests, and 15 native resource tests passed.
A separate differential sweep matched sequential event handling and
failure atomicity across 3,360 batches. Both hosted execution modes
passed 40 puzzle reference cases and rejected denied stdin and stdout
grants. Malformed source and overload diagnostics matched the previous
build byte for byte, as did the standalone thin AOT object.

[Raw measurements](managed-commit.json) · [Previous source timings](overload-resolution.md) · [Prebuilt program timings](prebuilt-artifact.md)
