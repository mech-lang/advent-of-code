# Day 6 hosted timings

[Follow-up benchmark for 32-bit packed graphs](wide-graph.md)

The compiler recognizes decimal edge parsing in the typed comprehensions.
For private graphs it can construct the packed adjacency index directly
from stdin. The short set-based Part 1 also benefits from fusing edge
parsing with index construction. Typed captures skip malformed IDs.
Sparse, wide, or high-degree graphs use the general representation.
The JIT and interpreter use the same graph lowering as thin AOT.
[Part 1 source](../part1.mec) · [Two-answer source](../graph.mec)

All paths read the complete manual and produce the same answer for each
Part 1 case or the same pair of answers for each combined case. The
two-answer example uses the example anchors and imports the edge index
directly. The benchmark uses the published stdin and stdout grants and
unlimited runtime limits. [Run configuration](../run.mcfg)

The Apple M1 Mac mini ran 15 shuffled process trials per mode and window,
or nine for 301×301. Launch measures from process start to exit. The
stdin window starts after consumption of one witness byte and ends at
complete stdout. Preloaded input alternates equivalent manuals in two
line orders and measures parsing, computation, and formatting in 21
batches after five warmup batches. Ratios divide the medians by LuaJIT
`-joff` for the interpreter and LuaJIT `-jon` for either JIT policy.
[LuaJIT reference](hosted-graph.lua) · [Raw samples](hosted-timings.json)

## Part 1

| Input | Interpreter launch | JIT launch | Throughput launch | Interpreter stdin | JIT stdin | Throughput stdin | Interpreter preloaded | JIT preloaded | Throughput preloaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 3.352× | 3.449× | 3.536× | 1.238× | 1.260× | 1.219× | 0.142× | 0.129× | 0.127× |
| 41×41 puzzle | 1.863× | 1.630× | 1.670× | 0.104× | 0.079× | 0.075× | 0.037× | 0.044× | 0.044× |
| 11×11 | 3.143× | 2.804× | 2.875× | 0.572× | 0.225× | 0.209× | 0.033× | 0.038× | 0.039× |
| 31×31 | 2.303× | 1.997× | 2.047× | 0.136× | 0.084× | 0.091× | 0.032× | 0.038× | 0.039× |
| 41×41 | 1.859× | 1.611× | 1.648× | 0.106× | 0.077× | 0.076× | 0.036× | 0.045× | 0.042× |
| 51×51 | 1.481× | 1.348× | 1.391× | 0.083× | 0.067× | 0.066× | 0.036× | 0.043× | 0.043× |
| 101×101 | 0.605× | 0.640× | 0.658× | 0.056× | 0.059× | 0.058× | 0.035× | 0.041× | 0.040× |
| 301×301 | 0.081× | 0.094× | 0.096× | 0.033× | 0.039× | 0.039× | 0.021× | 0.024× | 0.024× |

## Parts 1 and 2

| Input | Interpreter launch | JIT launch | Throughput launch | Interpreter stdin | JIT stdin | Throughput stdin | Interpreter preloaded | JIT preloaded | Throughput preloaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.992× | 12.806× | 14.432× | 1.645× | 0.993× | 1.052× | 1.529× | 0.440× | 0.372× |
| 41×41 puzzle | 6.381× | 5.997× | 6.691× | 0.495× | 0.086× | 0.070× | 0.452× | 0.054× | 0.024× |
| 41×41 | 6.472× | 5.937× | 6.669× | 0.489× | 0.086× | 0.069× | 0.448× | 0.054× | 0.024× |
| 51×51 | 4.992× | 4.868× | 5.458× | 0.452× | 0.072× | 0.054× | 0.437× | 0.051× | 0.023× |
| 101×101 | 1.973× | 2.115× | 2.370× | 0.307× | 0.057× | 0.040× | 0.303× | 0.047× | 0.026× |
| 301×301 | 3.115× | 1.026× | 0.582× | 2.858× | 0.863× | 0.362× | 2.441× | 0.827× | 0.343× |

On the puzzle, the default JIT dropped from 2.344 ms to 0.304 ms from stdin readiness to both answers. Thin AOT took 0.140 ms in the same window. The larger 301×301 combined case exceeds the packed layout's label width. Its interpreter time includes the general graph traversal.
