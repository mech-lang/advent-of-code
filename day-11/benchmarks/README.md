# Day 11 • Sprawling Warehouse

[Fold](../both.mec) · [Fast version](../fast.mec) · [Independent checks](../verify-both.py) · [Raw samples](comparison.json)

The [fold](../both.mec) has 28 code lines and 71 physical lines. Its seed
is `[]`. The first parameter of `spread` gives the empty row its element
kind. Each step returns the next row of changes in multiplicity. On this
input the fold ends with 190 pairs. An explicitly typed seed
`flat<jumps> := []` followed by `program_fold(flat, spread)` produced a
byte-identical Cranelift object. The original binding still held zero pairs
when read after the fold.

The [fast version](../fast.mec) has 46 code lines and 94 physical lines.
It represents the current coordinate as `a * z + b`. All 98 unconditional
instructions update just these two numbers. The 96 conditional instructions
still have to split the number line and transform the jumps. The translation
loop selects an integer offset for each position. On ARM64 the compiler
lowers that choice to `csel`. The compiler also streams a checked sum from
the comprehension and reuses split word spans and invariant row addresses.

The fast version uses a tail call and keeps a typed empty row. The same
unannotated `[]` passed directly to `locate` currently fails during type
checking. Both versions assume valid puzzle syntax and signed 64-bit
intermediate values. Both passed 69 checks, including the empty program,
negative locations, equality at a cut, and a case with 2⁵⁶ solutions.
Line counts include indented code and omit prose, headings and imports.

## Puzzle

