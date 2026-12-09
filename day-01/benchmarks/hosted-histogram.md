# Day 1 ranked histograms in the hosted interpreter and JIT

The hosted runner now uses the same source-derived decimal histogram
and rank selection as thin AOT. Cranelift emits the packed scan for
the JIT. The interpreter executes the same lowering with four
32-bit lanes and typed calls to the host helpers. An input that misses
the packed scan still uses the existing sparse histogram. The hosted
runner compiles the published `raw.mec` and `both.mec` sources directly.

The hosted transaction authorizes the same stdin and stdout operations
and publishes the output lines together. Both lines remain pending
until the calculation completes. The previous hosted interpreter
declined both sources. The previous JIT used the general native route.

## Ratios to LuaJIT

The interpreter compares with LuaJIT `-joff`. Both JIT policies
compare with `-jon`. The Lua reference counts directly in a map,
sorts IDs by frequency and ID, and checks unsigned products.

| Program | IDs | Distinct IDs | Interpreter launch | Interpreter stdin | Interpreter preloaded | JIT launch | JIT stdin | JIT preloaded | Throughput launch | Throughput stdin | Throughput preloaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Part 1 | 10 | 4 | 2.535× | 1.663× | 0.314× | 2.697× | 1.670× | 0.091× | 2.766× | 1.697× | 0.067× |
| Part 1 | 100 | 12 | 2.534× | 1.216× | 0.125× | 2.620× | 0.711× | 0.020× | 2.690× | 0.739× | 0.014× |
| Part 1 | 1,000 | 120 | 2.275× | 0.427× | 0.087× | 2.359× | 0.299× | 0.010× | 2.498× | 0.311× | 0.006× |
| Part 1 | 10,000 | 120 | 1.513× | 0.162× | 0.100× | 1.599× | 0.079× | 0.008× | 1.659× | 0.073× | 0.004× |
| Part 1 | 100,000 | 120 | 0.417× | 0.119× | 0.102× | 0.379× | 0.024× | 0.007× | 0.389× | 0.021× | 0.003× |
| Part 1 | 1,000,000 | 120 | 0.148× | 0.112× | 0.101× | 0.061× | 0.017× | 0.007× | 0.059× | 0.014× | 0.003× |
| Part 1 | 2,012 (puzzle) | 500 | 1.982× | 0.276× | 0.153× | 2.055× | 0.149× | 0.008× | 2.134× | 0.153× | 0.005× |
| Both parts | 10 | 4 | 2.975× | 1.667× | 0.244× | 2.988× | 1.359× | 0.107× | 3.108× | 1.473× | 0.083× |
| Both parts | 100 | 12 | 2.924× | 1.239× | 0.123× | 3.003× | 0.695× | 0.024× | 2.969× | 0.699× | 0.017× |
| Both parts | 1,000 | 120 | 2.761× | 0.425× | 0.088× | 2.687× | 0.322× | 0.010× | 2.719× | 0.301× | 0.006× |
| Both parts | 10,000 | 120 | 1.803× | 0.162× | 0.101× | 1.844× | 0.078× | 0.008× | 1.920× | 0.077× | 0.004× |
| Both parts | 100,000 | 120 | 0.487× | 0.119× | 0.101× | 0.456× | 0.025× | 0.007× | 0.470× | 0.022× | 0.003× |
| Both parts | 1,000,000 | 120 | 0.157× | 0.113× | 0.101× | 0.069× | 0.018× | 0.007× | 0.070× | 0.014× | 0.003× |
| Both parts | 2,012 (puzzle) | 500 | 2.338× | 0.276× | 0.153× | 2.339× | 0.158× | 0.008× | 2.484× | 0.172× | 0.006× |

## Fresh process launch in milliseconds

| Program | IDs | Distinct IDs | Interpreter | Previous JIT | Current JIT | Previous throughput | Current throughput | LuaJIT -joff | LuaJIT -jon | Thin AOT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Part 1 | 10 | 4 | 8.029 | 9.964 | 8.365 | 12.968 | 8.579 | 3.167 | 3.102 | 2.744 |
| Part 1 | 100 | 12 | 8.029 | 10.045 | 8.479 | 12.945 | 8.706 | 3.169 | 3.237 | 2.717 |
| Part 1 | 1,000 | 120 | 7.899 | 10.002 | 8.265 | 13.064 | 8.751 | 3.472 | 3.504 | 2.682 |
| Part 1 | 10,000 | 120 | 8.296 | 10.312 | 8.474 | 13.043 | 8.791 | 5.485 | 5.298 | 2.713 |
| Part 1 | 100,000 | 120 | 10.808 | 12.463 | 8.829 | 15.415 | 9.062 | 25.900 | 23.287 | 3.082 |
| Part 1 | 1,000,000 | 120 | 34.015 | 33.668 | 12.326 | 36.514 | 11.760 | 229.278 | 200.742 | 5.002 |
| Part 1 | 2,012 (puzzle) | 500 | 8.574 | 10.362 | 8.716 | 13.582 | 9.055 | 4.326 | 4.242 | 3.003 |
| Both parts | 10 | 4 | 10.092 | 11.866 | 10.266 | 15.379 | 10.678 | 3.392 | 3.436 | 2.970 |
| Both parts | 100 | 12 | 10.111 | 11.962 | 10.507 | 15.338 | 10.387 | 3.458 | 3.498 | 2.961 |
| Both parts | 1,000 | 120 | 10.201 | 12.121 | 10.262 | 15.406 | 10.384 | 3.695 | 3.819 | 2.985 |
| Both parts | 10,000 | 120 | 10.456 | 12.371 | 10.431 | 15.753 | 10.860 | 5.800 | 5.657 | 2.977 |
| Both parts | 100,000 | 120 | 12.649 | 14.443 | 10.768 | 17.694 | 11.105 | 25.948 | 23.609 | 3.200 |
| Both parts | 1,000,000 | 120 | 35.873 | 35.666 | 14.111 | 38.971 | 14.177 | 229.021 | 203.771 | 5.013 |
| Both parts | 2,012 (puzzle) | 500 | 10.189 | 12.141 | 10.091 | 15.829 | 10.713 | 4.358 | 4.314 | 3.015 |

## Measurement and verification

The Apple M1 Mac mini ran the same source, raw input, and unlimited-work
capability configuration in each Mech comparison. Launch to exit
includes source preparation, compilation, and complete I/O. The stdin
window begins after the child consumes the witness byte. The preloaded
runs alternate two text inputs, then parse, solve, and format each answer
in the timed loop.

The process trials use 31 shuffled samples per mode through 100,000
IDs and 13 at one million. Each preloaded median combines 31 batches
in three fresh processes through 100,000 IDs, and 11 batches per process
at one million. Every process answer and the initial output
on both preloaded inputs was checked against an independent oracle.

Both programs passed 122 fixtures in the interpreter, both JIT
policies, and thin AOT. Cases covered three-digit input, mixed widths,
leading zeros, CRLF, malformed data, ties, unsigned overflow, and
inputs up to one million IDs. The atomic output check forced the
second product to overflow after the first succeeded. Capability
checks covered denied stdin, denied stdout, and finite interpreter
limits. Both thin AOT objects matched their previous bytes.

Paired example checks for Days 2, 4, and 8 returned the same answers.
Fresh launch medians for those examples stayed within 1% of the
previous build in all three hosted modes.

[Part 1 source](../raw.mec) · [Both parts source](../both.mec) · [LuaJIT reference](ranked-histogram.lua) · [Raw samples](hosted-histogram.json)
