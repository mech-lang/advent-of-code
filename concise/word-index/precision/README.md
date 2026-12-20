# Interrupted eight-panel Advent replication

**No combined score.** The last complete [352-comparison study](../bounds/TIMINGS.md) remains at **345 clear wins, seven inconclusive comparisons and zero clear losses**. This follow-up used exactly the same programs, four familiar inputs per day and Apple M1. No compiler, runtime, library or solution changed. The only planned change to sampling was a larger fixed number of pairs with fresh random permutations.

At 12:44:29 UTC on December 20 the collector ran out of space while writing a record in the eighth panel. The [published plan](https://github.com/mech-lang/advent-of-code/blob/89a41f73306bcf9edef762a28a09c28f07368e30/concise/word-index/precision/PLAN.md) requires all eight panels. It prohibits repeating a failed panel under this plan. The first seven stand as individual diagnostics. None can substitute for the missing evidence.

## What can be verified

All 2,176 preflight checks passed. There are 4,284,655 complete process records of 4,526,080 planned, including 66,096 warmups. The audit checks the order, sign and count of answers through the exact output digest, the executable and tool bindings, the sample seals, the positive durations and the event order. It recomputes the intervals from the physical record order for each complete panel. It does not recover the 241,425 unrecorded observations.

| Panel | Verified records | Launch wins | Resident wins | Clear wins | Inconclusive | Clear losses |
|---|---:|---:|---:|---:|---:|---:|
| [1](p01/results/by-order.csv) | 565,760 | 158 | 176 | 334 | 18 | 0 |
| [2](p02/results/by-order.csv) | 565,760 | 157 | 176 | 333 | 19 | 0 |
| [3](p03/results/by-order.csv) | 565,760 | 161 | 176 | 337 | 15 | 0 |
| [4](p04/results/by-order.csv) | 565,760 | 163 | 176 | 339 | 13 | 0 |
| [5](p05/results/by-order.csv) | 565,760 | 161 | 175 | 336 | 16 | 0 |
| [6](p06/results/by-order.csv) | 565,760 | 165 | 171 | 336 | 16 | 0 |
| [7](p07/results/by-order.csv) | 565,760 | 163 | 172 | 335 | 17 | 0 |
| [8](p08/run.log) | 324,335 | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |

Mech had the lower median paired time in every comparison in each complete panel. The failed uncertainty checks were concentrated in launches on Days 1, 2, 5 and 8. Resident checks also left one Day 7 comparison open in panel 5 and nine comparisons on Days 2 and 8 across panels 6 and 7. [Recorded machine activity](overlap.txt) includes concurrent work and disk cleanup. The preflight checked for other jobs between panels. This was a shared workstation, and the activity log is incomplete. Differences from earlier results do not establish a change in the speed of these unchanged programs.

[Per-panel counts](observed.csv) · [Independent check output](interruption.txt) · [Exact precommitted protocol](PLAN.md) · [Original complete timing list](../bounds/TIMINGS.md)

## Failure boundary

The [partial stream](p08/results/partial.ndjson.gz) contains 18 complete visits and 6,095 records of `04-blind-b`. Its final record is round 85, Day 12, resident, position 1, `p33`. The next expected event is round 85, Day 5, resident, position 0, `p15`. No duration is imputed. A write failure does not identify a solver failure. The [log](p08/run.log) substitutes placeholders for local paths. The complete raw byte stream before lossless compression is 77,201,296 bytes with SHA-256 `6bf33d1609dc582e520535e8556a42a0b0ea5e6e1c39a7276edac85c7ab51bb6`.

The ordinary verifier requires every scheduled event. It cannot accept these files as a completed study. To verify only the evidence actually saved, run from the Advent repository with Python 3.14.6 and assertions enabled.

~~~sh
set -eu
ROOT=$(mktemp -d)
Q="$PWD/concise/word-index"
P="$Q/precision"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_precision.py" -v
python3 -B "$P/interruption.py" > "$ROOT/check.txt"
cmp "$ROOT/check.txt" "$P/interruption.txt"
~~~

The [original instructions](REPLAY.md) describe a complete run. A future attempt would need a new experiment with separate schedules, storage reserved before collection and all failures retained. No partial data here should be carried into a later score.
