# 2026 benchmark results

The reports cover the puzzle inputs and the synthetic sizes and distributions measured during development. The latest comparisons are linked here. Earlier results remain available with their original commands, revision information, work sizes, and samples wherever those were recorded.

The public snapshots preserve the compiler source used for these measurements. [Days 1–5 compiler](https://github.com/mech-lang/mech/commit/e4286ac7591398e1396223528547bddecbc60a70) · [Day 6 compiler](https://github.com/mech-lang/mech/commit/f77bcf84049985f74880217a0948fb847edcd94c)

| Day | Results and raw samples |
| --- | --- |
| 1 | [Final literate entry](../day-01/benchmarks/final-entry-timings.json) · [Scaling through one million IDs](../day-01/benchmarks/large-two-part.md) · [All reports](../day-01/benchmarks) |
| 2 | [Scaling through one million instructions](../day-02/benchmarks/scale-million.json) · [Hosted interpreter, JIT, and AOT](../day-02/benchmarks/hosted-collections.json) · [All reports](../day-02/benchmarks) |
| 3 | [Part 1 thin AOT](../day-03/benchmarks/thin-aot.json) · [Part 2 thin AOT](../day-03/benchmarks/part2-thin-aot.json) · [All reports](../day-03/benchmarks) |
| 4 | [Thin AOT](../day-04/benchmarks/thin-aot-day4-and-day3.json) · [Interpreter and JIT](../day-04/benchmarks/interpreter-and-jit-small-inputs.json) · [All reports](../day-04/benchmarks) |
| 5 | [Latest comparison with the posted C solver](../day-05/benchmarks) · [Earlier experiments](archive/day-05) |
| 6 | [Part 1 thin AOT versus C](../day-06/benchmarks) |
| 7 | [Thin AOT and hosted comparisons](../day-07/benchmarks) |
| 8 | [Password extraction and compiler comparisons](../day-08/benchmarks) |
| 9 | [Circuit solver checks](../day-09/README.md) |
| 10 | [Runtime and compilation](../day-10/benchmarks) · [51 rounds](../day-10/benchmarks/fast.json) · [Build samples](../day-10/benchmarks/compile.json) |

[Posted solutions compared across Days 1–4](reddit-frontier.md) · [Full comparison data](reddit-frontier.json.gz) · [Timing archive](archive)

The comparison data is compressed without changing any samples. Decompress it locally to read the uncompressed JSON.

~~~sh
gzip -dc benchmarks/reddit-frontier.json.gz > benchmarks/reddit-frontier.json
~~~

Tests use the included examples or a private copy of your puzzle input. Benchmark reports identify inputs by size, generator settings, and checksums where available.
