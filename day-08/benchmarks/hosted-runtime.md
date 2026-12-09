# Day 8 Part 1 interpreter and hosted JIT

[Paired runtime optimization](hosted-runtime-optimization.md)

On the puzzle, the interpreter took 11.72× LuaJIT
`-joff` from launch to exit. The hosted Cranelift JIT took
12.28× LuaJIT `-jon`. With raw text preloaded and setup
complete, the ratios were 232.34× and 163.37×.

The four inputs match the thin AOT comparison. Both Mech executables used
the same single-document form of the published adaptive Part 1 solver. The
LuaJIT reference uses the same backward window search, prefix expansion, and
indexed fallback for the ASCII inputs.
[Mech solver](../password.mec) · [Lua reference](hosted-adaptive.lua) ·
[Preloaded Lua runner](hosted-preloaded.lua) ·
[Thin AOT comparison](thin-aot-line-publication.md)

## Launch to exit (ms)

| Input | Mech interpreter | LuaJIT -joff | Interpreter / LuaJIT | Mech hosted JIT | LuaJIT -jon | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|
| Example | 26.623 | 2.331 | 11.42× | 28.678 | 2.213 | 12.96× |
| Puzzle | 26.953 | 2.299 | 11.72× | 28.376 | 2.310 | 12.28× |
| Start 1,000,000 | 27.159 | 2.328 | 11.67× | 28.481 | 2.306 | 12.35× |
| Length 4,096 | 36.871 | 2.359 | 15.63× | 37.617 | 2.455 | 15.32× |

## After the first stdin byte until the complete answer (µs)

| Input | Mech interpreter | LuaJIT -joff | Interpreter / LuaJIT | Mech hosted JIT | LuaJIT -jon | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|
| Example | 1469.833 | 98.209 | 14.97× | 1287.750 | 101.250 | 12.72× |
| Puzzle | 1854.958 | 103.416 | 17.94× | 1300.458 | 103.625 | 12.55× |
| Start 1,000,000 | 2058.125 | 101.417 | 20.29× | 1360.083 | 104.000 | 13.08× |
| Length 4,096 | 11887.708 | 191.709 | 62.01× | 10681.833 | 248.666 | 42.96× |

## Preloaded raw text to formatted answer (µs)

| Input | Mech interpreter | LuaJIT -joff | Interpreter / LuaJIT | Mech hosted JIT | LuaJIT -jon | JIT / LuaJIT |
|---|---:|---:|---:|---:|---:|---:|
| Example | 1070.779 | 5.750 | 186.22× | 814.478 | 4.844 | 168.15× |
| Puzzle | 1423.111 | 6.125 | 232.34× | 816.852 | 5.000 | 163.37× |
| Start 1,000,000 | 1602.340 | 6.188 | 258.96× | 859.645 | 5.031 | 170.86× |
| Length 4,096 | 10623.594 | 65.000 | 163.44× | 9337.729 | 45.125 | 206.93× |

## Measurement

Launch includes source loading, process startup, real stdin and stdout, and
exit. The first-stdin-byte window uses a pipe and measures until the verified
newline-terminated answer is available. The first byte proves the child has
started consuming input before the timed delivery continues. Each window
uses 61 shuffled measured runs after five warmups.

The preloaded adapter delivers the same raw text as a string argument to the
same solver. Code compilation and interpreter activation are complete before
timing begins. Each timed solve parses the fields and produces the formatted
answer. The interpreter turns use an already-activated resident instance.
The hosted JIT uses already-generated code and a fresh managed invocation.
The input alternates between the original seed and a same-length shifted
seed so every resident turn recomputes. Both answers are checked in every
process, and all four modes consume a byte of every result in the timed
loop. Three fresh processes record 31 batches each after five warmup batches.

LuaJIT completed the following numbers of traces in separate cold/warm
checks with tracing diagnostics enabled. Example 0/35, Puzzle 0/33, Start 1,000,000 0/39, Length 4,096 1/24. These diagnostics are
outside the timing runs.

Apple M1 Mac mini. LuaJIT 2.1.1785763465.
[Raw samples and executable identities](hosted-runtime.json)

## Where time goes

In a separate nine-run puzzle diagnostic, the hosted runner spent a median
of 5.22 ms compiling the source into the canonical
artifact and 6.99 ms lowering that
artifact and generating machine code. These stages finish before the
preloaded benchmark starts.

In two-second profiles of the preloaded puzzle, `memmove` was the highest
named leaf in both Mech paths. The profiles also sampled allocator calls
and `plan_call_memory`. The published thin AOT executable uses a separate
lowering path that specializes the ASCII parsing and prefix construction.
[Phase samples and profile counts](hosted-runtime.json)
