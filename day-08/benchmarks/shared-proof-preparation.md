# Shared thin AOT and hosted text preparation

Thin AOT and the two hosted JIT policies lower the same Mech control
plan. The hosted interpreter lowers that control into bytecode. The
shared text passes now borrow the plan's ordinary actions while finding
their edits. Programs without a histogram skip guarded-histogram
discovery. Validation builds a histogram read inventory for selected
queries. Each selected rewrite still goes through its existing proof checks.

The hosted JIT and interpreter can also take ownership of an entire
output string identified by the shared direct-line descriptor. They
copy sliced or borrowed output while the original bytes are live.

## Preparation from a validated program (µs)

| Program | Interpreter before → after | Low-latency JIT before → after | Throughput JIT before → after | Thin AOT object before → after |
| --- | ---: | ---: | ---: | ---: |
| Day 2 Part 1 | 107 → 102 | 320 → 316 | 558 → 551 | 579 → 572 |
| Day 2 Part 2 | 43 → 42 | 67 → 66 | 84 → 83 | 81 → 80 |
| Day 8 compact | 1,167 → 1,109 | 1,606 → 1,590 | 2,571 → 2,490 | 2,746 → 2,728 |

Each value is the median of nine paired batches after two warmups. Each
batch prepared execution 64 times from the same validated artifact.

## Day 8 compact solver

| Input | Window | Interpreter before → after | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon | Thin AOT |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | Launch (ms) | 10.496 → 10.493 | 5.254× | 11.190 → 11.115 | 6.362× | 12.055 → 12.100 | 6.926× | 1.588 |
| Example | Stdin (µs) | 156.958 → 157.291 | 1.412× | 135.917 → 142.417 | 0.855× | 149.167 → 148.166 | 0.889× | 61.084 |
| Example | Preloaded (µs) | 8.803 → 8.727 | 0.630× | 2.157 → 2.133 | 0.373× | 1.181 → 1.171 | 0.205× | — |
| Puzzle | Launch (ms) | 10.494 → 10.526 | 5.298× | 11.285 → 11.117 | 5.334× | 12.006 → 12.087 | 5.799× | 1.626 |
| Puzzle | Stdin (µs) | 161.708 → 155.417 | 1.245× | 143.208 → 150.500 | 0.810× | 148.083 → 147.333 | 0.793× | 68.125 |
| Puzzle | Preloaded (µs) | 16.100 → 16.002 | 0.697× | 3.530 → 3.515 | 0.476× | 1.570 → 1.551 | 0.210× | — |
| Start 1,000,000 | Launch (ms) | 10.530 → 10.597 | 5.260× | 11.051 → 11.277 | 5.292× | 12.080 → 12.020 | 5.640× | 1.589 |
| Start 1,000,000 | Stdin (µs) | 160.167 → 161.750 | 1.301× | 137.041 → 137.041 | 0.690× | 149.083 → 150.541 | 0.758× | 67.542 |
| Start 1,000,000 | Preloaded (µs) | 16.153 → 16.135 | 0.673× | 3.921 → 3.887 | 0.506× | 1.686 → 1.672 | 0.217× | — |
| Length 4,096 | Launch (ms) | 14.109 → 14.228 | 2.089× | 11.880 → 11.851 | 3.713× | 12.324 → 12.295 | 3.852× | 1.876 |
| Length 4,096 | Stdin (µs) | 3,693.292 → 3,690.750 | 0.753× | 903.833 → 903.375 | 0.697× | 404.375 → 410.125 | 0.316× | 335.041 |
| Length 4,096 | Preloaded (µs) | 3,623.703 → 3,547.005 | 0.768× | 758.891 → 759.859 | 0.965× | 225.089 → 225.359 | 0.286× | — |

## Day 2 process ratios

| Part | Input instructions | Interpreter launch / LuaJIT -joff | JIT launch / LuaJIT -jon | Throughput launch / LuaJIT -jon | Interpreter stdin / LuaJIT -joff | JIT stdin / LuaJIT -jon | Throughput stdin / LuaJIT -jon |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 10 | 2.666× | 2.767× | 2.837× | 1.227× | 1.264× | 1.261× |
| 1 | 100 | 2.540× | 2.624× | 2.773× | 1.194× | 0.716× | 0.722× |
| 1 | 1,000 | 2.622× | 2.655× | 2.790× | 1.040× | 0.659× | 0.645× |
| 1 | 1,086 (puzzle) | 2.508× | 2.617× | 2.736× | 1.005× | 0.651× | 0.641× |
| 1 | 10,000 | 2.249× | 2.577× | 2.701× | 0.697× | 0.398× | 0.427× |
| 1 | 100,000 | 1.306× | 1.778× | 1.904× | 0.611× | 0.130× | 0.125× |
| 1 | 1,000,000 | 0.704× | 0.537× | 0.556× | 0.600× | 0.058× | 0.052× |
| 2 | 10 | 2.525× | 2.645× | 2.624× | 1.149× | 1.208× | 1.214× |
| 2 | 100 | 2.507× | 2.564× | 2.556× | 1.287× | 1.145× | 1.149× |
| 2 | 1,000 | 2.493× | 2.498× | 2.547× | 1.243× | 1.254× | 1.259× |
| 2 | 1,086 (puzzle) | 2.488× | 2.541× | 2.538× | 1.253× | 1.313× | 1.327× |
| 2 | 10,000 | 2.468× | 2.539× | 2.572× | 1.143× | 1.202× | 1.210× |
| 2 | 100,000 | 2.462× | 2.493× | 2.544× | 1.142× | 1.128× | 1.102× |
| 2 | 1,000,000 | 2.253× | 2.268× | 2.299× | 1.072× | 1.066× | 1.074× |
## Measurement and verification

The Apple M1 Mac mini used the same Mech sources, puzzle bytes, and
capability grants for both hosted builds. Launch to exit includes
loading and compiling source on every hosted launch. The stdin window
starts once the child consumes a witness byte and ends at complete
stdout. The Day 8 preloaded window includes puzzle-input parsing,
both answers, and output formatting. Each process median uses
31 randomized paired runs after warmup. The preloaded test uses
31 measured batches in each of three fresh processes. The LuaJIT
comparisons run the same reference code with the policy shown in the table.

Both new projection regressions passed on source and decoded programs.
The guarded-histogram fixture retained its verified certificate.
The eight hosted tests passed, along with nine whole, sliced, and
borrowed Unicode output checks. Independent oracles checked
43 Day 8 compact inputs and 50 Day 2 inputs for both parts.
Malformed input and denied grants were also checked. Rebuilding
Day 8's compact solver and Day 2 Part 1 produced byte-for-byte
identical thin AOT program objects.

The separate check of published source examples reproduced existing
coverage gaps in both builds. For example, Day 1's combined solution
uses the general JIT, and the hosted interpreter declines it. The
Day 8 Part 1 wrapper needs a relative import that the single-document
runner cannot resolve. The compact Day 8 solver runs in all three
hosted modes. The raw report records the outcomes and error reasons.

[Day 8 Mech source](../compact.mec) · [Previous AOT-sharing comparison](compact-aot-informed.md) · [Raw paired samples](shared-proof-preparation.json)