Each run processed 5,848 bytes, 194 instructions with CRLF separators and
no final newline. It returned `19499804` and `133737155209166`.

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [C17 local](reference.c) | 26.853 | 0.78× | 127.583 | 0.83× | 3.497 | 0.94× |
| [Rust · maneatingape](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day11.rs) | 34.479 | 1.00× | 153.750 | 1.00× | 3.736 | 1.00× |
| [Mech fast](../fast.mec) | 57.605 | 1.67× | 173.625 | 1.13× | 3.459 | 0.93× |
| [Mech fold](../both.mec) | 160.318 | 4.65× | 285.542 | 1.86× | 3.626 | 0.97× |
| [Nim · p88h](https://github.com/p88h/aoc2026/blob/main/src/day11.nim) | 185.756 | 5.39× | 288.041 | 1.87× | 3.748 | 1.00× |
| Mech original | 314.554 | 9.12× | 441.834 | 2.87× | 3.697 | 0.99× |
| [Rust · Michel Kraemer](https://github.com/michel-kraemer/adventofcode-rust/blob/main/2026/day11/src/main.rs) | 1,482.264 | 42.99× | 2,052.209 | 13.35× | 5.820 | 1.56× |
| [Rust · Fadi88](https://github.com/Fadi88/AoC/blob/master/2026/days/day11/src/lib.rs) | 11,137.750 | 323.03× | 13,114.792 | 85.30× | 17.296 | 4.63× |
| [Rust · HHMagnus](https://github.com/HHMagnus/AdventOfCode2026/blob/master/src/bin/day11.rs) | 11,289.500 | 327.43× | 12,121.583 | 78.84× | 15.867 | 4.25× |
| [C++ · DeadlyRedCube](https://github.com/DeadlyRedCube/AdventOfCode/blob/main/2026/D11.ixx) | 16,070.167 | 466.08× | 17,183.625 | 111.76× | 20.788 | 5.57× |

The fast version used **1.67×** the preloaded time and **1.13×** the
stdin time of the fastest Rust entry measured here. The median launch
ratio was **0.93×**. Process timing includes scheduling noise. The original
and fast Mech results include changes to both the source and compiler.

## Example

The 305-byte [example](../example.txt) has 12 instructions and returns
`3545` and `40`.

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [C17 local](reference.c) | 0.436 | 0.31× | 74.916 | 0.89× | 3.672 | 0.93× |
| [Rust · maneatingape](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day11.rs) | 1.403 | 1.00× | 84.291 | 1.00× | 3.956 | 1.00× |
| [Rust · Michel Kraemer](https://github.com/michel-kraemer/adventofcode-rust/blob/main/2026/day11/src/main.rs) | 1.711 | 1.22× | 84.083 | 1.00× | 4.047 | 1.02× |
| [Mech fast](../fast.mec) | 2.862 | 2.04× | 84.250 | 1.00× | 3.662 | 0.93× |
| [Nim · p88h](https://github.com/p88h/aoc2026/blob/main/src/day11.nim) | 3.622 | 2.58× | 90.250 | 1.07× | 3.777 | 0.95× |
| [Rust · HHMagnus](https://github.com/HHMagnus/AdventOfCode2026/blob/master/src/bin/day11.rs) | 4.398 | 3.13× | 94.125 | 1.12× | 3.894 | 0.98× |
| [Mech fold](../both.mec) | 5.003 | 3.57× | 79.167 | 0.94× | 3.619 | 0.91× |
| [Rust · Fadi88](https://github.com/Fadi88/AoC/blob/master/2026/days/day11/src/lib.rs) | 5.187 | 3.70× | 100.333 | 1.19× | 3.941 | 1.00× |
| [C++ · DeadlyRedCube](https://github.com/DeadlyRedCube/AdventOfCode/blob/main/2026/D11.ixx) | 5.295 | 3.77× | 129.709 | 1.54× | 3.804 | 0.96× |
| Mech original | 7.323 | 5.22× | 93.333 | 1.11× | 3.649 | 0.92× |

## Measurement

These are medians of 31 shuffled rounds after two warm-up rounds on an
Apple M1 Mac mini with 8 GB RAM and macOS 27.2.1. Each reported multiple is
the row median divided by the **maneatingape Rust** median for that window.
The [harness](compare.py) checks the two answers and exit status. The
[sample file](comparison.json) records the batch sizes and input hashes.
The personal input stays local.

- **Preloaded** starts with raw input in memory. Each call parses it,
  computes both answers and formats the result. This excludes process
  startup, stdin transfer and stdout delivery. The Mech probe links the
  same Cranelift `program.o` and creates a fresh execution context per call.
  Its capture interface uses the host's `mech_thin_jit` configuration.
  The object is compiled ahead of time.
- **Stdin** starts after the child consumes one input byte. Timing covers
  sending the remaining bytes, closing the pipe and reading both lines.
- **Launch** starts before process creation and ends after exit. Both
  process windows use the [Day 1 pipe timer](../../day-01/benchmark.py).
  Compilation is excluded throughout.

These are implementations with different algorithms and safety checks.
The [Rust baseline](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day11.rs)
updates jumps in place. The [local C17 comparison](reference.c) combines
parsing, the forward accumulator, prefix counts and updates in one pass.
The [separate C solution by ednl](https://github.com/ednl/adventofcode/blob/main/2026/11.c)
ran on the example after adapting the fixed line count and line endings,
but exceeded five seconds on the puzzle. It has no measured puzzle time.

The [Day 11 discussion](https://www.reddit.com/r/adventofcode/comments/1yi39mj/2026_day_11_solutions/)
also had a 461-byte Python one-liner excluding the trailing newline.
With its original answer labels it took 580.11 ms from launch to exit
on the puzzle using CPython 3.14.6 (five timed runs after two warm-ups).
This separate run is excluded from the tables.

## Reproduction

The Mech compiler revision is `79230467fa7ab62edd8e5023d89641ca6097814e`.
The original Mech row used Advent commit `3e20f678e0118f0ec350e937e3cbca1a5632af0d`
and compiler commit `51aa7746b1e874e16b421770dfca4e14521e7ebc`.
Use the compiler and standard library from the same checkout. The measured
toolchains were Rust 1.98.0, Apple Clang 17 and Nim 2.4.2 using its C
backend. [Build commands](build-solvers.py) show optimization flags and
the adapters for stdin, answer formatting, and timing. Nim uses
`-d:danger`. The C and C++ builds target Apple M1.

Set `AOC` to the Advent checkout, `MECH` to the matching Mech checkout
with its release compiler built, and `INPUT` to the puzzle file. Use
absolute paths. Run these commands in a fresh scratch directory.

```sh
cp "$AOC"/day-11/benchmarks/{*.py,*.rs,*.c,sources.json} .
export RUSTUP_TOOLCHAIN=1.98.0
for pair in both:both11 fast:selectfast; do
  name=${pair#*:}
  "$MECH/target/release/mech" build --offline --backend cranelift --host thin \
    --workspace-root "$MECH" --config "$AOC/day-11/run.mcfg" \
    --out "$PWD/$name" --keep-project "$AOC/day-11/${pair%:*}.mec"
  python3 "$AOC/day-11/verify-both.py" "./$name"
  python3 mech-probe.py "$name"
done
```

For the comparison programs, save the reviewed source files under the
local names listed in [sources.json](sources.json). Each entry gives the
Git blob ID and source link. The build script checks the input blobs before
adapting them. The optional `ednl.c` file is only used by
`python3 adapt-ednl.py "$AOC/day-11/example.txt" "$INPUT"`.
Set `NIM` if the Nim executable is outside the search path.

```sh
python3 build-solvers.py
python3 compare.py "$INPUT" 19499804 133737155209166 --root "$AOC" \
  --rounds 31 --output rerun.json \
  --program both11 ./both11 ./both11-time 40 \
  --program selectfast ./selectfast ./selectfast-time 40 \
  --program cref ./cref ./cref 300 --program ape ./ape ./ape 200 \
  --program nim11 ./nim11 ./nim11 45 --program cube ./cube ./cube 1 \
  --program kraemer ./kraemer ./kraemer 3 --program fadi88 ./fadi88 ./fadi88 1 \
  --program magnus ./magnus ./magnus 1
```

To include the historical baseline, build the original revisions as
`mech-base`, run the same probe builder and add
`--program mech-base ./mech-base ./mech-base-time 40`. For new inputs,
replace both expected answers and use only programs that support that input.
