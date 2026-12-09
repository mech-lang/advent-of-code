# Day 7 sparse matrix solve in the hosted modes

The compiler keeps a matrix product sparse when its sole consumer is a
linear solve. The solver groups coefficients by the nonzero pattern and
uses the same partial pivot selection inside each independent block.
Products read by other expressions keep their usual representation.
The published program still checks the residual and prints both coordinates.
[Mech source](../part2.mec) · [Run configuration](../run.mcfg)

The comparison uses LuaJIT with sparse equation elimination over the
same inputs. An independent rational solver confirmed both coordinates
in the original and shuffled line orders. Launch includes source compilation
and process exit. Stdin begins after consumption of a witness byte and
ends when both answer lines are read. Preloaded timings include parsing,
solving, and formatting, alternating two line orders for 21 timed batches
after five warmups. An Apple M1 Mac mini ran 15 shuffled trials per
process window and mode, or nine for the 4,000-rule case.
[LuaJIT reference](hosted-matrix-luajit.lua) · [Raw samples](hosted-matrix-paired.json)

## Stdin to both answers

| Input | Interpreter, before → after (ms) | Default JIT, before → after (ms) | Throughput JIT, before → after (ms) |
| --- | ---: | ---: | ---: |
| Example, 9 rules | 0.223 → 0.221 | 0.204 → 0.200 | 0.207 → 0.210 |
| Puzzle, 811 rules | 4.866 → 3.440 | 4.201 → 2.810 | 4.153 → 2.764 |
| 100 rules | 0.432 → 0.409 | 0.346 → 0.310 | 0.350 → 0.324 |
| 1,000 rules | 5.380 → 2.153 | 4.513 → 1.286 | 4.482 → 1.232 |
| 4,000 rules | 84.789 → 7.766 | 82.131 → 4.393 | 81.831 → 4.201 |
| 1,500-rule chain | 11.142 → 5.826 | 9.733 → 4.524 | 9.708 → 4.408 |

## Ratios to LuaJIT

Interpreter ratios use LuaJIT `-joff`. Both JIT policies use LuaJIT `-jon`.

| Input | Interpreter launch | JIT launch | Throughput launch | Interpreter stdin | JIT stdin | Throughput stdin | Interpreter preloaded | JIT preloaded | Throughput preloaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example, 9 rules | 5.066× | 5.496× | 6.439× | 1.925× | 1.732× | 1.822× | 2.088× | 1.443× | 1.398× |
| Puzzle, 811 rules | 4.076× | 3.665× | 4.169× | 2.114× | 1.192× | 1.172× | 2.139× | 2.199× | 2.224× |
| 100 rules | 4.928× | 4.834× | 5.594× | 1.537× | 0.458× | 0.477× | 1.689× | 1.282× | 1.234× |
| 1,000 rules | 3.934× | 3.730× | 4.314× | 1.497× | 0.738× | 0.707× | 1.619× | 1.145× | 1.114× |
| 4,000 rules | 2.823× | 2.721× | 3.079× | 1.525× | 0.930× | 0.890× | 1.556× | 1.111× | 1.058× |
| 1,500-rule chain | 4.156× | 4.166× | 4.652× | 2.748× | 2.113× | 2.059× | 2.215× | 2.053× | 1.923× |

A focused thin AOT regression verified a sparse product with pivot swaps,
a product with another reader, and rejection of a singular system.
