# Day 8 Part 1 shared control-plan analysis

Thin AOT, the hosted text interpreter, and the hosted JIT use the same
control-plan emitter for Day 8. The emitter now shares one analysis of
value definitions, readers, and control flow across its optimization passes.
Thin AOT emitted a
byte-for-byte identical `program.o` before and after the change.

The interpreter uses `--interpret`. Ratios compare it with LuaJIT `-joff` and
compare the low-latency JIT with LuaJIT `-jon`. Values below 1× favor Mech.

## Preloaded input (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.523 | 1.527 | 5.688 | 0.269× | 0.409 | 0.408 | 4.719 | 0.086× |
| Puzzle | 1.909 | 1.914 | 5.969 | 0.321× | 0.512 | 0.512 | 4.844 | 0.106× |
| Start 1,000,000 | 2.056 | 2.082 | 6.156 | 0.338× | 0.507 | 0.509 | 4.875 | 0.104× |
| Length 4,096 | 27.896 | 28.151 | 64.625 | 0.436× | 2.010 | 2.021 | 44.625 | 0.045× |

## Stdin to answer (µs)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 173.709 | 174.583 | 107.625 | 1.622× | 171.500 | 175.417 | 106.917 | 1.641× |
| Puzzle | 159.916 | 174.167 | 106.833 | 1.630× | 175.250 | 160.708 | 109.833 | 1.463× |
| Start 1,000,000 | 157.291 | 163.709 | 108.250 | 1.512× | 166.333 | 160.291 | 108.958 | 1.471× |
| Length 4,096 | 192.250 | 203.334 | 188.625 | 1.078× | 176.083 | 167.166 | 246.166 | 0.679× |

## Launch to exit (ms)

| Input | Interpreter before | Interpreter after | LuaJIT `-joff` | Interpreter / LuaJIT | JIT before | JIT after | LuaJIT `-jon` | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 19.463 | 19.244 | 2.080 | 9.251× | 20.072 | 19.998 | 2.070 | 9.660× |
| Puzzle | 19.552 | 19.363 | 2.085 | 9.289× | 20.250 | 20.069 | 2.091 | 9.600× |
| Start 1,000,000 | 19.494 | 19.302 | 2.094 | 9.217× | 20.249 | 20.014 | 2.087 | 9.588× |
| Length 4,096 | 19.506 | 19.400 | 2.157 | 8.993× | 20.151 | 20.126 | 2.218 | 9.073× |

## Example startup phases (ms)

| Phase | Interpreter before | Interpreter after | JIT before | JIT after |
|---|---:|---:|---:|---:|
| Source admission and configuration | 7.751 | 7.753 | 7.746 | 7.736 |
| Compile Mech source | 5.254 | 5.262 | 5.261 | 5.271 |
| Lower and prepare execution | 2.451 | 2.278 | 3.150 | 2.981 |

## Measurement

The Apple M1 Mac mini ran both builds and LuaJIT modes in randomized order
with the same source, inputs, and Mech capability configuration. The
preloaded rows contain 31 batches from each of three measured processes.
They include puzzle input parsing, computation, and result formatting. The
stdin window starts after the process consumes one witness byte and ends
when it publishes the answer. Launch-to-exit includes source compilation,
stdin, and stdout. Each process test used 61 measured rounds with five
warmups and checked the complete answer. The raw samples include the
separately measured resident Mech command.

Both hosted paths passed 40 independent reference cases, the Part 2
example, and missing-capability checks. The hosted interpreter declined
finite work settings. The compiled thin AOT executable returned the
example answer.

Seven public thin-host tests passed in both builds. The same four failed
in both builds. Three fixtures require updates for fallible `parse-u64`.
The strided-period fixture also failed with `join requires a valid separator`.

[Raw paired samples](shared-control-analysis.json) · [Previous startup measurements](startup-comparison.md)
