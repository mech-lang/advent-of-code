# Short Mech programs against individual submissions

## Shared-frontier replay

The Mech median was lower than every retained peer in 24/24 windows. **24/24 cleared the simultaneous interval test** against all competitors for their day. Grouping adjacent reversed rounds gave 24/24. This is one run on the original inputs. Previous runs had unresolved margins. The [full 2,048-round report](frontier/README.md) includes all 24 windows, all [44 peer comparisons](frontier/comparisons.csv) and the [interrupted attempt](frontier/interruption.md). The [additional Day 10 layouts](../frontier/README.md) are separate from this count.

## Graph search replay

On December 16, 2026, a new 128-round comparison of all 12 days used a fresh randomized order and the [revised graph search](../order/README.md). Only the Day 10 executable changed. The Mech median was lower than the fastest retained individual median in all 24 windows on the original inputs. **18 of 24 windows showed a clear lead against every peer.** Grouping adjacent reversed rounds by their geometric mean gave 19, moving Day 6 after startup from unresolved to clear. Treat the small margins as uncertain.

The table divides the Mech median by the lowest peer median. Unresolved means the upper bound reached 1 against at least one peer. The sign intervals adjust for the 44 comparisons in this run. [All comparisons and grouped intervals](graph/comparisons.csv) · [Plans and build identities](graph/plan.json) · [8,976 records](graph/samples.ndjson) · [Correctness checks](graph/checks.txt)

| Day | Launch | After startup |
|---:|---:|---:|
| 1 | 0.9924× unresolved | 0.6760× |
| 2 | 0.9889× unresolved | 0.9503× |
| 3 | 0.8693× | 0.9409× |
| 4 | 0.9341× | 0.9101× |
| 5 | 0.9944× unresolved | 0.8948× |
| 6 | 0.8951× | 0.9667× unresolved |
| 7 | 0.8565× | 0.9672× |
| 8 | 0.9868× unresolved | 0.9901× unresolved |
| 9 | 0.9059× | 0.9403× |
| 10 | 0.9362× | 0.9375× |
| 11 | 0.8998× | 0.8219× |
| 12 | 0.9544× | 0.9890× |

The [separate Day 10 experiment](../order/README.md) held the solver fixed across 22 inputs. Mech led Nim on 18 permutations of the original puzzle. Nim led Mech on four fresh sets of rooms in both windows. These are results for specific programs, inputs and builds on one Apple M1. A language-wide ranking or a twelve-day sweep would overstate the evidence.

## What held up across earlier runs

The December 16 independent audit of the original build compared the published run below, two replays and one changed input per day. **16 of 24 leads held across all four comparisons**, or 15 when grouping reversed rounds. Those counts intersect four separate decisions. They do not give a joint confidence level across runs. They refer to the earlier build, which chose its search anchor by input order.

## Original comparison

In the original December 16 run, the median for each of the twelve Mech programs was below the fastest retained peer median on that day in both timing windows. **19 of 24 windows had simultaneous upper bounds below 1 against every peer.** The remaining five include parity. They are Day 1, 2, 5 and 8 launch and Day 6 resident.

The comparison uses the 22 independent executables in the [retained cohort](../../benchmarks/post-advent/qualification/plan.json) and the 12 Mech sources below. It describes these specific builds on one Apple M1, macOS 26B131, with the puzzle inputs used for tuning. It does not rank languages or cover the full Reddit survey. The Day 1 C program returned the right puzzle answers but [failed the two-digit example](../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up).

### Original December 16 results

Each row selects the individual peer with the lowest raw median for its day and window. The **median ratio** divides the Mech median by the peer median. The **paired ratio** takes the median of the ratios within corresponding rounds. Their values can differ. The intervals use paired ratios. A value below 1 favors Mech.

