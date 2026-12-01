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

#### Results

Measured December 1, 2026 on an Apple M1 with macOS 15.6.1. The Mech CLI
and Rust solution used Rust 1.98.0. Mech linked the AOT hosts with
`nightly-2026-03-03`. Both Lua runs used LuaJIT 2.1.1785763465.

##### 100 entries across 12 distinct integers

Expected answer `1694`.

| Implementation | Median (ms) | Middle 50% (ms) |
| --- | ---: | ---: |
| Rust release | 2.308 | 2.237–2.657 |
| LuaJIT interpreter (-joff) | 2.756 | 2.487–2.937 |
| LuaJIT with JIT (-jon) | 2.738 | 2.558–2.975 |
| Mech raw interpreted | 43.280 | 43.066–44.596 |
| Mech library interpreted | 15.583 | 15.319–16.289 |
| Mech raw AOT | 25.501 | 25.279–26.571 |
| Mech library AOT | 3.688 | 3.453–3.908 |

##### 1,000 entries across 120 distinct integers

Expected answer `3600`.

| Implementation | Median (ms) | Middle 50% (ms) |
| --- | ---: | ---: |
| Rust release | 2.276 | 2.244–2.348 |
| LuaJIT interpreter (-joff) | 2.589 | 2.526–2.667 |
| LuaJIT with JIT (-jon) | 2.685 | 2.593–2.997 |
| Mech raw interpreted | — | — |
| Mech library interpreted | — | — |
| Mech raw AOT | 1857.312 | 1848.956–1876.000 |
| Mech library AOT | 3.533 | 3.453–3.629 |

Mech raw interpreted was rejected with comparison work 616,008, budget 65,536.

Mech library interpreted was rejected with comparison work 164,031, budget 65,536.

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

Inline `_length` after a matrix comprehension is tracked in the Mech compiler.
[mech-lang/mech#1012](https://github.com/mech-lang/mech/issues/1012)
