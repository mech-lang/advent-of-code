# All-language retiming checkpoint

This is a partial, independently identifiable survey dated December 20, 2026. The prior historical survey and controlled finalist replays remain available. Coverage uses the current candidate roster of one submission per author, language and day; confirmed single-part submissions are excluded. Day 12 has one computational part. Pending intake and eligibility reviews may change the denominator.

Each recorded timing uses the pinned puzzle input and passes the strict answer parser on the original and a separate frozen input during admission. The record includes the observation identity and plan digest, input hashes, each duration, and the output hashes. Launch includes process startup, input delivery and exit. Resident times begin after input readiness and end with output completion. File-based and pipe-based transport are identified, and every recorded observation uses positive wall-clock time. Peak RSS is the operating system's per-process high-water mark during launch. The first cohort contains ten measured rounds and two warmups per admitted program. The remaining cohorts use four, six or ten measured rounds based on the historical costs, with two warmups and seeded order reversal in each pair.

Compile and binary metrics identify the measured build and its output artifacts. Historical build observations for the same submission variant are eligible as independently measured build metrics. The runtime observation records whether its executable and a historical build artifact share the exact digest. A missing metric remains missing. LOC is an independently measured property of the selected source. An exact-source LOC record may be present before the program has passed runtime admission, and its provenance identifies that status. Third-party source code, local commands and puzzle inputs are held privately.

The coverage checkpoint includes preparation attempts, successful preparation, and completed timing windows. Failed builds, runtime failures and unresolved source records are retained in the working ledger. The report is ongoing and does not establish rankings for the complete field.

The fresh explorer dataset displays measurements from this checkpoint. Historical build observations for the same selected submission variant can be retained as independent measurements, with their artifact hashes and original target labels. Concurrent preparation build durations are retained as diagnostic values. Later cohorts use stable reference controls to record batch drift, preserving original measured samples and raw ratios.

The progress snapshot tracks preparation, completed launch and resident windows, RSS, source LOC and applicable build metrics separately. Remaining execution is estimated from historical per-program timing costs and the adaptive sample counts. The observed collection wall-time multiplier incorporates scheduling and collector overhead. Preparation projections extrapolate from recent successful recoveries and can change as the unresolved dependency mix changes.

The third sweep retains admission failures for reference controls that differed in their environment or working directory. Later cohorts use the prior reference command, environment and retained executable path. The five affected groups were replayed with both original reference identities and complete measurements in both windows. The original observations and failed admissions are preserved. The control ratios record the observed drift in each group, including the short resident timings that vary more on Days 1–2. The fourth sweep completed across all twelve days, adding newly recovered submissions. The progress snapshot also includes observed end-to-end completion rates over 30, 60 and 120 minutes, conditional on continued throughput. The collector also checks the alternate input and both supported input transports before admitting a program.

The source roster is provisional because the external archive refresh did not expose a current live Reddit comment feed. The dated intake and incomplete-source review tables identify the additional discovered submissions and the evidence for exclusions. The published data contain source links, counts and digests, without copying other authors' programs into the repository.

The fifth sweep covers all twelve days. For newly admitted programs without historical timing costs, the adaptive round policy uses the measured preflight cost and records its basis in the cohort plan. Separate isolated build runs retain source and runtime identity, freshly validated output digests and artifact hashes. A differing reproducible build artifact is explicitly represented as a separate build observation, while the displayed size of a timed executable uses the actual recorded artifact when available.

Sweeps six and seven add recovered compiler and interpreter toolchains and additional verified local I/O adapters. Launch and resident windows for a paired program are required to bind the identical observed execution identity, including when a new entry point necessitates retiming both windows. Recovery included the current Xcode SDK for compatible C++ compilation, an independently checksum-verified Lean release, and the previously used pinned CBQN revision. Historical observations remain separately selectable.

Sweeps eight and nine included strict additional output formats, restored K and Rust toolchains and local dependency support, and verified equivalent stdin entry points. A Day 4 cohort was interrupted by storage exhaustion; its partial raw observations were retained and unfinished cases resumed in a new cohort. All 313 missing runtime support files identified by the identity audit were restored with their original SHA-256 digests. A subsequent inventory found no missing recorded identity or artifact paths. The source snapshots and original program text remain private.

Sweeps ten through twelve restored the published PowerShell, Easylang, Emacs Lisp and Futhark runtimes or dependencies and recovered additional C#, Perl and Kotlin entries. The Day 12 Perl libraries and Kotlin JGraphT artifacts were checked using their published package digests, and the C# utility sources were checked against the author's pinned Git blob identifiers. New input entry points must pass both frozen inputs before timing. The completion counts reflect successful full timing pairs, and file-only launch records remain identifiable.

