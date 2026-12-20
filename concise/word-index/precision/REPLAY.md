# Repeat the Advent analysis

Use Python 3.14.6 from the Advent root. No private inputs or programs are required to recount the published evidence. The plan checks run before collection. The remaining public commands apply once all eight panels and the reports have been published.

~~~sh
set -eu
umask 077
Q="$PWD/concise/word-index"
P="$Q/precision"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/precision.XXXXXXXX)
(cd "$P" && shasum -a 256 -c PLAN.sha256)
python3 -B "$P/test_precision.py" -v
python3 -B "$P/neighbors.py" "$Q/bounds" --reference > "$ROOT/slots.csv"
cmp "$ROOT/slots.csv" "$P/reference-slots.csv"
~~~

~~~sh
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/precision.py" check "$P"
python3 -B "$P/score.py" > "$ROOT/changes.csv"
cmp "$ROOT/changes.csv" "$P/changes.csv"
python3 -B "$P/timings.py" > "$ROOT/timings.csv"
cmp "$ROOT/timings.csv" "$P/timings.csv"
python3 -B "$P/timings.py" --markdown > "$ROOT/TIMINGS.md"
cmp "$ROOT/TIMINGS.md" "$P/TIMINGS.md"
python3 -B "$P/neighbors.py" "$P" > "$ROOT/new-slots.csv"
cmp "$ROOT/new-slots.csv" "$P/new-slots.csv"
python3 -B "$P/independent.py" > "$ROOT/recount.txt"
cmp "$ROOT/recount.txt" "$P/recount.txt"
~~~

## Collect a fresh, separately identified replication

Follow [the original instructions](../bounds/REPLAY.md) for the compiler, build, retained competitors, tools and private input tree. Keep the resulting `BUILT`, restored `TRIAL` and `PRIVATE` directories local. Preserve the published trial as-is. The new run has new IDs and seals, with the same event seeds, case hashes, executable images, timing boundaries and protocol.

~~~sh
W="$ROOT/experiment"
python3 -B "$P/precision.py" stage "$W" --build "$BUILT" --trial "$TRIAL" --private "$PRIVATE"
ARCHIVE="$ROOT/new-pins"
for p in p01 p02 p03 p04 p05 p06 p07 p08
do
    mkdir -p "$ARCHIVE/$p/results"
    for f in id.json schedule.json builds.json checks.txt
    do
        cp "$W/$p/results/$f" "$ARCHIVE/$p/results/$f"
    done
done
python3 -B "$P/precision.py" pins "$W" --archive "$ARCHIVE"
~~~

Save the new plan and checksums before collecting. Check for competing jobs and sufficient space before each panel. Use the same M1, OS and shared cache with `sandbox-exec` available. Each collection leaves a lossless copy of the raw observations, including warmups. The collector verifies decompression against the original bytes before deleting the redundant uncompressed scratch copy.

~~~sh
for p in p01 p02 p03 p04 p05 p06 p07 p08
do
    python3 -B "$P/precision.py" run "$W" --archive "$ARCHIVE" --panel "$p"
done
python3 -B "$P/precision.py" report "$W"
python3 -B "$P/precision.py" check "$W"
python3 -B -c 'import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import timings; timings.show(Path(sys.argv[2]),False)' "$P" "$W" > "$W/timings.csv"
python3 -B "$P/independent.py" "$W"
~~~

Each standalone panel has the original by-visit, peer, order and window tables. The combined by-window table asks whether **every** competitor in both orders cleared both intervals for that input and window. The two-by-two split results in `by-order.csv` and `timings.csv` govern the primary score.
