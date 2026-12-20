# Checked vector products on Apple M1

**The new compiler reduced time for six of nine public workloads. All eight Day 8 launch and resident comparisons with the previous compiler remain inconclusive.** The [last full peer comparison](../renewal/TABLES.md) remains at 341/352.

[Plan fixed before timing](https://github.com/mech-lang/advent-of-code/commit/77168a5bebcff2145aded8759ef673f0311f67f3) · [Compiler](https://github.com/mech-lang/mech/commit/9a780581ce05fde80af3b40955c38a17e20ce8a7) · [Reproduction](REPLAY.md) · [All estimates for the public program](public/summary.csv)

## What changed

AArch64 lacks a native two-lane multiply for 64-bit integers. For an unsigned multiplication already proven safe, the emitter uses a shift for a known power of two and a mask for a factor proven to be zero or one. Either operand can provide the proof. Arbitrary unsigned factors retain the multiply. The [diff](scale.patch) has 48 insertions and one deletion in production code plus 45 new lines of tests. Applications, runtime and libraries are unchanged.

The recorded Day 8 object went from 1,116 to 1,044 [instructions](objects.txt). Twelve vector multiplies on 32-bit lanes became four. All four paired square roots remain. The other eleven [release images](scale/builds.json) are byte-identical to their [controls](stock/builds.json).

## Independent programs

The [radial grouping program](radial-bands.mec) assigns positions to labels. Swapping the two operands also changed the generated object. Three scalar controls and one vector grouping with a wider factor kept byte-identical executables. All [1,200 checks](public/cases.csv) matched an independent reference, including cases near the unsigned limit. Both [isolated proof tests](proof-tests.txt), 99 selected [CLI tests](cli.txt), [736 repository cases](scale/checks.txt), [811 audit cases](scale/additional.txt) and [48 private checks](scale/private.csv) passed.

| Positions | 5 labels | 16 labels | 33 labels | Decision for time |
|---:|---:|---:|---:|---|
| 257 | 0.9989× | 1.0012× | 1.0005× | All inconclusive |
| 16,381 | 0.9746× | 0.9721× | 0.9805× | All faster |
| 131,071 | 0.8657× | 0.8653× | 0.8825× | All faster |

Each value is the median of paired launch ratios, new over old. Peak RSS medians were equal in all nine cases. The six improvements and absence of a clear regression satisfy the [development criterion](PLAN.md) for keeping the change. These workloads exercise this optimization directly.

## Day 8

| Familiar input | Launch | Resident | EOF to first write on instrumented copies |
|---|---:|---:|---:|
| Original | 1.0001× | 1.0000× | 0.9992× |
| Changed | 1.0027× | 1.0035× | 1.0000× |
| A | 1.0016× | 0.9938× | 1.0000× |
| B | 1.0040× | 0.9980× | 0.9690× |

Every [release interval](comparisons.csv) and every [diagnostic interval](summary.csv) includes parity. On the original input both resident medians were 23.042 µs. The interval from the final read to output took about 1.25 µs on the instrumented candidate. Fewer static instructions did not give a measurable end-to-end gain here.

All 21,928 records, including scheduled warmups, are retained in [public measurements](public/times.csv), [instrumented measurements](profile.csv) and [paired measurements](paired/samples.ndjson.gz). The two release builds use the same prebuilt host. The comparison with C still needs a fresh release run.
