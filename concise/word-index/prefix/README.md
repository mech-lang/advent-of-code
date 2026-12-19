# Input buffer size on Apple M1

**Retain the 16 KiB initial buffer.** Halving it did not recover the extra page seen on the 1,024-symbol single line. Eight workloads used more peak memory. All 16 time intervals include parity. The [predeclared rule](PLAN.md) stops this experiment before an Advent timing run. The [field score](../field/TABLES.md) is unchanged.

| Signal workload | Cases | Median paired change in peak RSS |
|---|---:|---:|
| 1,024 symbols, three layouts | 3 | 0 |
| 65,536 symbols, three layouts | 3 | +16 KiB each |
| 1,048,576 symbols, three layouts | 3 | +16 KiB each |
| 8,191–8,193, 12,288 and 16,383 bytes | 5 | 0 |
| 16,384 and 16,385 bytes | 2 | +32 KiB each |

The boundary cases include a final LF. The [summary](summary.csv) uses symbol counts excluding the LF. Each layout had four warmup pairs and 128 measured pairs, with order reversed every other round. The [4,224 raw records](times.csv) include the warmups. The process had regular files on stdin, stdout and stderr. Wall time includes launch and exit. Peak RSS comes from wait4. The growth path starts earlier with the smaller buffer. Process RSS alone cannot establish which allocation accounts for each extra page.

Only the initial input array length changed in four generated host kinds. This was one line replaced per kind in temporary generated code. Production runtime, compiler, shared libraries and submitted programs all have zero changed lines. The [seven affected applications](images.json) retained their original program objects. Five other executables were reused. The 14 separate signal programs used the same streaming hosts as Day 2. Checks covered [48 retained answers](private.csv), [5,600 generated cases](cases.csv) and [84 descriptor faults](faults.csv).

## Verify the archive

From the Advent checkout on Python 3.14 with assertions enabled run

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/prefix"
V=$(mktemp -d)
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS && shasum -a 256 -c plan.sha256)
python3 -B "$P/test_prefix.py"
python3 -B "$P/verify.py" > "$V/replay.csv"
cmp "$V/replay.csv" "$P/summary.csv"
~~~

The [local pins](plan.sha256) cover the plan, controls, identities and scripts before collection. The public commit includes both plan and results. These are development inputs on one shared machine. The [preflight](activity.txt) checked for compiler jobs before collection. Other processes could start during the run.

## Collect a separate development run

Use the [streaming build instructions](../records/REPLAY.md) at Mech `0d2ca63c1192fdfd43a9b8713b89590930e4a6fd`. Set APPS to the scanned application folder, STOCK to the corresponding Cargo output folder ending in thin-runtime with thin-*.o alongside it, EXAMPLES to the generated signal examples containing scanned.json, and DAILY to the private directory with the four pinned datasets. Use the same Apple Silicon toolchain. Check compiler activity and wait for any builds to finish before collecting.

~~~sh
D="$V/rebuild"
python3 -B "$P/build.py" "$APPS" "$STOCK" "$EXAMPLES" "$D"
cmp "$D/images.json" "$P/images.json"
for arm in base buffer
do
  cmp "$D/examples/$arm.json" "$P/$arm.json"
done
python3 -B "$P/confirm.py" "$APPS" "$D" "$DAILY" > "$D/private.csv"
python3 -B "$P/signals.py" check "$D/examples" > "$D/cases.csv"
python3 -B "$P/signals.py" faults "$D/examples" > "$D/faults.csv"
for study in private cases faults
do
  cmp "$D/$study.csv" "$P/$study.csv"
done
python3 -B "$P/signals.py" run "$D/examples" > "$D/examples/times.csv"
python3 -B "$P/signals.py" report "$D/examples" > "$D/examples/summary.csv"
~~~

The executable and input checks are exact. Fresh timings and peak memory can vary.
