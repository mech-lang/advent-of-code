# One-shot host lifetime experiment

December 19, 2026 on the Apple M1. This is a development experiment with three versions of the same Mech programs. It does not decide any comparisons against other submissions.

* The field control is compiler `4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445` and the exact binaries in [field](../field/builds.json).
* The previous compiler is `0d2ca63c1192fdfd43a9b8713b89590930e4a6fd` with the binaries in [records](../records/builds.json).
* The candidate adds only [this change](source.patch) to the previous compiler. On process exit the one-shot host already retires its buffers together. Apply that policy after native errors as well. Return an owned diagnostic for the caller to print. The reusable host, worker contexts, computation, checked error paths and measured programs must stay unchanged.

## Admission

* Compare application objects, source, output slots, capability settings and compiler records across the twelve builds. Require byte-identical application objects between the previous and candidate compilers. Keep all differences in linked images.
* Run the repository checks, additional generated cases, retained private inputs and the CLI integration tests for the thin host. Preserve all failures.
* Reuse the public [14-program transition suite](../records/programs.py). On both the previous and candidate builds require all 200 cases per program to match status, stdout and stderr. Separately supply an unreadable input descriptor, an unwritable output descriptor and an output pipe whose read end has closed. Require exit status 1 and the exact system diagnostic on stderr.
* Check for active compiler processes before timing. The M1 is a shared machine. Keep the archive of the release build and checks separate from all new measurements.

## Measurements

Use the [signal controls](signal_replay.py) and the unmodified [measurement code](../records/measure.py). Keep the nine size and line width combinations, regular-file launch through exit, Darwin high-water RSS, 128 scored pairs and four warmup pairs per case, fixed balanced order and sign intervals over 18 comparisons. Recheck the 1,024-symbol single-line regression. The original arena and streaming comparison remains a separate study.

For Days 1, 2 and 8 use the existing [collector](../dispatch/tools/build_pilot.py) in that sequence. Keep every arm in the same round. Pass the field release as the base arm, previous as `scanned` and candidate as `terminal`. Use the four retained workloads, both windows and four warmups followed by 1,024 scored rounds per input and window. Use the pinned private input, executable, plan, result and protocol checks. Preserve every raw event, including warmups. Compare the candidate to each older version separately with one family of 48 paired intervals, using the [existing correction](../../balanced_report.py). Include ties. Report the windows separately. Use the other nine days for correctness and code size only in this development study.

The control against the previous build isolates the lifetime change. The field control also includes the intervening compiler changes. The earlier diagnostic links established binary sizes before this plan. Those links do not supply any timing observations.
