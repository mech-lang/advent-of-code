# Day 11 • Sprawling Warehouse

[Fold](../both.mec) · [Fast version](../fast.mec) · [Independent checks](../verify-both.py) · [Current samples](parity.json) · [Previous run](optimization.json) · [Earlier comparison](comparison.json)

The [fold](../both.mec) has 30 code lines and 75 physical lines. Its seed
is `[]`. The first parameter of `spread` gives the empty row its element
kind. Each step returns the next row of changes in multiplicity. On this
input the fold ends with 190 pairs. In the earlier version, a typed seed
`flat<jumps> := []` followed by `program_fold(flat, spread)` produced a
byte-identical Cranelift object. The original binding still held zero pairs
when read after the fold.

The [fast version](../fast.mec) has 46 code lines and 94 physical lines.
It represents the current coordinate as `a * z + b`. All 98 unconditional
instructions update just these two numbers. The 96 conditional instructions
still have to split the number line and transform the jumps. The translation
loop selects an integer offset for each position. On ARM64, the latest
compiler can select two offsets at a time. It also streams a checked sum
from the comprehension and reuses invariant row addresses.

The fast version uses a tail call and keeps a typed empty row. The same
unannotated `[]` passed directly to `locate` currently fails during type
checking. Both versions assume valid puzzle syntax and signed 64-bit
intermediate values. Both passed 129 checks, including the empty program,
negative locations, equality at a cut, and a case with 2⁵⁶ solutions.
Line counts include indented code and omit prose, headings and imports.

## Thin AOT with the same Mech sources

Both Mech programs ran below **1× Rust** on both inputs in all three
timing windows. The biggest change was in the compact fold. With the
puzzle text already in memory, its time fell from **75.117 µs to
29.698 µs**. The fast version fell from **30.562 µs to 19.585 µs**.

The before and after builds use the same Day 11 files. Both include input
parsing, signed arithmetic checks and formatting both answers. Each table
shows medians from [101 shuffled rounds](parity.json) after two warm-ups.
Preloaded batches used 100 calls on the puzzle and 1,000 on the example
for every program. Multiples divide each time by the Rust median in the
same column. Lower is faster.

### Puzzle with 194 instructions

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rust · maneatingape | 33.858 | 1.000× | 150.416 | 1.000× | 2.907 | 1.000× |
| Mech fast · before | 30.562 | 0.903× | 114.250 | 0.760× | 2.549 | 0.877× |
| [Mech fast](../fast.mec) | 19.585 | 0.578× | 100.292 | 0.667× | 2.571 | 0.884× |
| Mech fold · before | 75.117 | 2.219× | 157.833 | 1.049× | 2.604 | 0.896× |
| [Mech fold](../both.mec) | 29.698 | 0.877× | 113.000 | 0.751× | 2.557 | 0.879× |
| [Local C17](reference.c) | 26.180 | 0.773× | 122.458 | 0.814× | 2.582 | 0.888× |

### Example with 12 instructions

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rust · maneatingape | 1.349 | 1.000× | 77.542 | 1.000× | 2.768 | 1.000× |
| Mech fast · before | 2.034 | 1.508× | 60.459 | 0.780× | 2.479 | 0.896× |
| [Mech fast](../fast.mec) | 0.896 | 0.665× | 60.083 | 0.775× | 2.485 | 0.898× |
| Mech fold · before | 3.457 | 2.563× | 62.083 | 0.801× | 2.479 | 0.896× |
| [Mech fold](../both.mec) | 0.895 | 0.664× | 59.375 | 0.766× | 2.486 | 0.898× |
| [Local C17](reference.c) | 0.420 | 0.311× | 62.666 | 0.808× | 2.531 | 0.914× |

### How the compiler reduced the work

- When a split is read only through counts, short comparisons and selected
  numbers, the native code scans the line and records just those fields.
  It still counts values beyond the requested prefix. Tuple rows written
  from lines go to their destination in batches.
- A fold can use two private buffers when the compiler proves that every
  update maps a whole row and appends a short suffix. It keeps a pointer
  and a count between iterations. The buffers grow as needed. A rejected
  suffix still evaluates its checked expressions.
- ARM64 code processes pairs of records together. A vector sum commits
  only when a bound on absolute values proves that every partial sum fits
  in a signed 64-bit integer. Otherwise the scalar loop retries in order.
- Signed values used only as output can wait until publication for decimal
  formatting. Failed executions still publish no lines.

The compact entry went from 1,261 to 836 ARM64 instructions. The fast
entry went from 1,213 to 1,040. These are static instruction counts in
the text section of each Cranelift object, excluding the linked host.
The launch medians changed by less than 2% for both Mech programs. Most
of the time saved shows up after the input is available.

## Previous thin AOT comparison

The following measurements used two earlier compiler revisions. The
source for the fold also changed in that comparison.

