# Day 1 follow-up · 15 December 2026

The submitted Mech program used **0.951× the launch time and 0.623× the resident time of the selected Nim entry** on this Apple M1. The C entry ran faster on this input and failed the original two-digit example. Its numbers are included below. This comparison covers the selected programs on one development input. The earlier 12-day replay remains frozen.

[Exact submitted program](day1.mec) · [Compiler and host changes since audit](index.patch) · [All runs](results.txt) · [Final timing plan](short/daily.json) · [Raw observations](short/raw.ndjson) · [Verification](verify_day.py)

The last build in this run is [v05](https://github.com/mech-lang/mech/commit/60f026a710694cd8f46cc41d7a22b4035fc4c2d4). The [next 1,000-round comparison](covered/README.md) remeasured that exact binary against [v06](https://github.com/mech-lang/mech/commit/6075ff1f206621fb241ee71e47ca5dd649d8c123) and the same C and Nim entries. See the [compiler history](../README.md#review-the-compiler-and-reproduce-the-tables) for the source of each version.

## Same input, same timing windows

We used 500 paired rounds per window after six warmups for each participant, alternating randomized orders with their reverse. Each row uses a single executable for both windows. Times are raw medians. The last two columns divide that row's median by Nim's median. Smaller is better.

| Build or submission | Launch through exit | Resident | Launch / Nim | Resident / Nim |
|---|---:|---:|---:|---:|
| g01 · restricted audit | 3.002771 ms | 745.333 µs | 1.2300× | 11.5184× |
| v02 · equality counting index | 2.383188 ms | 114.709 µs | 0.9762× | 1.7727× |
| v03 · decimal conversion, sets and full sort | 2.336042 ms | 64.709 µs | 0.9569× | 1.0000× |
| v04 · reusable scratch, initial capacities and ordered keys | 2.317396 ms | 40.688 µs | 0.9493× | 0.6288× |
| v05 · checked decimal prefixes | 2.321104 ms | 40.333 µs | 0.9508× | 0.6233× |
| p02 · p88h, Nim | 2.441250 ms | 64.708 µs | 1.0000× | 1.0000× |
| p01 · ednl, C, diagnostic | 2.315750 ms | 39.645 µs | 0.9486× | 0.6127× |

The **final build used 1.0023× C at launch and 1.0173× C resident**. The launch result is inconclusive. C led on resident time. The C exclusion predates this tuning pass. It correctly handled the three-digit puzzle input, but its earlier validation used a replacement example. The original two-digit example failed in the audit.

[Paired analysis](paired.txt) takes the geometric mean of the two within-round time ratios in each mirrored block. Across 250 blocks the median Mech/Nim ratios were 0.9491 at launch and 0.6311 resident. Two-sided sign intervals with a 95% family target over two peers and two windows were 0.9454–0.9537 and 0.6245–0.6424. The C intervals were 0.9986–1.0045 and 1.0387–1.1570. These statistics describe block ratios. The table divides separate medians. Noise, shared-machine load and outliers can make these measures differ. The intervals assume independent blocks. They do not account for development on this input or selection of the two peers.

[Collector](daily_collect.py) measures launch from immediately before process creation through process exit. That includes the supervisor's identity check, pipes, I/O and parsing. For resident measurements it sends one byte, waits until the process consumes it, then starts the clock immediately before sending the remaining input. It stops at the last nonempty stdout read. Exact stdout, empty stderr, successful exit and unchanged image identity are required for both windows. Resident includes pipe and scheduling costs. It is not CPU time. There is no batch scaling or subtraction of startup costs.

## What the compiler proves

The restricted profile still disables the whole-program histogram and ranking rewrite. Its [object imports](short/m1.build), [instructions](short/m1.asm) and [relocations](short/m1.reloc) show individual parse, distinct, table, full sort, gather, indexing and output operations. The products still come from the compiled program. The compiler recognizes a length of a filtered collection whose predicate is equality on unsigned words. Neither a table nor ranking is required. [Separate query keys](probe-keys.mec) exercise it without either.

- The conservative audit build disabled even the existing equality index. It compared 2,012 values with 500 distinct probes, or 1,006,000 equality checks. The original frozen resident median was 741.500 µs. The new 745.333 µs is a separate run of the same executable.
- [v02](indexed/index.patch) restores the existing [Cranelift count lowering](dense.rs) for that single operation. For consecutive probes it writes directly to the output. Otherwise it checks the live bounds. A span of at most 65,536 values and at most eight values per probe can use an index. The compiler emits a pass over the input followed by a read per probe. Offset bounds exclude absent keys. Duplicate and unsorted probes retain their order. When the checks or allocation fail, the nested loops remain available.
- [v03](optimized/index.patch) changes the shared Rust host primitives. A checked decimal scan preserves malformed-line and overflow semantics. Compact integer sets use a bounded offset bitmap and still produce sorted distinct elements. Stable counting passes produce the complete one-based permutation, including ties and mixed directions. Sparse inputs fall back to comparison sorting. The Mech object is byte-identical to v02.
- [v04](scratch/index.patch) emits a borrow of temporary bytes from the host, aligns and clears the active counters, and finishes reading them before another borrow. It also improves allocation estimates and skips sorting suffix keys that already preserve input order. These changes were measured as a group.
- [v05](short/index.patch) validates runs of equal-width decimal lines with one to nine digits, the range of widths guaranteed to fit in a 32-bit unsigned intermediate. Every digit and separator is checked. The first mismatch returns to the ordinary parser at the start of that record. This last change left the Mech object identical to v04 and changed the linked host. The median launch time increased slightly and the resident time decreased slightly. Most of the improvement came earlier.

## Check the evidence

The solver, peers, expected stdout and inputs are pinned by hashes. For the timed Mech program the source SHA-256 is `5a023df37dd2de567d733ff952c39e3f39882fd38e8ebbf43847ec6b5badc0c1`. The final executable is `0dd05029aa61481d2f5aec76766986787523633d936535cb7be738cc1c18537b`. All runs used the same 8,048-byte LF-separated input, containing the original 2,012 IDs in order. Both puzzle answers were checked exactly, 208811148 then 36672000.

The [repository program](published.mec) at Advent commit 99e757cd94b7bc3f8ed39db3b007c491b1f087f8 has prose, different imports and a different placement of the first output. It compiled to a different object and executable. In a separate [256-round comparison](repo-compare/daily.json) it measured 2.294209 ms launch and 40.042 µs resident, 0.9525× and 0.6184× Nim. These results are separate from the submitted version.

The [equivalent source](equivalent1.mec) with a renamed binding and reversed equality generated a byte-identical executable. The [final checks](short/checks) cover 128 inputs each for the submission, the equivalent source, arbitrary probes and a [range-generator control](probe-range.mec) that used a different lowering. Another [160 mixed inputs](short/extra), [180 repeated counts](short/repeats) and [264 width and length perturbations](short/holdout) passed, for 1,116 generated executions across the final programs. The last group used a seed derived from the compiled executable. [All 12 Mech entries](short/all-days.ndjson) were rebuilt and checked against two fixtures apiece. Only Day 1 was timed in this follow-up.

Run from this directory with Python 3.11 or later. Replaying the recorded results requires no external program execution.

```sh
python3 -B verify_day.py
python3 -B paired.py
(cd ../.. && python3 -B -m unittest qualification.day01.test_day01)
```

The scripts check the plan and timing digests, exact round schedule, complete observations, positive times, executable and object identities, output hashes and helper inventory. [Negative controls](test_day01.py) exercise substitutions, dropped observations and zero times. Hashes detect changes relative to this package. They are not digital signatures or independent attestation of historical execution.

The integration worktree was based on 730c6b3ff97eadb9c2f6d62e97f88e37eaf01c4e with existing edits. The CLI identifies itself as Mech 0.3.6. The [combined patch](all-changes.patch) is relative to that local starting state. [general.patch](general.patch) records the first audit restrictions. [index.patch](index.patch) records the follow-up against those restrictions. The unrestricted compiler can still select other transformations. We used the restricted feature explicitly, Cranelift for the Mech object and Rust 1.98.0 for the host. Two temporary builds failed during symbol stripping due to low disk space and supplied no observations. The [successful build](compile.log) produced a functioning ARM64 executable.

```sh
# From the matching Mech source tree
RUSTFLAGS="-D warnings -A unused-imports" cargo +1.98.0 build --release --locked --offline --features cranelift_build,thin-general --bin mech
# From this evidence directory, with MECH_ROOT pointing to that tree
"$MECH_ROOT/target/release/mech" build --backend cranelift --host thin --keep-project --offline --workspace-root "$MECH_ROOT" --config run.mcfg --out m1 day1.mec
python3 unit.py "$MECH_ROOT/src/cli/commands/templates/thin_main.rs.in"
rustc +1.98.0 --edition 2024 --test -C opt-level=2 -C overflow-checks=on test_host.rs -o test_host
./test_host
```

[proof.py](proof.py) checks the exact archived compiler, config, source and executable alongside the retained project. A rebuild under another source URI can change the provenance hash. A new trial needs its own reviewed plan. Repeating the timings requires the private input and peer binaries. Neither is included in this package. Keep third-party programs sandboxed. Earlier timing campaigns for the [index](indexed/raw.ndjson), [prefix diagnostics](stages/raw.ndjson), [host](optimized/raw.ndjson), [scratch](scratch/raw.ndjson), [final build](short/raw.ndjson) and [repository version](repo-compare/raw.ndjson) are retained separately.