| Day | LOC | Window | Fastest peer | Mech | Peer | Median ratio | Paired ratio | Simultaneous 95% interval | All peers |
|---:|---:|---|---|---:|---:|---:|---:|---:|---|
| [1](../../day-01/fast.mec) | 26 | launch | ednl (C) | 2.3594 ms | 2.3853 ms | 0.9892× | 0.9879× | 0.9753–1.0019 | unresolved |
| [1](../../day-01/fast.mec) | 26 | resident | ednl (C) | 34.77 µs | 39.79 µs | 0.8738× | 0.8857× | 0.6953–0.9606 | below 1 |
| [2](../../day-02/both.mec) | 25 | launch | extractedtarball (C) | 2.3449 ms | 2.3609 ms | 0.9932× | 0.9925× | 0.9796–1.0046 | unresolved |
| [2](../../day-02/both.mec) | 25 | resident | ednl (C) | 22.77 µs | 23.21 µs | 0.9811× | 0.9563× | 0.8684–0.9827 | below 1 |
| [3](../../day-03/short.mec) | 40 | launch | maneatingape (Rust) | 2.7473 ms | 3.1649 ms | 0.8681× | 0.8680× | 0.8596–0.8805 | below 1 |
| [3](../../day-03/short.mec) | 40 | resident | maneatingape (Rust) | 372.04 µs | 394.19 µs | 0.9438× | 0.9418× | 0.9163–0.9619 | below 1 |
| [4](../../day-04/short.mec) | 40 | launch | p88h (Nim) | 2.5613 ms | 2.7619 ms | 0.9274× | 0.9282× | 0.9049–0.9616 | below 1 |
| [4](../../day-04/short.mec) | 40 | resident | erikade (Go) | 205.54 µs | 227.46 µs | 0.9036× | 0.9023× | 0.8844–0.9219 | below 1 |
| [5](../../day-05/short.mec) | 40 | launch | ednl (C) | 2.5464 ms | 2.5636 ms | 0.9933× | 0.9923× | 0.9788–1.0054 | unresolved |
| [5](../../day-05/short.mec) | 40 | resident | maneatingape (Rust) | 179.08 µs | 200.06 µs | 0.8951× | 0.8976× | 0.8880–0.9087 | below 1 |
| [6](../../day-06/short.mec) | 38 | launch | ywgdana (C) | 2.5048 ms | 2.8157 ms | 0.8896× | 0.8877× | 0.8612–0.9120 | below 1 |
| [6](../../day-06/short.mec) | 38 | resident | erikade (Go) | 119.02 µs | 122.02 µs | 0.9754× | 0.9810× | 0.9544–1.0066 | unresolved |
| [7](../../day-07/short.mec) | 40 | launch | p88h (Nim) | 2.7200 ms | 3.1326 ms | 0.8683× | 0.8545× | 0.8251–0.8907 | below 1 |
| [7](../../day-07/short.mec) | 40 | resident | erikade (Go) | 222.81 µs | 233.77 µs | 0.9531× | 0.9601× | 0.9411–0.9737 | below 1 |
| [8](../../day-08/compact.mec) | 23 | launch | ednl (C) | 2.3830 ms | 2.3877 ms | 0.9980× | 0.9949× | 0.9816–1.0100 | unresolved |
| [8](../../day-08/compact.mec) | 23 | resident | ednl (C) | 22.63 µs | 23.40 µs | 0.9671× | 0.9528× | 0.8949–0.9946 | below 1 |
| [9](../../day-09/short.mec) | 40 | launch | maneatingape (Rust) | 3.4153 ms | 3.7821 ms | 0.9030× | 0.9008× | 0.8897–0.9083 | below 1 |
| [9](../../day-09/short.mec) | 40 | resident | maneatingape (Rust) | 1,011.62 µs | 1,081.04 µs | 0.9358× | 0.9364× | 0.9323–0.9430 | below 1 |
| [10](../../day-10/fast.mec) | 36 | launch | p88h (Nim) | 7.0800 ms | 7.4217 ms | 0.9540× | 0.9443× | 0.9343–0.9587 | below 1 |
| [10](../../day-10/fast.mec) | 36 | resident | p88h (Nim) | 4,485.67 µs | 4,645.60 µs | 0.9656× | 0.9679× | 0.9434–0.9803 | below 1 |
| [11](../../day-11/short.mec) | 36 | launch | p88h (Nim) | 2.4206 ms | 2.6872 ms | 0.9008× | 0.9009× | 0.8885–0.9132 | below 1 |
| [11](../../day-11/short.mec) | 36 | resident | maneatingape (Rust) | 98.25 µs | 119.81 µs | 0.8200× | 0.8199× | 0.8098–0.8290 | below 1 |
| [12](../../day-12/short.mec) | 40 | launch | p88h (Nim) | 3.9868 ms | 4.1841 ms | 0.9528× | 0.9587× | 0.9393–0.9763 | below 1 |
| [12](../../day-12/short.mec) | 40 | resident | p88h (Nim) | 1,445.56 µs | 1,482.79 µs | 0.9749× | 0.9802× | 0.9649–0.9895 | below 1 |

