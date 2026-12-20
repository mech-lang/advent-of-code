# Advent of Code 2026 · paired replay

December 15, 2026 · Apple M1 · macOS build 26B131

**Restricted Mech took a median 1.12× at launch and 4.25× resident relative to the lowest admitted daily median.** This measures selected programs on their development inputs. It does not establish the fastest language.

[Explorer](../cumulative/explorer.html) · [Daily scores](scores.csv) · [All paired intervals and executable hashes](comparisons.csv)

| Window | Faster than all selected peers | Inconclusive | Slower than at least one peer |
| --- | --- | --- | --- |
| Launch through exit | 9, 10, 11 | 2, 5, 8 | 1, 3, 4, 6, 7, 12 |
| Resident | 5, 9, 11 | 2, 8, 10 | 1, 3, 4, 6, 7, 12 |

We selected the union of the two lowest historical medians per day for raw launch, adjusted launch and resident time. These rankings selected 34 submissions before retesting. The collector ran each of them and 12 restricted Mech builds. The historical Mech controls stay outside the replay rankings. We also excluded one fixed-width Day 1 C entry after the extra fixture check. It solved the puzzle but failed the original two-digit example. Its old record used a three-digit override. Its timing, error status and hashes remain visible. Including this entry would still put restricted Mech behind on Day 1.

The paired chart has 33 submissions in six languages. In the historical survey, 2,249 of 2,369 eligible entries had measurements. The historical reader could accept a negated number, answers in the wrong order or answers embedded in diagnostics. Their old durations have no reliable binding to an executing image. The frozen hashes guard against subsequent swaps and preserve the original survey. They cannot restore missing evidence. Cross-batch adjustments can change rankings. The survey flags known repairs, adaptations and example overrides. Its launch, resident and build measurements may describe distinct binaries.

## Later source comparison

A [separate replay of Days 3, 4 and 12](source-review/README.md) holds
the compiler and host fixed while changing the Mech source. It includes
the earlier versions, the same six retained peers, both compiler profiles
and the unadjusted process measurements.

## Seven-day timing study

