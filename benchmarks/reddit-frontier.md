# Advent of Code 2026 Reddit benchmark

All Mech timings use the standalone thin Cranelift AOT build with the existing puzzle sources and capability grants. The buffered window starts with input in memory and includes the solver call and answer staging. The Day 2 Part 2 reference in the main buffered table receives an already validated Rust string. The separate raw-byte comparison starts before UTF-8 validation for both implementations. The two process windows use the actual standalone applications and deliver the same bytes through stdin.

| Case | Buffered reference | Mech buffered | Reference buffered | Buffered ratio | Launch to exit | Stdin to answer |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Day 1, Part 1 | ednl C | 1.393 µs | 2.435 µs | 0.572× | 1.003× | 0.698× |
| Day 1, both | ednl C | 1.497 µs | 2.288 µs | 0.654× | 0.995× | 0.679× |
| Day 2, Part 1 | Posted packed Rust | 0.036 µs | 0.073 µs | 0.493× | 1.004× | 0.499× |
| Day 2, Part 2 | ThunderChaser Rust | 0.011 µs | 0.006 µs | 2.031× | 1.002× | 0.796× |
| Day 3, Part 1 | ednl C | 15.332 µs | 20.427 µs | 0.751× | 0.970× | 0.877× |
| Day 3, Part 2 | maneatingape Rust | 244.753 µs | 276.276 µs | 0.886× | 0.853× | 0.790× |
| Day 4, Part 1 | p88h Nim | 15.911 µs | 85.871 µs | 0.185× | 0.930× | 0.537× |
| Day 4, Part 2 | p88h Nim | 9.904 µs | 35.409 µs | 0.280× | 0.938× | 0.675× |
| Day 4, both | p88h Nim | 20.529 µs | 97.289 µs | 0.211× | 0.915× | 0.593× |

Ratios divide the Mech median by the fastest reproduced public submission in that timing window. The native harness times Day 1 and Day 2 against the eager-binding C executables at the same macOS 11.0 deployment floor. The Python harness times the Day 3 and Day 4 processes. Day 3 uses a common LF-normalized grid. Day 4 uses the same LF-normalized and LF-terminated barcodes for every entry. A separate local C control is recorded below.

