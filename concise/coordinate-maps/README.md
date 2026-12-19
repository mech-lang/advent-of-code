# Day 10 width replay on Apple M1

On the M1 running macOS 26B131, Mech `1dac9891ed` cleared **28 of 28** comparisons against p88h's retained Nim program. This covers 14 fixed width variants of two graphs in two timing windows. The second check combining adjacent rounds with reversed order also cleared 28 of 28. The layouts are development inputs. They share graphs and are not 14 independent puzzles.

[All 14 final layouts](WIDTH.md) · [Fresh baseline](before/results.csv) · [Candidate](after/results.csv) · [Pre-measurement plan](PLAN.md) · [Direct controls](controls-summary.csv) · [Map costs](maps-summary.csv)

## Recheck after the scheduler change

Compiler `e7a33a7b` changed the linked binary again. A [new full replay](release/results.csv) also cleared 28/28 with both calculations. Its worst median paired ratios were 0.93347 at launch and 0.92665 resident. The largest upper bounds were 0.94112 and 0.93871. These are separate runs on known layouts. The direct Mech controls, map profiles and fresh oracle results below concern the initial map change. To replay the later image use its matching compiler build and pass `--run release` in a new work folder.

## Earlier layouts on the final build

The final build also cleared **202/202** against the same Nim image on the 101 previously tested layouts. The [regression plan](PRIOR.md) preserves the four earlier panels, with the original random seeds, fixture and answer pins. These panels overlap the unpadded graphs and the four daily inputs. Keep them separate from the width score.

| Panel | Primary | Mirrored | 220-way adjustment | Largest primary upper bound |
|---|---:|---:|---:|---:|
| [First audit](prior-mazes/extra/comparisons.csv) | 48/48 | 48/48 | 48/48 | 0.9170 |
| [Second audit](prior-mazes/holdout/comparisons.csv) | 48/48 | 48/48 | 48/48 | 0.8777 |
| [Original maze collection](prior-mazes/mazes/comparisons.csv) | 100/100 | 100/100 | 100/100 | 0.8570 |
| [Other daily inputs](prior-mazes/variants/comparisons.csv) | 6/6 | 6/6 | 6/6 | 0.7116 |

The reference solver recomputed all expected answers. The collector verified 404 preflight results and recorded 58,176 launches, including 6,464 warmups. Each time window has 128 matched pairs. These are known tests. The original study's wider 220-comparison correction is retained for sensitivity. The holdout directory name is historical.

```sh
python3 -B concise/coordinate-maps/prior_mazes.py
python3 -B concise/coordinate-maps/test_panel.py
```

[Full private replay commands](../host-replay/REPLAY.md) · [Build and test notes](VERIFYING.md) · [All twelve days](../host-replay/README.md)

## Three previous resident losses

Times are medians in ms. The ratios are medians of matched Mech/Nim pairs, which can differ from dividing the two time columns. Each row uses the same Nim executable. The fresh baseline cleared 22 comparisons, lost these three resident comparisons and left the corresponding launches unresolved. The older review cleared 25/28.

| Wilson padding | Baseline resident | New resident | Nim resident | Resident ratio | New launch | Nim launch | Launch ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| +3 | 2.502 | 1.975 | 2.208 | 0.902× | 4.595 | 4.955 | 0.922× |
| +4 | 2.503 | 1.977 | 2.178 | 0.909× | 4.611 | 4.971 | 0.922× |
| +6 | 2.502 | 1.973 | 2.158 | 0.917× | 4.585 | 4.924 | 0.931× |

The largest simultaneous upper bounds were 0.938 launch and 0.930 resident. The corresponding mirrored bounds were 0.936 and 0.926. The family uses 28 two-sided sign intervals with a Bonferroni correction at 95%. The mirrored calculation is a separate sensitivity check. Neither analysis establishes independence between adjacent benchmark rounds.

## What changed

The [36-line source](../../day-10/fast.mec), shared libraries, config and generated program object stayed identical. All 12 solver objects matched. Only the thin host changed, affecting the final images for Days 10 and 12. The host now compares storage costs for direct indexing, a bitmap with rank and packed values, and sorted triples. For partial maps, each block of 64 possible keys stores a presence mask and the packed index of the block's first value. One population count finds the offset. This works for scalar and pair keys with arbitrary unsigned values. There is no stride, graph or input check in the selection rule. The host template changed by +64/−32 lines. Application, library and code generator LOC changes were zero. The other changes in the compiler commit are CLI tests.

