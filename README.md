# Advent of Code in Mech

The `2026` branch contains this year's solutions. Start future years from `main`.

The [Day 8 and Day 10 follow-up](concise/focus/README.md) compares the same program objects against the retained C and Nim entries on one M1. Day 10 cleared 48/48 on each audit panel and 100/100 on the earlier 50 layouts. Day 8 cleared 8/8 against C under the balanced rule and with 64-round grouping. The launch result still changed direction with order. [Raw observations and replay instructions](concise/focus/REPLAY.md)

[Short solutions for all 12 days](concise/README.md) include sources, line counts and correctness checks. The [independent replay](concise/replication/README.md) reproduced 96/96 daily wins under the planned rule against 22 retained programs on one Apple M1. With 64-round grouping, 91 wins were clear in both sessions. All five exceptions were on Day 8. Execution order mattered on Days 1, 2, 5 and 8. On Day 10, Nim won one layout after startup in both sessions.

[Balanced study](concise/balanced/README.md) · [Study plan](concise/balanced/PLAN.md) · [Reading copies](concise/field/reading/README.md) · [Verify the measurements](concise/replication/README.md#verify-the-evidence)

For the earlier programs, use the [pinned v0.4 compiler and standard library](https://github.com/mech-lang/mech/tree/8ed06da48bd24fc48f59160cb71000b6f9d68f2d) for Days 1–10. Day 11 also needs the v0.4 compiler changes for signed sequences, patterns, sums and tuple rows. Historical benchmark reports identify the revisions they measured.

| Day | Solutions | Timings and checks |
| --- | --- | --- |
| 1 | [Raw Mech](day-01/both.mec) · [Library Mech](day-01/library-both.mec) · [Thin histogram](day-01/library-thin.mec) | [Day 1](day-01/benchmarks) |
| 2 | [Part 1](day-02/part1.mec) · [Part 2](day-02/part2.mec) | [Day 2](day-02/benchmarks) |
| 3 | [Fast](day-03/fast.mec) · [Both parts](day-03/both.mec) · [Part 1](day-03/part1.mec) · [Part 2](day-03/part2.mec) | [Day 3](day-03/benchmarks) |
| 4 | [Fast](day-04/fast.mec) · [Both parts](day-04/compact.mec) · [Part 1](day-04/part1.mec) · [Part 2](day-04/part2.mec) | [Day 4](day-04/benchmarks) |
| 5 | [Both parts](day-05/both.mec) · [Thin AOT entry](day-05/fast.mec) | [Day 5](day-05/benchmarks) |
| 6 | [Part 1](day-06/part1.mec) · [Part 2](day-06/part2.mec) · [Thin AOT entry](day-06/fast.mec) · [Both parts](day-06/wiring.mec) | [Day 6](day-06/benchmarks) |
| 7 | [Part 1](day-07/part1.mec) · [Compact Part 1](day-07/compact.mec) · [Both parts](day-07/part2.mec) | [Day 7](day-07/benchmarks) |
| 8 | [Both parts](day-08/both.mec) · [Part 1](day-08/part1.mec) · [Part 2](day-08/part2.mec) | [Day 8](day-08/benchmarks) |
| 9 | [Both parts](day-09/compact.mec) · [Grid](day-09/grid.mec) · [Map](day-09/map.mec) · [Circuit search](day-09/circuit.mec) | [Verification](day-09/README.md) |
| 10 | [Both parts](day-10/compact.mec) · [Generic A*](day-10/generic.mec) · [Library guide](day-10/library) | [Execution and compile times](day-10/benchmarks) |
| 11 | [Both parts](day-11/both.mec) · [Fast](day-11/fast.mec) · [Part 1](day-11/part1.mec) · [Example](day-11/example.txt) | [Both parts](day-11/verify-both.py) · [Accumulator checks](day-11/verify.py) · [Timings](day-11/benchmarks/README.md) |
| 12 | [Fast](day-12/fast.mec) · [Indexed solver](day-12/compact.mec) · [Reference](day-12/part1.mec) · [Example](day-12/example.txt) | [Build and verification](day-12/README.md) |

[Source-only replay for Days 3, 4 and 12](benchmarks/post-advent/qualification/source-review/README.md) · [All timing reports and raw samples](benchmarks/README.md) · [Posted solution comparisons for Days 1–4](benchmarks/reddit-frontier.md) · [Post-Advent community solution study](benchmarks/post-advent/)

## Day 1

Part 1 multiplies the three most frequent container IDs. Part 2 multiplies the
three least frequent IDs. The input must contain at least three distinct IDs.

- [Raw Mech, Part 1](day-01/raw.mec) finds the distinct keys and counts the matching entries with a comprehension.
- [Library Mech, Part 1](day-01/library.mec) uses `map/histogram` and `table/sort-indices`.
- [Raw Mech, both parts](day-01/both.mec) and [library Mech, both parts](day-01/library-both.mec) rank the IDs once. They print Part 1 on the first line and Part 2 on the second.

| Input | Part 1 | Part 2 |
| --- | ---: | ---: |
| Published example | 186276 | 193050 |
| Supplied puzzle input | 208811148 | 36672000 |

On the supplied input, the reverse slice returns `[384, 250, 382]`. Both programs printed the two answers above in the interpreter, JIT and managed AOT. The raw standalone executable also produced both lines with only stdin. [Two-part verification](day-01/two-part-checks.json)

All Day 1 programs read stdin through EOF. The declaration
`keys<[u64?]> := text/lines(@input/text)` parses one unsigned decimal ID per
line. A malformed or out-of-range line becomes `_` and is skipped when counting.
`007` and `7` count as the same ID, and zero is a valid ID. The multiplications use checked `u64` arithmetic. Equal counts are ordered by increasing numeric ID.
The raw and table-based two-part programs select the first three IDs with `ranked[1..=3]` and the last three with `ranked[-1..=-3]`. The latter reads from the end of the ranking toward the front, including both endpoints. Neither cutoff splits a tie in the published example or supplied puzzle input.

Raw Mech converts the valid IDs to a set. The declaration `bins<[u64]> := unique`
materializes its members as a row in ascending numeric order, including an empty row for an empty set. The library version
converts valid IDs to decimal strings because `map/histogram` currently takes
string keys. It converts the distinct labels back to numbers before ranking them.
The raw and table-based library programs rank the inventory with `inventory_sort-indices([(.count, :desc), (.id, :asc)])`.
Each pair names a column and its direction.

The [standalone histogram entry](day-01/library-thin.mec) uses the same
`map/histogram` operation. It sorts the IDs numerically first, then uses
a stable descending sort of their counts to preserve the tie break. This
version targets thin AOT. The interpreter and managed host use the
table-based [library entry](day-01/library-both.mec).

Run [the histogram checks](day-01/verify-library.py) with
`python3 day-01/verify-library.py --mech "$MECH_SOURCE/target/release/mech"`.
Use `--thin PATH` to check the standalone histogram executable and
`--input PATH` to include your own puzzle file. The cases cover numeric
ties, leading zeroes, invalid IDs and unsigned overflow during parsing.

Filtered `u64` set comprehensions return a set directly. For example, `{id | id <- [1u64 3u64], id == 2u64}` returns an empty set.

### Build

The optimized compiler source for the latest benchmark runs is pinned in the
public review branch. Earlier reports retain the compiler revisions and
binary hashes recorded when those runs were taken. [Compiler snapshot](https://github.com/mech-lang/mech/commit/e4286ac7591398e1396223528547bddecbc60a70) · [v0.4 integration](https://github.com/mech-lang/mech/tree/integration/v0.4) · [Mech #1001](https://github.com/mech-lang/mech/pull/1001)

Build Mech from the reviewed checkout with the profile used for the recent standalone comparisons.

```sh
RUSTFLAGS='-D warnings -A unused-imports' \
  cargo +1.98.0 build --release --locked --no-default-features \
    --features standard-standalone,cranelift_build \
    --config 'profile.release.package.mech-engine.opt-level=1' \
    --config 'profile.release.package.mech-gpu.opt-level=1' \
    --bin mech --example hosted_jit
```

From this Advent of Code repository, set `MECH_SOURCE` to that checkout and
build both executables.

```sh
MECH_SOURCE=/absolute/path/to/mech
mkdir -p target/day-01
for solution in raw library; do
  RUSTUP_TOOLCHAIN=1.98.0 \
    "$MECH_SOURCE/target/release/mech" build --no-config --backend cranelift \
    --profile release --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/$solution" "day-01/$solution.mec"
done
```

### Run

The [launch policy](day-01/launch.json) grants `cli/stdin/text` read access and
`cli/stdout/line` write access. Its three resource sites cover one read and both output lines. It sets execution and library work budgets to
`u64::MAX`, the native unlimited setting.

```sh
target/day-01/raw day-01/launch.json - -- < day-01/example.txt
target/day-01/library day-01/launch.json - -- < day-01/example.txt
```

Both print `186276` for the published example (`57 × 43 × 76`). Redirect `day-01/input.txt` to run
the same executables with your own list. Git ignores `input.txt`.

For the resident interpreter, `run.mcfg` grants the same two operations
and sets output elements, retained nodes, temporary workspace, compute work,
comparison work and turn duration to `"unlimited"`.

```sh
solution="$PWD/day-01/both.mec"
"$MECH_SOURCE/target/release/mech" run --config day-01/run.mcfg \
  --quiet --deny-default-capabilities --no-default-capabilities \
  --allow-read "$solution" "$solution" < day-01/example.txt
```

This runs both parts. Set `solution="$PWD/day-01/library-both.mec"` for the histogram version or `solution="$PWD/day-01/raw.mec"` for Part 1 alone. Redirect `day-01/input.txt` to solve your own input.

To run both parts as a standalone binary, build the raw solver once and pass the puzzle input on stdin. Substitute `day-01/library-thin.mec` for the histogram implementation.

```sh
"$MECH_SOURCE/target/release/mech" build --offline --backend cranelift --host thin \
  --profile release --config day-01/run.mcfg --workspace-root "$MECH_SOURCE" \
  --out target/day-01/both-thin day-01/both.mec
target/day-01/both-thin < day-01/input.txt
```

### Benchmark

The raw Mech, Rust and Lua benchmark measures Part 1. The recorded managed runs used a two-site limit for one read and one write. The programs collect distinct IDs, scan the input for
each bin, rank by descending count and ascending numeric ID, then multiply
the three selected IDs. Rust stores unsigned integers. LuaJIT keeps canonical
decimal keys and uses unsigned 64-bit arithmetic for the product.
[Raw Mech](day-01/raw.mec),
[raw Rust](day-01/raw.rs), [raw Lua](day-01/raw.lua)

The other reference builds a hash table in one pass, then ranks the IDs by count.
This is the idiomatic performance target for the same puzzle. The raw benchmark
reports both denominators. AOT uses release Rust, JIT uses LuaJIT `-jon`, and
the resident interpreter uses LuaJIT `-joff`. A ratio of 1.00× is equal elapsed
time. [Hash-table Rust](day-01/rust.rs), [hash-table Lua](day-01/lua.lua)

Each trial receives the same immutable bytes through stdin. Timed fixtures
contain unsigned decimal IDs. The harness checks the line count, cardinality and
answer, prints the SHA-256 of the input, and requires a successful exit and one
exact answer line. Eleven untimed checks cover the published example, CRLF,
a missing final newline, zero, a tie at third place, a last-line change in the
winning set, decimal aliases, malformed and out-of-range IDs, and exact 64-bit arithmetic.
The interpreter runs the production `mech run --quiet` command with read access
to its source file and the explicit stdin/stdout grants. [Benchmark script](day-01/benchmark.py)

- **Launch through exit.** Both AOT binaries are prebuilt. Every interpreter
  and JIT trial starts a new process from source. Mech reads its launch policy
  and enforces the requested capabilities. Rust and Lua use process stdin and
  stdout directly. On macOS the harness waits
  for the child with blocking `waitpid` and a separate watchdog.
- **Stdin to answer.** The harness sends one real byte, waits until the child
  consumes it, then times the rest of the input, EOF and the flushed answer.
  It also checks the pipe for unread bytes. Mech has already compiled its JIT
  code at the first read. LuaJIT records hot traces during execution. This
  window measures response to input and includes pipe and OS scheduling costs.

The [fresh-process benchmark results](day-01/benchmarks/source-launch.md) cover the subsequent compiler startup changes on `b31b8b908d`, with both timing windows and all four raw reference comparisons.

The raw two-part benchmark at `db94eb1415` includes Rust, thin and managed Mech AOT, Mech JIT and interpretation, and LuaJIT with JIT on and off. The reports include both timing windows and the full puzzle input. [Both parts](day-01/benchmarks/startup-set-row.md) · [Part 1 only](day-01/benchmarks/startup-set-row-part1.md) · [100,000 and 1,000,000 IDs at 120 and 500 distinct IDs](day-01/benchmarks/large-two-part.md)

### Standalone thin AOT with build-time grants

The same raw program builds for both AOT hosts. With `--host thin`, the compiler binds the `cli/stdin/text` read and `cli/stdout/line` write grants at build time. The executable takes no arguments and reads the whole input at runtime. Cranelift emits the count loops and checked arithmetic. The thin host supplies I/O, conversion, collection storage and sorting. The AOT columns therefore measure differences in collection execution as well as host startup.

The thin backend reads stdin through EOF and supports multiple writes to the granted stdout line route. The two-part raw program uses two writes. The compiler determines the number of result handles and output lines from the program and reserves those slots in the standalone binary. The binary sizes its input-dependent collections at runtime. It reports unsupported operations at build time. The measured run configuration sets `max-steps-per-turn`, `max-output-bytes` and `max-cloned-bytes` to unlimited along with the other work limits. [Exact configuration and correctness checks](day-01/benchmarks/thin-aot-equivalence.json)

The main tables give medians over 40 shuffled rounds for each synthetic input and 32 for the puzzle. AOT uses prebuilt executables. The thin host and raw Rust use the same pinned Rust compiler (`ec818fda3`), release optimization, fat LTO, one codegen unit and stripped symbols. Each Mech and Lua source trial starts a fresh process. Mech compiles its JIT program before reading input. LuaJIT traces hot code during execution. Its raw solver uses canonical decimal strings for IDs and checked unsigned 64-bit arithmetic for the product.

Each multiplier divides the Mech median by the median for the named raw reference. All synthetic inputs in the main tables have consecutive IDs. The puzzle has 500 distinct IDs spread across 100–999. The thin compiler recognizes the equality-count loop and emits a runtime check. Both distributions qualify for a single counting pass. Raw Rust and Lua scan once per distinct ID. The paired comparison below also covers a distribution too wide for the optimization. All ten commands returned `208811148` for the puzzle.

**Launch through exit**

| Lines | Distinct IDs | Raw Rust | Managed AOT / Rust | Thin AOT / Rust | JIT / Lua on | Interpreter / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.241 ms | 3.731 ms · 1.665× | 2.218 ms · 0.990× | 8.941× | 8.003× |
| 100 | 4 | 2.222 ms | 3.761 ms · 1.693× | 2.224 ms · 1.001× | 8.366× | 7.601× |
| 1,000 | 4 | 2.258 ms | 3.776 ms · 1.673× | 2.251 ms · 0.997× | 7.731× | 7.045× |
| 100 | 12 | 2.249 ms | 3.750 ms · 1.667× | 2.285 ms · 1.016× | 8.419× | 7.777× |
| 1,000 | 120 | 2.265 ms | 3.840 ms · 1.695× | 2.287 ms · 1.009× | 7.257× | 5.583× |
| 10,000 | 120 | 2.777 ms | 4.180 ms · 1.505× | 2.594 ms · 0.934× | 3.773× | 1.432× |
| 100,000 | 120 | 7.428 ms | 7.714 ms · 1.038× | 6.177 ms · 0.832× | 0.710× | 0.216× |
| 2,012 | 500 | 2.329 ms | 3.998 ms · 1.717× | 2.276 ms · 0.977× | 5.768× | 2.246× |

[Synthetic launch samples](day-01/benchmarks/thin-aot-launch.json) · [Puzzle launch samples](day-01/benchmarks/thin-aot-input-launch.json)

**Stdin to answer**

After observing that the child has consumed the first input byte, the harness starts the timer, releases the remaining input and waits for the answer line. This includes pipe transfer and scheduling.

| Lines | Distinct IDs | Raw Rust | Managed AOT / Rust | Thin AOT / Rust | JIT / Lua on | Interpreter / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.075 ms | 0.413 ms · 5.505× | 0.110 ms · 1.461× | 4.298× | 4.490× |
| 100 | 4 | 0.105 ms | 0.419 ms · 3.989× | 0.111 ms · 1.052× | 2.258× | 3.798× |
| 1,000 | 4 | 0.122 ms | 0.424 ms · 3.469× | 0.129 ms · 1.054× | 1.226× | 1.438× |
| 100 | 12 | 0.113 ms | 0.419 ms · 3.719× | 0.109 ms · 0.969× | 2.156× | 4.134× |
| 1,000 | 120 | 0.152 ms | 0.490 ms · 3.215× | 0.135 ms · 0.885× | 0.968× | 1.454× |
| 10,000 | 120 | 0.506 ms | 0.660 ms · 1.304× | 0.318 ms · 0.627× | 0.236× | 0.193× |
| 100,000 | 120 | 3.298 ms | 2.341 ms · 0.710× | 1.996 ms · 0.605× | 0.088× | 0.052× |
| 2,012 | 500 | 0.259 ms | 0.712 ms · 2.750× | 0.175 ms · 0.676× | 0.530× | 0.752× |

[Synthetic stdin-to-answer samples](day-01/benchmarks/thin-aot-response.json) · [Puzzle stdin-to-answer samples](day-01/benchmarks/thin-aot-input-response.json)

The native-only repeat ran all six process orders 12 times per input, for 72 trials per executable. Times below are median milliseconds from launch through exit. Each multiplier divides the thin median by the Rust median. Both native-only receipts include order and individual times. [Native launch repeat](day-01/benchmarks/thin-aot-native-paired-launch.json) · [Native stdin-to-answer repeat](day-01/benchmarks/thin-aot-native-paired-response.json)

| Lines / distinct IDs | Raw Rust | Managed AOT | Thin AOT | Thin / Rust |
| --- | ---: | ---: | ---: | ---: |
| 10 / 4 | 2.179 | 3.513 | 2.177 | 0.999× |
| 100 / 12 | 2.191 | 3.545 | 2.201 | 1.004× |
| 1000 / 120 | 2.238 | 3.623 | 2.224 | 0.994× |
| 100000 / 120 | 7.421 | 7.601 | 6.131 | 0.826× |
| 2012 / 500 | 2.333 | 3.850 | 2.279 | 0.977× |

The first thin build counted nonconsecutive probes by rescanning all IDs for each probe. The revised build can allocate a small counter array for a bounded span, count once, then gather counts in the original probe order. Consecutive probes count directly into the output buffer. Wider spans use the general per-probe scan. The independent repeat below interleaved the two thin binaries with the same raw Rust executable, covering all six orders eight times per case. Both timers report median milliseconds. Span includes both endpoints. [Paired revision samples](day-01/benchmarks/thin-aot-sparse-counts.json)

| Lines | Distinct IDs | Span | First thin launch | Revised thin launch | Rust launch | Revised / Rust | Thin stdin to answer, first → revised | Rust stdin to answer |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 4 | 2.091 | 2.110 | 2.070 | 1.019× | 0.101 → 0.072 | 0.068 |
| 1,000 | 120 | 892 | 2.215 | 2.150 | 2.158 | 0.997× | 0.201 → 0.129 | 0.143 |
| 1,000 | 120 | 3,989 | 2.207 | 2.217 | 2.153 | 1.030× | 0.203 → 0.201 | 0.143 |
| 2,012 | 500 | 900 | 2.819 | 2.187 | 2.273 | 0.962× | 0.801 → 0.169 | 0.251 |
| 100,000 | 120 | 120 | 5.975 | 6.002 | 7.287 | 0.824× | 1.956 → 1.974 | 3.265 |

From the Advent of Code repository, set `MECH` to a release Mech CLI built with `cranelift_build`, `HOSTED_JIT` to its release JIT runner, and `MECH_ROOT` to its compiler checkout. This run used compiler `bc22063b19`. These commands use the same code generation settings for the Rust support code and reference.

```sh
mkdir -p target/day-01/bench
"$MECH" build --no-config --offline --backend cranelift --profile release --workspace-root "$MECH_ROOT" --out target/day-01/bench/raw day-01/raw.mec
"$MECH" build --backend cranelift --host thin \
  --config day-01/run.mcfg --workspace-root "$MECH_ROOT" --profile release --out target/day-01/bench/thin day-01/raw.mec
rustc +nightly-2026-03-03 --edition=2024 -O -C lto=fat -C codegen-units=1 -C strip=symbols \
  day-01/raw.rs -o target/day-01/bench/rust-raw-matched
target/day-01/bench/thin < day-01/input.txt
python3 day-01/benchmark.py --raw-only --mech "$MECH" --jit "$HOSTED_JIT" \
  --aot-dir target/day-01/bench --thin-aot target/day-01/bench/thin --rust-raw target/day-01/bench/rust-raw-matched \
  --rounds 40 --case 10 4 --case 100 12 --case 1000 120 --case 100000 120
```

### Typed raw benchmarks

The compiler recognizes the equality-filtered length over `u64`. It makes
one pass over the input when the bins are contiguous. Ordered sparse bins
use a binary search. Duplicate or unordered probes retain their input
positions. On 1,000 lines with 120 distinct IDs, the same source and stdin
went from 31.441 to 2.002 ms in AOT, 34.454 to 2.177 ms in JIT, and 1,743.473
to 15.401 ms in interpretation. [Count reduction sample pairs](day-01/benchmarks/typed-count-paired.json)

The typed generator then gained a bulk path for the present IDs in an optional
matrix. The 1,000-line stdin-to-answer medians moved from 2.006 to 1.095 ms
in AOT, 2.133 to 1.182 ms in JIT, and 15.391 to 2.656 ms in interpretation
over 24 adjacent randomized pairs. AOT made 638 execution visits, down from
8,638 for the same source and input. [Filter sample pairs](day-01/benchmarks/typed-filter-paired.json)
[Native execution and JIT phase measurements](day-01/benchmarks/typed-filter-diagnostics.json)

On the merged integration branch, the runtime now constructs the distinct
U64 keys from packed words. A small key span uses a bitmap. A wider span
sorts a packed copy. The same build also skips serializing a redundant
bytecode copy when loading source for immediate execution. In 24 paired
rounds at 10,000 lines, AOT input response fell from 6.342 to 4.443 ms,
JIT from 6.663 to 4.881 ms, and interpretation from 9.940 to 8.683 ms.
The first launch comparison showed a roughly 1 ms interpreter slowdown
at 10, 100 and 1,000 lines. In 32 repeat pairs, interpreter launch medians
were 0.08 to 0.14 ms lower. An additional 48 pairs running the same source
or the same bytecode also found changes under 0.17 ms.
[Startup controls](day-01/benchmarks/packed-set-startup-controls.json),
[initial launch pairs](day-01/benchmarks/packed-set-paired-launch.json),
[input-response pairs](day-01/benchmarks/packed-set-paired-response.json)

Compiler `1d990f1d55` ran 32 shuffled rounds per synthetic case and 24 on the
2,012-line puzzle input on Apple M1. Each cell shows Mech time divided by
the matching raw reference, followed by Mech time divided by the one-pass
hash reference. [Launch samples](day-01/benchmarks/packed-set-launch.json),
[stdin-to-answer samples](day-01/benchmarks/packed-set-response.json),
[puzzle input launch samples](day-01/benchmarks/packed-set-input-launch.json),
[puzzle input stdin-to-answer samples](day-01/benchmarks/packed-set-input-response.json)

| Lines | IDs | Launch AOT / Rust | Launch JIT / Lua on | Launch interpreted / Lua off | Stdin AOT / Rust | Stdin JIT / Lua on | Stdin interpreted / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.78× / 1.72× | 10.00× / 10.38× | 8.56× / 8.57× | 4.35× / 5.60× | 5.06× / 5.11× | 4.39× / 4.64× |
| 100 | 4 | 1.79× / 1.79× | 9.85× / 9.66× | 8.55× / 8.71× | 4.23× / 4.67× | 2.91× / 3.30× | 4.22× / 4.58× |
| 1,000 | 4 | 1.97× / 1.92× | 9.26× / 9.48× | 8.09× / 8.23× | 6.60× / 7.13× | 2.42× / 2.74× | 3.13× / 3.66× |
| 100 | 12 | 1.69× / 1.73× | 9.72× / 9.70× | 8.62× / 8.37× | 4.20× / 4.60× | 2.69× / 3.16× | 4.66× / 5.08× |
| 1,000 | 120 | 1.91× / 1.99× | 8.88× / 9.16× | 6.29× / 8.51× | 5.74× / 7.46× | 1.84× / 2.39× | 1.94× / 6.76× |
| 10,000 | 120 | 2.79× / 3.17× | 5.07× / 6.20× | 2.03× / 6.00× | 8.26× / 15.41× | 1.49× / 2.19× | 0.73× / 3.61× |
| 100,000 | 120 | 6.22× / 7.95× | 1.99× / 2.90× | 0.75× / 3.46× | 11.85× / 23.20× | 1.43× / 2.22× | 0.58× / 3.06× |
| 2,012 | 500 | 2.09× / 2.10× | 6.90× / 7.96× | 2.68× / 9.00× | 5.72× / 8.60× | 1.17× / 1.91× | 0.91× / 8.40× |

The raw and library solutions both returned `208811148` on all 2,012 lines
in the interpreter, fresh Cranelift JIT, and native AOT.

### Packed optional unsigned conversion

Compiler `aed67882f9` writes the result of converting a String matrix to
a `[u64?]` matrix directly into one packed buffer. The typed generator reads its
unsigned values in source order. The wire encoding and the handling of
malformed and out-of-range text retain their existing semantics.

Compared with `e58c726478` on the same v0.4 integration revision, median
input response changed as follows in 24 adjacent randomized pairs per case.
[Paired input-response samples](day-01/benchmarks/packed-parse-paired-response.json)

| Lines | IDs | AOT before → after | JIT before → after | Interpreted before → after |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 120 | 0.963 → 0.586 ms | 1.052 → 0.660 ms | 2.622 → 1.938 ms |
| 10,000 | 120 | 4.609 → 1.043 ms | 4.974 → 1.133 ms | 8.990 → 2.342 ms |
| 100,000 | 120 | 43.805 → 5.581 ms | 45.762 → 5.938 ms | 71.478 → 6.346 ms |

At 100,000 lines, AOT launch fell from 52.006 to 12.795 ms in the paired run.
The first launch comparison showed a roughly 1 ms increase for short JIT
and interpreter runs. In a separate 48-pair rerun, the paired median
launch changes across all modes at 10 and 100 lines were within 0.10 ms.
[Paired launch samples](day-01/benchmarks/packed-parse-paired-launch.json),
[short-launch rerun](day-01/benchmarks/packed-parse-paired-launch-short-recheck.json),
[JIT phase measurements](day-01/benchmarks/packed-parse-hosted-phases.json)

The reference comparisons used 32 shuffled rounds per synthetic case and
24 for the puzzle input on Apple M1. Each cell divides the Mech median by
the median of the corresponding raw Rust or LuaJIT program. Launch covers
process start through exit. Input response starts when the harness releases
the rest of stdin after observing the first byte was read. The archived
samples also include absolute times and the one-pass hash controls.
[Launch samples](day-01/benchmarks/packed-parse-launch.json),
[input-response samples](day-01/benchmarks/packed-parse-response.json),
[puzzle input launch samples](day-01/benchmarks/packed-parse-input-launch.json),
[puzzle input response samples](day-01/benchmarks/packed-parse-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.76× | 9.30× | 7.99× | 4.66× | 5.11× | 4.70× |
| 100 | 4 | 1.82× | 8.68× | 8.27× | 3.95× | 2.55× | 3.64× |
| 1,000 | 4 | 1.75× | 8.53× | 7.22× | 3.90× | 1.53× | 1.38× |
| 100 | 12 | 1.68× | 8.67× | 7.98× | 4.53× | 2.48× | 4.17× |
| 1,000 | 120 | 1.65× | 8.13× | 6.10× | 3.54× | 1.13× | 1.46× |
| 10,000 | 120 | 1.58× | 4.45× | 1.67× | 1.94× | 0.34× | 0.19× |
| 100,000 | 120 | 1.44× | 0.91× | 0.24× | 1.63× | 0.19× | 0.05× |
| 2,012 | 500 | 1.84× | 6.76× | 2.55× | 3.39× | 0.63× | 0.75× |

The full puzzle input returned `208811148` in all three Mech modes. The
benchmarks used explicit unlimited work settings and required every timed
process to publish the expected answer.

### Reusing the compiled source artifact

Compiler `94b0af772a` checks resource writes against the artifact it will run.
The previous compiler built an additional artifact for the check. Both versions
emitted identical Day 1 bytecode, and the comparison used the same AOT
executable in both arms. The actual stdin read still occurs during execution.

Compared with `aed67882f9`, median source compilation fell by about 0.10 ms
at 10, 1,000, and 10,000 lines. Another 48 paired launches per input size at
10, 100, and 1,000 lines found changes of −0.097 to −0.100 ms for source
and −0.005 to −0.046 ms when running identical bytecode.
[Hosted phase samples](day-01/benchmarks/single-artifact-hosted-phases.json),
[source and bytecode samples](day-01/benchmarks/single-artifact-source-startup-controls.json)

The initial paired launch run measured the candidate about 0.7 ms slower
in JIT and 1.0 ms slower in interpretation. A 64-pair repeat at 10, 100,
and 1,000 lines found JIT changes of −0.157 to −0.126 ms, interpreted changes
of −0.109 to −0.013 ms, and fixed-AOT changes of −0.185 to +0.062 ms.
[Initial launch pairs](day-01/benchmarks/single-artifact-paired-launch.json),
[short-launch repeat](day-01/benchmarks/single-artifact-paired-launch-short-recheck.json),
[paired input response](day-01/benchmarks/single-artifact-paired-response.json)

Each ratio is the Mech median divided by the median of the corresponding
raw reference. The JIT comparison uses LuaJIT `-jon` and the interpreted
comparison uses `-joff`. Launch covers process start through exit. Input
response begins when the harness releases the rest of stdin after the
solver reads the first byte and ends when the answer line arrives. The
archives include absolute times and the one-pass hash references. On Apple
M1, there were 32 shuffled rounds per synthetic case and 24 on the actual
input. Every timed solver produced the expected answer, including
`208811148` on the full puzzle input.
[Launch samples](day-01/benchmarks/single-artifact-launch.json),
[input-response samples](day-01/benchmarks/single-artifact-response.json),
[puzzle input launch samples](day-01/benchmarks/single-artifact-input-launch.json),
[puzzle input response samples](day-01/benchmarks/single-artifact-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.80× | 10.45× | 9.10× | 4.32× | 5.09× | 4.34× |
| 100 | 4 | 1.79× | 9.98× | 8.91× | 3.92× | 2.67× | 3.86× |
| 1,000 | 4 | 1.86× | 9.19× | 8.32× | 4.01× | 1.49× | 1.38× |
| 100 | 12 | 1.73× | 10.06× | 9.28× | 4.05× | 2.55× | 4.30× |
| 1,000 | 120 | 1.78× | 8.94× | 6.47× | 3.67× | 1.16× | 1.43× |
| 10,000 | 120 | 1.65× | 4.40× | 1.64× | 1.95× | 0.34× | 0.19× |
| 100,000 | 120 | 1.45× | 0.88× | 0.24× | 1.57× | 0.18× | 0.05× |
| 2,012 | 500 | 1.83× | 6.70× | 2.53× | 3.23× | 0.63× | 0.74× |

### Borrowing input lines during native integer conversion

Compiler `9b58607226` proves when the optional unsigned cast is the sole
consumer of `text/lines`. Cranelift JIT and AOT then borrow the original String
through the cast and build the packed `[u64?]` output directly. The standalone
build selected one private line-matrix region. Day 1 source bytecode matched
`94b0af772a` byte for byte. Six focused line-matrix tests passed, including
the cast on source-compiled and decoded artifacts with CRLF, malformed IDs, and
finite limits.

The input-response times below are medians from 32 adjacent randomized
before-and-after pairs with 120 distinct IDs in each input.
[Input-response pairs](day-01/benchmarks/borrowed-parse-paired-response.json)

| Lines | AOT before → after | JIT before → after | Interpreted before → after |
| ---: | ---: | ---: | ---: |
| 1,000 | 0.585 → 0.520 ms | 0.664 → 0.599 ms | 1.897 → 1.892 ms |
| 10,000 | 1.037 → 0.689 ms | 1.135 → 0.800 ms | 2.298 → 2.296 ms |
| 100,000 | 5.411 → 2.403 ms | 5.745 → 2.762 ms | 6.246 → 6.315 ms |

At 100,000 lines, AOT took 7.829 ms versus 7.521 ms for raw Rust from
launch to exit, and 2.400 ms versus 3.458 ms from stdin to
answer. Compared with the one-pass Rust hash reference, those ratios were
1.34× and 1.35× respectively. In the
separate 64-pair launch repeat, AOT medians fell from 11.383 to 8.411 ms.

For 10 through 1,000 lines, the initial paired launch changes ranged from
+0.716 to +0.789 ms in JIT and +1.059 to +1.155 ms in
interpretation. The repeat measured −0.139 to −0.053 ms in JIT and
+0.033 to +0.103 ms in interpretation. The AOT changes
in the short repeat were +0.021 to +0.085 ms.
[Launch pairs](day-01/benchmarks/borrowed-parse-paired-launch.json),
[launch repeat](day-01/benchmarks/borrowed-parse-paired-launch-recheck.json),
[hosted phase samples](day-01/benchmarks/borrowed-parse-hosted-phases.json)

Each ratio below divides the Mech median by the matching raw reference median.
The AOT executable and Rust reference were prebuilt release binaries. JIT and
interpretation started from source in each fresh process, with LuaJIT `-jon`
and `-joff` respectively. Launch covers process start through exit. Input
response starts when the harness releases the rest of stdin after observing
the first byte was read and ends at the answer line. The runs used 32
shuffled rounds per synthetic case and 24 on the 2,012-line puzzle input.
Every timed solver produced its expected answer, including `208811148` on
the full input. The timing files also include the one-pass hash references.
[Launch samples](day-01/benchmarks/borrowed-parse-launch.json),
[input-response samples](day-01/benchmarks/borrowed-parse-response.json),
[puzzle input launch samples](day-01/benchmarks/borrowed-parse-input-launch.json),
[puzzle input response samples](day-01/benchmarks/borrowed-parse-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.76× | 10.00× | 8.73× | 4.53× | 4.60× | 4.37× |
| 100 | 4 | 1.75× | 9.69× | 8.52× | 3.71× | 2.33× | 3.71× |
| 1,000 | 4 | 1.78× | 8.77× | 7.77× | 3.47× | 1.28× | 1.39× |
| 100 | 12 | 1.65× | 9.61× | 8.68× | 3.75× | 2.37× | 4.15× |
| 1,000 | 120 | 1.72× | 8.41× | 6.12× | 3.35× | 1.03× | 1.43× |
| 10,000 | 120 | 1.52× | 4.19× | 1.58× | 1.31× | 0.24× | 0.19× |
| 100,000 | 120 | 1.04× | 0.78× | 0.23× | 0.69× | 0.09× | 0.05× |
| 2,012 | 500 | 1.81× | 6.74× | 2.55× | 2.75× | 0.55× | 0.75× |

### Faster function catalog construction

Compiler `fc3e51ebe8` indexes each fixed operation signature once with
all of its execution targets, shares the factory's operation contract across
its bindings, and collects native Cargo features without a temporary tree.
The runtime, source, and native planning catalog inventories matched
`9b58607226` entry by entry. All 14 catalog tests passed, including
collision order, failed-insertion recovery, and native linkage validation.

At 10 lines, the hosted JIT's catalog phase fell from 5.713 to 4.631 ms.
Across 10, 100, and 1,000 lines, the first 32-pair launch run measured drops
of 0.370 to 0.456 ms in JIT and 0.062 to 0.110 ms in interpretation.
A 64-pair repeat measured drops of 1.250 to 1.339 ms in JIT and 1.063 to
1.170 ms in interpretation. The Mech release CLI went from 94.6 to 82.9 MiB.
Both arms emitted identical Day 1 bytecode and used the same prebuilt AOT
executable for the timing control.
[Hosted phase samples](day-01/benchmarks/catalog-init-hosted-phases.json),
[launch pairs](day-01/benchmarks/catalog-init-paired-launch.json),
[launch repeat](day-01/benchmarks/catalog-init-paired-launch-recheck.json),
[input-response pairs](day-01/benchmarks/catalog-init-paired-response.json)

The table divides each Mech median by the corresponding raw reference median.
Launch includes process start through exit. Input response starts after the
first byte is read, when the harness releases the rest of stdin, and ends
at the answer line. The reference runs used 32 shuffled rounds per synthetic
case and 24 on the puzzle input. All timed solvers produced their expected
answers, including `208811148` on the full input. The files include absolute
times and the one-pass hash comparisons.
[Launch samples](day-01/benchmarks/catalog-init-launch.json),
[input-response samples](day-01/benchmarks/catalog-init-response.json),
[puzzle input launch samples](day-01/benchmarks/catalog-init-input-launch.json),
[puzzle input response samples](day-01/benchmarks/catalog-init-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.80× | 9.64× | 8.41× | 4.03× | 5.06× | 4.65× |
| 100 | 4 | 1.78× | 9.32× | 8.31× | 3.66× | 2.46× | 3.83× |
| 1,000 | 4 | 1.78× | 8.55× | 7.61× | 3.39× | 1.34× | 1.45× |
| 100 | 12 | 1.69× | 9.27× | 8.45× | 3.85× | 2.39× | 4.36× |
| 1,000 | 120 | 1.76× | 8.23× | 5.95× | 3.29× | 1.08× | 1.46× |
| 10,000 | 120 | 1.51× | 4.04× | 1.51× | 1.32× | 0.25× | 0.20× |
| 100,000 | 120 | 1.04× | 0.75× | 0.22× | 0.69× | 0.09× | 0.05× |
| 2,012 | 500 | 1.77× | 6.33× | 2.44× | 2.82× | 0.57× | 0.76× |

A separate release rebuild reproduced the native Object and descriptor
byte for byte. Across five sizes in 32 shuffled rounds, the rebuilt host's
medians differed from the prior host by at most 0.075 ms at launch
and 0.006 ms during input response. The rebuilt host's launch
time was 1.80× raw Rust at 10 lines and 1.03× at 100,000 lines.
[Rebuilt AOT launch](day-01/benchmarks/catalog-init-rebuilt-aot-launch.json),
[rebuilt AOT input response](day-01/benchmarks/catalog-init-rebuilt-aot-response.json)

### Document parser continuation storage

Compiler `9ca0259d07` keeps the active delegated parser in a separate
slot and polls it in place. Grammar stack entries on Apple M1 decreased from
568 to 120 bytes. The generated grammar resolves rule IDs directly.
Syntax trees, diagnostics and work counts matched `fc3e51ebe8` across 466
documents at three parser budgets. Two existing remainder-offset assertions
failed identically in both builds.

In an isolated probe, Day 1 source parsing fell from 3.537 to 3.180 ms.
Launch configuration parsing fell from 1.341 to 1.223 ms. At 10 lines, the
hosted JIT's source and configuration read phase fell from 1.748 to 1.635 ms
and its source compilation phase from 4.994 to 4.654 ms. Across 10, 100 and
1,000 lines, the first 32 launch pairs measured JIT taking 0.130 to 0.229 ms
longer and interpretation taking 0.466 to 0.501 ms longer. The 64-pair repeat
measured JIT taking 0.463 to 0.467 ms less and interpretation taking 0.339
to 0.450 ms less. Both builds emitted identical bytecode and used the same
AOT executable built with `fc3e51ebe8`.
[Hosted phases](day-01/benchmarks/parser-dispatch-hosted-phases.json),
[launch pairs](day-01/benchmarks/parser-dispatch-paired-launch.json),
[launch repeat](day-01/benchmarks/parser-dispatch-paired-launch-recheck.json),
[input-response pairs](day-01/benchmarks/parser-dispatch-paired-response.json)

Each ratio divides Mech's median by the median of the matching raw Rust or
raw LuaJIT program on identical input. Launch runs from process start through
exit. Input response starts when the timer releases the rest of stdin after
confirming the first byte was read and ends at the answer line. Each synthetic
case used 32 shuffled rounds. The puzzle input used 24, all with answer
`208811148`. The source builds shared the same launch configuration with its
runtime limits set to unlimited. The samples also include absolute times and
the one-pass hash references.
[Launch samples](day-01/benchmarks/parser-dispatch-launch.json),
[response samples](day-01/benchmarks/parser-dispatch-response.json),
[puzzle input launch](day-01/benchmarks/parser-dispatch-input-launch.json),
[puzzle input response](day-01/benchmarks/parser-dispatch-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.76× | 9.29× | 8.06× | 4.70× | 4.66× | 4.73× |
| 100 | 4 | 1.77× | 9.12× | 8.00× | 3.56× | 2.45× | 4.05× |
| 1,000 | 4 | 1.80× | 8.25× | 7.32× | 3.28× | 1.34× | 1.46× |
| 100 | 12 | 1.67× | 9.03× | 8.17× | 3.95× | 2.40× | 4.37× |
| 1,000 | 120 | 1.78× | 8.05× | 5.77× | 3.13× | 1.06× | 1.46× |
| 10,000 | 120 | 1.51× | 3.98× | 1.48× | 1.33× | 0.25× | 0.19× |
| 100,000 | 120 | 1.04× | 0.74× | 0.22× | 0.69× | 0.09× | 0.05× |
| 2,012 | 500 | 1.77× | 6.25× | 2.41× | 2.89× | 0.56× | 0.76× |

### Native matrix reads with floating-point selectors

In a release timing probe at 10 lines, the earlier AOT host spent 245 µs
inside the native entry after stdin closed. Library helpers accounted for
236 µs, including about 48 µs across the three final scalar reads. The
compiled descriptor took about 0.59 ms to restore. This diagnostic build
recorded phases and callback sites separately from the benchmark.
[Timing probe](day-01/benchmarks/f64-native-index-baseline-profile.json)

Compiler `f454a83830` extends the selected native word read to floating-point
positions. It uses the maintained positional conversion and the same
one-based bounds, schema checks, and finite call admission as the selected
integer read. The focused tests compared successful reads with the resident
reference, including fractional positions and wide U64 values. They also
exercised invalid positions, finite limits, failure cleanup, and recovery
using original and decoded artifacts. The Day 1 bytecode matched
`9ca0259d07` byte for byte. The AOT executable was built from the new compiler
through the normal Cranelift build path.

At 10 lines the 32 paired runs measured AOT input response at
0.448 to 0.391 ms (-0.060 ms median paired difference) and hosted JIT input response at
0.527 to 0.464 ms (-0.064 ms median paired difference). AOT launch measured
4.437 to 4.415 ms (-0.279 ms median paired difference). The 64-pair launch repeat measured
4.076 to 4.038 ms (-0.201 ms median paired difference).
[Launch pairs](day-01/benchmarks/f64-native-index-paired-launch.json),
[launch repeat](day-01/benchmarks/f64-native-index-paired-launch-recheck.json),
[input response pairs](day-01/benchmarks/f64-native-index-paired-response.json),
[hosted phases](day-01/benchmarks/f64-native-index-hosted-phases.json)

Each cell divides the Mech median by the median of the indicated raw
reference on the same input. Launch covers process start to exit. Input
response starts when the harness releases the rest of stdin after confirming
its first byte was read and ends at the answer line. Each synthetic case
used 32 shuffled rounds. The puzzle input used 24, all with answer
`208811148`. The timed runs use the benchmark's unlimited work policies.
[Launch samples](day-01/benchmarks/f64-native-index-launch.json),
[response samples](day-01/benchmarks/f64-native-index-response.json),
[puzzle input launch](day-01/benchmarks/f64-native-index-input-launch.json),
[puzzle input response](day-01/benchmarks/f64-native-index-input-response.json)

| Lines | IDs | AOT launch vs Rust | JIT launch vs Lua on | Interpreted launch vs Lua off | AOT response vs Rust | JIT response vs Lua on | Interpreted response vs Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.72× | 8.72× | 7.80× | 3.20× | 3.98× | 4.57× |
| 100 | 4 | 1.68× | 8.62× | 7.43× | 3.05× | 2.08× | 3.51× |
| 1,000 | 4 | 1.72× | 7.71× | 6.88× | 2.84× | 1.18× | 1.42× |
| 100 | 12 | 1.62× | 8.42× | 7.44× | 3.33× | 2.10× | 4.15× |
| 1,000 | 120 | 1.65× | 7.62× | 5.49× | 2.88× | 0.93× | 1.44× |
| 10,000 | 120 | 1.44× | 3.84× | 1.47× | 1.21× | 0.23× | 0.19× |
| 100,000 | 120 | 1.04× | 0.74× | 0.22× | 0.68× | 0.09× | 0.05× |
| 2,012 | 500 | 1.78× | 6.24× | 2.38× | 2.64× | 0.54× | 0.75× |

### Managed execution startup

Compiler `781174f26c` skips Cargo packaging metadata when the interpreter or hosted JIT constructs the standard function catalog. Native application builds retain the packaging catalog. During JIT preparation and AOT loading, the compiler reuses control-flow validation while the plan is immutably borrowed and skips matrix and worker searches when the required operations are absent. The Cranelift object, compiled native descriptor, bytecode matched byte for byte across builds.

At 10 lines, fresh hosted JIT processes measured 4.439 to 3.093 ms for catalog construction and 5.689 to 5.532 ms for native JIT preparation and compilation. The release measurements below used the same raw Day 1 source, input bytes, work settings, and read/write permissions in both arms. Every trial checked the output. The 2,012-line puzzle input yielded `208811148` in every mode. [Hosted phases](day-01/benchmarks/managed-startup-hosted-phases.json)

| 10-line process, previous → current (ms) | AOT | JIT | Interpreter |
| --- | ---: | ---: | ---: |
| Launch, 32 pairs | 3.988 → 3.865 | 22.055 → 21.255 | 19.212 → 18.847 |
| Launch, 64-pair repeat | 4.010 → 3.924 | 22.654 → 21.109 | 20.061 → 18.758 |
| Input to answer, 32 pairs | 0.391 → 0.388 | 0.443 → 0.448 | 0.481 → 0.470 |

Each arm ran adjacent to the other on identical data with randomized execution order. [Launch pairs](day-01/benchmarks/managed-startup-paired-launch.json), [launch repeat](day-01/benchmarks/managed-startup-paired-launch-recheck.json), [input-to-answer pairs](day-01/benchmarks/managed-startup-paired-response.json)

All 37 focused tests passed. [Verification and AOT execution report](day-01/benchmarks/managed-startup-verification.json)

The AOT executable and the hosted JIT use managed native execution. The interpreter uses the resident runtime. All three acquire stdin and publish stdout under the program’s grants. The configured work limits are unlimited. At that revision, only the managed host could run Day 1 end to end. The standalone thin AOT measurements use the newer compiler and a separately built, matched Rust baseline.

Launch covers process creation through exit. Input to answer starts when the harness releases the remaining stdin bytes after the first byte was read and ends with the answer line. The ratios divide the Mech median by raw Rust, LuaJIT on, or LuaJIT off respectively. Synthetic cases used 32 shuffled rounds each and the puzzle input used 24. [Launch samples](day-01/benchmarks/managed-startup-launch.json), [input-to-answer samples](day-01/benchmarks/managed-startup-response.json), [puzzle launch](day-01/benchmarks/managed-startup-real-launch.json), [puzzle input to answer](day-01/benchmarks/managed-startup-real-response.json)

| Lines | IDs | Raw Rust launch (ms) | AOT launch / Rust | JIT launch / Lua on | Interpreter launch / Lua off | AOT input / Rust | JIT input / Lua on | Interpreter input / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.165 | 1.73× | 8.60× | 7.91× | 3.68× | 4.20× | 5.15× |
| 100 | 4 | 2.219 | 1.66× | 8.25× | 7.58× | 3.07× | 2.17× | 3.87× |
| 1,000 | 4 | 2.247 | 1.69× | 7.40× | 7.00× | 2.98× | 1.19× | 1.40× |
| 100 | 12 | 2.319 | 1.59× | 8.05× | 7.88× | 3.33× | 2.13× | 4.29× |
| 1,000 | 120 | 2.385 | 1.59× | 7.21× | 5.44× | 2.81× | 0.94× | 1.44× |
| 10,000 | 120 | 2.853 | 1.44× | 3.69× | 1.43× | 1.20× | 0.23× | 0.19× |
| 100,000 | 120 | 7.455 | 1.02× | 0.69× | 0.21× | 0.67× | 0.09× | 0.05× |
| 2,012 | 500 | 2.304 | 1.73× | 5.76× | 2.25× | 2.61× | 0.52× | 0.75× |

### Historical measurements for the product of the counts

The timings, profiles and answers below come from the earlier program that
multiplied three frequencies. Its sources and fixtures are preserved in the
Advent of Code repository at commit `b4706cc`. The current programs multiply
IDs and are checked against the published example.

LuaJIT `-jon -jv` recorded no traces for either Lua solver at 10 entries. At
100 and 1,000 entries the hash version recorded two and seven traces and the
raw version recorded fourteen and seventeen. Warmups launch fresh processes
and warm the OS cache. [LuaJIT command-line options](https://luajit.org/running.html)

#### Audited raw benchmarks

These measurements used compiler `6dccef8c65` on an Apple M1 with macOS 15.6.1. Each case had three warmups and 40 timed rounds. Each round shuffled all nine implementations and all input sizes. The tables report medians. The recorded samples include the command lines, source and executable hashes, exact answers and fixture hashes. [Launch through exit](day-01/benchmarks/whole-process.json), [stdin to answer](day-01/benchmarks/stdin-to-answer.json)

Each ratio pair gives Mech time divided by the one-pass hash reference, then by the raw reference that follows the Mech source algorithm. Each column uses the corresponding language and execution mode.

| Lines | Distinct | Launch AOT / Rust | Launch JIT / Lua on | Launch interpreted / Lua off | Stdin AOT / Rust | Stdin JIT / Lua on | Stdin interpreted / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 1.64× / 1.62× | 9.26× / 9.33× | 8.01× / 8.16× | 5.82× / 5.66× | 7.63× / 6.80× | 5.85× / 5.36× |
| 100 | 4 | 1.67× / 1.68× | 9.75× / 8.97× | 8.14× / 7.84× | 5.53× / 5.22× | 4.57× / 2.60× | 5.59× / 3.47× |
| 1,000 | 4 | 1.66× / 1.67× | 9.19× / 7.84× | 7.92× / 6.41× | 5.00× / 3.47× | 3.71× / 1.19× | 4.05× / 0.76× |
| 10,000 | 4 | 1.82× / 1.61× | 7.71× / 3.41× | 6.68× / 2.02× | 4.54× / 1.83× | 2.15× / 0.32× | 2.35× / 0.19× |
| 20,000 | 4 | 2.05× / 1.54× | 6.63× / 2.07× | 5.98× / 1.16× | 4.65× / 1.65× | 1.94× / 0.25× | 2.18× / 0.16× |
| 100,000 | 4 | 2.60× / 1.43× | 3.73× / 0.55× | 3.56× / 0.31× | 4.54× / 1.48× | 1.79× / 0.17× | 2.00× / 0.11× |
| 100 | 12 | 1.68× / 1.71× | 9.34× / 8.78× | 8.21× / 7.75× | 5.56× / 4.96× | 4.49× / 2.42× | 5.47× / 3.19× |
| 1,000 | 120 | 1.68× / 1.45× | 8.75× / 7.77× | 7.94× / 4.86× | 4.83× / 1.08× | 2.87× / 0.98× | 3.43× / 0.31× |
| 10,000 | 120 | 1.90× / 0.61× | 7.35× / 3.02× | 6.51× / 1.01× | 4.47× / 0.24× | 1.89× / 0.28× | 2.14× / 0.09× |
| 20,000 | 120 | 2.02× / 0.44× | 6.21× / 1.78× | 5.61× / 0.55× | 4.55× / 0.20× | 1.74× / 0.22× | 2.00× / 0.07× |
| 100,000 | 120 | 2.55× / 0.25× | 3.35× / 0.49× | 3.25× / 0.16× | 4.73× / 0.17× | 1.65× / 0.16× | 1.88× / 0.06× |

The absolute input-response medians below show the effect of input size on elapsed time. All cells are milliseconds. Each reference cell gives hash then raw.

| Lines | Distinct | Rust | Mech AOT | LuaJIT on | Mech JIT | LuaJIT off | Mech interpreted |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.088 / 0.090 | 0.511 | 0.086 / 0.097 | 0.657 | 0.086 / 0.094 | 0.502 |
| 100 | 4 | 0.095 / 0.101 | 0.525 | 0.146 / 0.256 | 0.666 | 0.094 / 0.152 | 0.527 |
| 1,000 | 4 | 0.124 / 0.178 | 0.619 | 0.206 / 0.645 | 0.766 | 0.157 / 0.842 | 0.636 |
| 100,000 | 4 | 2.465 / 7.579 | 11.200 | 6.662 / 69.385 | 11.904 | 6.772 / 121.583 | 13.528 |
| 1,000 | 120 | 0.138 / 0.614 | 0.666 | 0.283 / 0.830 | 0.812 | 0.199 / 2.200 | 0.684 |
| 100,000 | 120 | 2.573 / 70.925 | 12.163 | 7.821 / 80.624 | 12.934 | 7.787 / 251.337 | 14.641 |

With four distinct values, the growth from 1,000 to 100,000 lines is visible in every implementation. The raw Rust and Lua programs scan the input for each bin. The Mech compiler combines these counts into one pass. The one-pass hash references provide a separate comparison for the same answer.

#### Call planning on the 10-line input

The earlier compiler resolved each port’s schema and shape three times to build one physical layout. It also copied the entire bound call to supply a turn’s current output regions. Compiler `6dccef8c65` carries the checked contract into layout planning, borrows the template, and installs the allocation list after final placement. Shape, storage, current-footprint, publication and finite-limit checks still run.

The following measurements pair the previous and current executable on the same 25 input bytes. Every trial starts a fresh process, uses the same stdin/stdout grants and prints `18`. Each of 64 rounds shuffles the cases and execution modes, then the order of the two executables in each adjacent pair. The last column is a distribution-free 95% interval for the median paired change. Negative values mean the new build was faster.

| Raw Mech | Previous ms | Current ms | Paired change µs | 95% interval µs |
| --- | ---: | ---: | ---: | ---: |
| AOT | 0.578 | 0.530 | -45.8 | -55.3 to -39.8 |
| JIT | 0.694 | 0.650 | -43.6 | -55.7 to -34.3 |
| interpreter | 0.534 | 0.506 | -29.7 | -38.5 to -21.3 |

A separate diagnostic compiled the same Cranelift program once per process and created a fresh runtime and grant set for each invocation. It checked every output. Across five shuffled process pairs, the median checked native turn went from **277 to 243 µs**. This interval covers the compiled turn, including its runtime helpers. Input capture, host publication and process launch are timed by the end-to-end benchmarks above. [Paired samples, compiler hashes and diagnostic source](day-01/benchmarks/turn-planning.json)

In 20 fresh JIT processes with the same 10 lines, the median was 6.291 ms to build the function catalog, 5.515 ms to compile Mech source, 7.619 ms to lower and compile Cranelift code, and 0.671 ms in the phase that reads stdin, executes and publishes. The hosted JIT’s `--timings` option reports these phases on stderr. [Per-process measurements](day-01/benchmarks/turn-planning.json)

#### Resident memory for the sorted keys

The 100,000-line, 120-key fixture contains 334,349 input bytes. The strings
in the gathered matrix contain 234,349 bytes of text. Its 100,000 string
headers occupy another 1,600,000 bytes on arm64, giving 1.75 MiB before
allocator and matrix metadata. The input, sort indices, result and transaction
storage can all be live at once.

Only `max-temporary-bytes` varied in the cap experiment. Each boundary was
checked at the lowest passing cap and one byte below it. The programs use the
same stdin and output grants, and the complete solver prints `782982144`.

| Minimum passing cap in bytes | Before (`44c4e3ee5f`) | After (`2031042553`) |
| --- | ---: | ---: |
| Stop after sorting indices | 13,035,825 | 13,035,825 |
| Also gather the sorted strings | 24,611,210 | 13,035,825 |
| Full raw solver | 24,611,210 | 13,035,825 |

The previous planner reserved a generic draft array for a constructor that
writes directly into packed storage. It also used the total live-node count
as the candidate's size. The corrected plan measures the candidate separately
and retains its finalization, transaction and live-input costs. The full
solver now passes a 16 MiB temporary cap. At 13,035,824 bytes the preceding
index sort rejects the turn. Invalid gather indices, missing capability grants,
and the independent element and retained-node limits still reject execution.

In nine interleaved launches per executable and stage, macOS reported median
peak RSS of **41.28 MiB before and 41.33 MiB after** for the full resident CLI.
The new build peaked at 37.64 MiB through index sorting and 39.88 MiB with the
gather included. These whole-process peaks include source compilation and the
runtime. The 47% improvement is in the minimum passing workspace cap.

In 40 interleaved runs of the same stage programs on the new build, the
median from the first stdin read to the answer was 6.383 ms through index
sorting and 10.063 ms with the gather. Subtracting the two times within each
round gives a median
added cost of 3.676 ms for 100,000 lines and 0.016 ms for 10. The full
resident solver measured 13.554 ms before and 13.572 ms after the planner
change. Its median paired change was +0.017 ms, with a two-sided 95% sign
interval of −0.010 to +0.073 ms. [Stage sources, samples, cap boundaries and peak RSS](day-01/benchmarks/resident-stages.json)

The following command reproduces the 16 MiB run on the audited fixture.

```sh
mkdir -p target/day-01
sed 's/max-temporary-bytes: "unlimited"/max-temporary-bytes: 16777216/' \
  day-01/run.mcfg > target/day-01/finite.mcfg
PYTHONPATH=day-01 python3 -B -c 'import benchmark, sys; sys.stdout.buffer.write(benchmark.workload(100000, 120)[0])' | \
  "$MECH_SOURCE/target/release/mech" run --quiet --config target/day-01/finite.mcfg \
  --deny-default-capabilities --no-default-capabilities \
  --allow-read "$PWD/day-01/raw.mec" "$PWD/day-01/raw.mec"
```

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

#### Before the comparison audit, compiler `99da8f23c5`

These historical ratios use the hash-table references and the original timer.
The raw program reads stdin through its capability and computes its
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
LuaJIT with tracing disabled. On an Apple M1, the 10-entry fixture used 100
interleaved rounds per timer. It contains four distinct integers in 25 bytes
and gives `18`. The 100- and 1,000-entry fixtures used 40 rounds per timer.

| Dataset and timer | Rust (ms) | Mech raw AOT | LuaJIT -jon (ms) | Mech raw JIT | LuaJIT -joff (ms) | Mech raw interpreted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 entries, whole process | 2.698 | 4.349 (1.61×) | 2.952 | 26.950 (9.13×) | 2.935 | 23.146 (7.89×) |
| 10 entries, stdin to answer | 0.081 | 0.563 (6.95×) | 0.108 | 0.669 (6.18×) | 0.108 | 0.557 (5.14×) |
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

### Run the benchmarks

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
rustc +1.98.0 --edition=2024 -O day-01/raw.rs -o target/day-01/bench/rust-raw
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit"
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit" --stdin-to-answer
```

To compare the raw solution against Rust and both LuaJIT modes at fixed
cardinality, run the nine implementations with the following options. A time
ratio of 1× means equal elapsed time. Raw AOT uses Rust as its reference.
Raw JIT uses LuaJIT `-jon`, and raw interpretation uses LuaJIT `-joff`.

```sh
python3 day-01/benchmark.py --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit" --raw-only \
  --stdin-to-answer --samples target/day-01/input-response.json \
  --rounds 40 --case 10 4 --case 100 4 --case 1000 4 \
  --case 10000 4 --case 20000 4 --case 100000 4 --case 100 12 \
  --case 1000 120 --case 10000 120 --case 20000 120 --case 100000 120
```

To measure a compiler change with adjacent trials, supply the two sets of release executables. Each set contains the Mech CLI, hosted JIT, and raw AOT application in that order.

```sh
python3 day-01/compare_compilers.py \
  --previous "$PREVIOUS_MECH" "$PREVIOUS_JIT" "$PREVIOUS_AOT" \
  --current "$CURRENT_MECH" "$CURRENT_JIT" "$CURRENT_AOT" \
  --rounds 64 --samples target/day-01/paired.json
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

## Day 2

[Part 1](day-02/part1.mec) counts the times the robot wraps around the six-color cycle. [Part 2](day-02/part2.mec) uses the colors present to find the final offset in the longest greedy walk. The measured puzzle answers are **3,958** and **6,511**. [Thin AOT scaling](day-02/benchmarks/scale-million.json) · [Hosted timing reports](day-02/benchmarks/hosted-collections.json)

## Day 3

[Part 1](day-03/examples/part1.mec) counts grid-aligned squares.
[Part 2](day-03/examples/part2.mec) also counts rotated squares.
Both declare the function's result directly after `=>`.
[The combined program](day-03/both.mec) checks each candidate edge once
and looks up the other two corners in a flat row-major grid.
The [bit-parallel version](day-03/fast.mec) checks up to 64 side lengths at once.
The measured puzzle answers are **349** and **1,862**. [Timing records](day-03/benchmarks)

```mech
tree-at(row<string>, x<u64>) => found<bool> :=
  found := row[x] == "#".
```

## Day 4

[Part 1](day-04/part1.mec) checks the periods for each barcode and sums the
smallest valid period on each line. [Part 2](day-04/part2.mec) joins the lines,
uses the first few known colors to rule out incompatible periods, and checks
the remaining periods by sorting their printer slots and colors. Two different
known colors must occupy different positions within a period. The puzzle answers are **7,984** and
**1,999**.

The [compact program](day-04/compact.mec) prints both answers. Its shared search
checks each printer slot in strides of the candidate period. Two different known colors in the
same slot immediately rule out that period. Part 1 runs the search on each line and
sums the results with `stats/sum`. Part 2 joins the lines before running the search once.
[Earlier timing samples on the puzzle input](day-04/benchmarks/compact-puzzle.json)

The [windowed solution](day-04/fast.mec) scans the input once to price each row and build windows for the joined search. It checks eight slots at a time.

All versions express the period search in Mech. From the Advent of Code
repository, set `MECH_SOURCE` to the v0.4 checkout with the release Mech CLI
and `DAY4_INPUT` to your local puzzle input.

```sh
for part in 1 2; do
  "$MECH_SOURCE/target/release/mech" run --quiet --deny-default-capabilities \
    --no-default-capabilities --allow-read day-04 --config day-04/run.mcfg \
    "day-04/part$part.mec" < "$DAY4_INPUT"
done
```

The same sources run with the hosted Cranelift JIT. The
[LuaJIT reference](day-04/raw.lua) uses the same candidate checks for each part.

The [hosted benchmark](day-04/benchmark_hosts.py) verifies the answer and
measures both launch through exit and stdin through the answer.

```sh
mkdir -p target/day-04
python3 day-04/benchmark_hosts.py \
  --mech "$MECH_SOURCE/target/release/mech" \
  --jit "$MECH_SOURCE/target/release/examples/hosted_jit" \
  --puzzle "$DAY4_INPUT" --samples target/day-04/hosted.json
```

The [hosted timing samples](day-04/benchmarks/hosted-standard.json) cover
10 through 10,000 barcode characters and the puzzle input.

The early Day 4 thin-host ratios of 1.009× and 1.020× used the retired
`text/byte-period` helper. The current thin compiler builds the maintained
Part 1 and Part 2 sources and the combined program. Each standalone executable
uses the stdin/stdout grants declared in `run.mcfg`. The current measurements
include both the optimized Rust reference and a Rust control that follows the
Mech algorithms. [Thin AOT timing and verification samples](day-04/benchmarks/thin-aot-day4-and-day3.json)

The [thin benchmark](day-04/benchmark.py) builds the two Mech sources and the
Rust reference itself. Its report records the actual build commands and
diagnostics, and timings are produced for parts that compile and pass answer
checks.

```sh
RUSTUP_TOOLCHAIN=1.98.0 python3 -B day-04/benchmark.py \
  --mech "$MECH_SOURCE/target/release/mech" --workspace-root "$MECH_SOURCE" \
  --puzzle "$DAY4_INPUT" --samples target/day-04/thin.json
```

## Day 5

[The Day 5 solution](day-05/both.mec) parses each button once. It uses integer
arithmetic for single-digit appends, single-digit replacements on four-digit
displays, and octal conversion on four-digit displays. The text paths handle
larger values and multi-digit replacements.

The search applies one button at a time to the previous frontier and keeps a
set of all displays reached. Part 1 stops after three presses. Part 2 admits
only members of the refined kind `<u64:0..=9999>` and stops when there are no new
displays or all 10,000 values have been reached.
The [example](day-05/example.txt) prints `4268` followed by `35332647`.

[Part 1 alone](day-05/part1.mec) uses the state machine.

```sh
"$MECH_SOURCE/target/release/mech" run --quiet --deny-default-capabilities \
  --no-default-capabilities --allow-read day-05 --config day-05/run.mcfg \
  day-05/both.mec < day-05/example.txt
```

[The Day 5 benchmark](day-05/benchmark.py) times prebuilt executables with
the same stdin and checks both answers in every run. It compares launch to
exit and stdin to both answers. The [posted Rust
entry](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day05.rs)
needs a small stdin and stdout wrapper. The [posted C
entry](https://github.com/ednl/adventofcode/blob/main/2026/05.c) reads stdin
directly and expects nine buttons.

```sh
python3 day-05/benchmark.py --input input.txt --answers PART1 PART2 \
  --program Mech ./mech-day-05 --program Rust ./posted-rust --program C ./posted-c
```

### Day 5 thin AOT

[The faster entry](day-05/fast.mec) records both answers in one search when
the buttons have single-digit operands. A fixed row holds the visited flags
and queue. Append buttons and large multipliers scan only frontier values
that could produce a four-digit result. The compiler determines the row
storage from the source. Multi-digit buttons take the general set path.
Digit replacements reuse two 100-entry tables during each pass through the frontier.
The measured puzzle answers are **23,141** and **40,354,128**. The latest
launch-to-exit median is **0.9969×** the posted C executable. [Timing results and raw samples](day-05/benchmarks)

```sh
"$MECH_SOURCE/target/release/mech" build --backend cranelift --host thin \
  --offline --workspace-root "$MECH_SOURCE" --config day-05/run.mcfg \
  --out ./mech-day-05-fast day-05/fast.mec
./mech-day-05-fast < day-05/example.txt
```

## Day 6

The lights with fewer than four neighbors form the boundary. The solver expands
inward one layer at a time. An edge can only connect lights in the same layer
or adjacent layers, so only the current and previous layers are needed.
The last layer contains the center of the odd-sized grid. The example returns
**6**. [Part 1 in Mech](day-06/part1.mec) · [C reference](day-06/reference.c)

The optimized entry starts at a corner, follows the boundary to find the
midpoint of a side, and walks straight inward. It packs neighbor IDs for
labels up to 131,070 and uses the boundary-layer algorithm for wider labels.
Both entries read stdin to EOF and print one light ID.
[Optimized Mech](day-06/fast.mec) · [Timing results and raw samples](day-06/benchmarks)

```sh
mkdir -p target/day-06
"$MECH_SOURCE/target/release/mech" build --backend cranelift --host thin \
  --offline --workspace-root "$MECH_SOURCE" --config day-06/run.mcfg \
  --out target/day-06/mech day-06/fast.mec
cc -std=c17 -O3 -march=native day-06/reference.c -o target/day-06/c
./target/day-06/mech < day-06/example.txt
python3 day-06/benchmark.py --mech target/day-06/mech --c target/day-06/c \
  --out target/day-06/timings.json
```

Part 2 measures each anchor and the target from two adjacent corners. The
sum and difference of those distances give the two grid axes. The solver
uses the three supplied anchors to transform the target into the requested
coordinates. [Part 2 in Mech](day-06/part2.mec)


## Day 7

Both solvers scan manuals of up to 16 rules in input order. On larger
inputs, Part 1 indexes instructions by name and Compact Part 1 finds rules
directly in the text. Both print `10185,13797` for the example.
[Indexed Mech](day-07/part1.mec) · [Compact Mech](day-07/compact.mec) · [Thin AOT timings](day-07/benchmarks/thin-aot-optimized.md)

Build with the v0.4 compiler that supports dynamic string-keyed maps and
floating-point output in thin AOT.

```sh
mkdir -p target/day-07
for solver in part1 compact; do
  RUSTUP_TOOLCHAIN=1.98.0 "$MECH_SOURCE/target/release/mech" build \
    --backend cranelift --host thin --offline --workspace-root "$MECH_SOURCE" \
    --config day-07/run.mcfg --out "target/day-07/$solver" "day-07/$solver.mec"
done
./target/day-07/compact < day-07/example.txt
```

The [build configuration](day-07/run.mcfg) binds the stdin and stdout grants
and sets the work limits to unlimited. Each executable reads the instructions
from stdin at runtime.

### Both parts

Each instruction contributes one row to the coefficient matrix `A`. The
solver builds those rows from the subject and reference indicators, with the
subject coefficients applied by broadcasting. It selects the `SHOVEL` and
`X` columns and solves `(A Aᵀ) W = A[:, targets]` with both columns at once.
It checks the residual against the two unit columns and prints the
coordinates of `SHOVEL` followed by the coordinates of `X`.
[Combined source](day-07/part2.mec)

The combined solver expects instructions for both targets. The published example only defines `SHOVEL`. For a small two-target check, append `X is +1,-1 from SHOVEL` to the example. The two answers are `10185,13797` and `10186,13796`.

Build it with the v0.4 thin AOT compiler and the Day 7 stdin and stdout grants.

```sh
mkdir -p target/day-07
RUSTUP_TOOLCHAIN=1.98.0 "$MECH_SOURCE/target/release/mech" build \
  --backend cranelift --host thin --offline --workspace-root "$MECH_SOURCE" \
  --config day-07/run.mcfg --out target/day-07/part2 day-07/part2.mec
./target/day-07/part2 < day-07/input.txt
```