Day 1 selects the requested ends while grouping equal decimal IDs. The compiler reserves four KiB of counters for the fused loop and clears them with vector stores on Apple silicon. A lower stack allowance retains heap allocation. The host lends a caller-owned 16 KiB prefix and separate storage for ranked keys when the compiler admits both. Longer streams grow through EOF. Bit masks select tied keys in order. The puzzle took 1.497 µs buffered against 2.288 µs for ednl C. [ednl Day 1](https://github.com/ednl/adventofcode/blob/main/2026/01.c)

The standalone Day 1 Part 1 program selects three sort positions inside the gather. The compiler proves that the gather uses the matching histogram column, the range has fixed bounds, and the intermediate table and indices have no other consumers. It reuses the existing ranked histogram for the requested prefix. The unchanged source took 12.95 µs before and 1.39 µs after in the same buffered run. ednl C took 2.43 µs on the same bytes. The C Part 1 driver uses the posted histogram for the shared fixed-width puzzle input. The earlier combined table covers Part 2 using the authored two-result program. [ednl Day 1](https://github.com/ednl/adventofcode/blob/main/2026/01.c)

Two additional Day 1 launch trials deferred copies used when the inline input grows. The linked binaries retained an eager memcpy import for other callers. Paired intervals for both trials included the original host timing in each case. The existing standalone Part 1 host measured 0.999× in this recheck.

The interleaved launch audit checked the same 8,047 input bytes and both answers. Mech went from 1,119.88 µs to 1,104.58 µs against 1,109.75 µs for C. The ratio was 0.9953× with a paired 95% interval of 0.9942–0.9959×. Stdin-to-answer measured 0.679× with blocking delivery and 0.624× with select.

The C entry is timed on its fixed puzzle layout. The size sweep uses the variable-size Reddit submissions on the same generated IDs.

| Day 1 IDs | Fastest reproduced reference | Mech buffered | Mech / reference |
| ---: | --- | ---: | ---: |
| 10 | maneatingape Rust | 0.124 µs | 0.904× |
| 100 | maneatingape Rust | 0.312 µs | 0.646× |
| 1,000 | Terje Rust | 0.788 µs | 0.548× |
| 10,000 | Terje Rust | 5.929 µs | 0.669× |
| 100,000 | Terje Rust | 49.748 µs | 0.622× |
| 1,000,000 | Terje Rust | 487.420 µs | 0.615× |

Day 2 Part 1 performs the byte lookup and adjacent comparisons on packed bytes. The thin host lends its stdin buffer to the native entry and receives a word. The single-line machine code is unchanged and measured 36.14 ns buffered, or 0.493× posted Rust. The paired entry-only runs matched on 10 and 100,000 instructions and the puzzle. [Posted Rust function](https://www.reddit.com/r/adventofcode/comments/1ybkyok/2026_day_2_part_1_rust_in_under_100ns/)

The compiler emits a second entry for scan misses. It skips LF and CRLF, keeps the preceding mapped value across lines, and counts directly from the same input bytes. On a map miss the thin host checks UTF-8 before reporting a missing key. The multiline puzzle went from 1.895 µs to 1.409 µs, and the 100,000-instruction multiline case went from 153.35 µs to 102.08 µs. The native object went from 3,720 to 2,600 bytes and has no host helper imports. The standalone executable is 33,952 bytes, and the byte entries fit the previous 1,360-byte native code limit. The public CLI and 3,390 differential cases passed, including unmapped Unicode characters and invalid UTF-8 after an earlier missing key.

| Day 2 Part 1 instructions | Mech buffered / posted Rust |
| ---: | ---: |
| 10 | 0.880× |
| 100 | 0.733× |
| 1,000 | 0.513× |
| 10,000 | 0.512× |
| 100,000 | 0.523× |
| 1,000,000 | 0.521× |

For Day 2 Part 2, the compiler packs the fixed search order into a byte table. When a preferred byte is present in the prefix, the thin host proves that successive 256-byte blocks are ASCII and contain no LF. An ambiguous block starts an exact scan over its suffix. When the preferred byte is absent, one vector pass checks the input and ranks matches. ASCII multiline input uses the shared vector line counter.

The private stdin buffer can also hold the joined Unicode text. The thin host validates UTF-8 across the original input, packs away LF and CRLF in place, and counts graphemes after joining. Allocator instrumentation measured one allocation before and zero after on two Unicode controls. The short Unicode control went from 0.221 µs to 0.184 µs. The 87,500-byte control went from 610.9 µs to 609.7 µs. Buffered Unicode runs prepare a fresh input before timing each call.

The posted Rust function takes 5.62 ns with an already-validated string. It uses the byte length of a single trimmed line. Mech joins the lines and counts Unicode graphemes. Rust with that behavior measured 114.85 ns. [Day 2 submissions](https://www.reddit.com/r/adventofcode/comments/1yapqcy/2026_day_2_solutions/?sort=top)

The raw-byte audit keeps the posted Rust function body and includes validation. It takes the fastest observed Rust wrapper at each size from standard UTF-8 validation, Rust’s ASCII check, and a NEON ASCII check. Each ASCII wrapper uses full UTF-8 validation if it encounters a high byte. On the puzzle, Mech took 11.42 ns and the fastest raw Rust wrapper took 12.57 ns.

| Day 2 Part 2 instructions | Mech / posted Rust (&str) | Mech / behavior-matched Rust | Raw Mech / fastest raw Rust |
| ---: | ---: | ---: | ---: |
| 10 | 0.752× | 0.261× | 0.633× |
| 100 | 0.805× | 0.196× | 0.659× |
| 1,000 | 2.003× | 0.106× | 0.942× |
| 1,086 (puzzle) | 2.031× | 0.099× | 0.908× |
| 10,000 | 12.380× | 0.079× | 0.742× |
| 100,000 | 117.334× | 0.077× | 0.662× |
| 1,000,000 | 2049.682× | 0.135× | 0.999× |

The Apple silicon thin host reads the first two KiB into a stack buffer and then grows through EOF. It resolves allocation, diagnostics, and process termination functions on first use. Against eager-binding C at the same deployment target, native launch measured 1.0040× and 1.0020×. Native stdin-to-answer measured 0.499× and 0.796×. [ednl Day 2](https://github.com/ednl/adventofcode/blob/main/2026/02.c)

The earlier startup audit found a 23.8 µs and 28.3 µs delay by entry to `main`. In a control with the same input and output loop, increasing imports from 2 to 13 added 39.0 µs to launch. The 1,101-round uninstrumented linker recheck measured 1.0015× and 0.9999×. Part 2’s paired interval includes parity. A separate uninstrumented recheck put Mech a few microseconds behind in both parts. The current host remains the shared choice. The instrumented traces use extra clock and output calls and change launch behavior. [Apple dyld startup design](https://github.com/apple-oss-distributions/dyld/blob/main/doc/dyld4.md)

Two additional Day 2 builds left either both cold imports or just the error accessor lazy while binding descriptor I/O at launch. They measured 1.015× and 1.012× for Part 1 and 1.008× and 1.010× for Part 2 against C. The existing host measured 1.000× and 1.003× in that same run, with paired intervals spanning parity. The selective binding layouts added a lazy-pointer page and were slower in paired trials.

The current build passed eight targeted public CLI tests. Additional checks covered 145 process and descriptor cases, 254 grid case-parts, and every barcode of length one through eight over three colors and a wildcard.

Day 3 lowering uses the ARM64 widening sum across eight 16-bit lanes and reuses its widened result. The packing host proves LF row widths and reuses the stride without splitting the text a second time. Part 1 measured 0.751× of ednl C. Part 2 measured 0.886× of maneatingape Rust. Sampling puts most Part 2 CPU time in the rotated-grid kernel. [Arm UADDLV](https://support.arm.com/documentation/111108/2025-09/SIMD-FP-Instructions/UADDLV--Unsigned-sum-long-across-vector-)

The Day 4 compiler proves that the recursive checks search for the first compatible period. The Apple silicon build validates palette membership and finds row boundaries in 64-byte blocks. A CRLF-aware decoder can resume at the first unprocessed row. It verifies each carriage return against its next byte and excludes it from the row width. The joined search can reuse the validated prefix when it follows the same text and palette. The scalar paths handle unsupported, incomplete and invalid rows. All puzzle sources and capability grants have the same hashes.

The original CRLF attachment took 83.11 µs before and 25.89 µs after for both parts in the same buffered run. The paired LF intervals included parity for Part 1 and for the combined solver. The table below records the original bytes separately from the common LF fixture.

The fastest buffered Reddit references I reproduced were ednl C for Day 1, the packed Rust and memchr Rust submissions for Day 2, ednl C and maneatingape Rust for Day 3, and p88h Nim for Day 4. The separate Day 3 AVX timing remains unverified. [Day 3 AVX discussion](https://www.reddit.com/r/adventofcode/comments/1yc1swc/2026_day_3_part_2_is_there_a_faster_way/)

- [ednl Day 1](https://github.com/ednl/adventofcode/blob/main/2026/01.c)
- [ednl Day 2](https://github.com/ednl/adventofcode/blob/main/2026/02.c)
- [ednl Day 3](https://github.com/ednl/adventofcode/blob/main/2026/03alt.c)
- [maneatingape Day 3](https://github.com/maneatingape/advent-of-code-rust/blob/main/src/year2026/day03.rs)
- [p88h Day 4](https://github.com/p88h/aoc2026/blob/main/src/day04.nim)

The raw dataset includes source hashes, verified answers, individual timings, paired intervals, and profile records. [Download the compressed samples](reddit-frontier.json.gz)

## Day 4 local C control

p88h’s Nim solution was compiled to C and built with Clang at `-O3`. It intersects eight color masks per word and rejects candidate periods early. The local C control checks short rows in one word and shares its row scan with the joined barcode. Its fast path assumes valid puzzle colors. All timed programs receive the same LF-normalized bytes.

| Day 4 | p88h Nim | Mech | Local C | Mech / local C |
| --- | ---: | ---: | ---: | ---: |
| Part 1 | 85.87 µs | 15.91 µs | 24.71 µs | 0.644× |
| Part 2 | 35.41 µs | 9.90 µs | 21.32 µs | 0.464× |
| Both | 97.29 µs | 20.53 µs | 31.75 µs | 0.646× |

On both parts in the LF buffered run, p88h Nim took 97.29 µs, maneatingape Rust took 172.80 µs, and ednl C took 183.66 µs. Fadi88 Rust and Terje Rust also ran on these bytes. Launch-to-exit medians were 2.211 ms for Mech and 2.278 ms for local C. [p88h Day 4](https://github.com/p88h/aoc2026/blob/main/src/day04.nim)

The public Day 4 regression test passed, including a CRLF pair split across blocks and a bare CR after a valid prefix. Independent checks covered 87,380 short rows, 561 additional case-parts, 214 mixed-ending and boundary inputs, and 126 matching failure cases.

## Day 4 on the original CRLF input

| Day 4 | Mech before | Mech | p88h Nim | Local C | Mech / local C |
| --- | ---: | ---: | ---: | ---: | ---: |
| Part 1 | 78.53 µs | 15.91 µs | 87.47 µs | 31.90 µs | 0.499× |
| Part 2 | 10.56 µs | 10.58 µs | 37.84 µs | 28.53 µs | 0.371× |
| Both | 83.11 µs | 25.89 µs | 98.36 µs | 35.96 µs | 0.720× |

This run used the original 27,934-byte attachment. p88h Nim, Terje Rust and Fadi88 Rust passed the raw answer check. Ednl C and maneatingape Rust passed on the common LF representation. The combined buffered comparison with local C gave a paired interval of 0.684–0.767×. The combined CRLF executable measured 0.915× from launch to exit and 0.585× from stdin to answer against the fastest verified public reference in each window.
