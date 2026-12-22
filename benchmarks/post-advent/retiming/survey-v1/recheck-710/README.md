# Days 3 and 9 on Apple M1, December 22, 2026

The [fresh survey](https://mech-lang.org/benchmarks/advent-of-code-2026/?language=Mech&v=3ffb092) uses the 256-round comparison. Only four submissions changed from [the preceding dataset](https://github.com/mech-lang/advent-of-code/tree/ebc8c016dd0d357ee0dca01251442e66b3b41091/benchmarks/post-advent/retiming/survey-v1). The [full reconciliation](audit-710.json) checks the published data against retained local observations. The additional Day 9 experiment stays separate.

## Survey results

Both programs used the original input. Each row compares the two medians in the same run. Smaller ratios favor Mech.

| Day | Window | Mech | Peer | Mech / peer | Paired intervals by order, Mech first then peer first |
| --- | --- | ---: | ---: | ---: | --- |
| 3 | Launch | 3.623 ms | Rust 4.046 ms | 0.896× | 0.866–0.904 and 0.882–0.910 |
| 3 | Resident | 322.46 µs | Rust 380.17 µs | 0.848× | 0.821–0.871 and 0.845–0.875 |
| 9 | Launch | 4.012 ms | C 4.071 ms | 0.986× | 0.974–1.006 and 0.964–1.006 |
| 9 | Resident | 916.23 µs | C 996.69 µs | 0.919× | 0.915–0.925 and 0.915–0.924 |

Day 9 launch is **inconclusive in both orders** in this survey. On Day 3, maneatingape's Rust submission was the resident challenger. The fastest other launch median in the updated field was gorbit99's C at 3.676 ms. The 0.986× comparison with that C entry spans batches and carries no paired interval. The earlier Day 9 finalist comparison used Rust. The expanded survey includes gorbit99's faster C entry. The earlier Day 3 comparison already included the same Rust executable. Changes in a close result there cannot be attributed to a new executable.

## Day 9 follow-up

After seeing the inconclusive launch intervals, we fixed [a second protocol](supplement-protocol.json) for a separate run with the same executable hashes. There were 2,048 measured rounds per input, plus two warmups. The follow-up uses the comparison driver's working directories and individual execution identities. The survey collector binds a list of identities. The runs have distinct plans and are never pooled.

| Input | Window | Mech | C | Ratio | Mech first | C first |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Original | Launch | 3.539 ms | 3.609 ms | 0.980× | 0.974–0.979 | 0.983–0.987 |
| Original | Resident | 889.33 µs | 969.17 µs | 0.918× | 0.916–0.920 | 0.916–0.919 |
| Changed | Launch | 3.580 ms | 3.639 ms | 0.984× | 0.979–0.983 | 0.985–0.989 |
| Changed | Resident | 897.63 µs | 966.48 µs | 0.929× | 0.927–0.931 | 0.927–0.930 |

All eight upper bounds were below 1 in this follow-up. The inputs were previously known. The results describe these binaries and this machine. Selection after tuning, paired reversal, scheduling and machine drift limit generalization. The intervals assume independent paired ratios within each order. They use binomial ranks 46 of 128 for the [survey](survey-protocol.json) and 468 of 1,024 for the follow-up, with two-sided family error budgets of 5% over 32 and 8 comparisons respectively. The ratio of separate medians can differ from the median of paired ratios.

## Changes and checks

The two solutions each retain 40 nonblank lines. Compiler, shared libraries and runtime each changed by zero lines. The [manifest](manifest.json) identifies compiler, host, object, executable, source and input hashes. Both [before and after](results.txt) comparisons interleaved the retained binary, candidate and peer in the same rounds. The final whitespace changes preserved object and executable hashes.

| Original input | Retained launch | Updated launch | Retained resident | Updated resident |
| --- | ---: | ---: | ---: | ---: |
| Day 3 | 3.329 ms | 3.302 ms | 354.62 µs | 318.46 µs |
| Day 9 | 3.775 ms | 3.638 ms | 1,010.31 µs | 888.81 µs |

* [Day 3](../../../../../day-03/sweep.mec) counts the aligned case once for both answers. The rotated sweep starts at the next offset and advances the three ray indices directly. Each clipped block contributes at most 64 hits per offset. The limits come from the grid dimensions. The implementation retains ragged-row padding. [71 independent cases](sweep-checks.txt) passed.
* [Day 9](../../../../../day-09/worklist.mec) binds the immutable table lookup once. Trimming still uses the updated key. The unresolved-cell queue now advances without a conditional branch. Each mask is at most 255, so the high bit of unsigned wrapping subtraction of 16 is set exactly for masks below 16. Multiplication by the signed-direction step represented in u64 therefore selects the same queue positions in either traversal. Search and single-loop validation remain. [68 independent cases](worklist-checks.txt) passed.

The [exploratory observations](exploration.ndjson.gz) include the incomplete first Day 3 probe with a peer launch setup error and the interrupted slow fused-copy probe. Some candidate forms failed compilation before measurement. The initial survey invocation held a lock required by its child and was restarted before collecting observations. Each complete run retained every scheduled sample.

Within the Day 9 resident sweep d9b, the original took 1,013.71 µs, lookup reuse alone 1,010.48 µs, arithmetic changes alone 994.00 µs and both 989.96 µs. In d9e, queue compaction alone took 921.40 µs against 1,019.73 µs for the original. The selected direct form took 893.13 µs. The experimental leanprice variant reached 880.81 µs in that sweep. Day 3 sweep d3f measured 362.90 µs for the original, 330.56 µs for reuseaxis and 327.12 µs for offs2. These are diagnostic medians.

## Reproduction

From the repository root, verify the five complete runs with the Python standard library. The verifier checks sample digests, positive durations, the seeded schedule and its reverse, input and output digests, build identities, and the survey vectors. It prints [the results](results.txt). The two trial files use the internal names offs2 and direct for the Day 3 and Day 9 candidates. The separate exploration file contains raw development observations and has no role in the intervals.

```sh
python3 benchmarks/post-advent/retiming/survey-v1/recheck-710/verify.py
```

To exercise the source with the matching Mech toolchain and prebuilt hosts, set MECH_ROOT to its checkout and MECH to the matching compiler binary. The original environment used RUSTUP_TOOLCHAIN=1.98.0 and CARGO_NET_OFFLINE=true. The build staged each candidate as short.mec beside its configuration. The inputs, peer programs, full local paths and private execution plans stay on the measurement host. Recomputing the summaries is independent of those files. Repeating the measurements requires them.

```sh
out=$(mktemp -d)
for pair in 03/sweep 09/worklist
do
  day=day-${pair%/*}
  name=${pair#*/}
  mkdir "$out/$day"
  cp "$day/$name.mec" "$out/$day/short.mec"
  cp "$day/run.mcfg" "$out/$day/"
  (cd "$out/$day" && "$MECH" build --backend cranelift --host thin --keep-project --offline --workspace-root "$MECH_ROOT" --config "$PWD/run.mcfg" --out "$PWD/solver" "$PWD/short.mec")
done
python3 benchmarks/post-advent/qualification/source-review/check.py 3 "$out/day-03/solver"
python3 day-09/verify-compact.py "$out/day-09/solver"
```