The original threshold was a memory budget. On Wilson +3 the direct representation exceeded the size of sorted triples and fell back to binary search. The new representation uses 3,465 words including its header instead of 9,503. Building it took 9.8 µs instead of 2.9 µs. The 12,664 neighbor lookups in the isolated probe took 51.9 µs instead of 519.3 µs. These probes reconstruct the keys from the input and call the actual host functions separately. The 22 synthetic tests include dense and very sparse maps. Some lookups got slower, including the complete one-dimensional map (43.1 → 47.7 µs per pass). Sorting the input keys is outside this probe.

The two main runs took place at different times. To isolate the effect, [control.py](control.py) alternates the two Mech images in a separate 64-pair launch check with mirrored order and four warmup pairs per layout. It measures process creation through wait4 with pipe stdin and verifies the exact stdout afterward. Its 14-way sign intervals show improvement for all six sorted layouts and inconclusive changes in the other eight. Median peak RSS went both ways. A smaller index did not give a reliable whole-process memory saving.

## Evidence and reproduction

One run contains 56 visits, 56 preflight records and 8,064 process records, including 896 warmups. Each layout and window has 128 matched pairs in four blocks. Launch measures the entire process to exit. Resident uses the retained reader from the first byte after readiness to the read returning the entire answer, followed by validation of complete stdout, stderr, status and image. See the [collector](../../benchmarks/post-advent/qualification/seven-days/confirmation/collect.py). The expected column in each results.csv is the **old** representation prediction from the review's [pinned layout list](layouts.csv). The actual before and after layouts are in maps-summary.csv.

The new public replay uses the repository's existing protocol and was checked against the original reviewer's 56 baseline visits. For each arm it verifies the build digests, all preflight and timing records, and reproduces the original reviewer's table exactly. The original primary runs used the reviewer's collector and schedule. All data for the following offline verification are in this directory. Run from the Advent repository root.

```sh
(cd concise/coordinate-maps && shasum -a 256 -c SHA256SUMS)
python3 -B concise/coordinate-maps/panel.py
python3 -B concise/coordinate-maps/diagnostics.py
```

For an exact rerun on the original M1 use the retained Python 3.14.6, system cache and pinned builds. PRE and POST below are private build directories from concise/check.py. TRIAL holds the qualification tools and p28 solver. PRIVATE holds the original and Wilson input/answer directories from the balanced study. Each replay requires a new work folder. No submitted program, executable, private input or answer bytes are included here.

```sh
# Run once per clean compiler checkout. Use 2b73aed8c4 for PRE and 1dac9891ed for POST.
(cd "$MECH" && RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" cargo build --release --offline --locked --features cranelift_build --bin mech -j 5)
python3 -B concise/check.py --workspace "$MECH" --mech "$MECH/target/release/mech" --work "$BUILD"
python3 -B concise/check_layouts.py --fixtures "$PRIVATE" --solver "$BUILD/10-short/solver"
python3 -B day-10/verify-compact.py "$BUILD/10-short/solver"
python3 -B concise/graph_cases.py --trees --workspace "$MECH" --mech "$MECH/target/release/mech"

P="$PWD/concise/coordinate-maps"
ROOT=$(mktemp -d /private/tmp/coordinate-maps.XXXXXXXX)
python3 -B "$P/panel.py" --run before --work "$ROOT/base" --build "$PRE" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$P/panel.py" --run after --work "$ROOT/test" --build "$POST" --trial "$TRIAL" --private "$PRIVATE"
(cd "$ROOT" && RUSTUP_TOOLCHAIN=1.98.0 python3 -B "$P/map_probe.py" "$PRE/10-short/solver.project/src/flow.rs" "$POST/10-short/solver.project/src/flow.rs" && ./map_probe base/staging/00-*/input/10 > map.csv)
python3 -B "$P/control.py" "$ROOT/base/staging" "$ROOT/test/staging" > "$ROOT/control.csv"
```

Both builds passed 736 suite checks, 101 retained layouts and the small exhaustive tests. The candidate passed 235 reversible automata with each of two capacities. The isolated map check passed 2,104 differential cases plus duplicate rejection. See [regressions](regressions.txt) and the checks.txt files. The 24 [new local cases](extra.csv) use a random namespace generated after the compiler commit. No independent blinding is claimed. The two images agreed with the reviewer's separate C++ solver (SHA-256 04cebe59b5d0e2c1667808a6c5bf3dbb69d113658387007bf1ea0466d0e7f8b1). To repeat that check, supply the reviewer's maze_oracle.cpp and run the following commands.

```sh
c++ -std=c++20 -O3 "$ORACLE_SRC" -o "$ROOT/oracle"
python3 -B "$P/check_extra.py" concise "$ROOT/oracle" "$PRE/10-short/solver" "$POST/10-short/solver" --seed 453f4bbbcdaa036e1f2c8c0f232f54e0 > "$ROOT/extra.csv"
cmp "$ROOT/extra.csv" "$P/extra.csv"
```
