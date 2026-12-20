# Width screening before distinct key extraction

**Rejected.** The width check did not remove the extra page on the 4,096-row workload ending with a wide string. This version used 161 pages, the release used 160 and the spare-only control used 161. On that same comparison at 65,536 rows the interval included parity. Compared directly with spare, the width check increased peak RSS on six short-key cases. No production code changed.

The growth of peak process RSS cannot be assigned to a single vector using these measurements. This version checks all stored cell widths first and skips the packed-key vector if any cell is too long. Avoiding that temporary allocation did not lower overall peak RSS on either wide workload. For the public 65,536-row mixed input, the candidate took 0.9768× the control time. The other nine public timing comparisons were inconclusive.

| Input | Resident time relative to release | Median saving |
|---|---:|---:|
| Original | 0.9723× | 6.17 µs |
| Changed | 0.9704× | 6.67 µs |
| A | 0.9698× | 6.81 µs |
| B | 0.9722× | 6.27 µs |

All four Day 7 resident intervals excluded parity and all four launch intervals included parity. The [full comparison with peers](../bounds/README.md) stays separate. All 1,305 public checks and 12 private input controls passed. This reused the seed and both control builds from the [initial study](../text-keys/README.md). The test programs and the Day 7 solver were unchanged.

[Published decision](https://github.com/mech-lang/advent-of-code/blob/ad63d930035a9dbcbccf703a6a0e123593ae2267/concise/word-index/text-width/PLAN.md) · [Public estimates](summary.csv) · [Increment over spare](added.csv) · [Day 7 estimates](comparison.csv) · [3,060 public processes](times.csv) · [24,672 Day 7 processes](paired/samples.ndjson.gz)
## Reproduce

Use Python 3.14.6 and the Advent repository root.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/text-width"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered:$Q/stages-seven"
V=$(mktemp -d /private/tmp/text-width.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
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
for f in base spare width
do
  cmp "$P/$f.json" "$V/arms/$f.json"
done
python3 -B "$P/extent.py" test "$V/arms" > "$V/arms/cases.csv"
cmp "$V/arms/cases.csv" "$P/cases.csv"
python3 -B "$P/extent.py" prep "$V/arms" "$PRIVATE/daily" > "$V/controls.json"
cmp "$V/controls.json" "$P/controls.json"
python3 -B "$P/extent.py" run "$V/arms" > "$V/arms/times.csv"
python3 -B "$P/extent.py" report "$V/arms"
python3 -B "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V/arms" "$TRIAL" "$PRIVATE" 7 base spare width
~~~
