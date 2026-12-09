# Day 8 Part 1 interpreter and JIT

The hosted text interpreter consumes the same fused control lowering and borrowed text
operations as thin AOT and the Mech JIT. It lowers optimized control to register
instructions and executes them in a Rust dispatch loop without generating machine
code. The JIT lowers that control to machine code. Both run the same Mech solver.

The bytecode column uses `hosted_jit --interpret`. The resident column times
the regular Mech interpreter. Mech source and puzzle input are both parsed for
launch-to-exit. The optimized modes select their execution path before stdin capture.

All runs used the same Apple M1 Mac mini, LuaJIT 2.1.1785763465, and unlimited execution allowances.
Ratios divide Mech by its LuaJIT baseline. Values below 1× favor Mech.

## Preloaded input (µs)

| Input | Resident Mech | Mech bytecode | LuaJIT `-joff` | Bytecode / LuaJIT `-joff` | Mech JIT | LuaJIT `-jon` | Mech JIT / LuaJIT `-jon` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Example | 1030.116 | 1.434 | 5.594 | 0.256× | 0.406 | 4.781 | 0.085× |
| Puzzle | 1363.220 | 1.801 | 5.938 | 0.303× | 0.491 | 4.812 | 0.102× |
| Start 1,000,000 | 1537.738 | 1.938 | 6.156 | 0.315× | 0.479 | 4.875 | 0.098× |
| Length 4,096 | 7161.641 | 25.766 | 64.750 | 0.398× | 1.990 | 45.375 | 0.044× |

## Stdin to answer (µs)

| Input | Resident Mech | Mech bytecode | LuaJIT `-joff` | Bytecode / LuaJIT `-joff` | Mech JIT | LuaJIT `-jon` | Mech JIT / LuaJIT `-jon` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Example | 1328.250 | 167.958 | 105.209 | 1.596× | 166.625 | 105.000 | 1.587× |
| Puzzle | 1664.959 | 154.084 | 99.542 | 1.548× | 153.000 | 100.250 | 1.526× |
| Start 1,000,000 | 1853.167 | 149.875 | 100.833 | 1.486× | 152.958 | 101.250 | 1.511× |
| Length 4,096 | 7540.541 | 200.625 | 186.958 | 1.073× | 179.292 | 245.959 | 0.729× |

## Launch to exit (ms)

| Input | Resident Mech | Mech bytecode | LuaJIT `-joff` | Bytecode / LuaJIT `-joff` | Mech JIT | LuaJIT `-jon` | Mech JIT / LuaJIT `-jon` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Example | 24.125 | 20.368 | 2.086 | 9.764× | 21.042 | 2.080 | 10.114× |
| Puzzle | 24.346 | 20.273 | 2.019 | 10.041× | 21.001 | 2.016 | 10.416× |
| Start 1,000,000 | 24.490 | 20.278 | 1.994 | 10.170× | 21.009 | 1.982 | 10.602× |
| Length 4,096 | 30.330 | 20.469 | 2.149 | 9.525× | 21.093 | 2.211 | 9.539× |

## Startup profile

A separate run of 21 example launches per mode found 8.15 ms for source admission
and runtime configuration and 5.24 ms for source compilation. Preparing the
bytecode took 3.05 ms. Preparing and compiling the JIT took 3.71 ms. The measured
host phase for stdin, execution, and publication took 0.11 ms in both modes.

The interpreter and JIT matched 40 independent reference cases, the example with
extra blank lines, and the Part 2 example. Permission checks rejected missing
stdin or stdout grants before publishing. The thin AOT object had the same SHA-256
as the preceding build.

## Measurement

Preloaded timings use 31 measured batches from each of three fresh processes
after five warmup batches. Every batch alternates two inputs and measures parsing
the puzzle text, solving, and producing a formatted result. Mech also validates
the result snapshot. The 4,096-letter input uses eight solves per batch. The
other inputs use 32.

Each cold window uses 61 randomized paired rounds after five warmup rounds.
The stdin window first confirms that the process consumed one real byte. It then
times delivery of the remaining input through the validated answer. The launch
window starts before spawning the process and ends at process exit. Both check
the complete stdout against an independent reference.

[Raw timing samples](shared-text-interpreter.json) · [Previous hosted JIT results](shared-text-jit.md)