The [full table](second/comparisons.csv) includes the slower peers too. The last column above requires the upper bound against **each** retained competitor in that window to be below 1. With [two-sided sign intervals](../../benchmarks/post-advent/qualification/protocol.py) and Bonferroni correction for all 44 comparisons, 39 intervals lie below 1 and five cross 1. These intervals assume independent rounds. They do not account for repeated tuning or any correlation between neighboring rounds.

## What changed during testing

Each row below uses one complete run for all days. The results include slower iterations. The compiler, sources and measured objects are identified by SHA-256 in each plan. The two 128-round runs differ in source or executable on Days 5, 10 and 12 alone. For instance, the unchanged Day 8 binary went from 1.008× to 0.967× resident. That change reflects measurement variability.

| Run | Measured rounds per window | Observations including warmups | Lower medians | All bounds below 1 |
|---|---:|---:|---:|---:|
| Dec 15 [Initial](initial/comparisons.csv) · [Plan](initial/plan.json) · [Raw](initial/samples.ndjson) | 64 | 4,624 | 17/24 | 12/24 |
| Dec 15 [First update](first/comparisons.csv) · [Plan](first/plan.json) · [Raw](first/samples.ndjson) | 128 | 8,976 | 20/24 | 16/24 |
| Dec 16 [Second update](second/comparisons.csv) · [Plan](second/plan.json) · [Raw](second/samples.ndjson) | 128 | 8,976 | 24/24 | 19/24 |

### Mech source changes

All three runs use 424 nonblank lines across 12 programs, with a median of 39. Each source is self-contained apart from the standard library. Counts include comments, headings and imports. Several lines in Days 5 and 12 are dense. This measures physical lines and says little about readability.

- [Day 3](../../day-03/short.mec) intersects packed rows with infix bitwise operators. The Mech program enumerates the displacements and counts the surviving bits. A sweep covers two successive vertical offsets. Longer rows use more blocks.
- [Day 5](../../day-05/short.mec) maintains a queue of newly reached displays. The four-digit limit eliminates values of 2,000 or more for multipliers of at least five. The queue records the sum after the third layer. If a button could exceed the display limit in three steps, Part 1 runs an independent uncapped search. The fast case allows single-digit appends, single-digit replacements, multiplication by at most ten, division, octal conversion and backspace. From zero the first two steps give at most 9 and 99. A third press in that family stays below 10,000.
- [Day 9](../../day-09/short.mec) revisits unresolved tiles, lengthens the search for premature cycles when a pass stalls, and backtracks if necessary. The final walk checks the entire circuit.
- [Day 12](../../day-12/short.mec) can reuse **which edges** make up a path. It adds their new weights at every level. The graph tests and fallback are in Mech. The derivation is below.

### Day 12 route proof

The ordinary calculation gives each connected pair of outer doors a weighted edge. A node on a seam can join two adjacent rooms only at matching positions. At the final expansion, all west entrances can share a source and all east exits can share a target. Counting visited cells includes the starting cell, so the final distance subtracts one.