Sweep thirteen repeated nine previously measured Scala entries whose external JVM classpath jars were present but were not individually bound to their earlier execution identities. The new collector binds the classpath artifacts and the complete launch and resident observations to a common identity. All nine replacement pairs completed and the independent classpath inventory matched each recorded dependency digest. Their earlier raw data and original cohort plans remain retained. The public explorer selects the replacement measurements.

Sweeps fourteen through sixteen recovered published Fuzion, Lobster and Intcode implementations, including general runtime portability changes for native clock constants and nonseekable input streams. The `runtime-recovery.json` file records upstream and local runtime identities. Additional programs were recovered from the authors' exact source files and pinned dependencies, using stdin entry points and excluding non-answer diagnostics. The long Day 4 Intcode and Day 9 Python cases completed the adaptive schedule of four measured pairs and two warmup pairs after both frozen-input checks. The refreshed archive still does not expose later Day 12 comments, so its intake remains provisional.

Sweep seventeen added the checksum-verified published Rockstar runtime, recovered C++, Perl and Uiua programs and paired Python programs with previously file-only launch observations. Uiua input uses its stdin stream primitive with explicit printing of the original result stack. Python programs which read their input more than once replay the same stdin bytes for those reads. The five Intcode isolated rebuilds reproduced byte-identical bytecode and verified both frozen inputs. Their compile measurements cover assembly of the posted program, with the shared author-provided VM prebuilt. Newly installed Perl dependencies were isolated from the earlier measured runtime paths.

Sweep eighteen prioritized the latest Day 12 recoveries, adding the original Rust, Odin, C# and Scala submissions after both frozen-input checks. It also recovered the published JitPack `aoc-lib` 3.1.0 artifact, whose SHA-1 matches the package repository, and bound it to the Scala runtime identities. All four Day 12 entries completed both timing windows. The optional Fastest per language/day comparison selects a single winning measured submission for each language and puzzle in the chosen timing window. Full-field baselines and coverage remain available independently of this selection.

## December 21 checkpoint

The earlier checkpoint contained 1,341 launch timings and 1,268 resident timings across 2,389 eligible submissions. Day 8 and Day 12 include 256 measured rounds for the focused comparisons, with two separate warmups. Only complete, sealed vectors enter the chart. The wider pass repeats each sub-millisecond window that still has fewer than 256 measurements. Longer windows retain their original samples. The measured population can grow as additional entries pass both input checks.

Day 12 uses the new forest implementation, with its source count, compile observation, binary size and timings tied to the new executable. This is an optimized source revision. The earlier short implementation and its cohort remain in the history. The chart uses independent survey medians. The order-balanced comparison against Rust is a separate experiment.

## December 21 at 02:24 Eastern

[Day-by-day progress](coverage.csv) covers 2,389 eligible submissions. Of these, 1,413 have verified launch and peak RSS observations, and 1,341 have both launch and resident timings. The latter number includes 10 of the 24 additional candidates. Only submissions with the complete required answers are eligible. Day 12 has one required answer. The archive refresh remains provisional.

Each timing window with an initial raw median below 1 ms was scheduled for 256 measured rounds after two warmups. All 365 sub-millisecond windows in this checkpoint have 256 observations. The first pass retained a failed J attempt. Restoring the missing distribution configuration allowed its rerun to pass. The selected windows can be checked against the sample counts, observation seals and plan identifiers in the measurement export.

Build columns count measured or matching artifacts. Separate historical builds have independent provenance and do not add to these columns. Source counts use nonblank lines. Two console reports were removed from the LOC inputs. A verified source replaces the Day 9 report. The corresponding Day 12 submission stays in the roster with LOC unavailable.

## December 21 at 02:41 Eastern

The survey has 1,460 verified launch and peak RSS observations and 1,392 paired resident timings, covering 58.3% of the 2,389 eligible submissions. All 380 windows with a median below one millisecond contain 256 measured rounds. Thirteen of the 24 additional candidates have both timings. Day 12 has 72 verified entries out of 75. The remaining candidate source links and runtime problems are still being investigated.

## December 21 at 03:29 Eastern

The survey now has 1,475 verified launch and peak RSS measurements and 1,408 paired resident measurements (59.0% of 2,388 eligible submissions). All 383 windows below one millisecond contain 256 measured observations. Day 12 has 73 of 75 eligible entries verified, including the recovered PFCL runtime. LOC is available for 2,341 entries, with additional exact source hashes retained for independent review. The Day 2 COBOL post has been excluded because it supplies only Part 2. The remaining recoveries are in progress.