[Results and reproduction instructions](seven-days/README.md) cover Days 1, 2, 5, 6, 7, 8 and 10.
The study retains the initial Day 1 result, the follow-up with a different
Mech program and the [development measurements](seven-days/development/).
The [compiler source](https://github.com/mech-lang/mech/tree/1a317d47ea116b64145ec6d41f3cbbd189f85188) is pinned to the measured revision.

## Later compiler checks

The tables above describe the earlier restricted build. The
[generality checks](generality/README.md) exercise the updated compiler on
seven unrelated workloads and verify the current Day 12 solver on both
off-center and blocked doorways. Historical measurements stay with their
original programs.

## Review the compiler and reproduce the tables

The [December 15 view](https://mech-lang.org/benchmarks/advent-of-code-2026/?series=paired) preserves the original 12-day replay. Its restricted Mech participant is **[v01](https://github.com/mech-lang/mech/commit/83512c1fb51388ed5a143eb02bf4b11bdf886f25)**. The later Day 1 experiments have separate plans and never replace those 12-day observations.

| Compiler source | Role |
| --- | --- |
| [baseline](https://github.com/mech-lang/mech/commit/68aa374a133757338f61f788f1035cd744e728aa) | Reconstructed local source before the restrictions, on top of the [earlier public review](https://github.com/mech-lang/mech/tree/8ed06da48bd24fc48f59160cb71000b6f9d68f2d) |
| [v01](https://github.com/mech-lang/mech/commit/83512c1fb51388ed5a143eb02bf4b11bdf886f25) | Opt-in restricted compiler and object identity reporting used in the 12-day comparison |
| [v02](https://github.com/mech-lang/mech/commit/89566abbdebe4329a59726e03f5eba6a6f29fc5c) | Indexed counts with checked storage and fallback |
| [v03](https://github.com/mech-lang/mech/commit/1c19f6b1917e80c9e56c482078cfd2a320eb8da0) | Decimal conversion, set construction and stable sorting |
| [v04](https://github.com/mech-lang/mech/commit/b777ee51bfb38041751164cade26702f2d7510a9) | Temporary storage reuse |
| [v05](https://github.com/mech-lang/mech/commit/60f026a710694cd8f46cc41d7a22b4035fc4c2d4) | Validated runs of decimal lines in the [500-round Day 1 study](day01/README.md) |
| [v06](https://github.com/mech-lang/mech/commit/6075ff1f206621fb241ee71e47ca5dd649d8c123) | Directional set-inclusion proof in the [1,000-round Day 1 follow-up](day01/covered/README.md) |

These [source snapshots](compiler-commits.json) reconstruct the tested changes from the retained local tree and archived diffs. They were committed after collection. The plans identify the actual artifacts by digest. A new checkout can have different paths and produce different bytes. Use the feature flag below when rebuilding. The default profile still allows algorithm-specific transformations.

To verify the published data without private inputs or third-party executables, start in `benchmarks/post-advent` and run the [evidence checks](#evidence-and-checks), followed by these commands.

```sh
python3 -B qualification/day01/verify_day.py
python3 -B qualification/day01/paired.py
python3 -B qualification/day01/covered/check_covered.py
```

## Timing and results

Each contestant used the same native arm64 executable for both windows. One trial is a fresh process. The frozen schedule uses 40 measured rounds after two warmups. Each pair of rounds randomly permutes each comparison group and reverses that permutation. We randomized day and window order. The 3,864 recorded observations include warmups. We used both parts in order except on Day 12, which has one numerical answer.

- Launch starts just before process creation and ends at child exit as observed by the parent. It includes running-image checks, pipe setup inside the process, scheduling, delivery, computation and output.
- Resident measures from just before the write of the remaining input, after one byte confirms readiness, to the read that contains the last stdout byte. It includes transport and scheduling. The reader consumes through EOF. Strict validation runs after exit. Neither window is subtracted from the other.
- Scores divide each program's median by the day's minimum admitted median and then take the median across days. The lowest raw Mech medians occurred on four days at launch and six resident. Rankings alone ignore uncertainty.
- Intervals in Compare builds use medians of within-round ratios. The sign intervals assume independent rounds. The target is 95% familywise coverage with Bonferroni correction over 68 peer and historical control contrasts across both windows. The separate compiler experiment uses 24 contrasts. To count as faster, all admitted comparisons for the day must have upper bounds below one. A lower bound above one against any admitted peer establishes a loss. Everything else is inconclusive. Scheduling noise, carryover, workstation load, prior tuning and selection of finalists limit inference. No isolated cores or independent hardware replication.

## Compiler experiment

The restricted v1 profile disables plan-wide histogram ranking, dense probe counting, mapped adjacent comparisons fused through parsing, specialized grid counting, period discovery, graph shortcuts, relaxation history, indicator joins and specific scan/parse rewrites. It keeps ordinary primitives, library implementations, loop optimizations and Cranelift code generation. Some disabled operations are reusable. Disabling the whole group measures their combined impact. It does not isolate each pass or prove the absence of every specialized implementation elsewhere.

A separate 32-round comparison with two warmups used two fresh builds per day with identical source provenance, configuration and flags. The standard compiler and the restricted compiler produced byte-identical files for Days 5, 8, 9, 10 and 11. Day 2 changed without a clear speed difference. The standard builds were materially faster for Days 1, 3, 4, 6, 7 and 12. Day 3 changed from about 351 µs to 425 ms resident. Its original compiler recognized square counting and emitted a packed-bit algorithm.

The v1 build used Rust 1.98.0 and a v0.4 integration checkout with local edits. The [plan](plan.json) pins the actual compiler, host, source, program object, imports, command, configuration, exact executable and declared dependency identities. Compiler inputs and approvals must be reviewed for any new build. Recreate the restricted compiler with these options.

```sh
RUSTFLAGS="-D warnings -A unused-imports" cargo +1.98.0 build --release --locked --offline --features cranelift_build,thin-general --bin mech
mech build --backend cranelift --host thin --keep-project --offline --workspace-root "$MECH_ROOT" --config "$CONFIG" --out "$OUT" "$SOURCE"
python3 -m qualification.check_build "$DAY" "$1a317d47ea116b64145ec6d41f3cbbd189f85188" "$CONFIG" "$SOURCE" "$OUT"
```

The exact-project check fails if a new compiler, artifact, path-dependent source provenance, helper list or backend differs. The checker intentionally rejects ordinary builds. A new build needs a new manifest. This procedure does not guarantee bitwise reproduction from a clean checkout.

## Evidence and checks

Run from the study directory with Python 3.11 or newer.

```sh
python3 -B -m unittest discover
python3 -B -m qualification.report
python3 -B -m explorer.build
python3 -B verify-coverage.py
node --test explorer/test.cjs
node --test explorer/browser.test.cjs
```

The last test uses Playwright and Chromium. The Python verification recomputes finalists, enforces an exact case partition, replays all scheduled rows, checks duration bindings, validates the declared challenge failure and recomputes intervals. The [frozen survey](historical.json) binds historical measurements and resident vectors to their selected variants. Do not regenerate pins from changed data to make a check pass.

- [Collector](collect.py), [native reader](reader.c), [protocol](protocol.py), [admission](admit.py) and [negative controls](test_admission.py)
- [Replay plan](plan.json) and [raw observations](replay.ndjson)
- [Rebuilt compiler comparison](paired-stock.json) and [raw observations](ablation.ndjson)
- [Independent answers](oracles.py) and [input/output digests](oracles.txt) for both fixtures on all 12 days
- [Challenge generator](challenge.py), [equivalent expressions](rewrites.json) and [408 recorded checks](challenge.ndjson). The 12 restricted programs passed both fixtures. All 240 additional generated inputs on Days 1, 2, 3 and 8 passed. Days 1 and 3 also passed their puzzle and 60 generated cases apiece with equality operands reversed or independent filters reordered. The two rewrites include no ranking change. The challenge suite found the one failed C example described above.

For each scheduled record the fields are event, case digest, nanoseconds, stdout digest and digest of the plan plus those fields. The event holds round, day, window, position and participant. Negative rounds are warmups. Review the plan digest before execution. The collector checks the pinned Mach-O bytes and file identity before and after each process and observes the kernel-reported process path before input. This protocol accepts native executables only. Its linked runtime inventory records system libraries and the shared dyld cache UUID. It does not hash each transitively loaded image, attest every executed branch or establish historical peer build provenance. The Day 4 Odin image was first pinned at replay. Hashes detect changes against the retained commitments. They are not third-party signatures.

Execution needs the private staged files. Keep them outside the repository. Each participant directory contains a read-only solver and any declared stdin aliases. The input directory holds one file per day. The answers directory holds exact expected stdout per participant, including the explicit formatting adapters. The runner also requires a compiled meter.dylib, the reviewed sandbox profile, pinned tools and plan.json. Run only in a read-only, network-disabled sandbox. Archive stdout separately. Run failures stop collection. Never insert a partial stream into the chart. The public explorer contains summaries and hashes only.

## Day 1 follow-up

A [separate Day 1 run](day01/README.md) compares four compiler changes against the frozen audit build and both selected peers. The original 12-day results above remain unchanged.
