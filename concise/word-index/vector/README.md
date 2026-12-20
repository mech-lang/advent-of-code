# Checked two-lane release candidate

On 19 December 2026 the [AArch64 compiler change](https://github.com/mech-lang/mech/commit/1608ba0ed354fef168ee3eca4c4b16c9017bffa3) reproduced the [measured candidate](../packs/README.md) exactly for Day 8 and for two public spellings of a rank classifier. The other eleven Advent programs retained their previous application object and executable hashes.

**No new peer wins are claimed.** The [last full field comparison](../field/TABLES.md) remains 339/352 on its own earlier compiler. The eight rows in [comparisons.csv](comparisons.csv) reconstruct the same [original pilot](../packs/paired) with the release object and executable identities. All eight launch or resident intervals include parity. The instrumented speedups apply only to the EOF-to-first-output work in the [two-lane study](../packs/README.md).

## Compiler scope

On AArch64, independent integer cursors in a proven pure batch can now execute arithmetic on two 64-bit lanes. The existing eligibility analysis already checks control flow, loop-carried values and bounded operations. Conditional addition and subtraction select an overflow mask alongside their value. A selected error or stalled group hands control to the existing scalar loop before the uncommitted group. The same capacity and index checks guard writes. Non-power-of-two integer divisors and other CPU architectures keep the prior emitter. The experiment switch has been removed. No program names, input values or workload sizes select this path.

[Source changes](source.patch) total +314/−64 compiler lines and +151 regression test lines including whitespace. Runtime, standard library, program sources and configuration changed by zero lines. The twelve submitted programs still total **424 nonblank lines**.

## Validation on Apple M1

| Evidence | Outcome |
|---|---:|
| [Public thin-host CLI tests](cli.txt) | 98/98 passed |
| [Twelve-program checks](checks.txt) | 736/736 passed |
| [Additional audit cases](additional.txt) | 811/811 passed |
| [Four exact workloads across twelve days](private.csv) | 48/48 passed |
| [Boundary cases, two source forms and two compilers](classifier/cases.csv) | 1,324/1,324 passed |
| [Fresh generated examples, two compilers](generated.csv) | 1,536/1,536 matched |

The [new generator](oracle.py) picked a random seed after building the compiler. It tested six divisors with 128 cases each, including 540 normal answers, 228 expected errors per compiler, wide unsigned values, Unicode and mixed branches. The four power-of-two builds used packed square roots. Both other builds were byte-identical to the scalar version. These development checks leave independent reviewer testing outstanding. No counts in this table are combined into a new score.

The first direct test-runner link selected an incompatible cached dependency and failed before running tests. The successful build selected the compatible archive explicitly. The suite ran serially against the optimized CLI. Five tests outside the public thin-host filter were excluded. All [build identities](builds.json) and the [replay instructions](REPLAY.md) are included.