## December 21 at 03:30 Eastern

The next Rust batch verified four additional pairs, bringing coverage to 1,412 of 2,388 eligible submissions. All 386 measured sub-millisecond windows have 256 observations. A historical timing for the subsequently excluded single-part COBOL source is retained in the evidence files but no longer appears in the explorer.

## December 21 at 03:31 Eastern

Two more Lisp entries bring the verified survey to 1,414 paired measurements and 1,481 launch and peak RSS measurements. All 386 sub-millisecond windows retain 256 observations. Incomplete sources remain excluded from all chart populations while previous raw evidence is preserved.

## December 21 at 03:58 Eastern

The file-interface, Dart, C++, JavaScript and Uiua recovery batches increased the verified paired field to 1,465 of 2,385 eligible submissions (61.4%). There are 1,513 launch and peak RSS results. All 395 sub-millisecond windows contain 256 measured observations. Exact source counts are available for 2,361 eligible entries. The archived single-part reviews added three exclusions, with reasons and Reddit permalinks.

## December 21 at 04:13 Eastern

The C#, PFCL, linked-archive, Ruby, and Perl recovery batches bring the verified timing pairs to 1,512 of 2,385 eligible submissions (63.4%). There are 1,560 launch and peak RSS measurements, and all 400 windows below one millisecond retain 256 observations. Exact posted-source counts and hashes accompany selected measurements where available; recovery notes in the explorer describe the stdin, output, and missing-helper adaptations. The submitted code itself remains outside the public repository.

## December 21 at 04:33 Eastern

The Odin, Nim, D, Python and GNU APL recovery batches bring the verified timing pairs to 1,543 of 2,385 eligible submissions (64.7%). There are 1,591 launch and peak RSS measurements. All 413 windows below one millisecond contain 256 measured observations. Ten previous compile-time records were recovered by matching the sealed qualification plan, source variant, and retained executable digest.

## December 21 at 04:59 Eastern

The Raku, pinned Rust workspace, Haskell, PFCL, Nilang and Tinsel recovery batches increased the verified paired field to 1,574 of 2,384 eligible submissions (66.0%). The current launch and peak RSS field has 1,617 submissions, and all 419 windows below one millisecond include 256 measured observations. Review excluded one additional Python submission whose only archived invocation solves Part 1. A further check of all twelve comment archives, including nested author replies and edited bodies, found no changes since the December 20 refresh.

## December 21 at 05:31 Eastern

The Chatter and Quest recoveries, matched stdin adapters for already validated native solvers, and complete two-part Python, OCaml, Crystal, Go, and shell submissions brought the field to 1,612 of 2,384 eligible submissions (67.6%), with 1,637 launch and peak RSS results. All 430 sub-millisecond windows meet the 256-observation protocol. Two Day 11 submissions explicitly record the minimal empty-preimage repair required to pass the changed input.

## December 21 at 05:53 Eastern

The Python helper, Admiran, Quest, native input, C#, and other recovery batches bring the field to 1,644 of 2,384 eligible submissions (69.0%), including 1,660 launch and peak RSS observations. Complete paired timings now span 72 languages. All 430 sub-millisecond windows have 256 measured observations. The benchmark source and compiler recovery notes identify each variant, and the original submissions remain in private storage.

## December 21 at 06:10 Eastern

The native Amber, PonieScript, Pascal, Rust, C++ and Haskell recoveries increased the field to 1,682 of 2,384 eligible submissions (70.6%). There are 1,698 launch and peak RSS results. All 443 windows below one millisecond retain 256 measured observations. The PonieScript adaptation suppresses the standalone runtime’s elapsed-time diagnostic while preserving the clock readings and the original solver computation. The exact answer parser now accepts coordinate components expressed with zero fractional digits and continues to reject fractional coordinates.

## December 21 at 06:40 Eastern

The validated retiming export holds 1,690 complete launch/resident pairs of 2,383 eligible submissions (70.9%). All 445 sub-millisecond windows use 256 measured rounds. The admitted Day 5 recursive Bash entry required approximately 91 seconds per invocation. Original and changed inputs passed before timing. One archived Anathame Day 8 submission contains only Part 2 and has been excluded with its source permalink.

## December 21 at 07:01 Eastern

The export contains 1,731 complete launch/resident timing pairs for 2,382 eligible submissions (72.7%), across 76 languages. All 455 sub-millisecond windows have 256 measured rounds. The new results include Clojure, Fuzion, Mojo, Zig, Julia, C++ and PonieScript recoveries. One additional archived Python entry contains only Part 2 and is excluded with a source permalink. A fresh Day 12 archive check found the same 132 comment records and no changed bodies, with the newest archived timestamp on December 14 at 03:11:42 UTC. Live-feed completeness remains unverified.

