# Day 8 AOT register allocation in the hosted JIT

Thin AOT, the hosted interpreter, and both JIT policies start from the same
source-derived control lowering. The throughput JIT already uses the
AOT optimization level and backtracking allocator. The trial changed only
the default JIT's allocator to backtracking. It kept the targeted control
passes and left Cranelift's general optimization level at `none`.

Backtracking alone sped up preloaded runs but increased fresh launch time
on all four inputs. The default JIT keeps single-pass allocation. The
throughput JIT and thin AOT took about 225 µs each on the preloaded
4,096-letter input.
[Mech source](../compact.mec) · [Run configuration](../run.mcfg) · [Paired samples](aot-allocator-jit.json)


## Launch to exit (ms)

Fresh source admission, compilation, stdin, stdout, and exit are timed in the hosted modes. Thin AOT compiles at build time.

| Input | Default JIT | Allocator trial | Throughput JIT | Thin AOT | Interpreter | LuaJIT `-jon` | LuaJIT `-joff` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.887 | 13.113 | 12.778 | 2.278 | 11.586 | 2.785 | 2.673 |
| Puzzle | 11.951 | 13.093 | 12.864 | 2.291 | 11.576 | 2.817 | 2.700 |
| Start 1,000,000 | 12.106 | 13.047 | 12.928 | 2.328 | 11.614 | 2.837 | 2.758 |
| Length 4,096 | 12.718 | 13.475 | 13.315 | 2.579 | 15.137 | 3.940 | 7.594 |

## Stdin to both answers (µs)

Timing begins after the process consumes one witness byte and ends after both answer lines are read.

| Input | Default JIT | Allocator trial | Throughput JIT | Thin AOT | Interpreter | LuaJIT `-jon` | LuaJIT `-joff` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 139.9 | 140.8 | 147.8 | 55.8 | 140.0 | 162.9 | 110.2 |
| Puzzle | 127.4 | 127.7 | 127.9 | 51.7 | 141.1 | 174.6 | 115.0 |
| Start 1,000,000 | 150.2 | 155.7 | 155.9 | 55.7 | 157.2 | 199.2 | 123.8 |
| Length 4,096 | 904.3 | 643.2 | 421.4 | 338.8 | 3668.1 | 1293.5 | 4911.1 |

## Preloaded input to both formatted answers (µs)

| Input | Default JIT | Allocator trial | Throughput JIT | Thin AOT | Interpreter | LuaJIT `-jon` | LuaJIT `-joff` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 2.103 | 1.569 | 1.159 | 0.970 | 8.506 | 5.758 | 13.617 |
| Puzzle | 3.487 | 2.454 | 1.539 | 1.375 | 15.642 | 7.383 | 22.643 |
| Start 1,000,000 | 3.810 | 2.623 | 1.675 | 1.512 | 16.026 | 7.570 | 23.854 |
| Length 4,096 | 758.354 | 475.755 | 224.594 | 224.729 | 3523.776 | 774.500 | 4612.500 |

## Ratios to LuaJIT

Each entry lists launch, stdin, and preloaded ratios in that order.
The interpreter uses LuaJIT `-joff`. Both JIT policies use LuaJIT `-jon`.

| Input | Default JIT | Throughput JIT | Interpreter |
| --- | ---: | ---: | ---: |
| Example | 4.268× / 0.859× / 0.365× | 4.588× / 0.907× / 0.201× | 4.334× / 1.270× / 0.625× |
| Puzzle | 4.243× / 0.730× / 0.472× | 4.567× / 0.733× / 0.208× | 4.288× / 1.227× / 0.691× |
| Start 1,000,000 | 4.267× / 0.754× / 0.503× | 4.556× / 0.783× / 0.221× | 4.210× / 1.269× / 0.672× |
| Length 4,096 | 3.228× / 0.699× / 0.979× | 3.380× / 0.326× / 0.290× | 1.993× / 0.747× / 0.764× |

## Compilation phases and verification

For the example, the default JIT spent 2.971 ms on source admission
and configuration, 2.592 ms compiling Mech source, and 2.133 ms
lowering and generating machine code. Machine code preparation rose to
3.009 ms in the allocator trial and 3.061 ms in the throughput JIT.
These are medians from 21 separately instrumented launches per mode.

The Apple M1 Mac mini ran 31 measured launches per case and window after
three warmups. Mode order was shuffled within each round. Preloaded input
alternated two seeds in 31 timed batches per process across three measured
processes after one warmup process. The preloaded AOT driver links the
standalone build's Cranelift object and calls its borrowed-input entry.
The hosted and AOT drivers use their respective Rust host allocators.
Every timed process or preloaded run checked both complete answers against
an independent integer reference. Additional checks covered Unicode and
CRLF, blank lines, zero-length windows, malformed input, checked overflow,
and denied capabilities.

[Process LuaJIT reference](compact-indexed.lua) · [Preloaded LuaJIT reference](compact-preloaded.lua)
