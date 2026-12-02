# Advent of Code in Mech

The `2026` branch contains this year's solutions. Start future years from `main`.

## Day 1

Count the occurrences of each integer, sort the counts from highest to lowest,
and multiply the three highest counts. The list must contain at least three
distinct integers.

- [Raw Mech](day-01/raw.mec) finds the distinct keys and counts the matching entries with a comprehension.
- [Library solution](day-01/library.mec) uses `map/histogram` and `sequence/sort-indices`.

Both programs read all of stdin through EOF and split the text into lines. Use
one canonical decimal integer per line, such as `-4` or `9`. The lines are the
histogram keys.

### Build

The optimized compiler is on `codex/v04-sequence-comprehensions`, based on
`a225dd875f` from the v0.4 integration PR. The original integration
measurements used `b195551e26`. On Apple Silicon the following flags allow
an unused import in vendored Cranelift. [Mech #1001](https://github.com/mech-lang/mech/pull/1001)

```sh
CARGO_PROFILE_DEV_DEBUG=0 RUSTFLAGS='-D warnings -A unused-imports' \
  cargo +1.98.0 build --locked --bin mech --features cranelift_build
```

From this Advent of Code repository, set `MECH_SOURCE` to that checkout and
build both executables.

```sh
MECH_SOURCE=/absolute/path/to/mech
mkdir -p target/day-01
for solution in raw library; do
  RUSTUP_TOOLCHAIN=1.98.0 CARGO_PROFILE_DEV_DEBUG=0 \
    "$MECH_SOURCE/target/debug/mech" build --no-config --backend cranelift \
    --profile debug --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/$solution" "day-01/$solution.mec"
done
```

### Run

The [launch policy](day-01/launch.json) grants `cli/stdin/text` read access and
`cli/stdout/line` write access. It sets execution and library work budgets to
`u64::MAX`, the native unlimited setting.

```sh
target/day-01/raw day-01/launch.json - -- < day-01/example.txt
target/day-01/library day-01/launch.json - -- < day-01/example.txt
```

Both print `24` for the sample (`4 × 3 × 2`). Redirect `day-01/input.txt` to run
the same executables with your own list. Git ignores `input.txt`.

For the resident interpreter, `run.mcfg` grants the same two operations
and sets output elements, retained nodes, temporary workspace, compute work,
comparison work and turn duration to `"unlimited"`.

```sh
"$MECH_SOURCE/target/release/mech" run --config day-01/run.mcfg \
  --deny-default-capabilities day-01/raw.mec < day-01/example.txt
```

### Benchmark

Rust and Lua count the same input lines in hash tables. [Rust](day-01/rust.rs),
[Lua](day-01/lua.lua)

LuaJIT runs the same Lua source with `-joff` for its assembly interpreter and
`-jon` for tracing compilation. The Mech interpreted entries run through the
resident source runner, `mech run`. [LuaJIT overview](https://luajit.org/luajit.html),
[LuaJIT command-line options](https://luajit.org/running.html)

The benchmark measures whole processes, including startup, input and output.
`mech run` includes source compilation, and `-jon` includes any tracing
compilation in each process. The AOT binaries and Rust executable are built
before timing. Each dataset uses three warmups per implementation and 40
measured rounds with shuffled order. The runner checks each answer against
Python's `Counter`. [Benchmark script](day-01/benchmark.py)

A separate `-jv` run confirmed that LuaJIT recorded traces on both inputs.

With `--jit`, Mech builds the entire source program with Cranelift in each
fresh process and delivers the result through the same stdout capability.
On Unix, `--stdin-to-answer` measures after startup. The harness sends the
first byte of the real payload, waits until the child has read it, then starts
the clock, sends the remaining bytes and closes stdin. Timing ends at the
first complete answer line. Each program reads through EOF. Both measurements
check the result and successful exit. Each LuaJIT sample starts a new VM.

#### Why the raw AOT program sped up

For 1,000 entries and 120 distinct keys, the source requests 120 filtered
lengths. Direct native string equality removed general library dispatch
from the 120,000 comparisons. Whole-process time fell from about 1,908 ms
in the original PR benchmark to about 121 ms in a preliminary build.

The next compiler build recognized the equality-filtered length inside the
outer comprehension. With sorted bins, the kernel scans the input once,
binary-searches for each key and increments its counter. It also avoids
allocating 120 filtered sequences. The raw AOT median fell to 30.25 ms.
The program still reads all its input from stdin and prints `3600`.

Later builds gather sorted strings and their changes between adjacent entries
in bulk. Short string sort keys with equal primary values can share a machine
word with the original position, preserving stable ties. The raw Mech source
uses the same comprehensions throughout.

To check which change mattered, the saved AOT executables were run again with
identical stdin. Each row used two warmups and nine measured runs in shuffled
order. Process CPU time includes user and system time. A compiler build was
running concurrently during this comparison.

| Executable at 1,000 entries | Whole process (ms) | Process CPU (ms) |
| --- | ---: | ---: |
| Original raw AOT on Mech #1001 | 1,993.880 | 1,991.329 |
| Direct UTF-8 equality | 122.445 | 121.290 |
| Count all filtered lengths in one pass | 32.513 | 31.364 |
| Bulk gather and adjacent-key checks | 5.691 | 4.473 |
| Pack short sort keys with their position | 5.492 | 4.311 |
| Rust release | 3.475 | 2.453 |

#### Raw solution on the current compiler

The raw program still reads stdin through its capability and computes its
counts with a filtered comprehension. The measured compiler is `99da8f23c5`.
The sorting change is `8e8e8fc110`. When primary sort keys are constant and
secondary keys repeat, the sorter counts short
UTF-8 keys, sorts the distinct keys and writes their one-based input
positions in stable order. It reuses the result buffer. Long keys and crowded
lookup tables use the ordinary comparison sort. On the 100,000-entry fixture,
this orders 120 distinct keys. The program still builds the sorted string
sequence and the index sequence. [Raw source](day-01/raw.mec)

All cells give median milliseconds. Parentheses give Mech time divided by the
matching reference time immediately to its left. The reference for AOT is
Rust, for JIT it is LuaJIT with tracing enabled, and for interpretation it is
LuaJIT with tracing disabled. The two smaller fixtures used 40 interleaved
rounds per timer on an Apple M1.

| Dataset and timer | Rust (ms) | Mech raw AOT | LuaJIT -jon (ms) | Mech raw JIT | LuaJIT -joff (ms) | Mech raw interpreted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 entries, whole process | 2.617 | 4.365 (1.67×) | 2.834 | 27.142 (9.58×) | 2.922 | 23.298 (7.97×) |
| 100 entries, stdin to answer | 0.107 | 0.587 (5.50×) | 0.172 | 0.689 (4.01×) | 0.117 | 0.586 (4.99×) |
| 1,000 entries, whole process | 2.789 | 4.460 (1.60×) | 3.126 | 27.233 (8.71×) | 3.023 | 23.629 (7.82×) |
| 1,000 entries, stdin to answer | 0.139 | 0.720 (5.17×) | 0.306 | 0.839 (2.74×) | 0.212 | 0.899 (4.24×) |

The following sweep keeps 120 distinct keys. Each entry uses 15 interleaved
rounds from the first confirmed stdin read to the answer line.

| Dataset and timer | Rust (ms) | Mech raw AOT | LuaJIT -jon (ms) | Mech raw JIT | LuaJIT -joff (ms) | Mech raw interpreted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 entries | 0.140 | 0.736 (5.28×) | 0.298 | 0.822 (2.75×) | 0.211 | 0.901 (4.28×) |
| 10,000 entries | 0.400 | 1.719 (4.29×) | 0.990 | 1.914 (1.93×) | 0.906 | 3.634 (4.01×) |
| 20,000 entries | 0.713 | 2.832 (3.97×) | 1.744 | 3.009 (1.73×) | 1.641 | 6.728 (4.10×) |
| 100,000 entries | 2.988 | 12.153 (4.07×) | 7.861 | 12.664 (1.61×) | 7.724 | 31.567 (4.09×) |

At 100,000 entries the raw interpreter consumed all 334,349 input bytes and
printed `782982144`. For this run the resident configuration selects unlimited
output elements, retained nodes and temporary workspace. With the default output
limit the interpreter rejects 100,000 elements against 65,536. With finite
temporary workspace, the raw zero-key comprehension requests 26,637,227
bytes against 16,777,216. Its packed `u64` payload alone occupies 800,000
bytes. An isolated program that only constructs the zeros reproduces this
request. A program that just reads the lines and prints their length returns
100,000 under the same finite workspace limit. Independently finite element
and node limits still reject the 1,000-entry workload. [Run configuration](day-01/run.mcfg)

The following 20-round comparison interleaved the saved previous and current
raw AOT binaries with Rust on identical stdin. The AOT changes between these
builds affect the sorting of repeated short keys.

| Entries | Rust (ms) | Previous raw AOT (ms) | Current raw AOT (ms) | Previous / current |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 0.148 | 0.739 (4.98×) | 0.725 (4.89×) | 1.02× |
| 10,000 | 0.403 | 1.884 (4.67×) | 1.731 (4.29×) | 1.09× |
| 100,000 | 2.963 | 14.791 (4.99×) | 11.770 (3.97×) | 1.26× |

#### Earlier optimized compiler results

The compiler checkout for this comparison was `9d4d9c0b21`. All times below are median milliseconds on the same Apple M1. The 100-entry input is 240 bytes with 12 distinct keys and gives `1694`. The 1,000-entry input is 3,304 bytes with 120 distinct keys and gives `3600`. Each column uses 40 shuffled rounds after three warmups.

| Implementation | 100, whole process | 1,000, whole process | 100, stdin to answer | 1,000, stdin to answer |
| --- | ---: | ---: | ---: | ---: |
| Rust release | 2.626 | 2.595 | 0.110 | 0.138 |
| Mech raw AOT | 4.315 | 4.420 | 0.590 | 0.805 |
| Mech library AOT | 3.963 | 3.943 | 0.512 | 0.640 |
| Mech raw JIT | 28.419 | 28.614 | 0.696 | 0.920 |
| LuaJIT with JIT (-jon) | 2.831 | 3.027 | 0.166 | 0.302 |
| Mech raw interpreted | 24.582 | 24.959 | 0.589 | 1.017 |
| Mech library interpreted | 22.031 | 22.233 | 0.416 | 0.539 |
| LuaJIT interpreter (-joff) | 2.826 | 2.852 | 0.117 | 0.210 |

At 1,000 entries the middle 50% of whole-process samples covered 4.352–4.766 ms for raw AOT and 2.391–2.744 ms for Rust. The stdin-to-answer intervals were 0.785–0.817 ms and 0.133–0.141 ms.

A separate 12-run profile of the 1,000-entry JIT process measured 7.864 ms
to build the function catalog, 5.373 ms to compile Mech source and 7.531 ms
to lower and compile the Cranelift program. Reading stdin, executing and
publishing the answer took 0.888 ms. These are medians for individual
phases. Pass `--timings` before the source filename in `hosted_jit` to print
them on stderr.

The following sweep kept 120 distinct keys and increased the input length. It used 15 interleaved rounds of the stdin-to-answer measurement.

| Entries | Rust release (ms) | Mech raw AOT (ms) | Mech library AOT (ms) |
| ---: | ---: | ---: | ---: |
| 1,000 | 0.135 | 0.793 | 0.629 |
| 10,000 | 0.417 | 2.497 | 1.128 |
| 100,000 | 2.849 | 21.997 | 5.930 |

#### Original resident comparison-work configuration gap

On `b195551e26`, the `mech run` resident CPU profile fixes the comparison-work
budget at 65,536. Both interpreted solutions reached that admission check on
the 1,000-entry input. The raw solution required 616,008 units and the library
solution required 164,031.

Mech rejected `runtime.limits.max-comparison-work` in `.mcfg` as an unknown
field. `--rounds-per-step 1000000` left both reported comparison budgets at
65,536. The compiler branch above now carries explicit work limits through
planning and execution. With a comparison limit of 15, the raw interpreter
rejected an operation requiring 16. [Original resident CPU profile](https://github.com/mech-lang/mech/blob/b195551e263a777df5dc8d37855427d0b9000d54/src/core/src/memory_plan/target.rs#L55-L84)

The resident CPU profile and `.mcfg` limits parser match at the checked
head of [Mech #1001](https://github.com/mech-lang/mech/pull/1001).

#### Integration branch results

Measured December 1, 2026 on an Apple M1 with macOS 15.6.1. The Mech CLI
and Rust solution used Rust 1.98.0. Mech linked the AOT hosts with
`nightly-2026-03-03`. Both Lua runs used LuaJIT 2.1.1785763465.

##### 100 entries across 12 distinct integers

Expected answer `1694`.

| Implementation | Median (ms) | Middle 50% (ms) | Outcome |
| --- | ---: | ---: | --- |
| Rust release | 2.308 | 2.237–2.657 | Completed |
| LuaJIT interpreter (-joff) | 2.756 | 2.487–2.937 | Completed |
| LuaJIT with JIT (-jon) | 2.738 | 2.558–2.975 | Completed |
| Mech raw interpreted | 43.280 | 43.066–44.596 | Completed |
| Mech library interpreted | 15.583 | 15.319–16.289 | Completed |
| Mech raw AOT | 25.501 | 25.279–26.571 | Completed |
| Mech library AOT | 3.688 | 3.453–3.908 | Completed |

##### 1,000 entries across 120 distinct integers

Expected answer `3600`.

| Implementation | Median (ms) | Middle 50% (ms) | Outcome |
| --- | ---: | ---: | --- |
| Rust release | 2.276 | 2.244–2.348 | Completed |
| LuaJIT interpreter (-joff) | 2.589 | 2.526–2.667 | Completed |
| LuaJIT with JIT (-jon) | 2.685 | 2.593–2.997 | Completed |
| Mech raw interpreted | **Rejected** | — | Resident comparison-work budget. 616,008 units required, 65,536 allowed |
| Mech library interpreted | **Rejected** | — | Resident comparison-work budget. 164,031 units required, 65,536 allowed |
| Mech raw AOT | 1857.312 | 1848.956–1876.000 | Completed |
| Mech library AOT | 3.533 | 3.453–3.629 | Completed |

The baseline timed the two input sizes in separate blocks. The middle 50% of
library AOT timings overlapped. These process totals include startup, input,
computation and output.

#### Rust input-size check

The earlier Rust process medians of 2.299 ms and 2.251 ms had overlapping
middle 50% ranges. Rust consumed 240 bytes for the 100-entry fixture and
3,304 bytes for the 1,000-entry fixture. The checked answers were `1694` and
`3600` respectively.

With both fixtures already in memory, the same optimized Rust solver took
3.280 µs and 32.576 µs per call. The measurement alternated input order over
40 batches of 500 solves per size. The paired median increase was 29.426 µs,
about 0.03 ms. That is smaller than the observed spread in process timings.

#### AOT follow-up on Mech #1001

The release Mech executables were built from `71db35867f` and timed with
the optimized Rust executable. Each of 40 rounds shuffled both input sizes
and implementations. Cells show the median and middle 50% in milliseconds.
[Mech #1001](https://github.com/mech-lang/mech/pull/1001)

| Implementation | 100 entries, 12 distinct | 1,000 entries, 120 distinct |
| --- | ---: | ---: |
| Rust release | 2.637 (2.526–2.816) | 2.718 (2.575–2.904) |
| Mech raw AOT | 26.959 (26.821–27.131) | 1907.573 (1901.496–1915.499) |
| Mech library AOT | 4.080 (3.839–4.308) | 3.976 (3.908–4.266) |

#### Scaling with 120 distinct integers

The sweep increased the list length while keeping 120 distinct keys. It ran
15 interleaved rounds with the same Rust and #1001 library executables.
Cells show the median and middle 50% in milliseconds.

| Entries | Input bytes | Rust release | Mech library AOT |
| ---: | ---: | ---: | ---: |
| 1,000 | 3,304 | 3.204 (3.056–3.339) | 4.444 (4.333–4.611) |
| 10,000 | 33,486 | 3.620 (3.536–3.649) | 5.224 (5.052–5.353) |
| 100,000 | 334,349 | 7.862 (7.709–8.092) | 11.727 (11.527–11.816) |
| 1,000,000 | 3,342,253 | 50.451 (49.614–51.302) | 78.735 (78.319–81.077) |

#### Reproduce

Build the optimized Mech CLI and hosted JIT example in the compiler checkout.

```sh
RUSTFLAGS='-D warnings -A unused-imports' cargo +1.98.0 build --release \
  --locked --features cranelift_build --bin mech --example hosted_jit
```

From this repository, use the Cranelift-enabled CLI from the build instructions
above to build the release AOT executables. Run the benchmark with `luajit` on
`PATH`.

```sh
MECH_SOURCE=/absolute/path/to/mech
mkdir -p target/day-01/bench
for solution in raw library; do
  "$MECH_SOURCE/target/release/mech" build --no-config --backend cranelift \
    --profile release --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/bench/$solution" "day-01/$solution.mec"
done
rustc +1.98.0 --edition=2024 -O day-01/rust.rs -o target/day-01/bench/rust
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit"
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit" --stdin-to-answer
```

To compare the raw solution against Rust and both LuaJIT modes at fixed
cardinality, run the same six executables with the following options. A time
ratio of 1× means equal elapsed time. Raw AOT uses Rust as its reference.
Raw JIT uses LuaJIT `-jon`, and raw interpretation uses LuaJIT `-joff`.

```sh
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit" --raw-only \
  --stdin-to-answer --rounds 15 --case 1000 120 --case 10000 120 \
  --case 20000 120 --case 100000 120
```

For the #1001 follow-up, build the Cranelift-enabled CLI from commit
`71db35867f4c87c63235c66336848a1e3c012023`. Set `MECH_SOURCE` to that checkout
and build the release executables into a separate output directory.

```sh
mkdir -p target/day-01/bench/pr-1001
for solution in raw library; do
  "$MECH_SOURCE/target/debug/mech" build --no-config --backend cranelift \
    --profile release --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/bench/pr-1001/$solution" "day-01/$solution.mec"
done
python3 day-01/benchmark.py --aot-only --aot-dir target/day-01/bench/pr-1001
python3 day-01/benchmark.py --scale --rounds 15 --aot-dir target/day-01/bench/pr-1001
```

Inline `_length` after a matrix comprehension is tracked in the Mech compiler.
[mech-lang/mech#1012](https://github.com/mech-lang/mech/issues/1012)
