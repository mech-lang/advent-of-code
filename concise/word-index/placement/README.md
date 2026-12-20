# Grouping statically called helpers on M1

**Rejected.** Grouping helpers by first reference caused four clear resident regressions. None of the six launch intervals excluded equal time. The production linker is unchanged. There are no changes to the compiler, runtime, standard library or applications from this test.

[Decision before collection](https://github.com/mech-lang/advent-of-code/commit/e30495114057ff350db8c13556ce61603e4f56b5) · [Complete estimates](comparisons.csv) · [12,384 records](samples.ndjson.gz) · [Executable and order file hashes](links.txt)

| Program | Launch change, µs | Resident change, µs | Resident ratio | Resident decision |
|---|---:|---:|---:|---|
| 1 | +1.00 | +2.63 | 1.1113 | Slower |
| 2 | +1.17 | +0.13 | 1.0062 | Inconclusive |
| 3 | −3.23 | +1.98 | 1.0055 | Slower |
| 4 | −0.25 | +1.90 | 1.0106 | Slower |
| 8 | +1.33 | −0.12 | 0.9946 | Inconclusive |
| 11 | −0.90 | +0.67 | 1.0080 | Slower |

These are within-round median differences and median ratios compared with [release 1608ba0ed3](../vector/README.md). Both images use the same compiled code, imports, host and number of bytes. The only changed linker input was the order file. The run estimates the effect of that layout on six programs on one shared M1. We did not measure cache misses or page faults here. The [comparison with other languages](../renewal/README.md) is separate.

## Reproduction

From the Advent root with Python 3.14.6, recompute all twelve decisions.

~~~sh
set -eu
Q="$PWD/concise/word-index"
P="$Q/placement"
export PYTHONPATH="$Q/stages:$Q/dispatch/tools:$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c PLAN.sha256)
python3 -B "$P/layout.py" report "$P" | cmp - "$P/comparisons.csv"
~~~

For a fresh run, start with the [release build and loader reproduction](../loader/README.md), including RELEASE, TRIAL, PRIVATE and the staging directory Z containing the original objects on the same M1. The new run will have a new ID.

~~~sh
umask 077
V=$(mktemp -d /private/tmp/placement.XXXXXXXX)
mkdir "$V/control"
cp "$RELEASE/builds.json" "$V/control/"
for folder in "$Z/images/base/"*-short
do
  ln -s "$folder" "$V/control/"
done
python3 -B "$P/layout.py" build "$V/control" "$V/images" > "$V/links.txt"
cmp "$P/links.txt" "$V/links.txt"
python3 -B "$P/layout.py" prepare "$V/images" "$TRIAL" "$PRIVATE" "$V/study"
cmp "$P/images.json" "$V/study/images.json"
cp "$V/study/run/plan.json" "$V/study/plan.json"
python3 -B "$P/layout.py" collect "$V/study"
gzip -cn "$V/study/samples.ndjson" > "$V/study/samples.ndjson.gz"
python3 -B "$P/layout.py" report "$V/study"
~~~
