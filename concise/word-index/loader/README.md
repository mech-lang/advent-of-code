# Darwin loader fixups with a fixed deployment target

**Keep the existing release linker.** Adding chained fixups increased the paired median launch time of all six commands on this M1. Resident execution showed two regressions and four inconclusive comparisons. The [release score](../renewal/README.md) stays at 341/352.

| Program | Launch change, µs | Resident change, µs | Resident decision |
|---|---:|---:|---|
| 1 | +17.77 | −0.06 | Inconclusive |
| 2 | +17.00 | −0.13 | Inconclusive |
| 3 | +28.90 | +1.71 | Slower |
| 4 | +24.56 | +1.77 | Slower |
| 8 | +20.92 | −0.08 | Inconclusive |
| 11 | +24.31 | −0.13 | Inconclusive |

These are medians of paired differences. The [decision](PLAN.md) uses intervals on paired ratios with a family of 12. Each interval for launch was strictly above one before rounding. The [complete table](comparisons.csv) also records both marginal medians. All [9,312 records](samples.ndjson.gz) include the image identity, answer digest and timing seal. Each combination of day, host and window had four warmups and 384 retained scored observations.

The [relinker](link.py) reproduced the six original releases byte for byte. Both arms used the same application object and prebuilt host, minimum macOS version 11, CPU target, segment names and permissions, imports and code signing checks. The first build check incorrectly assumed that every baseline lacked writable data. Day 11 already had writable data. We corrected the check to compare segment names and permissions across each pair before the [plan was committed](https://github.com/mech-lang/advent-of-code/commit/3c6248cf279fb3f10a0c77cc0a794a8862f62449). That attempt produced no measurements. No compiler, application or library code was changed.

## Public replay

From the Advent root on Python 3.14.6, verify the original identities and recompute the twelve intervals.

~~~sh
set -eu
Q="$PWD/concise/word-index"
D="$Q/loader"
export PYTHONPATH="$Q/stages:$Q/dispatch/tools:$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$D" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
python3 -B "$D/trial.py" report "$D" | cmp - "$D/comparisons.csv"
~~~

## Rebuild and collect

Use [these release instructions](../vector/REPLAY.md) to obtain RELEASE with the twelve projects and OUT with the prebuilt thin host objects. Use the same macOS 26B131 Apple M1, Python version, TRIAL and PRIVATE described in the [original replay](../renewal/REPLAY.md). The private data stay outside Git. The run ID changes for a fresh execution.

~~~sh
umask 077
Z=$(mktemp -d /private/tmp/loader-replay.XXXXXXXX)
python3 -B "$D/link.py" "$RELEASE" "$OUT" "$Z/images" > "$Z/links.txt"
cmp "$D/links.txt" "$Z/links.txt"
python3 -B "$D/trial.py" prepare "$Z/images" "$TRIAL" "$PRIVATE" "$Z/study"
cmp "$D/images.json" "$Z/study/images.json"
cp "$Z/study/run/plan.json" "$Z/study/plan.json"
python3 -B "$D/trial.py" collect "$Z/study"
gzip -cn "$Z/study/samples.ndjson" > "$Z/study/samples.ndjson.gz"
python3 -B "$D/trial.py" report "$Z/study"
~~~
