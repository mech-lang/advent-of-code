# Direct text output on the Apple M1

The [runtime change](https://github.com/mech-lang/mech/commit/8dc4ecfcb6b6789df5086b28154b87fff9f6b647) reduced Day 8 launch time by **7–13 µs** relative to the [frame build](../frame/README.md). The resident comparison was inconclusive on all four inputs. The last [scored comparison against other languages](../startup/README.md) remains at **334/352**, with 18 unresolved. These development visits compared Mech builds only.

## Which binaries changed

The [new compiler](textout/builds.json) emits the same twelve Cranelift application objects as the frame build. Eleven executables are byte-identical to that baseline. The remaining executable uses the same direct text host as a separate [string replacement program](transform.mec). The host receives a line directly from the application. The small-buffer implementation now resolves heap routines only on demand, keeps growth on a separate path and uses the common release optimization setting. A local copy can take the halfword and byte path immediately when the length is smaller than a four-byte word. The output ABI selects that strategy at build time.

The [application sources](../../footprint.csv), Mech libraries and application-code generator changed by zero lines. The [compiler build script and runtime templates](textout/lines.tsv) changed by +1/−3 and +26/−12 lines respectively. The Day 8 executable grew from 83,240 to 99,608 bytes. All trial scripts in this directory run outside the application.

## Day 8 measurements

The table uses the median of matched differences and the median of matched ratios from `tail8`, comparing `tail` with `base`. The final linked executable, application object and host must match the measured candidate byte for byte. The verifier rejects an attempt to transfer credit to a different build. No extra timing visit was made for the final relink.

| Known input | Launch change | New / old launch | Upper bound | Resident change |
|---|---:|---:|---:|---:|
| Original | −13.02 µs | 0.99431 | 0.99883 | +0.042 µs |
| Changed | −10.71 µs | 0.99540 | 0.99936 | 0.000 µs |
| Reserved A | −7.25 µs | 0.99683 | 0.99990 | 0.000 µs |
| Reserved B | −10.19 µs | 0.99536 | 0.99860 | 0.000 µs |

[All 80 paired comparisons](comparisons.csv) use a single correction over this development set. Each comparison includes 1,024 paired measurements per input and window, combining both launch orders. Four warmups per visit remain in the archive. The earlier `release8` used two builds. All eight intervals include one under this correction. The three-build `tail8` repeated that contrast and added the short-copy variant. Both candidates improved launch time against the baseline on all four inputs. No isolated effect of the added branch was resolved on this application.

The workload was already known. Shared M1, macOS 26B131, one timing job at a time. Background services, status reads, editing and evidence checks ran during parts of the series. The intervals do not account for choosing a candidate after looking at several development screens.

## Rejected versions and why

* **Large text slowdown.** The first [direct version](direct/builds.json) passed [28 text and error checks per executable](transform.txt). Yet [ordinary replacement on 500,003 bytes](transform-summary.txt) took 6.92% longer. The [factor comparison](text-arms/summary.txt) reproduced the problem with local copies alone (+6.59%). Delaying allocator lookup by itself helped. The [copy alternatives](moves/summary.txt) used a single application object. The sub-word path (`quad`) reduced this time by 2.04% relative to the baseline, with a corrected interval of 0.97615–0.98329. At 256, 16,384 and 65,536 bytes the intervals included parity. This command measures process launch through exit, including I/O, over 128 pairs per size after four warmups. Each diagnostic uses its own comparison family.
* **Queued-output slowdown.** Applying the short-copy branch across all inline hosts changed seven Advent executables. [That build](tail/builds.json) increased resident time on all four inputs on Day 3 by 0.35–0.68%, on all four on Day 4 by 0.91–1.06%, and on the original input on Day 11 by 0.65%. The revised implementation leaves queued hosts unchanged. Day 11 shows why separate medians are sensitive to drift. The original resident marginal medians were 68.40 and 93.50 µs. The median paired difference was 0.50 µs. All rows are retained.
* **Numeric output.** A [6,500-observation launch screen](screens/digits.txt) compared reverse queue filling and a numeric-only output ABI with and without outlining a sort comparator. None established a launch improvement on Days 1 or 2. A shell variable error interrupted the command after data collection. We kept the completed sample file and ran the summary separately.

## Checks

The selected release passed [736 repository cases](textout/checks.txt), [811 reviewer cases](textout/additional.txt), and [48 exact-output checks](textout/private.csv). The independent text program exercised empty input, UTF-8 split across reads, invalid bytes, spills and a closed output pipe. Each of three production objects passed [131,976 guarded calls](textout-guard.txt). The [replay instructions](REPLAY.md) cover all builds, the diagnostics and the paired experiments. Raw solver input and third-party code remain private.
