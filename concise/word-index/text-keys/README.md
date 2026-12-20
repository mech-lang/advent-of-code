# Time and memory of distinct UTF-8 extraction

**Neither candidate passes the [precommitted rule](https://github.com/mech-lang/advent-of-code/blob/6e70afe19a489e2822aa551717571a492af2a694/concise/word-index/text-keys/PLAN.md).** Both reduced Day 7 resident time and both had measurable memory regressions. The [comparison with other submissions](../bounds/README.md) uses the unchanged release.

| New runtime behavior | Day 7 resident | Day 7 launch | Public time | Public peak RSS |
|---|---|---|---|---|
| Initialize the entire buffer first | 4 faster | 4 open | 1 faster, 9 open | 6 larger, 4 open |
| Write only the next spare element | 4 faster | 4 open | 1 faster, 9 open | 7 smaller, 1 larger, 2 open |

On 65,536 identical keys the first version touched an additional 32 pages, raising median peak RSS from 450 to 482 pages. The spare version used 448 pages. With 4,096 keys and a final wide string, the spare version used 161 pages instead of 160. The isolated one-page increase matters under this protocol even though it is only 0.625%. We cannot attribute it to a particular allocation from peak RSS alone.

In both versions the only clear public time gain was on the 65,536-row mixed input. The initialized buffer took 0.9778× the control and the spare buffer took 0.9748×. The latter reduced Day 7 resident time by 6.48–7.46 µs across the four familiar inputs. The timings include all 3,060 public processes and all 24,672 private-input executions. Each comparison uses 96 public or 1,024 Day 7 scored pairs. The declared families cover 40 public and 16 Day 7 comparisons.

[Time and peak RSS](summary.csv) · [Raw public data](times.csv) · [Day 7 comparisons](comparison.csv) · [Day 7 raw records](paired/samples.ndjson.gz) · [Source for both experiments](link.py)

All 1,305 independent checks on [tag-set](tag-set.mec), [labels](labels.mec) and [census](census.mec) passed, including invalid UTF-8, cache collisions, embedded zeros, duplicate labels and long keys. The [seed](seed.txt) was generated after the builds. All 12 private input controls passed. The control and first prototype reproduced the previous [Day 7 images](../stages-seven/controls.json). No production runtime, compiler, library or submission changed.

## Replay

Use Python 3.14.6 with assertions enabled, from the Advent checkout.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/text-keys"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered:$Q/stages-seven"
V=$(mktemp -d /private/tmp/text-keys.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
python3 -B "$P/program_check.py" check "$P"
python3 -B "$P/bench.py" report "$P" > "$V/summary.csv"
python3 -B "$P/day.py" > "$V/comparison.csv"
cmp "$V/summary.csv" "$P/summary.csv"
cmp "$V/comparison.csv" "$P/comparison.csv"
~~~

For a new development comparison use the [same compiler and private files](../bounds/REPLAY.md). APPS is the release build, HOST its prebuilt thin-runtime workspace and NEW the Mech checkout. Use a new directory on the M1. Keep the exact same seed for replay. The compiler-built programs must match their recorded objects and the baseline relinks must match byte for byte.

~~~sh
python3 -B "$P/link.py" "$V/arms" "$MECH" "$NEW" "$T/day-07/run.mcfg" "$HOST" "$APPS"
cp "$P/seed.txt" "$V/arms/"
for f in base compact spare
do
  cmp "$P/$f.json" "$V/arms/$f.json"
done
python3 -B "$P/program_check.py" test "$V/arms" > "$V/arms/cases.csv"
cmp "$V/arms/cases.csv" "$P/cases.csv"
python3 -B "$P/day.py" "$V/arms" "$PRIVATE/daily" > "$V/controls.json"
cmp "$V/controls.json" "$P/controls.json"
python3 -B "$P/bench.py" run "$V/arms" > "$V/arms/times.csv"
python3 -B "$P/bench.py" report "$V/arms"
python3 -B "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V/arms" "$TRIAL" "$PRIVATE" 7 base compact spare
~~~
