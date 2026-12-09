# Day 8 Part 1 prebuilt program

The standard `mech build --emit bytecode` command prepared one canonical
program from the Day 8 source. The thin AOT build and a prototype hosted
runner both accepted that same file. Thin AOT emitted a byte-for-byte
identical object when built from source and from the bytecode. The
prototype loaded and validated the bytecode on each launch. It then
prepared the interpreter or generated native JIT code using the same
compiler lowering as the source route. The prototype calls
`decode_program_artifact_bytecode_v1` before handing the artifact to
the existing hosted interpreter or JIT. The native build uses
`mech build --backend cranelift --host thin` with the bytecode file
as its input.

Preparing the bytecode is a separate build step outside the launch
measurement. The prototype receives its run capabilities from the same
configuration as the source route, reads puzzle input from stdin, and
publishes the answer through the same hosted transaction. Ratios below
1× favor Mech over the corresponding LuaJIT mode.

## Launch to exit (ms)

| Input | Interpreter source | Interpreter prebuilt | Prebuilt / LuaJIT -joff | JIT source | JIT prebuilt | Prebuilt / LuaJIT -jon | Throughput JIT source | Throughput JIT prebuilt | Prebuilt throughput / LuaJIT -jon | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 17.110 | 8.355 | 4.337× | 17.722 | 9.064 | 4.611× | 19.056 | 10.318 | 5.249× | 1.531 |
| Puzzle | 17.129 | 8.365 | 4.229× | 17.831 | 9.008 | 4.578× | 19.065 | 10.302 | 5.236× | 1.546 |
| Start 1,000,000 | 17.070 | 8.321 | 4.217× | 17.764 | 9.048 | 4.548× | 19.060 | 10.314 | 5.185× | 1.540 |
| Length 4,096 | 17.115 | 8.395 | 4.123× | 17.825 | 9.080 | 4.270× | 19.030 | 10.365 | 4.874× | 1.549 |

## Stdin to answer (µs)

| Input | Interpreter source | Interpreter prebuilt | Prebuilt / LuaJIT -joff | JIT source | JIT prebuilt | Prebuilt / LuaJIT -jon | Throughput JIT source | Throughput JIT prebuilt | Prebuilt throughput / LuaJIT -jon | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 132.792 | 138.417 | 1.356× | 140.333 | 136.167 | 1.321× | 131.041 | 129.583 | 1.258× | 52.625 |
| Puzzle | 147.709 | 140.667 | 1.339× | 148.291 | 128.042 | 1.205× | 143.167 | 137.542 | 1.295× | 53.959 |
| Start 1,000,000 | 140.375 | 131.250 | 1.236× | 143.292 | 138.291 | 1.312× | 142.958 | 137.000 | 1.300× | 53.542 |
| Length 4,096 | 168.750 | 162.167 | 0.874× | 146.584 | 140.041 | 0.589× | 147.833 | 138.083 | 0.581× | 59.500 |

## Example low-latency JIT phases (ms)

| Phase | From source | From prebuilt bytecode |
| :--- | ---: | ---: |
| Source admission and configuration | 7.277 | |
| Compile Mech source | 3.869 | |
| Load and validate bytecode, configuration, and catalog | | 2.782 |
| Lower and generate native code | 2.955 | 2.906 |

The Apple M1 Mac mini ran 61 measured repetitions per mode in randomized
order after five warmups. Process launches received the same prefilled
stdin pipe. The stdin window begins after a witness byte is consumed and
ends when the full answer is published. Each run checked the answer. A
separate verification passed all 40 reference inputs with the three
prebuilt execution policies and checked that invalid input, truncated
bytecode, and denied stdin and stdout grants produce errors without
publishing an answer. The interpreter still enforced its unlimited-work
requirement.

[Raw paired samples](prebuilt-artifact.json) · [Shared AOT and JIT lowering](aot-jit-lowering.md) · [Earlier source startup timings](overload-resolution.md)
