# Day 6 timing results

[Source archive](https://github.com/mech-lang/advent-of-code/tree/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-06) from before the optional parsing update. These timings describe the earlier builds.

Hosted JIT and interpreter timings cover both parts through 301×301.
[Hosted timings](hosted-timings.md) · [Two-answer source](../graph.mec)

The short Mech Part 1 source uses sets to peel layers from the boundary toward
the center. It returns **6** on the example. [Mech Part 1](../part1.mec) ·
[Mech Part 2](../part2.mec) · [C reference](../reference.c)

The two standalone binaries read each complete manual and print the same
answer. Launch to exit measures the process lifetime. Stdin to answer starts
after the child consumes its first byte and ends at its complete output line.
Medians are in milliseconds. The synthetic cases use 501 shuffled trials
after five warmups. The example pools batches of 501 and 1201 trials. Its launch estimate is within measurement uncertainty of parity.
The puzzle run uses 501 trials after three warmups.
Mech / C divides the medians from the same measurement window.

| Input | C launch | Mech launch | Mech / C | C stdin | Mech stdin | Mech / C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 2.036 | 2.032 | 0.998× | 0.075 | 0.071 | 0.939× |
| 11×11 | 1.918 | 1.899 | 0.990× | 0.087 | 0.055 | 0.629× |
| 31×31 | 1.972 | 1.948 | 0.988× | 0.132 | 0.119 | 0.907× |
| 51×51 | 2.124 | 2.077 | 0.978× | 0.270 | 0.234 | 0.869× |
| 101×101 | 3.496 | 3.282 | 0.939× | 0.920 | 0.708 | 0.769× |
| 301×301 | 12.638 | 9.467 | 0.749× | 9.084 | 6.230 | 0.686× |
| 11×11 (sparse 64-bit IDs) | 2.390 | 2.379 | 0.995× | 0.121 | 0.119 | 0.983× |
| 41×41 (puzzle) | 2.595 | 2.541 | 0.979× | 0.237 | 0.202 | 0.852× |

Thin AOT supports optional tuple arrays and tuple destructuring in comprehensions.
The compiler builds the index while parsing the numeric pairs, filters by
index cardinality, and expands each layer with an indexed membership set.
Small thin hosts can lend the validated stdin buffer to the native entry.
[Compiler snapshot](https://github.com/mech-lang/mech/commit/864e3fce06970034ea96881f6c8fe3af8cc15563)

[Raw timings for the short source](short-source.json) ·
[Benchmark harness](../benchmark.py) · [Capability grants and runtime limits](../run.mcfg)

## Earlier implementation

The historical measurements below use the separate packed graph program.
[Earlier Mech source](../fast.mec)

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
