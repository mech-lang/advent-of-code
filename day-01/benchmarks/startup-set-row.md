# Day 1 after compiler startup and set projection changes

The raw two-part Mech program ran at integration revision `db94eb1415`. All seven implementations received the same bytes, ranked once and printed two checked products. Medians use 40 fresh processes per implementation, input and timing window. The thin AOT binary accepts the input on stdin with its grants bound at build time. The managed executable uses runtime grants. Ratios divide each Mech median by the named reference. [Raw two-part samples](startup-set-row-two-part.json) · [Earlier measurements](two-part-timings.md)

## Process launch through exit

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | Lua on ms | JIT ms (× Lua on) | Lua off ms | Interpreter ms (× Lua off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.771 | 2.712 (0.98×) | 4.378 (1.58×) | 2.992 | 15.875 (5.31×) | 2.894 | 16.591 (5.73×) |
| 100 | 4 | 2.788 | 2.748 (0.99×) | 4.409 (1.58×) | 3.091 | 15.934 (5.15×) | 2.962 | 16.708 (5.64×) |
| 1,000 | 4 | 2.763 | 2.857 (1.03×) | 4.448 (1.61×) | 3.226 | 15.880 (4.92×) | 3.148 | 16.710 (5.31×) |
| 100 | 12 | 2.827 | 2.683 (0.95×) | 4.559 (1.61×) | 3.037 | 15.857 (5.22×) | 3.096 | 16.905 (5.46×) |
| 1,000 | 120 | 2.919 | 2.873 (0.98×) | 4.630 (1.59×) | 3.463 | 16.010 (4.62×) | 4.262 | 16.856 (3.96×) |
| 10,000 | 120 | 3.497 | 3.297 (0.94×) | 5.078 (1.45×) | 6.397 | 16.557 (2.59×) | 15.446 | 17.523 (1.13×) |
| 100,000 | 120 | 8.343 | 6.841 (0.82×) | 8.807 (1.06×) | 37.444 | 20.648 (0.55×) | 127.589 | 24.354 (0.19×) |
| 2,012 (puzzle) | 500 | 3.048 | 2.962 (0.97×) | 4.850 (1.59×) | 4.422 | 16.403 (3.71×) | 11.925 | 17.090 (1.43×) |

## Waiting on stdin through the second answer

Timing starts when the program has consumed the first input byte and includes the rest of stdin, EOF, and both flushed answer lines. Mech JIT compiles before its first read. LuaJIT traces running loops as the program executes.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | Lua on ms | JIT ms (× Lua on) | Lua off ms | Interpreter ms (× Lua off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.062 | 0.077 (1.23×) | 0.462 (7.41×) | 0.092 | 0.447 (4.86×) | 0.091 | 0.506 (5.57×) |
| 100 | 4 | 0.095 | 0.093 (0.98×) | 0.471 (4.95×) | 0.201 | 0.446 (2.22×) | 0.112 | 0.508 (4.53×) |
| 1,000 | 4 | 0.109 | 0.107 (0.98×) | 0.485 (4.43×) | 0.408 | 0.469 (1.15×) | 0.375 | 0.554 (1.48×) |
| 100 | 12 | 0.101 | 0.094 (0.93×) | 0.473 (4.68×) | 0.211 | 0.455 (2.16×) | 0.126 | 0.516 (4.10×) |
| 1,000 | 120 | 0.135 | 0.118 (0.87×) | 0.570 (4.21×) | 0.587 | 0.558 (0.95×) | 1.354 | 0.607 (0.45×) |
| 10,000 | 120 | 0.505 | 0.279 (0.55×) | 0.754 (1.49×) | 3.392 | 0.760 (0.22×) | 12.298 | 1.026 (0.08×) |
| 100,000 | 120 | 3.388 | 1.839 (0.54×) | 2.530 (0.75×) | 32.234 | 2.895 (0.09×) | 122.471 | 5.345 (0.04×) |
| 2,012 (puzzle) | 500 | 0.249 | 0.162 (0.65×) | 0.867 (3.49×) | 1.521 | 0.882 (0.58×) | 8.933 | 0.839 (0.09×) |

## Adjacent compiler comparisons

Each entry uses 32 randomized pairs on the identical two-output program and input. Times are medians in milliseconds. The paired saving is the median of the before-minus-after differences within individual pairs. [All paired samples](startup-set-row-compiler-pairs.json)

| Window | IDs / distinct | Mode | Earlier ms | Current ms | Paired saving ms |
| --- | ---: | --- | ---: | ---: | ---: |
| Launch | 10/4 | interpreter | 18.905 | 16.012 | 2.929 |
| Launch | 10/4 | jit | 18.406 | 15.818 | 2.516 |
| Launch | 1000/120 | interpreter | 20.396 | 16.080 | 4.353 |
| Launch | 1000/120 | jit | 18.564 | 16.009 | 2.596 |
| Launch | 2012/500 | interpreter | 25.196 | 16.213 | 8.952 |
| Launch | 2012/500 | jit | 18.976 | 16.389 | 2.568 |
| Response | 10/4 | interpreter | 0.576 | 0.502 | 0.074 |
| Response | 10/4 | jit | 0.536 | 0.443 | 0.086 |
| Response | 1000/120 | interpreter | 2.071 | 0.605 | 1.468 |
| Response | 1000/120 | jit | 0.647 | 0.549 | 0.098 |
| Response | 2012/500 | interpreter | 6.898 | 0.841 | 6.050 |
| Response | 2012/500 | jit | 0.966 | 0.876 | 0.086 |

## What changed

The source catalog now creates concrete runtime factories on first use. In a separate two-part 10-ID comparison, median catalog setup fell from 3.296 to 1.099 ms. Tests exercised the actual registrations, all 3,290 concrete factories, and fallback lookup. Cranelift now reuses its validation result when the cleanup pass makes no changes to the verified IR. Direct fresh native compilation of the two-output program fell from 1.831 to 1.684 ms.

The parser skips unnecessary operator probes at sealed delimiters and uses one borrowed traversal for recovery checks. Across 19,188 tight parsing-budget cases, parser trees, IDs, diagnostics and statistics matched the earlier compiler. The two-part source-to-artifact phase fell from 5.133 to 4.795 ms in a separate matched comparison.

The interpreter now extracts a canonical set’s ordered u64 keys directly into the admitted row. This retains the usual snapshot publication and shape checks. Tests cover both source and decoded bytecode, empty and changing sets, rejection without publication when a finite element limit is exceeded, and a successful subsequent turn.

The hosted JIT launcher also uses the ordinary Mech compiler allocator. An independent pair on the puzzle measured 18.708 ms with its old allocator and 18.195 ms with the standard compiler allocator. This measurement applies to the launcher. The other compiler changes apply through the corresponding library and compiler entry points.

LuaJIT recorded zero traces on the 10-ID input with JIT enabled, seven on the 100-ID/four-key input and thirteen on the puzzle. Mech eagerly compiles the application before its first read. Each traced run checked both products. [LuaJIT command-line documentation](https://luajit.org/running.html) · [Phase measurements, trace logs and checks](startup-set-row-diagnostics.json)

Reproduction uses the build and timing commands in the earlier two-part report, with the revision above and the exact run configuration in the diagnostic JSON. Part 1 has its own matched comparison. [Two-part procedure](two-part-timings.md) · [Part 1 results](startup-set-row-part1.md)

## Native build checks

The interpreter, JIT, managed AOT and both standalone builds passed 11 fixtures each. Compiling the two-part source and its archived bytecode produced byte-identical standalone executables. The full puzzle input returned 208811148 and 36672000 in every mode.

The native builder derives an application name from its input filename. A dotted stem such as `both.final.mecb` produces an invalid application name when only `--out` is supplied. Passing `--name both` works with the same bytecode and produces the same binary. [Build checks and error output](startup-set-row-diagnostics.json)

## Rejected eager native call layouts

The candidate prepared shared layouts for native calls before execution. Six scalar reads in the two-part program already use a dedicated path. Preparing layouts for these sites shifted allocations to JIT preparation. The full 10-ID run went from 76,593 to 76,587 allocations for two answers and from 64,984 to 65,021 for one.

Across 64 randomized trials with the baseline and candidate launchers copied into the same directory, the median paired change on 10 IDs was +0.019 ms from launch and +0.007 ms from the first input byte through both answers. We reverted the candidate. [Paired timings, call sites and allocation counts](fixed-layout-evaluation.json)
