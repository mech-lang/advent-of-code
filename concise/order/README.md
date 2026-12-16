# Day 10 and the order of tied paths

On December 16, 2026, we compared the published Mech binary, a new build with one standard library change, and p88h’s Nim binary on an Apple M1 running macOS 26B131. The [36-line Day 10 program](../../day-10/fast.mec) and the thin host were unchanged. All three programs returned both expected answers in every timed run.

**The change removed the large reversal when the same rooms were reordered.** The revised program had lower medians than Nim for launch and after startup on all 18 orderings. **Nim was faster in both windows on four fresh sets of rooms.** The two groups answer different questions. The first tests sensitivity to ordering. The second changes the paths themselves.

## What changed

The [old graph search](https://github.com/mech-lang/mech/blob/3885b39bffdfe2a7afb8cb3dc32988e45916147b/src/stdlib/source/graph/search/product.mec#L501-L531) took the first position farthest from its goal and built exact pair distances between that position and the others in small components. Rooms 8 and 9 in the second region both require 12 steps individually. Swapping them changed which pairs guided A*.

The [Mech library change](https://github.com/mech-lang/mech/commit/4abe6151446f4a739ea256e260785c13d093348d) ([patch](product.patch)) breaks ties using the mean distance from all vertices in a component to its goal. It keeps every factor tied for the greatest mean. The two means in this example are 112/17 and 88/17. The choice depends only on the graph. The mean selects pairs and never enters the lower bound. Every solution of the complete product must also solve each of its selected pairs. The search takes the maximum of those lower bounds.

When several factors tie on both measures, the number of tables can grow to one per unordered pair. The library skips projected routes for small exact products, uses fixed table offsets and immediately accepts products of singleton components. It adds no public function. The compiler backend is unchanged.

## Reordering the same rooms

Each time is a median in milliseconds. The last column divides revised Mech by Nim. The launch window covers process start through exit. The after-startup window in the same study starts with sending the remaining input after a readiness byte and ends when the complete answer arrives. Both include pipe and scheduling costs in a fresh process.

| Second region | Window | Published Mech | Revised Mech | Nim | Revised / Nim |
|---|---|---:|---:|---:|---:|
| Original | Launch | 7.006 | 7.009 | 7.566 | 0.926× |
| Original | After startup | 4.499 | 4.502 | 4.683 | 0.961× |
| Swap 8 and 9 | Launch | 19.073 | 7.143 | 7.625 | 0.937× |
| Swap 8 and 9 | After startup | 16.377 | 4.502 | 4.752 | 0.947× |

We recreated the eight other pairs of layouts in the independent audit and verified the input hashes. Across all nine pairs, the median of the nine after-startup medians was 4.479 ms with either room first. For the published binary those medians were 4.479 and 16.183 ms. Relative to the published binary, all nine comparisons with room 9 first showed a clear improvement in both windows. All nine comparisons with room 8 first were unresolved in both windows.

## Changing the rooms

After freezing the build, we replaced all twelve rooms in the second region with freshly generated perfect mazes of the same dimensions. Each set uses randomized Kruskal trees on a 3 × 3 lattice, with corridors between adjoining vertices. We retained the other four regions. An [independent Python solver](../../benchmarks/post-advent/day-10/reference.py) computed the answers using all pairs. The [generator](../permutations.py) includes all four consecutive seeds. Each changed the output.

| Seed | Mech launch (ms) | Nim launch (ms) | Ratio | Mech after startup (ms) | Nim after startup (ms) | Ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 2026121602 | 60.046 | 17.213 | 3.488× | 56.957 | 14.053 | 4.053× |
| 2026121603 | 10.452 | 7.830 | 1.335× | 7.782 | 4.887 | 1.592× |
| 2026121604 | 226.860 | 40.744 | 5.568× | 222.873 | 37.517 | 5.941× |
| 2026121605 | 12.631 | 7.569 | 1.669× | 9.993 | 4.738 | 2.109× |

The revised build improved on published Mech in three of these four cases. The fourth was unresolved. Nim clearly led the revised build on all four cases. The tests use one family of generated mazes, so their results do not estimate a general win rate.

## Evidence

The [plans](plans.json) fix the three images, inputs, answers, collector, schedule and compiler identities. Each layout had four warmups and 64 measured rounds in each window. Every adjacent pair of rounds reverses program order. The [8,976 observations](samples.ndjson) include warmups. The [88 comparisons](comparisons.csv) exclude them. For the 22 layouts, two windows and two baselines, the simultaneous 95% intervals use the paired sign procedure with Bonferroni correction across all 88 comparisons. The block columns first combine adjacent reversed ratios by their geometric mean. Both calculations agree on the direction of every comparison with Nim. The intervals do not correct for tuning on the original puzzle or possible dependence across rounds.

The [build inventory](builds.json) shows that only Day 10 changed among the twelve executables. The [736 checks](checks.txt) passed. The [selection probe](../check_anchors.py) inspects which pairs the library builds on tracks, a star and an isolated vertex. It passed [54 permutations](anchors.txt). The published first-index rule failed this test on the order `5 2 9`. The probe runs in a temporary copy and never supplies a measured executable.

## Reproduction

From the Advent checkout, the offline check reconstructs the plans and schedule, verifies all event bindings and retained evidence, and recomputes the table.

```sh
python3 -B concise/order_study.py | cmp - concise/order/comparisons.csv
```

For a new build, start with a clean checkout of [3885b39b](https://github.com/mech-lang/mech/tree/3885b39bffdfe2a7afb8cb3dc32988e45916147b) in `MECH_SOURCE`. Apply the patch once. A checkout with the library change already present can skip the two Git commands.

```sh
git -C "$MECH_SOURCE" apply --check "$PWD/concise/order/product.patch"
git -C "$MECH_SOURCE" apply "$PWD/concise/order/product.patch"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
(cd "$MECH_SOURCE" && cargo build --release --offline --locked --features cranelift_build --bin mech -j 4)
MECH="$MECH_SOURCE/target/release/mech"
work=$(mktemp -d /private/tmp/mech-order.XXXXXX)
python3 -B concise/check.py --mech "$MECH" --workspace "$MECH_SOURCE" --work "$work/build"
python3 -B concise/check_anchors.py --mech "$MECH" --workspace "$MECH_SOURCE"
python3 -B day-10/verify-compact.py "$work/build/10-short/solver"
```

New timings require the private staging directory from the [published second run](../paired/README.md#reproduction) as `PUBLISHED_TRIAL`. It contains the original input, binaries and meter. Keep that directory and the new staging directory private. The focused runner requires matching tool and executable hashes. It restricts the original scheduler to Day 10 and uses the same collector. Fresh plans bind the new correctness log to all 12 Mech executable hashes.

```sh
python3 -B concise/order_study.py --stage "$work/matrix" "$work/build" "$PUBLISHED_TRIAL"
(cd "$work/matrix" && sandbox-exec -f case.sb "$(command -v python3)" -B run.py > samples.ndjson)
python3 -B concise/order_study.py --report "$work/matrix"
```