## December 21 at 07:36 Eastern

The verified survey contains 1,778 of 2,382 eligible launch/resident timing pairs (74.6%), across 77 languages, with 1,793 launch and peak RSS measurements. All 466 sub-millisecond timing windows have 256 measured rounds. The new grouping and rankings controls preserve the independent study populations and metric coverage. The published dataset contains submission metadata, measurements and source digests only.

Checkpoint 2026-12-21T13:08:26.405277+00:00. The survey contains 1,834 of 2,382 eligible submissions with both validated timing windows and peak RSS (76.99%). Sub-millisecond windows retain 256 observations.

Checkpoint 2026-12-21T14:06:10.352948+00:00. The survey contains 1,863 of 2,381 eligible submissions with both validated timing windows and peak RSS (78.24%). All 483 windows below one millisecond retain 256 measured observations. LOC is recorded for 2,367 entries. Source-only counts include verified APL, Scheme, Python, and workbook formula source. The Desmos count records the expressions from its versioned graph. The newly excluded spreadsheet entry explicitly used a separate calculator for Part 2.

Checkpoint 2026-12-21T14:29:46.951193+00:00. Verified 1,896 of 2,381 eligible submissions with both timing windows and peak RSS (79.63%). All 489 sub-millisecond windows use 256 rounds. Fifteen Dyalog APL entries passed after replacing partial pipe reads with native repeated input reads, and three additional Day 7 submissions use the genuine Z3 dependency.

Checkpoint 2026-12-21T15:29:06.273579+00:00. Verified 1,994 of 2,381 eligible submissions with both timing windows and peak RSS (83.75%), covering 82 languages. All 505 sub-millisecond windows have 256 measured rounds. The exporter now includes methodological adapter descriptions for the selected measured variant without relying on a fixed list of recovery batches. All twelve available comment archives were rechecked with no new or changed comments, although current live-feed completeness remains unverified.

Checkpoint 2026-12-21T15:48:02.333132+00:00. Verified 2,025 of 2,381 eligible submissions with both timing windows and peak RSS (85.05%), across 84 languages. All 514 sub-millisecond windows retain 256 measured rounds. Native Pharo Smalltalk and Anathame have their first validated timing pairs. The latter declares an exact two-integer vector output format, bound to the executed identity and exported in both timing windows. The collector rejects extra output, missing or additional values, and malformed numbers in that format. New Day 10 Rust and C# results use the author-linked grid and search libraries.

Checkpoint 2026-12-21T16:20:09.318190+00:00. Verified 2,042 of 2,379 eligible submissions (85.83%) across 85 languages. All 516 sub-millisecond windows have 256 measured rounds. The new Jou entry passes both frozen inputs. Recovered Day 9 Rust helper and JavaScript submissions retain their source provenance and original deduction logic. Two newly discovered Day 9 submissions were removed from the eligible roster following direct review of the author comments, which supply only an automated Part 1. Publication and timing now use a shared exclusive lock.

Checkpoint 2026-12-21T16:32:28.541427+00:00. Verified 2,051 of 2,379 eligible submissions (86.21%) across 86 languages. All 516 sub-millisecond windows retain 256 measured rounds. Native Vim joins the measured field through both original literal keystroke solutions with validated fresh file output. Three Day 6 and one Day 7 previously unavailable C++, awk and Perl solvers were recovered, preserving their original graph work and documenting orientation repairs. Two source-only LOC records for the linked Sheets workbook and Desmos graph were restored after fixing the source coverage join.

Checkpoint 2026-12-21T17:24:27.725759+00:00. Verified 2,056 of 2,376 eligible submissions (86.53%) across 86 languages. All 516 sub-millisecond windows retain at least 256 measured rounds. The additional recovered competitors include the original Day 7 symbolic equation solver, validated on both frozen inputs. Three manual-only candidate selection or calculator-assisted entries were removed from the complete automated submission denominator with their original Reddit provenance.

Checkpoint 2026-12-21T17:45:25.187398+00:00. Verified 2,094 of 2,374 eligible submissions (88.21%) across 87 languages. All 528 sub-millisecond windows retain at least 256 measured rounds. Five original x86-64 assembly submissions were validated on both frozen inputs and measured through Rosetta, using the authors’ algorithm with Darwin ABI adaptations. Two further manual-only or incomplete entries were removed from the eligible denominator with their Reddit provenance.

