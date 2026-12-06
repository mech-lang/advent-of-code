# Day 6 timing results

Part 1 returns **6** on the example. The measured inputs include the example
and seeded square grids with shuffled IDs, edge directions, and line order.
The sparse case also includes repeated and reversed wires, CRLF line endings,
and arbitrary unsigned 64-bit IDs. The same programs passed all 13
verification inputs, including a single light with the largest `u64` label.

Both standalone programs read the complete input and print one answer.
The C reference constructs an undirected graph and finds its center using
boundary layers. The Mech entry packs neighbors and walks from a corner to
the center for IDs through 131,070. It uses boundary layers for wider IDs.
[Mech source](../fast.mec) · [C reference](../reference.c)

Medians are in milliseconds. Each window uses 301 shuffled trials after five
warmups on an Apple Silicon Mac. Launch to exit includes the process lifetime.
Stdin to answer starts after the child consumes its first byte and ends at
its complete output line. Each ratio divides Mech’s median by C’s median.

| Input | C launch | Mech launch | Mech / C | C stdin | Mech stdin | Mech / C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 2.105 | 2.130 | 1.012× | 0.078 | 0.072 | 0.916× |
| 11×11 | 2.417 | 2.443 | 1.011× | 0.091 | 0.091 | 0.999× |
| 31×31 | 2.190 | 2.217 | 1.012× | 0.137 | 0.130 | 0.951× |
| 51×51 | 2.367 | 2.366 | 0.999× | 0.275 | 0.266 | 0.967× |
| 101×101 | 3.125 | 3.033 | 0.970× | 0.903 | 0.800 | 0.885× |
| 301×301 | 11.254 | 10.110 | 0.898× | 8.614 | 7.249 | 0.842× |
| 11×11 (sparse 64-bit IDs) | 2.139 | 2.482 | 1.160× | 0.104 | 0.422 | 4.077× |

The native compiler reuses a checked pointer and length for an immutable
materialized row. It also reuses freshly built private rows in tail loops
when their previous contents have no remaining readers. The resident fix
lets set comprehensions deduplicate edge tuples. [Compiler source](https://github.com/mech-lang/mech/commit/f77bcf84049985f74880217a0948fb847edcd94c)

[Raw timings, trial order, and hashes](one-shot.json) · [Benchmark harness](../benchmark.py)
