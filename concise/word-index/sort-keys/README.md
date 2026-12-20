# Stable sort keys on Apple M1

The [general compiler change](https://github.com/mech-lang/mech/commit/6a4960b285771b0b513d89336c6211eac92572c7) improved launch time in 5 of 9 public station log tests. All 9 used less peak RSS. **All 8 Day 1 comparisons with the previous compiler were inconclusive.** The [release comparison against peers](../renewal/README.md) remains at 341/352.

## Proof

A stable sort uses the original position to resolve ties. An ascending key that is already strictly increasing in row order does the same thing. A descending key still needs its direction. Both resolve all remaining ties. After a proven distinct key, later keys do no work. Repeated keys also have no effect. The compiler follows aliases, unsigned ranges, ordered sets, permutations and injective gathers. It leaves unknown order intact. All producers, bounds and table column checks still run.

[Source patch](source.patch) · [LOC](lines.tsv) · [Plan fixed before timing](https://github.com/mech-lang/advent-of-code/commit/cdb93b70771a4fa2f858572471f60e133dd7235e) · [Reproduction](REPLAY.md)

The compiler added 90 physical lines and tests added 162, including blank lines. No runtime, library or Advent source changed. Only Day 1 changed application object and executable. All 12 host identities match [the previous release](../vector/builds.json).

## Verification

The isolated proof tests [passed](units-light.txt), including 62,937 comparisons over lists of up to three keys and every five-row tie pattern with three values. A separate Cargo invocation was [interrupted](interrupted.txt) during dependency compilation. [99 CLI tests](cli.txt), [736 repository cases](checks.txt), [811 audit cases](additional.txt) and [48 private cases](private.csv) passed. The [618 public checks](cases.csv) ran both compiler versions against exact independently derived streams and statuses. Errors are part of the test.

The unrelated [work queue](queues.mec) puts its variable-length column first. Reversing the first two declarations exposed a separate thin lowering issue for a fixed first extent. That form was outside this experiment. The [event](events.mec) and [station](serial.mec) examples project values through the resulting indices.

## Measurements on familiar inputs

[Public time and RSS](summary.csv) · [Raw public trials](times.csv) · [Day 1 intervals](comparisons.csv) · [All 16,448 Day 1 events](paired/samples.ndjson.gz)

The 127-row launch ratios all included parity. At 4,093 rows the two narrower spacings improved. All three spacings improved at 65,539 rows, with paired time ratios between 0.980 and 0.986. These times include process startup and output. The examples perform several independent sorts, so the effect need not predict the Day 1 program with one sort. The original Day 1 resident ratio was 0.991 with bounds 0.980–1.006. On the changed input it was 1.009 with bounds 0.995–1.023. The other inputs and both orders are retained. All comparisons are against the previous Mech build on one shared machine.
