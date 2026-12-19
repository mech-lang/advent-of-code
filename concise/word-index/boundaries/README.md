# Where the M1 executes the three short programs

On December 19 we timed the gap between the final stdin read and the first stdout write on copies of the [streaming build](../records/builds.json). These diagnostics identify where to spend optimization effort. They do not enter the [comparison with other programs](../field/TABLES.md).

| Day | Median on original, EOF to write | Selected intervals within that median |
|---|---:|---|
| 1 | 5.833 µs | 0.709 µs parsing decimals, 1.042 µs building the index, 0.916 µs enumerating distinct keys, 1.083 µs sorting |
| 2 | 0.542 µs | 0.166 µs preceding the first membership query, 0.084 µs inside it, 0.125 µs after the last imported call |
| 8 | 1.459 µs | 0.292 µs completing the line read and projection, 0.750 µs before concatenation, 0.167 µs inside it |

Each cell is an independent median. The intervals need not sum to the total. On Day 1 the generated index construction lies between reading the first data pointer and allocating the unique result. Projection lies between obtaining its writable pointer and the next length query. Intervals between callbacks include the cost of recording the preceding call. Day 2 and Day 8 have little work in this window compared with the [full process and pipe costs](../stages/summary.csv).

## Method

Each baseline link matched the executable, host object and program object in the earlier study. For each diagnostic copy, a typed C wrapper around every imported Mech function sampled the system uptime clock on entry and return. Read and write wrappers marked the two I/O boundaries. The program reported the events only after returning from main. The runner verifies input and expected output hashes, complete stdout, process status, image hashes, trace length and event order. Each of the 12 day and input combinations received four warmups and 128 measured processes. [All 1,584 processes](raw.csv.gz) are retained.

The [summary](summary.csv) labels calls by their sequence number. A gap ends on entry to the named callback. Runtime calls that include the final read are clipped at EOF. The clock can advance by about 42 ns per tick, so subintervals sometimes read zero. Every reading is retained. The clock column estimates average overhead across 65 calls at startup. No time was subtracted. These are instrumented runs using pipes with no readiness handshake. Instrumentation changes layout and timing.

## Reproduce

Use Python 3.14 at the root of the Advent checkout.

~~~sh
set -eu
T="$PWD"
Q="$T/concise/word-index"
P="$Q/boundaries"
V=$(mktemp -d)
export PYTHONPATH="$Q/joins:$Q/stages:$Q/cuts:$Q/dispatch/tools:$Q/host:$Q:$T/concise:$T/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/profile_calls.py" report "$P" > "$V/out.csv"
cmp "$P/summary.csv" "$V/out.csv"
~~~

For a separate diagnostic build on Apple Silicon set APPS, STOCK and DAILY as in the [buffer study](../prefix/README.md). OBJCOPY defaults to Homebrew LLVM.

~~~sh
python3 -B "$P/build.py" "$APPS" "$STOCK" "$V/probe"
cmp "$P/images.json" "$V/probe/images.json"
python3 -B "$P/profile_calls.py" run "$V/probe" "$DAILY" > "$V/probe/raw.csv"
gzip -nc "$V/probe/raw.csv" > "$V/probe/raw.csv.gz"
python3 -B "$P/profile_calls.py" report "$V/probe" > "$V/fresh.csv"
~~~

These diagnostic scripts made no changes to the compiler, shared libraries, shipping host or submitted programs.
