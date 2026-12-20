# Day 7 short-text measurements on Apple M1

**The compact write loop saved 6.35–6.98 µs of resident time in all four comparisons.** We rejected the change to the empty-slot representation. It made all four resident comparisons slower. Combining both changes gave less benefit than the compact loop alone. These compare Mech builds. The [345/352 result against peer submissions](../bounds/README.md) remains separate.

[Fixed plan](https://github.com/mech-lang/advent-of-code/blob/9437afbd187ffbb199ff0b3e1ff74ae85a4e3067/concise/word-index/stages-seven/PLAN.md) · [All 24 simultaneous intervals](comparison.csv) · [32,896 process records](paired/samples.ndjson.gz) · [Probe readings](raw.csv.gz)

## Why this change

On an instrumented copy of the unchanged application, the [profile](summary.csv) showed a median 172.21 µs between the EOF read and the first output write for the original input. The gap before extracting the first text column was 50.75 µs. Constructing a distinct key row took 27.15 µs, the first equality broadcast took 14.71 µs, and the matrix solve took 23.38 µs. For the changed input the corresponding figures were 172.54, 50.67, 27.13, 14.83 and 23.50 µs. Gaps include uninstrumented calls. Timing a copy changes its layout and adds overhead. The four ordinary binaries below use no probes.

When extracting distinct short UTF-8 keys, a small direct-mapped cache rejects exact repeats before sorting. A collision can let more duplicates through. The final comparison and sort still enforce exact distinctness. The compact prototype writes the candidate key to the next position and advances on a cache miss. The alternate slot encoding tests a separate index used by equality broadcasts. The [builder](variants7.py) shows both changes and reproduces the baseline executable exactly.

| Input | Compact launch | Compact resident | Slots resident | Both resident |
|---|---:|---:|---:|---:|
| Original | 0.9981× | 0.9686× | 1.0200× | 0.9900× |
| Changed | 0.9967× | 0.9715× | 1.0227× | 0.9937× |
| A | 0.9961× | 0.9693× | 1.0270× | 0.9958× |
| B | 0.9973× | 0.9712× | 1.0222× | 0.9943× |

Each ratio is the median of candidate time divided by baseline time in 1,024 scored pairs. Four additional warmups per case are preserved. A and B are familiar inputs. Three of the compact launch intervals were below parity and the original was inconclusive. The slots launch on the changed input regressed. All seven other launch intervals were inconclusive. All four combined resident intervals cleared parity, with one upper bound at 0.999816. The compact prototype initializes all reserved positions before compression. Extra writes on repeated inputs are a risk to evaluate independently before shipping. No production source changed in this study.

## Replay

Use Python 3.14.6 with assertions enabled in the Advent checkout. Verify the archives without the private applications or inputs.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/stages-seven"
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered:$P"
V=$(mktemp -d /private/tmp/short-text.XXXXXXXX)
(cd "$P" && shasum -a 256 -c PLAN.sha256 && shasum -a 256 -c SHA256SUMS)
python3 -BP "$P/check.py" > "$V/comparison.csv"
cmp "$V/comparison.csv" "$P/comparison.csv"
~~~

For fresh diagnostics use the Apple M1 with the [same release](../bounds/REPLAY.md). APPS is the checked build directory, HOST its Cargo thin-runtime directory with the sibling prebuilt objects, TRIAL the restored trial and PRIVATE the original private input root. The probe uses Homebrew LLVM objcopy. The host build uses nightly-2026-03-03.

~~~sh
python3 -BP "$P/probe.py" build "$APPS" "$HOST" "$V/probe"
python3 -BP "$P/probe.py" run "$V/probe" "$PRIVATE/daily" > "$V/probe/raw.csv"
gzip -nc "$V/probe/raw.csv" > "$V/probe/raw.csv.gz"
python3 -BP "$P/probe.py" report "$V/probe" > "$V/profile.csv"
python3 -BP "$P/variants7.py" "$APPS" "$HOST" "$V/build"
python3 -BP "$P/check.py" "$V/build" "$PRIVATE/daily" > "$V/controls.json"
cmp "$P/controls.json" "$V/controls.json"
python3 -BP "$Q/dispatch/tools/build_pilot.py" "$V/paired" "$V/build" "$TRIAL" "$PRIVATE" 7 base compact slots both
~~~

Keep the new run separate. The run ID and the timings will change. The private files are never included in the published artifacts.
