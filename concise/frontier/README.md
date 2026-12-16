# Day 10 against Nim on 26 layouts

Mech had a lower median in both timing windows on all 26 layouts. **51 of the 52 simultaneous intervals excluded parity.** On the last of the four development sets, the upper bound after startup reached 1.0003×. Grouping mirrored rounds brought that endpoint below one. The primary result for that run remains unresolved.

In the separate [blocked confirmation](replay/README.md), the same binaries cleared 8/8 windows on the four development inputs and 8/8 on the other four. On seed 2026121605 after startup the ratio of medians was 0.9721× with a paired upper bound of 0.9852×. The results below describe the first run.

| Inputs | Lower Mech median | Upper bound below 1 | Grouped upper bound below 1 |
|---|---:|---:|---:|
| 18 orderings of the original rooms | 36/36 | 36/36 | 36/36 |
| Four sets that Nim won in the [previous study](../order/README.md) | 8/8 | 7/8 | 8/8 |
| Four additional sets held out from optimization | 8/8 | 8/8 | 8/8 |

Each of the first 18 inputs uses the same rooms. They test sensitivity to order. The eight generated inputs each replace all 12 rooms in region two and keep the other four regions intact. All eight use randomized Kruskal trees on a 3 × 3 lattice. The second four seeds were set aside when tuning the search. After generating those inputs, a separate interpreter stress test prompted a memory allocation cap for products with many small factors. It leaves the allocation on these 12-factor, 17-vertex inputs unchanged. The final executable was frozen before timing any of the four held-out sets. These checks cover one generator family.

The [12-day results](../paired/frontier/README.md) measure the original inputs separately. Day 10 uses the same binary in both studies.

## Where the speedup came from