The faster Mech program ran in **29.561 µs** on the puzzle, down from
**52.750 µs** with the same source. That saved 44% of preloaded time.
The 30-line fold took **72.657 µs**, down from **148.322 µs**. The
compiler alone brought the original 28-line fold to **106.784 µs**.

These medians come from 101 shuffled rounds after two warm-ups. Each
preloaded batch used 100 calls for the puzzle and 1,000 for the example,
with identical batch sizes across programs. All runs include parsing raw
text and formatting both answers. Each multiple divides the time by the
[Rust entry by maneatingape](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day11.rs)
in the same window. Lower is faster. [Raw timings](optimization.json)
include the before and after samples.

### Puzzle · 194 instructions

The 5,848-byte input produced `19499804` and `133737155209166`.

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rust · maneatingape | 33.004 | 1.000× | 145.542 | 1.000× | 2.694 | 1.000× |
| [Local C17](reference.c) | 25.550 | 0.774× | 119.458 | 0.821× | 2.412 | 0.895× |
| Mech fast · before | 52.750 | 1.598× | 157.792 | 1.084× | 2.447 | 0.908× |
| [Mech fast](../fast.mec) | 29.561 | 0.896× | 110.708 | 0.761× | 2.395 | 0.889× |
| Mech fold · before | 148.322 | 4.494× | 265.417 | 1.824× | 2.546 | 0.945× |
| Mech fold · compiler only | 106.784 | 3.235× | 192.750 | 1.324× | 2.483 | 0.922× |
| [Mech fold](../both.mec) | 72.657 | 2.201× | 156.375 | 1.074× | 2.433 | 0.903× |

Fast Mech beat Rust in all three windows on this input. The local C
program still had the lowest preloaded time. Small differences in process
times can come from scheduling.

### Example · 12 instructions

The 305-byte example produced `3545` and `40`.

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rust · maneatingape | 1.390 | 1.000× | 71.042 | 1.000× | 3.071 | 1.000× |
| [Local C17](reference.c) | 0.435 | 0.313× | 61.167 | 0.861× | 2.753 | 0.897× |
| Mech fast · before | 2.849 | 2.050× | 63.625 | 0.896× | 2.775 | 0.904× |
| [Mech fast](../fast.mec) | 2.103 | 1.513× | 64.709 | 0.911× | 2.760 | 0.899× |
| Mech fold · before | 4.973 | 3.578× | 65.791 | 0.926× | 2.744 | 0.894× |
| Mech fold · compiler only | 4.370 | 3.144× | 64.708 | 0.911× | 2.809 | 0.915× |
| [Mech fold](../both.mec) | 3.573 | 2.571× | 63.000 | 0.887× | 2.783 | 0.906× |

The fixed costs still matter here. Fast Mech used **1.513×** Rust's
preloaded time on the example.

### What changed

- The compiler borrows input lines for local word comparisons and numeric
  conversions. It finds word boundaries in blocks and parses signed decimal
  digits eight at a time where the length permits.
- Integer row maps and sums can handle four elements per iteration.
  Arithmetic errors count only in the selected branch. Sums still run in
  source order, including overflow checks. A scalar loop handles the tail.
- Row builders keep spare capacity. A fold can alternate two buffers and
  keep its current buffer on an unchanged step. Appending cells can use
  a temporary row's storage when the compiler proves every possible source
  is private and the append is its only read.
- The revised fold parses nonempty lines in one pass. It chooses translation
  or reflection once per instruction, avoiding two multiplications per
  active jump. It still uses `final := program_fold([], spread)`.

One remaining type-checking gap affects a shorter variant. A match that
returns `moved` in one arm and `[moved a b]` in the other fails because
the inferred row lengths are `N` and `N + 2`. The compact solution keeps
the filtered `split` row so its length can be zero or two.

## Earlier comparison · puzzle

The tables below preserve the original 31-round run with the previous
compiler and fold. Their Rust baseline comes from that same run.

Each run processed 5,848 bytes, 194 instructions with CRLF separators and
no final newline. It returned `19499804` and `133737155209166`.

| Program | Preloaded (µs) | × Rust | Stdin (µs) | × Rust | Launch (ms) | × Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [C17 local](reference.c) | 26.853 | 0.78× | 127.583 | 0.83× | 3.497 | 0.94× |
| [Rust · maneatingape](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day11.rs) | 34.479 | 1.00× | 153.750 | 1.00× | 3.736 | 1.00× |
| [Mech fast](../fast.mec) | 57.605 | 1.67× | 173.625 | 1.13× | 3.459 | 0.93× |
| Mech fold · 28 lines | 160.318 | 4.65× | 285.542 | 1.86× | 3.626 | 0.97× |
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

