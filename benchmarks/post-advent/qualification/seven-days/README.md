# Seven-day thin AOT comparison

Apple M1, macOS build 26B131, December 15, 2026. These are measurements of specific native executables on seven retained Advent of Code inputs. The compiler and programs were tuned using these inputs. The results apply to the tested programs and inputs. The historical survey is unchanged.

[Compiler snapshot](https://github.com/mech-lang/mech/tree/1a317d47ea116b64145ec6d41f3cbbd189f85188) · [Mech sources](programs/) · [First run](replay/results.csv) · [Confirmation](confirmation/results.csv) · [Day 1 follow-up](#day-1-follow-up) · [Development measurements](development/)

## Results

Mech had a lower point estimate in all 14 comparisons in both runs. For 13 comparisons, every simultaneous upper bound was below 1 in both runs. The exception was Day 1 launch, where the second run reached 1.0001 against C. In the [Day 1 follow-up](#day-1-follow-up), a separate Mech version cleared that threshold twice. The comparison between the two Mech sources did not establish a launch speedup.

Each row names the fastest retained peer by raw median in its own window. The last column checks every peer for that day. “Ahead” requires every upper bound below 1. “Behind” requires a lower bound above 1 against at least one peer. Other rows are open. A ratio below 1 means less time for Mech. Ratios are estimated on paired blocks, so dividing two separately calculated medians will usually give a different number.

### First run

| Day | Window | Peer | Mech median | Peer median | Paired Mech / peer | Simultaneous 95% interval | All peers |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | launch | ednl (C) | 2.3278 ms | 2.3373 ms | 0.9953× | 0.9924–0.9988 | ahead |
| 1 | resident | ednl (C) | 27.29 µs | 39.83 µs | 0.8158× | 0.7931–0.8636 | ahead |
| 2 | launch | extractedtarball (C) | 2.3021 ms | 2.3280 ms | 0.9885× | 0.9845–0.9921 | ahead |
| 2 | resident | ednl (C) | 23.38 µs | 24.35 µs | 0.9237× | 0.9052–0.9406 | ahead |
| 5 | launch | ednl (C) | 2.4836 ms | 2.5267 ms | 0.9823× | 0.9778–0.9873 | ahead |
| 5 | resident | maneatingape (Rust) | 160.54 µs | 199.04 µs | 0.8055× | 0.8032–0.8078 | ahead |
| 6 | launch | ywgdana (C) | 2.4610 ms | 2.7734 ms | 0.8896× | 0.8812–0.8961 | ahead |
| 6 | resident | erikade (Go) | 119.29 µs | 122.08 µs | 0.9781× | 0.9707–0.9840 | ahead |
| 7 | launch | p88h (Nim) | 2.6194 ms | 3.1170 ms | 0.8456× | 0.8406–0.8510 | ahead |
| 7 | resident | erikade (Go) | 224.42 µs | 229.88 µs | 0.9760× | 0.9706–0.9804 | ahead |
| 8 | launch | ednl (C) | 2.3280 ms | 2.3507 ms | 0.9908× | 0.9856–0.9953 | ahead |
| 8 | resident | ednl (C) | 23.42 µs | 23.71 µs | 0.9635× | 0.9431–0.9784 | ahead |
| 10 | launch | p88h (Nim) | 7.1127 ms | 7.4045 ms | 0.9525× | 0.9495–0.9550 | ahead |
| 10 | resident | p88h (Nim) | 4537.12 µs | 4661.65 µs | 0.9724× | 0.9688–0.9760 | ahead |

### Confirmation with fresh order

| Day | Window | Peer | Mech median | Peer median | Paired Mech / peer | Simultaneous 95% interval | All peers |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | launch | ednl (C) | 2.3385 ms | 2.3460 ms | 0.9961× | 0.9920–1.0001 | open |
| 1 | resident | ednl (C) | 35.31 µs | 39.96 µs | 0.8519× | 0.8206–0.8911 | ahead |
| 2 | launch | extractedtarball (C) | 2.3106 ms | 2.3352 ms | 0.9898× | 0.9845–0.9944 | ahead |
| 2 | resident | ednl (C) | 23.25 µs | 25.44 µs | 0.9045× | 0.8867–0.9257 | ahead |
| 5 | launch | ednl (C) | 2.4964 ms | 2.5384 ms | 0.9822× | 0.9786–0.9865 | ahead |
| 5 | resident | maneatingape (Rust) | 160.75 µs | 199.08 µs | 0.8070× | 0.8042–0.8089 | ahead |
| 6 | launch | ywgdana (C) | 2.4756 ms | 2.7914 ms | 0.8866× | 0.8802–0.8934 | ahead |
| 6 | resident | erikade (Go) | 119.60 µs | 122.29 µs | 0.9777× | 0.9716–0.9842 | ahead |
| 7 | launch | p88h (Nim) | 2.6246 ms | 3.1303 ms | 0.8418× | 0.8361–0.8474 | ahead |
| 7 | resident | erikade (Go) | 224.25 µs | 230.25 µs | 0.9719× | 0.9683–0.9761 | ahead |
| 8 | launch | ednl (C) | 2.3384 ms | 2.3562 ms | 0.9913× | 0.9856–0.9960 | ahead |
| 8 | resident | ednl (C) | 23.42 µs | 24.58 µs | 0.9324× | 0.9189–0.9522 | ahead |
| 10 | launch | p88h (Nim) | 7.1169 ms | 7.4239 ms | 0.9505× | 0.9485–0.9531 | ahead |
| 10 | resident | p88h (Nim) | 4541.10 µs | 4664.23 µs | 0.9719× | 0.9684–0.9745 | ahead |

Day 1 includes ednl’s C binary because it solved this timed input. The earlier two-digit example failed with that binary. Its result belongs to this input only. Nim is included in the [first table](replay/results.csv) and [confirmation table](confirmation/results.csv). All peer programs are from the retained native comparison. The IDs in the [plan](replay/plan.json) identify the source lineages. The historical entries keep their recorded source and LOC.

## Day 1 follow-up

The seven-day confirmation left the Day 1 launch comparison with C open. We then tested a [source change](programs/day-01/fast.mec) that selects the first and last three positions before gathering IDs. Both versions still build and sort the full table. Copying six IDs avoids an extra copy of the entire ranked column. We selected this change after comparing two source alternatives in development. These results evaluate that new program separately. They do not replace either seven-day run.

Both runs put the new program ahead of C and Nim in both windows. The direct source comparison did not establish an improvement in both windows across both runs.

| Run | Comparator | Window | New median | Comparator median | Paired ratio | Interval |
|---|---|---|---:|---:|---:|---:|
| 1 | previous Mech | launch | 2.2971 ms | 2.2952 ms | 1.00001× | 0.99833–1.00178 |
| 1 | previous Mech | resident | 27.33 µs | 27.83 µs | 0.99716× | 0.97862–1.01167 |
| 1 | ednl C | launch | 2.2971 ms | 2.3043 ms | 0.99654× | 0.99503–0.99814 |
| 1 | ednl C | resident | 27.33 µs | 39.38 µs | 0.82753× | 0.80671–0.85203 |
| 1 | p88h Nim | launch | 2.2971 ms | 2.4296 ms | 0.94506× | 0.94346–0.94675 |
| 1 | p88h Nim | resident | 27.33 µs | 64.54 µs | 0.48301× | 0.47600–0.49040 |
| 2 | previous Mech | launch | 2.3131 ms | 2.3146 ms | 0.99965× | 0.99777–1.00142 |
| 2 | previous Mech | resident | 26.21 µs | 26.96 µs | 0.97221× | 0.95705–0.98594 |
| 2 | ednl C | launch | 2.3131 ms | 2.3259 ms | 0.99410× | 0.99232–0.99635 |
| 2 | ednl C | resident | 26.21 µs | 39.67 µs | 0.78677× | 0.77090–0.80050 |
| 2 | p88h Nim | launch | 2.3131 ms | 2.4509 ms | 0.94431× | 0.94240–0.94587 |
| 2 | p88h Nim | resident | 26.21 µs | 64.83 µs | 0.46238× | 0.45355–0.46969 |

The [first](slice01/results.csv) and [second](slice02/results.csv) trials used seeds 2026121503 and 2026121504, with 3,200 measured rounds and four warmups per window. The retained C and Nim executables and the initial Mech control were unchanged. The new Mech executable used the same compiler, flags, policy and prebuilt host. Intervals use the same procedure with a conservative family size of 28 to include the extra Mech comparator in both windows. [First raw stream](slice01/samples.ndjson) and [second raw stream](slice02/samples.ndjson).

## Changes under test in the seven-day runs

- **Day 1.** The [retained Mech program](programs/day-01/retained.mec) still calculates and sorts the full inventory. Stable counting sort can distribute a narrow unsigned column over four stripes. Each stripe counts independently. For each key, prefix sums visit stripes in order, preserving the input order within ties. The fast path checks every key. Other ranges use the existing general sort. The compiler also accepts a checked scalar selection from a sorted index vector, which the timed program does not use.
- **Days 2 and 8.** The common line reader searches UTF-8 for LF and strips CR only when immediately followed by LF. Small programs avoid resolving functions used only for long output until they need them. Both [Day 2](programs/day-02/both.mec) and [Day 8](programs/day-08/compact.mec) use the previous source.
- **Day 5.** The [program](programs/day-05/fast.mec) is unchanged. The shared Apple Silicon host delays allocator lookup for the pair ABI. Non-inline hosts can use up to 512 KiB of their existing virtual arena before falling back to heap allocation on small streams. That change may affect resident memory. This study measures elapsed time only.
- **Day 6.** Small, dense undirected graphs can store four 16-bit neighbor IDs in one word. IDs are offset by one to reserve zero for an empty lane. Larger IDs, sparse labels and higher degrees have a general fallback. The [source](programs/day-06/graph.mec) is responsible for the grid geometry. The layout decision depends on the vertex range, density and degree.
- **Day 7.** The [equations](programs/day-07/part2.mec) are unchanged. The distinct-string operation can skip exact repeat keys before sorting. Cache collisions cause extra sorting only. In the exact sparse solver a zero right-hand side with a nonzero pivot gives zero. The solver still updates the graph of dependencies and preserves the existing checks.
- **Day 10.** The [source](programs/day-10/fast.mec) keeps region boundaries as two extra indices instead of copying the input into a padded string. The original source is in [compact.mec](../../../../day-10/compact.mec). This solution checks for equal robot and shelter counts and distinct components for the robots. It assumes one reachable shelter per robot.

The only puzzle-source rewrite in the seven-day runs is Day 10. The Mech program object hashes also changed on Day 6 because its graph operations are emitted by Cranelift. The other five program objects stayed unchanged while the linked hosts changed. These are end-to-end measurements. A particular share of any speedup cannot be attributed to one change from this study alone.

## Timing and validation

Each seven-day run uses 20 native images, four warmups and 1,600 measured rounds per window. This gives 64,000 timed observations and 160 warmups per run. The independent schedules used seeds 2026121501 and 2026121502. The binaries, cases and checking rules were identical. Each pair of rounds uses one random order and its reverse within a day and window. The order of day/window groups is shuffled independently. No batch normalization, trimming or fastest-of-run selection is applied.

- Launch begins before process creation and ends when the supervisor observes exit. This includes the running-image check.
- Resident uses a fresh process. It starts after the program has consumed one input byte and ends at the read containing the last answer byte. It includes input delivery, scheduling and pipe transport. Output, exit status, stderr and EOF are checked even after that timing window ends.
- Each participant uses the same image for both windows. The collector verifies the running path and hashes the binary before and after each observation. The declared adapter specifies the entire output including signs, order, separators and final newline. A mismatch fails collection.
- For each round the ratio is Mech time divided by peer time. Each two-round block contributes the geometric mean of its two ratios. The estimate is the median across 800 blocks. Two-sided sign intervals use a Bonferroni correction for 26 comparisons within each run. Both separate runs must clear that threshold for a repeatable lead here. Independence between blocks is an assumption, and pipeline noise matters particularly for short calls. The intervals do not account for tuning or peer selection.
- The [original](replay/samples.ndjson) and [confirmation](confirmation/samples.ndjson) observations, including warmups, are linked to the plan by SHA-256. The offline checker also pins a release manifest covering the complete stream. Hashes protect against accidental substitutions relative to the trusted verifier. They cannot prove historical execution by themselves.

## Reproduction

From this directory, run the following offline checks with Python 3.14.

```sh
python3 -I -B verify.py
python3 -I -B controls.py
```

The [baseline commit](https://github.com/mech-lang/mech/commit/556a78d192c3628e4ebbc081e85fda9e425b8ef4) records the v0.4 integration sources after removal of specialized code. The [measured compiler sources](https://github.com/mech-lang/mech/tree/1a317d47ea116b64145ec6d41f3cbbd189f85188) include the [changes under test](https://github.com/mech-lang/mech/commit/1a317d47ea116b64145ec6d41f3cbbd189f85188). The [compiler patch](mech.patch) and [file hashes](compiler-files.json) describe that second commit. The two commits reconstruct the source trees used during the experiment. The compiler used Rust 1.98.0, Cargo release mode, the `cranelift_build` feature and the standard profile. The prebuilt host toolchain was nightly-2026-03-03. The [relinks](relinks.ndjson) and [follow-up link](slice-link.json) record the object, host and executable hashes. Every timed Mech binary was reproduced by an independent link before timing.

To build from source in a fresh checkout of mech-lang/mech, install the two Rust toolchains above and make the locked dependencies available locally. The measured build used these commands.

```sh
git switch --detach 1a317d47ea116b64145ec6d41f3cbbd189f85188
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
cargo build --release --offline --locked --features cranelift_build --bin mech -j 4
```

The offline verification above does not require this build. The rebuild script below checks the exact compiler executable hash and will reject a different build, even from the same source. Paths, toolchains and build environments can affect the resulting bytes. The public files omit private puzzle inputs, participant executables and the locally retained compiler binary.

To check a retained build, set M to the matching compiler checkout, CLI to the retained standard compiler, HOSTS to the matching prebuilt object directory, P to benchmarks/post-advent and INPUTS to the private input directory containing files named by day. Use absolute paths. Set OUT and TRANSFER to fresh output directories. The verification scripts contain no peer programs or private puzzle inputs.

```sh
export P RUSTUP_TOOLCHAIN=1.98.0
python3 -B independent.py "$INPUTS" | cmp - daily.json
python3 -B rebuild.py "$CLI" "$M" "$HOSTS" "$OUT"
python3 -B check.py "$OUT" | cmp - answers.ndjson
python3 -B linecheck.py "$M"
python3 -B sortcheck.py "$M/src/cli/commands/templates/thin_main.rs.in"
python3 -B ../generality/run.py "$CLI" "$M" "$P/../.." "$TRANSFER" standard --hosts "$HOSTS"
python3 -B graphcheck.py "$TRANSFER/network"
python3 -B ../../../../day-07/verify-solve.py "$OUT/m7-final" --puzzle "$INPUTS/7"
python3 -B ../../../../day-10/verify-compact.py "$OUT/m10-final"
```

The small-input generators in [check.py](check.py) are adapted from the December 15 daily review and extended with multi-stripe inventories, line endings and malformed records. The [generated answer checks](answers.ndjson) cover 320 cases. The Day 1 follow-up repeated 80 of them on the new binary. The [Day 7](regression7.log) and [Day 10](regression10.log) repository suites also passed. The [transfer checks](transfer.log) cover 224 cases across seven other programs plus three workshop maps. The [network checks](network.ndjson) compare 112 additional graphs with an independent breadth-first search. These include loops, repeated edges, paths, high-degree vertices and the 16-bit boundary. The sort and line checks exercise extracted production code. Passing these checks establishes evidence on these cases only. The historical survey and other days have not been retimed here.
