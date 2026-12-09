# Day 6 packed graph with 32-bit slots

The shared lowering uses 32-bit neighbor, traversal, and coordinate slots.
A dense graph whose labels exceed 16 bits can use packed adjacency and
the same rectangle proof. The compiler keeps the general representation
for sparse labels, high-degree vertices, and labels outside the packed range.
[Mech source](../graph.mec)

Both builds and both LuaJIT modes produce the complete pair of answers on
the same raw inputs. Launch covers source compilation and process exit.
Stdin timing starts after consumption of one witness byte and ends at
complete stdout. Preloaded input includes parsing, computation, and output
formatting, alternating two line orders in 21 measured batches after
five warmup batches. The Apple M1 Mac mini ran 15 shuffled trials per
process mode and window, or nine for 301×301.
[LuaJIT reference](hosted-graph.lua) · [Raw samples](wide-graph-paired.json)

## 301×301 before and after

| Mode | Launch (ms) | Stdin (ms) | Preloaded (ms) |
| --- | ---: | ---: | ---: |
| Interpreter | 675.826 → 87.555 | 646.440 → 53.261 | 635.981 → 52.185 |
| Default JIT | 193.280 → 44.227 | 154.357 → 7.242 | 154.422 → 6.037 |
| Throughput JIT | 107.474 → 45.660 | 66.595 → 4.438 | 64.179 → 3.344 |

Thin AOT went from 68.773 ms to 6.603 ms at launch
and from 64.700 ms to 4.184 ms from stdin readiness.

## Ratios to LuaJIT

The interpreter uses LuaJIT `-joff` as its baseline. Both JIT policies use
LuaJIT `-jon`. Each value divides the Mech median by the matching baseline.

| Input | Interpreter launch | JIT launch | Throughput launch | Interpreter stdin | JIT stdin | Throughput stdin | Interpreter preloaded | JIT preloaded | Throughput preloaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.283× | 12.061× | 13.739× | 1.535× | 0.909× | 0.904× | 1.668× | 0.431× | 0.379× |
| 41×41 puzzle | 6.242× | 5.916× | 6.723× | 0.541× | 0.086× | 0.064× | 0.516× | 0.054× | 0.024× |
| 41×41 | 6.278× | 5.861× | 6.551× | 0.530× | 0.078× | 0.066× | 0.520× | 0.056× | 0.025× |
| 51×51 | 4.923× | 4.842× | 5.435× | 0.495× | 0.071× | 0.054× | 0.488× | 0.054× | 0.024× |
| 101×101 | 2.023× | 2.142× | 2.396× | 0.359× | 0.061× | 0.040× | 0.357× | 0.049× | 0.027× |
| 301×301 | 0.392× | 0.230× | 0.237× | 0.246× | 0.038× | 0.023× | 0.203× | 0.034× | 0.019× |

## Change on smaller inputs

These preloaded ratios divide the 32-bit build by the 16-bit build.

| Input | Interpreter | Default JIT | Throughput JIT |
| --- | ---: | ---: | ---: |
| Example | 1.080× | 0.994× | 1.032× |
| 41×41 puzzle | 1.148× | 1.021× | 1.056× |
| 41×41 | 1.146× | 1.018× | 1.068× |
| 51×51 | 1.130× | 1.024× | 1.061× |
| 101×101 | 1.195× | 1.054× | 1.077× |

The hosted modes agreed on a 65,536-edge path, a wide graph that exceeds
four neighbors at a vertex, and sparse labels through the largest unsigned
64-bit value. The existing thin AOT graph qualification passed with the
wide path added.
