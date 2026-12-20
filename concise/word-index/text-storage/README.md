# Reuse of short-key storage for row offsets

**Rejected.** On 65,536 unique short keys, the candidate reduced peak RSS by a paired median of 80 KiB relative to the shipped runtime. With one long key at the end it instead cost 224 KiB, a ratio of 1.0212×. Retaining the abandoned scratch vector for output allows it to stay live while the fallback sorts full string spans. Peak RSS alone cannot establish the cause of each extra page.

[Decision published before measurement](https://github.com/mech-lang/advent-of-code/blob/920f6d12822c161e4f94886012ff2ddea6d872c5/concise/word-index/text-storage/PLAN.md) · [Public estimates](summary.csv) · [Direct effect against spare](added.csv) · [Day 7 estimates](comparison.csv) · [Public readings](times.csv) · [Day 7 readings](paired/samples.ndjson.gz)

| Familiar Day 7 input | Resident ratio to release | Paired median saving |
|---|---:|---:|
| Original | 0.9667× | 7.58 µs |
| Changed | 0.9649× | 8.23 µs |
| A | 0.9637× | 8.13 µs |
| B | 0.9687× | 7.37 µs |

All four Day 7 resident intervals were below parity. All four launch results were inconclusive. Baseline launch medians on this shared machine varied from 2.615 to 3.648 ms. All measurements were retained. On the public 65,536-row mixed input the candidate took 0.9751× the control time. The other nine public time comparisons were inconclusive. Compared directly with spare, peak RSS decreased on both unique inputs, increased on seven other workloads and was inconclusive on the smaller wide workload.

The [source transformation](extent.py) changes scratch host copies only. It checks packed keys against the native index width, leaves a fallback for unrepresentable words and avoids overwriting unread keys. The three tested builds passed 1,305 public checks and 12 private controls. The 3,060 public processes and 24,672 private-input processes had fresh timings with the same seed and input data. The [full comparison with other programs](../bounds/README.md) stays at 345/352.

The public tag-set test includes an additional output cost. The release [materialized join](https://github.com/mech-lang/mech/blob/29094f7deecd7af8b98452b38b82bd245be01aba/src/cli/commands/templates/thin_flow.rs.in#L4940-L4953) calls [store_text](https://github.com/mech-lang/mech/blob/29094f7deecd7af8b98452b38b82bd245be01aba/src/cli/commands/templates/thin_flow.rs.in#L435-L439) for every separator and item, requesting exact capacity each time. The submitted Day 7 solver has no import for that join. It was unchanged in all tested builds. The public intervals describe the whole command and cannot isolate the cost of sorting.

## Reproduce

Use Python 3.14.6 and the Advent repository root.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/text-storage"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered:$Q/stages-seven"
V=$(mktemp -d /private/tmp/text-storage.XXXXXXXX)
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
for f in base spare storage
do
  cmp "$P/$f.json" "$V/arms/$f.json"
done
python3 -B "$P/extent.py" test "$V/arms" > "$V/arms/cases.csv"
cmp "$V/arms/cases.csv" "$P/cases.csv"
python3 -B "$P/extent.py" prep "$V/arms" "$PRIVATE/daily" > "$V/controls.json"
cmp "$V/controls.json" "$P/controls.json"
python3 -B "$P/extent.py" run "$V/arms" > "$V/arms/times.csv"
python3 -B "$P/extent.py" report "$V/arms"
python3 -B "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V/arms" "$TRIAL" "$PRIVATE" 7 base spare storage
~~~