## Earlier comparison · example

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
| Mech fold · 28 lines | 5.003 | 3.57× | 79.167 | 0.94× | 3.619 | 0.91× |
| [Rust · Fadi88](https://github.com/Fadi88/AoC/blob/master/2026/days/day11/src/lib.rs) | 5.187 | 3.70× | 100.333 | 1.19× | 3.941 | 1.00× |
| [C++ · DeadlyRedCube](https://github.com/DeadlyRedCube/AdventOfCode/blob/main/2026/D11.ixx) | 5.295 | 3.77× | 129.709 | 1.54× | 3.804 | 0.96× |
| Mech original | 7.323 | 5.22× | 93.333 | 1.11× | 3.649 | 0.92× |

## Measurement

The comparisons ran on an Apple M1 Mac mini with 8 GB RAM and macOS 27.2.1. Each reported multiple is
the row median divided by the **maneatingape Rust** median for that window.
The [harness](compare.py) checks the two answers and exit status. The
sample files record batch sizes and input hashes.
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

For the latest run, use Advent revision `6822a3a141379e5bea1a2ea1846cf094bbdb9088`
for both builds. The before compiler is `285de87e6d4fa9306294882687f01629c98eed29`.
The after compiler is `8b794d82bd2c5835b9cb9929c7f879359ccddf1f`.
The Rust baseline and local C implementation are the same in both runs.

For the previous comparison, the optimized compiler revision is `285de87e6d4fa9306294882687f01629c98eed29`.
The earlier compiler revision is `79230467fa7ab62edd8e5023d89641ca6097814e`.
The earlier Advent sources are at `e82c5df05cd2ae2c8b1e25f98d41372487d1960b`.
The fast source is identical in both versions. The compiler-only fold
uses the earlier Advent source with the optimized compiler.
The original Mech row used Advent commit `3e20f678e0118f0ec350e937e3cbca1a5632af0d`
and compiler commit `51aa7746b1e874e16b421770dfca4e14521e7ebc`.
Use the compiler and standard library from the same checkout. The measured
toolchains were Rust 1.98.0, Apple Clang 17 and Nim 2.4.2 using its C
backend. [Build commands](build-solvers.py) show optimization flags and
the adapters for stdin, answer formatting, and timing. Nim uses
`-d:danger`. The C and C++ builds target Apple M1.

Start with the earlier revisions. Set `AOC` to the Advent checkout,
`MECH` to the matching Mech checkout with its release compiler built,
and `INPUT` to the puzzle file. Use absolute paths. Run these commands
in a fresh scratch directory.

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

For the new comparison, run the build loop with the earlier checkouts as
shown above. Then set `MECH` and `AOC` to the optimized checkouts. Export
the previous fold to a scratch file so both revisions use the same driver.

```sh
python3 build-solvers.py
git -C "$AOC" show e82c5df05cd2ae2c8b1e25f98d41372487d1960b:day-11/both.mec > old-fold.mec
for pair in old-fold:compact11 fast:fast11 both:fold11; do
  name=${pair#*:}
  source="$AOC/day-11/${pair%:*}.mec"
  if [ "$name" = compact11 ]; then source="$PWD/old-fold.mec"; fi
  "$MECH/target/release/mech" build --offline --backend cranelift --host thin \
    --workspace-root "$MECH" --config "$AOC/day-11/run.mcfg" \
    --out "$PWD/$name" --keep-project "$source"
  python3 "$AOC/day-11/verify-both.py" "./$name"
  python3 mech-probe.py "$name"
done
python3 compare.py "$INPUT" 19499804 133737155209166 --root "$AOC" \
  --rounds 101 --output optimization-rerun.json \
  --program rust ./ape ./ape 100 --program c-local ./cref ./cref 100 \
  --program fast-before ./selectfast ./selectfast-time 100 \
  --program fast ./fast11 ./fast11-time 100 \
  --program fold-before ./both11 ./both11-time 100 \
  --program fold-compiler ./compact11 ./compact11-time 100 \
  --program fold ./fold11 ./fold11-time 100
```

To repeat the latest run, keep `fast11`, `fold11` and their probes from
the before compiler. Set `MECH` to the after checkout and rebuild the two
unchanged sources in the same scratch directory.

```sh
for pair in fast:fast-current both:fold-current; do
  name=${pair#*:}
  "$MECH/target/release/mech" build --offline --backend cranelift --host thin \
    --workspace-root "$MECH" --config "$AOC/day-11/run.mcfg" \
    --out "$PWD/$name" --keep-project "$AOC/day-11/${pair%:*}.mec"
  python3 "$AOC/day-11/verify-both.py" "./$name"
  python3 mech-probe.py "$name"
done
python3 compare.py "$INPUT" 19499804 133737155209166 --root "$AOC" \
  --rounds 101 --output parity-rerun.json \
  --program rust ./ape ./ape 100 \
  --program fast-before ./fast11 ./fast11-time 100 \
  --program fast ./fast-current ./fast-current-time 100 \
  --program fold-before ./fold11 ./fold11-time 100 \
  --program fold ./fold-current ./fold-current-time 100 \
  --program c-local ./cref ./cref 100
```

To repeat the earlier comparison with the other languages, use the
previous checkouts and the original batch sizes.

```sh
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
