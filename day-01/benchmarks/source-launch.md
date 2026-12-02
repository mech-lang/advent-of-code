# Fresh-process Day 1 compiler benchmarks

Raw Part 1 on compiler `b31b8b908d`, compared with `bc22063b19`. Each trial checked the answer and used identical stdin bytes for all ten commands. Each synthetic input ran for 40 shuffled rounds. The puzzle input ran for 32. For both AOT columns, 1.000× is the time taken by release raw Rust. The JIT and interpreter columns use raw LuaJIT with JIT on and off, respectively. [Compiler, configuration and correctness checks](source-launch-equivalence.json) · [CLI and compiled artifact checks](source-launch-public-verification.json)

## Launch through exit

| IDs | Distinct | Rust (ms) | Managed AOT / Rust | Thin AOT / Rust | JIT / Lua on | Interpreter / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.710 | 1.611× | 0.982× | 6.076× | 6.521× |
| 100 | 4 | 2.648 | 1.642× | 1.035× | 5.853× | 6.045× |
| 1,000 | 4 | 2.693 | 1.633× | 1.029× | 5.412× | 5.629× |
| 100 | 12 | 2.627 | 1.663× | 1.016× | 5.756× | 6.212× |
| 1,000 | 120 | 2.757 | 1.581× | 1.017× | 5.089× | 4.818× |
| 10,000 | 120 | 3.285 | 1.453× | 0.930× | 2.787× | 1.303× |
| 100,000 | 120 | 8.276 | 1.029× | 0.790× | 0.585× | 0.205× |
| 2,012 | 500 | 2.986 | 1.647× | 0.978× | 4.348× | 2.154× |

[Synthetic samples](source-launch-launch.json) · [Puzzle samples](source-launch-input-launch.json)

## Stdin to answer

| IDs | Distinct | Rust (ms) | Managed AOT / Rust | Thin AOT / Rust | JIT / Lua on | Interpreter / Lua off |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.108 | 3.945× | 0.987× | 4.057× | 4.208× |
| 100 | 4 | 0.127 | 3.412× | 0.927× | 2.190× | 3.691× |
| 1,000 | 4 | 0.144 | 3.145× | 0.955× | 1.204× | 1.422× |
| 100 | 12 | 0.128 | 3.388× | 0.966× | 2.103× | 4.096× |
| 1,000 | 120 | 0.172 | 2.988× | 0.860× | 0.974× | 1.435× |
| 10,000 | 120 | 0.544 | 1.285× | 0.553× | 0.236× | 0.193× |
| 100,000 | 120 | 3.460 | 0.723× | 0.499× | 0.090× | 0.053× |
| 2,012 | 500 | 0.275 | 2.703× | 0.659× | 0.529× | 0.748× |

[Synthetic samples](source-launch-response.json) · [Puzzle samples](source-launch-input-response.json)

## Paired changes

On 10 lines, the paired median launch-time reduction was 4.63 ms for the JIT and 1.40 ms for the interpreter. The median changes after the first stdin read were under 0.01 ms. The bytecode, managed descriptor, managed object and thin Cranelift object for Part 1 were byte-identical across these compiler revisions. [32 paired launches per case](source-launch-paired-launch.json) · [32 paired responses per case](source-launch-paired-response.json)

The one-shot Cranelift register allocator reduced median native compilation on 10 lines from 5.784 ms to 2.028 ms with both settings measured on the same binary. Other changes cached the validated source index, simplified sealed parser and catalog dispatch, and removed async executor startup from synchronous CLI commands. [Same-binary JIT strategy samples](source-launch-jit-paired.json) · [Fresh-process phase timings](source-launch-hosted-phases.json)

The independent AOT repeat exercised all six possible launch orders for Rust and the two Mech executables, with 72 samples per executable and input. [AOT launches](source-launch-native-paired-launch.json) · [AOT stdin-to-answer samples](source-launch-native-paired-response.json)
