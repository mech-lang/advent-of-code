# Day 8 hosted branch optimization

The low-latency text JIT now removes loop arguments that repeat the same
value on every visit. It merges small integer branches whose operations
have no side effects and combines branches that share a checked error
exit. It selects each branch's original guard and result. Single-pass
register allocation then has fewer values to move between blocks.

The low-latency build uses these targeted passes with Cranelift's
optimizer level set to `none`. It still legalizes and verifies the
generated IR. The throughput build retains the speed optimizer and
backtracking allocation. The interpreter also merges a later block
into its sole unconditional predecessor, which removes bytecode jumps
and redundant edge moves.

## Launch to exit (ms)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` | Thin AOT before → after |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.794 → 11.786 | 5.690× | 12.675 → 12.522 | 5.946× | 13.523 → 13.509 | 6.415× | 1.653 → 1.648 |
| Puzzle | 11.041 → 11.066 | 5.434× | 11.741 → 11.638 | 5.514× | 12.626 → 12.602 | 5.970× | 1.619 → 1.618 |
| Start 1,000,000 | 11.050 → 10.997 | 5.419× | 11.818 → 11.609 | 5.505× | 12.659 → 12.602 | 5.976× | 1.617 → 1.614 |
| Length 4,096 | 14.975 → 14.620 | 2.160× | 12.780 → 12.337 | 3.880× | 12.835 → 12.885 | 4.052× | 1.830 → 1.829 |

## Stdin to both answers (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` | Thin AOT before → after |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 149.041 → 151.250 | 1.312× | 147.667 → 139.041 | 0.835× | 142.250 → 142.000 | 0.852× | 69.292 → 68.125 |
| Puzzle | 159.667 → 150.000 | 1.236× | 144.375 → 143.042 | 0.765× | 138.083 → 140.583 | 0.752× | 55.291 → 54.667 |
| Start 1,000,000 | 155.000 → 152.208 | 1.224× | 140.041 → 146.416 | 0.737× | 147.500 → 143.417 | 0.721× | 55.917 → 55.791 |
| Length 4,096 | 4002.541 → 3670.125 | 0.748× | 1096.375 → 902.625 | 0.697× | 408.292 → 406.583 | 0.314× | 339.042 → 339.375 |

## Preloaded input (µs)

| Input | Interpreter before → after | Interpreter / LuaJIT `-joff` | Low-latency JIT before → after | JIT / LuaJIT `-jon` | Throughput JIT before → after | Throughput / LuaJIT `-jon` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 9.509 → 8.772 | 0.643× | 2.625 → 2.161 | 0.373× | 1.174 → 1.169 | 0.202× |
| Puzzle | 17.108 → 15.805 | 0.685× | 4.410 → 3.534 | 0.478× | 1.562 → 1.564 | 0.211× |
| Start 1,000,000 | 17.658 → 16.209 | 0.668× | 4.785 → 3.925 | 0.510× | 1.693 → 1.686 | 0.219× |
| Length 4,096 | 3973.594 → 3558.026 | 0.771× | 938.766 → 756.146 | 0.960× | 225.349 → 225.203 | 0.286× |

On seven additional fresh processes, the 4,096-letter low-latency JIT
measured 757.271 µs against 779.250 µs for LuaJIT `-jon`,
or 0.972×.

## Compilation probe

In the separate probe the passes reduced the low-latency entry's code
from 6,148 to 5,416 bytes and its frame from
1,888 to 1,440 bytes. Example preparation measured
2.478 → 2.275 ms in that probe and
2.332 → 2.163 ms in the release run. A generated-code test compared both
checked branches with unsigned arithmetic at zero and near the maximum
word value, including failure on the selected branch.

## Day 2 Part 1 hosted qualification

The previous hosted text JIT rejected the solution's empty join
separator. The interpreter declined the multiply-high instruction
emitted for the checked scale. Joining now passes a full string span.
The interpreter handles unsigned multiply-high, and scalar indexing of
the mapped row uses the byte backing selected by the compiler.
Day 2 Part 2 still needs hosted text interpreter coverage.

| Instructions | Interpreter launch / LuaJIT `-joff` | JIT launch / LuaJIT `-jon` | Throughput launch / LuaJIT `-jon` | Interpreter stdin / LuaJIT `-joff` | JIT stdin / LuaJIT `-jon` | Throughput stdin / LuaJIT `-jon` |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 2.997× | 2.987× | 3.105× | 1.353× | 1.323× | 1.331× |
| 100 | 2.970× | 2.968× | 3.016× | 1.394× | 0.714× | 0.745× |
| 1,000 | 2.881× | 2.969× | 2.991× | 1.207× | 0.665× | 0.655× |
| 10,000 | 2.504× | 2.687× | 2.764× | 0.929× | 0.461× | 0.347× |
| 100,000 | 1.408× | 1.566× | 1.544× | 0.894× | 0.372× | 0.207× |
| 1,000,000 | 1.048× | 0.661× | 0.486× | 0.963× | 0.402× | 0.201× |

## Measurement and verification

The Apple M1 Mac mini ran the same Mech source and capability grants
for each build. The Day 8 process comparisons use 61 randomized rounds
after five warmups. The stdin window starts after one witness byte is
consumed and ends at complete stdout. Launch to exit also measures
source compilation and execution preparation. The Day 8 preloaded
test alternates two inputs on a prepared runner and includes parsing
the puzzle input, computing both answers, and formatting the result.
Its medians use 31 batches per process across three fresh processes.
The Day 2 process comparisons use the existing deterministic fixtures
and LuaJIT reference, with 21 rounds after three warmups.

Every timed invocation was checked against an independent answer.
The release passed the compact solver's 43 additional oracle cases
and its invalid-input and denied-grant checks. Seven hosted tests
covered string spans, byte-backed word rows, and the prior text
fixtures. Five focused Cranelift tests covered control flow and
checked arithmetic. Both Day 8 thin AOT objects matched their previous
builds byte for byte.

[Day 8 Mech source](../compact.mec) · [Day 2 Mech source](../../day-02/part1.mec) · [Raw measurements](compact-branches.json) · [Previous measurements](compact-aot-informed.md)