The [36-line Day 10 program](../../day-10/fast.mec) is unchanged. The [standard library search](https://github.com/mech-lang/mech/blob/35e46041ca6345f3ca00954468f1e02302cd7b23/src/stdlib/source/graph/search/product.mec) grew from 609 to 659 nonblank lines including its documentation. The [change](https://github.com/mech-lang/mech/commit/35e46041ca6345f3ca00954468f1e02302cd7b23) implements the search in Mech.

- Each priority used to have a fixed pool. A single full bucket forced a restart. The new buckets share one pool and recycle entries on pop. Exhausting the whole pool still triggers a larger retry.
- For small components the search builds exact distance tables for selected pairs. Mean squared distance to each root helps select difficult pairs. Every highest-scoring factor pairs with all others. The other pairs qualify at 90% of the overall mean score. That threshold was tuned on the development inputs. The score never enters the path cost. A word that solves the product must solve every selected pair, so the maximum of the exact pair distances is a lower bound.
- Each reverse search now processes the four labels together. When padded ranks fit in a word, the search extracts them with shifts and masks. Otherwise it keeps the existing radix representation or uses the row fallback.

The native compiler's default node budget rose from 4,096 to 8,192. Specifying the previous limit still rejects this build at 4,569 iteration blocks. The [build inventory](builds.json) and [earlier one](../order/builds.json) show identical program sources and identical binaries on the other eleven days. The code generator and the timing host did not change.

## Timings

Each time is a median in milliseconds on an Apple M1 running macOS 26B131 on December 16, 2026. Launch covers process start through exit. After startup measures from sending the rest of stdin after a readiness byte through receipt of the full answer. Both windows use fresh processes and include scheduling and transport. Ratios divide the Mech median by p88h’s Nim median. The upper endpoints use the paired ratios within rounds, which can differ from ratios of medians. Values below one favor Mech.

| Layout | Launch Mech | Nim | Ratio | Upper | After startup Mech | Nim | Ratio | Upper |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pair0-first8 | 8.034 | 9.256 | 0.8680× | 0.8832× | 4.628 | 5.445 | 0.8499× | 0.8693× |
| pair0-first9 | 6.999 | 7.620 | 0.9185× | 0.9231× | 4.320 | 4.703 | 0.9186× | 0.9288× |
| pair1-first8 | 7.020 | 7.640 | 0.9189× | 0.9238× | 4.325 | 4.838 | 0.8940× | 0.9213× |
| pair1-first9 | 6.948 | 7.597 | 0.9146× | 0.9225× | 4.307 | 4.737 | 0.9092× | 0.9277× |
| pair2-first8 | 6.959 | 7.605 | 0.9151× | 0.9254× | 4.290 | 4.735 | 0.9060× | 0.9281× |
| pair2-first9 | 6.989 | 7.641 | 0.9147× | 0.9200× | 4.323 | 4.854 | 0.8907× | 0.9111× |
| pair3-first8 | 6.948 | 7.659 | 0.9072× | 0.9126× | 4.309 | 4.790 | 0.8995× | 0.9168× |
| pair3-first9 | 6.976 | 7.620 | 0.9155× | 0.9232× | 4.300 | 4.743 | 0.9066× | 0.9227× |
| pair4-first8 | 6.962 | 7.622 | 0.9133× | 0.9160× | 4.303 | 4.780 | 0.9001× | 0.9218× |
| pair4-first9 | 6.954 | 7.567 | 0.9190× | 0.9241× | 4.302 | 4.764 | 0.9030× | 0.9307× |
| pair5-first8 | 6.951 | 7.603 | 0.9142× | 0.9236× | 4.303 | 4.693 | 0.9169× | 0.9304× |
| pair5-first9 | 6.959 | 7.632 | 0.9119× | 0.9196× | 4.309 | 4.706 | 0.9157× | 0.9295× |
| pair6-first8 | 6.972 | 7.670 | 0.9090× | 0.9140× | 4.310 | 4.781 | 0.9015× | 0.9166× |
| pair6-first9 | 7.004 | 7.644 | 0.9162× | 0.9228× | 4.319 | 4.796 | 0.9005× | 0.9340× |
| pair7-first8 | 6.977 | 7.712 | 0.9048× | 0.9120× | 4.316 | 4.796 | 0.9000× | 0.9126× |
| pair7-first9 | 6.989 | 7.591 | 0.9206× | 0.9267× | 4.310 | 4.722 | 0.9128× | 0.9361× |
| pair8-first8 | 8.015 | 9.186 | 0.8725× | 0.8923× | 4.612 | 5.388 | 0.8560× | 0.8721× |
| pair8-first9 | 6.988 | 7.714 | 0.9059× | 0.9149× | 4.323 | 4.773 | 0.9057× | 0.9207× |
| trees-2026121602 | 11.444 | 16.929 | 0.6760× | 0.6780× | 8.743 | 14.066 | 0.6215× | 0.6236× |
| trees-2026121603 | 8.010 | 8.999 | 0.8901× | 0.9179× | 4.662 | 5.271 | 0.8844× | 0.9149× |
| trees-2026121604 | 28.502 | 40.794 | 0.6987× | 0.7054× | 25.605 | 37.661 | 0.6799× | 0.6912× |
| trees-2026121605 | 7.322 | 7.589 | 0.9648× | 0.9784× | 4.641 | 4.728 | 0.9816× | 1.0003× |
| trees-2026121612 | 7.675 | 7.929 | 0.9679× | 0.9700× | 4.991 | 5.063 | 0.9859× | 0.9901× |
| trees-2026121613 | 6.931 | 7.693 | 0.9010× | 0.9118× | 4.245 | 4.739 | 0.8959× | 0.9183× |
| trees-2026121614 | 6.845 | 7.680 | 0.8914× | 0.8995× | 4.165 | 4.840 | 0.8605× | 0.8892× |
| trees-2026121615 | 6.709 | 7.491 | 0.8956× | 0.8992× | 4.075 | 4.667 | 0.8732× | 0.8853× |

## Evidence and verification

The [generator](../permutations.py) and [independent solver](../../benchmarks/post-advent/day-10/reference.py) provide the cases and answers. We matched the input and answer hashes of all 22 repeated layouts against the preceding study. [Plans](plans.json) fix the executable, input, output, environment, collector and randomized order. Each window per layout has four warmups followed by 128 paired rounds. Each successive pair of rounds reverses order. The collector checked the process path, executable hashes, exact output, stderr and exit status. The [13,728 raw events](samples.ndjson) include warmups. The [52 comparisons](comparisons.csv) exclude them.

We used the two-sided 95% sign interval with Bonferroni adjustment over the 52 comparisons in this study. The grouped sensitivity analysis takes the geometric mean of the two ratios in each pair of mirrored rounds first. Shared machine load, dependence between rounds and tuning can all affect these results. Each interval describes these measurements on this machine. It cannot establish a universal ranking.

The [suite log](checks.txt) covers 736 checks. The [pair-selection probe](anchors.txt) checked all 54 permutations on separate test graphs. A [separate exhaustive check](../graph_cases.py) generated 80 reversible automata products and repeated each in reverse factor order. The [160 cases](graph_cases.txt) include 24 unreachable outcomes. Both the production library and a test copy starting with a single queue entry agreed with breadth-first search. The public CLI regression test exercises the thin binary and interpreter, including products that cross the bit-field width boundary. The two large interpreter cases use a 20-second turn timeout with the original output limit. The test harness still has a 30-second process timeout. Neither test program supplies a measured executable.

From the Advent checkout, verify the saved runs offline with Python 3.11 or later.

```sh
python3 -B concise/order_study.py | cmp - concise/order/comparisons.csv
python3 -B concise/order_study.py --challenge | cmp - concise/frontier/comparisons.csv
```

To rebuild, set `MECH_SOURCE` to a checkout of [35e46041ca](https://github.com/mech-lang/mech/tree/35e46041ca6345f3ca00954468f1e02302cd7b23) and run the following commands on the build machine.

```sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
(cd "$MECH_SOURCE" && cargo build --release --offline --locked --features cranelift_build --bin mech -j 4)
MECH="$MECH_SOURCE/target/release/mech"
work=$(mktemp -d /private/tmp/mech-frontier.XXXXXX)
python3 -B concise/check.py --mech "$MECH" --workspace "$MECH_SOURCE" --work "$work/build"
python3 -B concise/check_anchors.py --mech "$MECH" --workspace "$MECH_SOURCE" --squared
python3 -B day-10/verify-compact.py "$work/build/10-short/solver"
python3 -B concise/graph_cases.py --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/frontier/graph_cases.txt
```

Fresh timings need the private input and retained binaries in the [original second trial](../paired/second/plan.json) under `PUBLISHED_TRIAL`. The verifier requires the exact original peer and collector. The private inputs and third-party code are excluded from this repository.

```sh
python3 -B concise/order_study.py --challenge --stage "$work/focus" "$work/build" "$PUBLISHED_TRIAL"
(cd "$work/focus" && sandbox-exec -f case.sb "$(command -v python3)" -B run.py > samples.ndjson)
python3 -B concise/order_study.py --report "$work/focus"
```
