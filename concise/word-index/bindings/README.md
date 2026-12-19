# Resolving Darwin I/O at process entry

**Keep the original host.** No variant cleared the improvement test. One made resident execution on Day 4 slower. The other 47 intervals included parity. The [Advent comparison](../field/TABLES.md) remains at 339/352.

On December 19, 2026 the M1 ran six unchanged application objects with five host versions. The [test plan](PLAN.md) and [build identities](images.json) were committed at `f2780d78fa2d7d5471d31a7d9ae1f087ae43e2a8` before timing. The candidate binds the error accessor before read or write so a dynamic lookup cannot change the observed error after a failed call. Resolving the function once still permits querying errno on the calling thread. The last configuration reduces the number of imported symbols on Days 1, 2 and 8 from five to one.

| Host modification | Day 1 launch | Day 2 launch | Day 8 launch |
|---|---:|---:|---:|
| Store direct functions in invocation | −6.29 µs | +0.69 µs | +11.79 µs |
| Also look up the error accessor | −1.44 µs | +0.98 µs | −12.85 µs |
| Also look up read and write | −13.19 µs | +9.25 µs | −11.63 µs |
| Also look up signal setup | −3.25 µs | −3.73 µs | −7.77 µs |

Each value is the median paired change from the original host. These point estimates come from 256 paired rounds per window, including both launch positions. On Day 4 the last configuration took 1.0119× the original resident time, interval [1.0039, 1.0200]. [All 48 comparisons](comparisons.csv) use simultaneous sign intervals and cover the other three programs using these host types. The [15,600 observations](samples.ndjson.gz) retain four warmups per cell.

All [270 checks](checks.csv) passed, including 120 input and answer checks and 150 error controls. [Replay tests](test_evidence.py) cover program substitution, altered error behavior, a changed protocol, broken sample seals and zero time. The [prototype generator](prototype.py) is diagnostic only. It adds zero lines to the shipping runtime, compiler, shared libraries and submitted solutions.

## Reproduce the report

From the Advent repository root with Python 3.14 and assertions enabled, run

~~~sh
set -eu
Q="$PWD/concise/word-index"
P="$Q/bindings"
export PYTHONPATH="$Q/stages:$Q/dispatch/tools:$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
V=$(mktemp -d /private/tmp/bindings.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_evidence.py"
python3 -B "$P/verify.py" > "$V/replay.csv"
cmp "$P/comparisons.csv" "$V/replay.csv"
~~~

## Repeat the development run

Use the M1 toolchain, build, private input directories and collector from [the prior study](../records/REPLAY.md). APPS is the scanned build folder. HOST is its matching prebuilt thin-runtime source folder, with the compiled host objects in its parent. No private source or data is required for the archived replay above. The comparison checks input, complete output and executable identities. The [schedule](plan.json) uses a single fresh ID and both windows from the original collector. Keep every timing from the new run in its own directory.

~~~sh
cd "$V"
python3 -B "$P/prototype.py" "$APPS" "$HOST" . > links.txt
python3 -B "$P/screen.py" prepare . "$TRIAL" "$PRIVATE" trial
cp trial/images.json trial/run/plan.json trial/pin .
cmp images.json "$P/images.json"
python3 -B "$P/checks.py" . "$PRIVATE/daily" > checks.csv
cmp checks.csv "$P/checks.csv"
# Wait until no other compiler or linker jobs are active.
python3 -B "$P/screen.py" collect trial
gzip -nc trial/samples.ndjson > samples.ndjson.gz
python3 -B "$P/screen.py" report . > fresh.csv
~~~

Fresh timing values vary. Comparing a dynamically resolved symbol with a directly linked one includes layout and code-generation effects. This experiment supplies no adjustments to launch or resident measurements.
