# Exact capacity for sorted text spans

**Rejected for release.** Against the [current production runtime](../bounds/README.md), the combination improved all four Day 7 resident timings and passed the public time and peak memory conditions. Against the spare-only control, three memory regressions failed the independent [incremental requirement](https://github.com/mech-lang/advent-of-code/blob/d82c99943f8a44466fb637b8497fd944d940caa2/concise/word-index/text-capacity/PLAN.md). No production source or score changed.

| Familiar input | Day 7 launch, new / base | Day 7 resident, new / base | Paired resident saving |
|---|---:|---:|---:|
| Original | 0.9985× | 0.9684× | 7.06 µs |
| Changed | 0.9963× | 0.9664× | 7.54 µs |
| A | 0.9965× | 0.9650× | 7.83 µs |
| B | 0.9974× | 0.9672× | 7.33 µs |

The original launch comparison was inconclusive. The other three launch upper bounds were below parity before rounding. The public 65,536-row mixed test took 0.9789× the baseline time. Other public time intervals included parity.

The spare-only version again used 161 pages for 4,096 keys ending in a wide string. Reserving the temporary span array from the total stored row count brought this to 159 pages, one below the release. Comparing the two candidates directly also found increases of 2 pages on 4,096 unique keys, 3 pages on 4,096 mixed keys and 1 page on 65,536 mixed keys. A page is 16 KiB. The new reservation is inside the wide-key fallback. The three increases occurred on inputs confined to the short-key path. Peak process RSS includes code and other allocations. This evidence cannot identify the individual page owners.

[Public estimates](summary.csv) · [Incremental estimates](added.csv) · [3,060 process observations](times.csv) · [Day 7 estimates](comparison.csv) · [24,672 process observations](paired/samples.ndjson.gz) · [All 1,305 answer checks](cases.csv)

## Retained failures

The first attempt linked all binaries and stopped while looking up the new variant as a previous control. The [first 12 image digests](first-links.txt) match the separate rebuild. That attempt produced no timing data. The [original incremental report](contrast.py) later stopped after emitting the [header](rejected-header.csv). It used the entire workload tuple as its lookup key. The [correction](recount.py) unpacks the key and ignores its associated payload. The schedules, raw records, pairing, thresholds and family sizes remain exactly as specified. No timing was repeated.

## Reproduce

Use Python 3.14.6 and the Advent repository root.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/text-capacity"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered:$Q/stages-seven"
V=$(mktemp -d /private/tmp/text-capacity.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
head -12 "$P/first-links.txt" | cmp - "$P/links.txt"
python3 -B "$P/extent.py" check "$P"
python3 -B "$P/extent.py" verify "$P"
python3 -B "$P/extent.py" report "$P" > "$V/summary.csv"
python3 -B "$P/extent.py" private > "$V/comparison.csv"
python3 -B "$P/recount.py" > "$V/added.csv"
for f in summary comparison added
do
  cmp "$V/$f.csv" "$P/$f.csv"
done
~~~

Use the private build and data paths described in the [first memory comparison](../text-keys/README.md) to start a separate replay. Preserve the original seed.

~~~sh
python3 -B "$P/extent.py" build "$V/arms" "$MECH" "$NEW" "$T/day-07/run.mcfg" "$HOST" "$APPS"
cp "$P/seed.txt" "$V/arms/"
for f in base spare reserve
do
  cmp "$P/$f.json" "$V/arms/$f.json"
done
python3 -B "$P/extent.py" test "$V/arms" > "$V/arms/cases.csv"
cmp "$V/arms/cases.csv" "$P/cases.csv"
python3 -B "$P/extent.py" prep "$V/arms" "$PRIVATE/daily" > "$V/controls.json"
cmp "$V/controls.json" "$P/controls.json"
python3 -B "$P/extent.py" run "$V/arms" > "$V/arms/times.csv"
python3 -B "$P/extent.py" report "$V/arms"
python3 -B "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V/arms" "$TRIAL" "$PRIVATE" 7 base spare reserve
~~~