Checkpoint 2026-12-21T18:39:25.850507+00:00. Verified 2,124 of 2,374 eligible submissions (89.47%) across 88 languages. All 536 sub-millisecond windows retain at least 256 measured rounds. This checkpoint includes recovered original Scratch, CP-SAT, JavaScript, R, Rust, C++, Haskell, C#, Odin, Scala, PHP, Gleam and PonieScript submissions as admitted by the verified timing ledger. The complete calculator submission passed the original case but exceeded the 900-second changed-input validation deadline; no duration was admitted for that case.

Checkpoint 2026-12-21T18:48:34.261354+00:00. Verified 2,125 of 2,374 eligible submissions (89.51%) across 88 languages. All 536 sub-millisecond windows retain at least 256 measured rounds. This checkpoint includes the recovered Mojo Day 10 submission and replaces six prior timing vectors that may have overlapped report aggregation. Both measurement and report aggregation use the same exclusive host lock. Original and replacement observations remain separately identifiable in the raw ledger.

Checkpoint 2026-12-21T18:56:24.521554+00:00. Verified 2,131 of 2,374 eligible submissions (89.76%) across 89 languages. All 539 sub-millisecond windows retain at least 256 measured rounds. This checkpoint includes the first validated Wolfram Language program executed with Mathics3, plus recovered Rust, Haskell and Klingon-filtered Perl entries. It explicitly identifies logic repairs, source completion, toolchain configuration and performance adaptations for reviewed source variants. The protocol and input validation are unchanged.

Checkpoint 2026-12-21T19:20:13.447675+00:00. Verified 2,138 of 2,374 eligible submissions (90.06%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint reaches 90 percent overall launch and resident coverage. Recovered submissions include separate original C square counters, original Odin graph orientation, a documented omitted Python graph embedding helper, Rust and Python repairs, and two original A-star maze solvers with declared equal-cost queue tie-break adaptations. Day 3 and Day 6 have reached 90 percent individually. Failed preparation attempts remain in the survey with their category and do not contribute timing values. All timings use the original frozen protocol and exact input validation.

Checkpoint 2026-12-21T19:32:49.950698+00:00. Verified 2,144 of 2,374 eligible submissions (90.31%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint adds the source-matched TypeScript maze solver, three C++ microwave solvers, a Kotlin solver using official Z3 Java/native bindings, and a declared SymPy linear-system adaptation. Day 5 has reached 90 percent individually. Separately validated isolated Zig compilation observations replace preparation-time estimates when available; artifact identity and source validation remain attached. The original timing protocol and precision checks remain in force.

Checkpoint 2026-12-21T19:44:49.257860+00:00. Verified 2,147 of 2,374 eligible submissions (90.44%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint retains corrected Day 7 Rust and Elixir observations from non-overlapping runs and completes the twelve separately validated isolated Zig compile measurements. It also includes any independently validated submissions admitted by the subsequent recovery passes. The original timing protocol and precision checks remain in force.

Checkpoint 2026-12-21T19:53:22.842753+00:00. Verified 2,149 of 2,374 eligible submissions (90.52%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint includes the recovered Swift/Z3 submission with compatible generated enum aliases and shared library paths, and the Python dense Gaussian solver with a declared zero-factor shortcut and numerical repair. Day 7 has now passed 90 percent of eligible submissions individually. All recovered programs must pass the strict original and changed-input checks. The original timing protocol and precision checks remain in force.

Checkpoint 2026-12-21T20:09:34.328971+00:00. Verified 2,152 of 2,374 eligible submissions (90.65%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint adds three Day 9 Python submissions whose original search and circuit-deduction work were recovered. The explicit adapter labels document incremental propagation, restored helper modules, and the native CPython recursion workaround. Each passed full original and changed-input qualification before timing. The original timing protocol and precision checks remain in force.

Checkpoint 2026-12-21T20:20:36.371671+00:00. Verified 2,155 of 2,374 eligible submissions (90.78%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint adds two independently validated Python submissions and the author’s alternate Kotlin circuit implementation. Day 9 has reached 90 percent coverage individually. For a source file used only in part, the LOC metric counts its documented used excerpt and retains the full archived source hash and line count. The original timing protocol and precision checks remain in force.

Checkpoint 2026-12-21T20:30:27.040595+00:00. Verified 2,159 of 2,374 eligible submissions (90.94%) across 89 languages. All 540 sub-millisecond windows retain at least 256 measured rounds. This checkpoint adds four Day 10 implementations in C++, Kotlin, Python and Perl. Their actual source-matched adapters retain the submitted search approaches and document the stronger admissible bound, ordinary static distance-grid helper, original BFS-heuristic path, or queue deduplication changes. All four passed both frozen workloads. The original timing protocol and precision checks remain in force.
