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

Build the Mech CLI from `integration/v0.4` with `cranelift_build`. The tested
revision is `b195551e263a777df5dc8d37855427d0b9000d54`. The `RUSTFLAGS` override
below allows an unused import in vendored Cranelift on Apple Silicon.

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

#### Resident comparison-work configuration gap

On `b195551e26`, the `mech run` resident CPU profile fixes the comparison-work
budget at 65,536. Both interpreted solutions reached that admission check on
the 1,000-entry input. The raw solution required 616,008 units and the library
solution required 164,031.

Mech rejected `runtime.limits.max-comparison-work` in `.mcfg` as an unknown
field. `--rounds-per-step 1000000` left both reported comparison budgets at
65,536. The interpreted runner needs a way to configure this budget for trusted
local workloads. [Resident CPU profile](https://github.com/mech-lang/mech/blob/b195551e263a777df5dc8d37855427d0b9000d54/src/core/src/memory_plan/target.rs#L55-L84)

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

Build an optimized Mech CLI in the same Mech checkout for the interpreted runs.

```sh
cargo +1.98.0 build --release --locked --bin mech
```

From this repository, use the Cranelift-enabled CLI from the build instructions
above to build the release AOT executables. Run the benchmark with `luajit` on
`PATH`.

```sh
MECH_SOURCE=/absolute/path/to/mech
mkdir -p target/day-01/bench
for solution in raw library; do
  "$MECH_SOURCE/target/debug/mech" build --no-config --backend cranelift \
    --profile release --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/bench/$solution" "day-01/$solution.mec"
done
rustc +1.98.0 --edition=2024 -O day-01/rust.rs -o target/day-01/bench/rust
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech"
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