The program attempts reuse once, on the first layer of templates after the floors. It requires a single shared offset among connected floor doors. Hence each copy has at most four active doors. Its reachable sets are cliques because each pair in a connected component has a finite distance. The proof uses unit weights to find the fewest local crossings.

For any component containing a reported door pair, conceptually replace each local clique of size k by a star with one private center. The stars connect the same seam vertices. If there are V reachable seam vertices, the connected star graph is a tree exactly when the sum of k − 1 over those stars is V − 1. The program multiplies this test by six to use integers. A two-door clique contributes 6 per edge, a three-door clique contributes 4, and a four-door clique contributes 3. Each contributes 6(k − 1) in total. Two disjoint pairs in a room receive a conservative value of 7 per edge, which rejects reuse on any affected component. The count cannot fall below the tree bound.

A tree has a unique route between the terminals. Inside one room, the direct distance between the chosen doors is already minimal by the triangle inequality. Each local crossing on the route therefore contributes its current weight once. The two distance rows identify those crossings by checking both orientations of every edge. Reuse also requires identical ordered lists of connected door pairs for every room after normalizing to a single common offset, and a unique left-to-right pair for T. These conditions preserve the same adjacency at the next level, so the argument repeats. If a check fails, the solver recomputes the weighted graph with each distinct offset. The general path processes one source at a time to bound distance storage. Arithmetic uses the existing unsigned graph distance cap.

The [route test](../routes.py) expands 48 small maps in full and compares their breadth-first distances with normal and forced-weighted builds. A third test build deliberately returns an unreachable marker at the reuse site. It shows that all 24 trees reached that site and all 24 cyclic cases took the fallback. Forced recomputation on the original puzzle gave the same result as the measured program. No instrumented build was timed. [Route test results](second/routes.txt)

### Compiler changes

