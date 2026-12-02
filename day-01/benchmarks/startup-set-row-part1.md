# Day 1 Part 1 timing

The raw Mech solver at integration revision `db94eb1415` and both raw references rank IDs by frequency and ID, then print the product of the three most frequent IDs. The puzzle answer is **208811148**. [Mech](../raw.mec) · [Rust](../raw.rs) · [Lua](../raw.lua) · [Measurements and verification](startup-set-row-part1.json)

The tables give milliseconds and elapsed-time multiples. A multiple above 1 means Mech took longer than its reference. Both AOT modes use raw Rust as the reference, the Mech interpreter uses LuaJIT with JIT disabled, and Mech JIT uses LuaJIT with JIT enabled.

## Process launch through exit

Start immediately before launching the fresh child and stop on process exit with its full output captured. Each implementation received 3 warmups per case, followed by 40 measured runs per generated input and 32 on the puzzle.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | LuaJIT on ms | Mech JIT ms (× LuaJIT on) | LuaJIT off ms | Mech interp. ms (× LuaJIT off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.524 | 2.491 (0.99×) | 4.065 (1.61×) | 2.693 | 14.668 (5.45×) | 2.607 | 14.540 (5.58×) |
| 100 | 4 | 2.454 | 2.519 (1.03×) | 4.099 (1.67×) | 2.867 | 14.661 (5.11×) | 2.740 | 14.488 (5.29×) |
| 100 | 12 | 2.445 | 2.474 (1.01×) | 4.159 (1.70×) | 2.822 | 14.633 (5.19×) | 2.734 | 14.498 (5.30×) |
| 1,000 | 4 | 2.536 | 2.542 (1.00×) | 4.145 (1.63×) | 3.077 | 14.683 (4.77×) | 2.954 | 14.636 (4.95×) |
| 1,000 | 120 | 2.630 | 2.613 (0.99×) | 4.192 (1.59×) | 3.253 | 14.691 (4.52×) | 3.907 | 14.575 (3.73×) |
| 2,012 (puzzle) | 500 | 2.763 | 2.633 (0.95×) | 4.503 (1.63×) | 4.134 | 15.064 (3.64×) | 11.535 | 15.893 (1.38×) |
| 10,000 | 120 | 3.078 | 2.859 (0.93×) | 4.530 (1.47×) | 6.242 | 15.186 (2.43×) | 15.047 | 15.178 (1.01×) |
| 100,000 | 120 | 7.924 | 6.305 (0.80×) | 8.203 (1.04×) | 37.051 | 19.154 (0.52×) | 127.226 | 21.644 (0.17×) |

## First stdin read through the answer

Start after the parent observes that the child has consumed the first real stdin byte. Release all remaining bytes and EOF, then stop on the complete newline-terminated answer. Each implementation received 3 warmups per case, followed by 40 measured runs per generated input and 32 on the puzzle.

Mech JIT compiles ahead of its first stdin read. LuaJIT can record and compile loops while processing the input. The window also includes pipe I/O and publication of the answer.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | LuaJIT on ms | Mech JIT ms (× LuaJIT on) | LuaJIT off ms | Mech interp. ms (× LuaJIT off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.074 | 0.077 (1.04×) | 0.398 (5.37×) | 0.091 | 0.390 (4.29×) | 0.093 | 0.404 (4.35×) |
| 100 | 4 | 0.093 | 0.094 (1.01×) | 0.402 (4.32×) | 0.202 | 0.389 (1.92×) | 0.113 | 0.412 (3.65×) |
| 100 | 12 | 0.094 | 0.095 (1.01×) | 0.409 (4.34×) | 0.214 | 0.397 (1.86×) | 0.121 | 0.409 (3.39×) |
| 1,000 | 4 | 0.111 | 0.106 (0.96×) | 0.424 (3.83×) | 0.404 | 0.414 (1.03×) | 0.373 | 0.454 (1.22×) |
| 1,000 | 120 | 0.139 | 0.119 (0.85×) | 0.484 (3.48×) | 0.582 | 0.473 (0.81×) | 1.352 | 0.477 (0.35×) |
| 2,012 (puzzle) | 500 | 0.248 | 0.162 (0.65×) | 0.710 (2.86×) | 1.525 | 0.729 (0.48×) | 8.928 | 0.645 (0.07×) |
| 10,000 | 120 | 0.508 | 0.283 (0.56×) | 0.673 (1.32×) | 3.419 | 0.681 (0.20×) | 12.292 | 0.897 (0.07×) |
| 100,000 | 120 | 3.394 | 1.846 (0.54×) | 2.427 (0.72×) | 32.233 | 2.781 (0.09×) | 122.374 | 5.168 (0.04×) |

## Paired native comparisons

Adjacent triples of fresh processes receive the same input. Each equal-sized group runs all six orders of Rust, thin AOT and managed AOT once. Calculate each Mech/Rust ratio and Mech-minus-Rust difference within each triple, then take the median. Each case has 72 timed triples in each window. A positive difference means Mech took longer.

### Launch through exit

| IDs | Distinct | Rust ms | Thin AOT ms | Paired thin / Rust | Thin − Rust ms | Managed AOT ms | Paired managed / Rust | Managed − Rust ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.622 | 2.601 | 1.006× | +0.015 | 4.114 | 1.580× | +1.502 |
| 100 | 12 | 2.614 | 2.580 | 1.002× | +0.006 | 4.108 | 1.606× | +1.576 |
| 1,000 | 120 | 2.637 | 2.585 | 0.975× | -0.066 | 4.183 | 1.586× | +1.563 |
| 2,012 (puzzle) | 500 | 2.726 | 2.690 | 0.972× | -0.077 | 4.450 | 1.625× | +1.722 |
| 100,000 | 120 | 8.128 | 6.623 | 0.816× | -1.492 | 8.536 | 1.052× | +0.424 |

### First stdin read through the answer

| IDs | Distinct | Rust ms | Thin AOT ms | Paired thin / Rust | Thin − Rust ms | Managed AOT ms | Paired managed / Rust | Managed − Rust ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.072 | 0.077 | 1.030× | +0.002 | 0.399 | 5.520× | +0.323 |
| 100 | 12 | 0.101 | 0.097 | 0.974× | -0.002 | 0.403 | 3.986× | +0.302 |
| 1,000 | 120 | 0.140 | 0.121 | 0.849× | -0.021 | 0.478 | 3.426× | +0.338 |
| 2,012 (puzzle) | 500 | 0.255 | 0.163 | 0.642× | -0.090 | 0.712 | 2.804× | +0.457 |
| 100,000 | 120 | 3.378 | 1.844 | 0.546× | -1.538 | 2.452 | 0.723× | -0.934 |

## Verification

The timing harness checked each answer and ran 11 untimed fixtures per command. A separate equivalence run exercised 42 cases across 5 implementations, including the example (186276) and puzzle (208811148). The public CLI check exercised 7 command lines and checked formatted HTML and canonical bytecode against the earlier build. The managed object, its descriptor and the thin object also matched. The JSON includes those receipts, the exact commands, input and binary digests, and all individual timing samples. [Timing harness](../benchmark.py) · [Two-part results](startup-set-row.md)
