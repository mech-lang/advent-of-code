# Text joins from indexed selections on the Apple M1

The [order-separated comparison with other programs](../field/TABLES.md) remains at 339/352. This follow-up compares Mech compiler `79b3f923cba6ab5f1863f4a92e546376506ffe8b` with `455c95774795e5007ac629c3270239412be06dde`. The [12 application sources](builds.json), dependencies, configuration and 424 nonblank lines of Mech are unchanged. No workload or sample was added to the peer results.

## What changed

A join can form a temporary string and copy it into another string before publication. The compiler previously assigned it different storage depending on whether it happened to be the last named variable. On the previous release, the [direct](../cuts/direct.mec) and [equivalent](../cuts/tiers.mec) forms produced different application objects. They now produce identical objects. A named binding alone can stay private. A return, an effect or an unsupported use through any alias prevents local storage.

Independent lookups can now be grouped when the destination grows beyond a stack buffer. Each group must validate before writing. If the owned destination fills, the compiler reuses the scalar growth operation with the initialized prefix, reloads the pointer and checks available space. An incomplete group resumes checked scalar execution. Unicode still uses grapheme selection.

The [compiler and test diff counts](lines.tsv) include whitespace. The changes add 46 compiler lines and remove 20, add six runtime lines and add 81 test lines. The Mech standard library and application sources have zero changes.

## What failed

The [earlier scheduling experiment](../cuts/README.md) improved a small part of Day 8. We tested the same scheduling idea on a separate program that maps integer ranks into a supplied alphabet. The [instrumented results](screen/profile-summary.csv) show that separating lookups into blocks made three short ASCII cases 4.8–5.9% slower than ordinary grouping. We left that experiment out. Simply choosing the grouped storage path made the 65- and 512-byte cases 1.34% and 1.18% slower than direct execution. This motivated supporting groups during buffer growth.

The [first candidate](attempt/controls/errors.json) then reported a missing destination buffer for an out-of-range position. The baseline already did this on four short cases in the alias form. The candidate showed the error for both spellings, with eight failures in 662 candidate executions. The invalid requests exited unsuccessfully and emitted no answer. The [original partial record](attempt/controls/partial.csv) stops before the first mismatch. We saved this attempt and collected all cases again with the same binaries.

We corrected the runtime to reject an impossible position before it accesses a destination handle. Local storage uses no handle. A valid grapheme position cannot exceed the byte count, and zero is invalid. The [regression test on the first candidate](attempt/error-regression.txt) failed as expected.


## Corrected build

Both source spellings passed all 331 cases including checked overflow, Unicode, the empty range, invalid positions, buffer boundaries and 65,537 output bytes. The [four remaining mismatches](controls/errors.json) belong to the baseline only. The [verifier](verify.py) records the exact earlier failures separately and rejects any discrepancy in the corrected compiler. [Negative tests](test_evidence.py) reintroduce a wrong error, change an answer, substitute an executable hash and drop an observation.

* [Eleven public build tests](green.log) passed with the rebuilt release CLI. The first candidate had also passed the original less precise error checks.
* [736 repository checks](checks.txt), [811 independent checks](additional.txt) and [48 private-input comparisons](private.csv) passed. These collections can overlap.
* The [prebuilt hosts](hosts.json) changed with the runtime correction. Comparing the [linked images](builds.json) to the [previous version](../first/builds.json) shows byte changes only for Day 8. The corrected and [rejected](attempt/builds.json) application objects match for all 12 days. Only the corrected candidate entered timing.

## Performance on an independent program

Against the old direct spelling, the corrected compiler reduced the [time from EOF to first write](release/profile-summary.csv) to 0.188×, 0.250× and 0.192× on the three short ASCII cases. Against the equivalent named spelling, none of those three gains cleared the adjusted test. This is primarily a fix for sensitivity to naming.

The 65-byte case improved to 0.985× the old direct time. **The 512-byte case regressed** to 1.058× the prior direct build and 1.053× the prior named build. The median paired differences were +771 ns and +709 ns. Unicode was inconclusive. No part of this diagnostic changes the peer score.

## Measurement boundaries

All eight intervals include parity. The launch ratios range from 0.99575 to 0.99929 and resident ratios from 1.00000 to 1.00636. These differences do not establish an end-to-end change.

The [release comparison](comparisons.csv) measures Day 8 on four known inputs. It uses 1,024 pairs per input and window, plus four warmup pairs. Launch covers startup through exit. Resident starts with the rest of the input after a single untimed readiness byte and stops at the read completing the exact result. The paired intervals account for these eight development comparisons with orders combined. They do not establish performance against other languages or resolve any order-specific comparison.

The independent classifier uses 384 scored observations and four warmups per build and input. Each round compares the same generated inputs, alternating order inside adjacent pairs. The [first](screen/profile.csv) and [second](release/profile.csv) studies instrument the time from end of input to the first write. Each panel accounts for 18 paired comparisons. This interval excludes any computation before EOF, process launch and output delivery.

We also [relinked six applications](layout/summary.csv) using three alternative section orders and a control. In 6,240 process observations including warmups, no alternative produced a clear improvement across the 18 comparisons after adjustment. The order that placed the entry first left the Day 8 executable byte-identical. We made no linker change.

All measurements used one shared Apple M1. Background programs could run. The paired run started after a compiler activity check. A subsequent process listing showed an unrelated Cargo job started during the paired run. We retained all observations. The comparisons cannot separate small effects from system noise. The build ran out of space at the linker once. We retained the preexisting measurement archives, removed four verified duplicate scratch copies and relinked without changing source or flags. [Reproduction steps](REPLAY.md) · [Process records](paired/samples.ndjson.gz)