The [compiler commit 3885b39b](https://github.com/mech-lang/mech/commit/3885b39bffdfe2a7afb8cb3dc32988e45916147b) contains the [compiler patch](compiler.patch) against [v0.4 integration snapshot 1a317d47](https://github.com/mech-lang/mech/tree/1a317d47ea116b64145ec6d41f3cbbd189f85188). It includes the earlier infix unsigned operations, Boolean text support and the general population-count operation. The compiler lowers `bits/count-ones` to Cranelift population count. ARM64 code for an independent unsigned-word test uses `cnt.8b` and `addv.8b`.

Independent range iterations can now publish homogeneous word tuples in source order. Workers finish their own partially filled buffers. Word-set operations, sums of unsigned rows and Boolean captures are eligible under the independence checks. Filtered products of ranges can stage tuples in bounded blocks. A final inner generator that yields each word unchanged can append a whole row after checking the buffers are separate. An intervening filter or computation keeps element-wise execution. These changes do not look up a puzzle, grid size, room layout or result. Day 10 produced different machine code from the same source after the second compiler update. The run combines source and compiler changes, so its deltas are end-to-end results.

## Verification and timing boundaries

The [build check](../check.py) verifies the source and dependency bytes, rejects local helpers and requires the standard Cranelift thin host. Each Mech program uses one executable for both windows. The [collector](../../benchmarks/post-advent/qualification/seven-days/confirmation/collect.py) checks process identity, input and output digests, complete ordered answers under fixed adapters, clean stderr and successful exit. Launch includes process start, input, output and exit. Resident starts when the remaining input is sent after the process consumes a readiness byte and stops at the complete response. Both include pipe and scheduling costs. All participants run under the same collection rules. The solver may use multiple cores. No batch normalization is applied.

Each plan fixes four warmups per window, then randomized paired rounds with adjacent orders reversed. The median excludes the warmups. The original inputs, third-party source and executable files stay private. The records and digests can check consistency and detect changes. They cannot recreate the physical state of the benchmark host.

- [736 checks on the twelve programs](second/checks.txt)
- [213 packing checks and 420 fully expanded workshop comparisons](second/variants.txt)
- [Day 5 search checks](second/microwave.txt) include 100 generated cases and 19 extra button sets. The former overlap the main suite.
- [Compiler checks](second/compiler-tests.txt) cover word primitives, worker results, changing weights and topology, Boolean text, dependent ranges and filtered flat maps.
- [Negative controls](validation.txt) exercise plan, sample, timing, output and identity checks.

## Reproduction

From the Advent checkout, Python 3.11 or later can check all five full runs offline. The original tool version was Python 3.14.6. These checks verify the retained timing, source and log bytes. For the original archives, the verifier also checks executable hashes in the eight groups that recorded them. Five older groups provide only pass summaries. Rebuild and run the answer tests to check correctness independently. New runs bind the log and every executable hash to their timing plan. A binding establishes consistency with the recorded plan and cannot certify the original execution environment.

```sh
python3 -B concise/parity.py concise/paired/second | cmp - concise/paired/second/comparisons.csv
python3 -B concise/parity.py concise/paired/graph --blocks | cmp - concise/paired/graph/comparisons.csv
python3 -B concise/parity.py concise/paired/frontier --blocks | cmp - concise/paired/frontier/comparisons.csv
python3 -B concise/audit_pairs.py | cmp - concise/paired/validation.txt
python3 -B concise/order_study.py | cmp - concise/order/comparisons.csv
```

For the shared-frontier run, follow the [2,048-round instructions](frontier/README.md#reproduction).

For the earlier graph search replay use the [revised build instructions](../order/README.md#reproduction), then use the all-day timing commands below with `--seed 2026121611` on the staging command and `--blocks` on the report command. A fresh run receives a distinct identifier.

For the original build, set `MECH_SOURCE` to a clean checkout of [3885b39b](https://github.com/mech-lang/mech/tree/3885b39bffdfe2a7afb8cb3dc32988e45916147b) with the Rust toolchain and locked dependencies available. This commit already includes the patch. The recorded compiler SHA-256 is `f3ba89977b7cc82eecdd45472488aa8dcf1385fdd8b779fa4f82daafec13ea7d`. Paths, toolchain and host details may change the bytes of a fresh build. The plan records each linked host and object hash separately.

```sh
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
(
  cd "$MECH_SOURCE" || exit 1
  test "$(git rev-parse HEAD)" = 3885b39bffdfe2a7afb8cb3dc32988e45916147b || exit 1
  cargo build --release --offline --locked --features cranelift_build --bin mech -j 4
) || exit 1
MECH="$MECH_SOURCE/target/release/mech"
work=$(mktemp -d /private/tmp/mech-short.XXXXXX)
python3 -B concise/check.py --workspace "$MECH_SOURCE" --mech "$MECH" --work "$work/build"
python3 -B concise/variants.py --workspace "$MECH_SOURCE" --mech "$MECH" --work "$work/variants"
python3 -B concise/microwave.py "$work/build/05-short/solver"
python3 -B concise/routes.py --workspace "$MECH_SOURCE" --mech "$MECH" --work "$work/routes"
```

A fresh timing replay on macOS additionally requires the private fixture directory. Set `FIXTURES` to its absolute path. It holds the numbered input files under `input/`, the canonical answers `answers/g01` through `answers/g12`, and the digest-matched peer images and expected outputs under `pNN/solver` and `answers/pNN` for the case IDs in the plan. Use the regular twelve-program build above. The route probe is a separate correctness test.

```sh
python3 -B concise/routes.py --workspace "$MECH_SOURCE" --mech "$MECH" --work "$work/full-check" \
  --input "$FIXTURES/input/12" --answer "$FIXTURES/answers/g12"
python3 -B concise/parity.py "$work/build" --fixtures "$FIXTURES" --rounds 128
(
  cd "$work/build/trial" || exit 1
  sandbox-exec -f case.sb "$(command -v python3)" -B collect.py "$(cat pin)" > samples.ndjson
)
python3 -B concise/parity.py "$work/build/trial"
```
