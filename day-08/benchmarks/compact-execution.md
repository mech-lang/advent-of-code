# Day 8 compact solver with shared AOT optimization

Thin AOT and both hosted text JIT policies use the same Cranelift control
emitter. The low-latency text JIT now runs the Cranelift speed optimizer
used by thin AOT and keeps its single-pass register allocator.

The text interpreter initializes constant registers once per invocation,
reuses registers for conversions that preserve their representation, and
dispatches a comparison and its following branch as one instruction. Block
edges run direct moves when their sources survive in order. Edges with
overlapping moves retain simultaneous assignment. The common 64-bit
arithmetic path uses a fixed register width.

## Stdin to both answers (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT | Throughput / LuaJIT `-jon` | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 167.958 → 155.167 | 1.358× | 146.083 → 143.375 | 0.857× | 140.833 | 0.842× | 71.042 |
| Puzzle | 172.459 → 156.125 | 1.312× | 146.375 → 144.459 | 0.793× | 145.125 | 0.797× | 57.250 |
| Start 1,000,000 | 176.500 → 162.125 | 1.307× | 143.209 → 145.750 | 0.735× | 149.833 | 0.755× | 55.125 |
| Length 4,096 | 8430.917 → 5481.083 | 1.117× | 1583.125 → 1140.792 | 0.881× | 534.666 | 0.413× | 456.708 |

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT | Throughput / LuaJIT `-jon` | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.041 → 11.157 | 5.523× | 11.604 → 11.969 | 5.752× | 12.793 | 6.148× | 1.625 |
| Puzzle | 11.107 → 11.074 | 5.463× | 11.637 → 11.957 | 5.681× | 12.951 | 6.154× | 1.609 |
| Start 1,000,000 | 11.116 → 11.113 | 5.470× | 11.782 → 11.959 | 5.646× | 12.803 | 6.044× | 1.606 |
| Length 4,096 | 19.386 → 16.414 | 2.415× | 13.109 → 12.979 | 4.053× | 13.166 | 4.111× | 1.973 |

## Cranelift settings in the text JIT

The example measures preparation and generated code size. A separate
preloaded test measures the same policy on the 4,096-letter window.
The low-latency build uses the second row. The throughput JIT uses
backtracking allocation and the speed optimizer.

| Register allocation | Cranelift optimizer | Prepare (ms) | Native code (bytes) | Stack frame (bytes) | Preloaded 4,096 letters (ms) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Single-pass | Off | 2.175 | 6,788 | 2,304 | 1.424 |
| Single-pass | Speed | 2.459 | 6,272 | 1,904 | 0.980 |
| Backtracking | Off | 3.138 | 4,024 | 368 | 0.426 |
| Backtracking | Speed | 3.273 | 3,780 | 256 | 0.363 |

## Preloaded interpreter

| Input | Before (µs) | After (µs) | After / before |
| :--- | ---: | ---: | ---: |
| Example | 17.810 | 12.000 | 0.674× |
| Puzzle | 33.534 | 22.308 | 0.665× |
| Start 1,000,000 | 36.004 | 23.647 | 0.657× |
| Length 4,096 | 8328.714 | 5339.760 | 0.641× |

Both preloaded tests time puzzle-input parsing, computation, and result
formatting with the text already in memory. Each median uses 31 batches
from each of three measured processes. The tests alternate two inputs.

## Example startup phases

| Phase | Interpreter before → after (ms) | Low-latency JIT before → after (ms) |
| :--- | ---: | ---: |
| Admit source and prepare configuration | 3.140 → 3.149 | 3.145 → 3.156 |
| Compile Mech source | 2.549 → 2.547 | 2.542 → 2.547 |
| Prepare execution | 1.581 → 1.597 | 2.171 → 2.468 |

These phase medians come from 31 instrumented launches after five warmups.
Source admission and compilation still account for several milliseconds
before the interpreter or JIT prepares the executable program.

## Measurement and verification

Each paired process measurement uses 61 rounds in randomized order after
five warmups on the same Apple M1 Mac mini. The Mech source and its
capability grants are identical across builds. The LuaJIT reference uses
the same per-character index recurrence for the four ASCII inputs.
Every timed process checked both answers against an independent integer
oracle. The stdin window starts after consumption of one witness byte
and ends when stdout contains both answers. Launch to exit also includes
process startup and any compilation. Lower ratios favor Mech.

All three hosted modes passed 43 additional oracle cases and the
invalid-input and denied-capability checks. Four hosted tests passed.
A direct interpreter fixture checked overlapping register rotation and the
comparison value passed on a branch. The rebuilt compact thin AOT
executable matched the prior binary byte for byte. The separate Part 1
object also matched its prior build byte for byte.

[Compact Mech source](../compact.mec) · [LuaJIT reference](compact-indexed.lua) · [Raw samples](compact-execution.json) · [Previous hosted timings](compact-hosted.md)
