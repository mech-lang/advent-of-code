# Raw Day 1 timings for both parts

Mech v0.4 integration commit `8497a7ece0` reads the input through stdin, ranks the IDs once, and emits the products of the first and last three IDs. Part 2 uses `ranked[-1..=-3]`. Rust and LuaJIT also rank once and print both products. Each program received the same bytes, and every trial checked both output lines and the exit status.

These are medians of 40 fresh processes per implementation, input and timing window on arm64 macOS 15.6.1. The runner warmed each combination once, then shuffled the order of inputs and implementations in every round. Each multiple divides the Mech median by its reference median. Both AOT modes use raw Rust, the JIT uses LuaJIT with `-jon`, and the interpreter uses LuaJIT with `-joff`.

## Process launch through exit

Includes process creation, startup, all input and output, and process exit. The interpreter and JIT each load the Mech source in a fresh process.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | Lua on ms | Mech JIT ms (× Lua on) | Lua off ms | Mech interp. ms (× Lua off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 2.772 | 2.724 (0.98×) | 4.389 (1.58×) | 3.016 | 19.305 (6.40×) | 2.849 | 20.008 (7.02×) |
| 100 | 4 | 2.735 | 2.783 (1.02×) | 4.464 (1.63×) | 3.149 | 19.271 (6.12×) | 2.896 | 20.226 (6.98×) |
| 1,000 | 4 | 2.790 | 2.853 (1.02×) | 4.453 (1.60×) | 3.175 | 19.526 (6.15×) | 3.190 | 20.195 (6.33×) |
| 100 | 12 | 2.819 | 2.601 (0.92×) | 4.445 (1.58×) | 2.984 | 19.368 (6.49×) | 3.026 | 20.197 (6.68×) |
| 1,000 | 120 | 2.898 | 2.838 (0.98×) | 4.682 (1.62×) | 3.511 | 19.552 (5.57×) | 4.240 | 21.668 (5.11×) |
| 10,000 | 120 | 3.473 | 3.216 (0.93×) | 5.061 (1.46×) | 6.464 | 20.335 (3.15×) | 15.576 | 22.550 (1.45×) |
| 100,000 | 120 | 8.304 | 6.723 (0.81×) | 8.897 (1.07×) | 37.614 | 23.897 (0.64×) | 128.128 | 28.803 (0.22×) |
| 2,012 (puzzle) | 500 | 3.029 | 2.900 (0.96×) | 4.941 (1.63×) | 4.414 | 19.705 (4.46×) | 12.040 | 27.002 (2.24×) |

## Waiting on stdin through the second answer

The runner waits for the program to consume the first byte, then times transmission of the remaining bytes and EOF through receipt of the second newline. This includes pipe and scheduling costs. Mech JIT has compiled the program by its first stdin read. LuaJIT can compile hot traces as the input is processed.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | Lua on ms | Mech JIT ms (× Lua on) | Lua off ms | Mech interp. ms (× Lua off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4 | 0.074 | 0.081 (1.10×) | 0.467 (6.34×) | 0.095 | 0.539 (5.66×) | 0.090 | 0.582 (6.45×) |
| 100 | 4 | 0.093 | 0.095 (1.02×) | 0.470 (5.07×) | 0.207 | 0.543 (2.63×) | 0.113 | 0.591 (5.23×) |
| 1,000 | 4 | 0.113 | 0.110 (0.97×) | 0.491 (4.34×) | 0.410 | 0.561 (1.37×) | 0.377 | 0.634 (1.68×) |
| 100 | 12 | 0.101 | 0.094 (0.93×) | 0.480 (4.77×) | 0.217 | 0.555 (2.56×) | 0.125 | 0.691 (5.54×) |
| 1,000 | 120 | 0.138 | 0.121 (0.88×) | 0.571 (4.15×) | 0.588 | 0.649 (1.10×) | 1.355 | 2.084 (1.54×) |
| 10,000 | 120 | 0.511 | 0.284 (0.56×) | 0.752 (1.47×) | 3.396 | 0.870 (0.26×) | 12.311 | 2.492 (0.20×) |
| 100,000 | 120 | 3.398 | 1.840 (0.54×) | 2.520 (0.74×) | 32.370 | 2.958 (0.09×) | 122.424 | 6.609 (0.05×) |
| 2,012 (puzzle) | 500 | 0.251 | 0.163 (0.65×) | 0.869 (3.47×) | 1.525 | 0.968 (0.64×) | 8.931 | 6.899 (0.77×) |

## Reproducing the measurements

The Rust reference used nightly-2026-03-03 (`ec818fda3`) with release optimization, fat LTO and one codegen unit. LuaJIT was 2.1.1785763465. Both AOT executables were compiled before timing. The thin executable takes only stdin. The managed executable uses the recorded launch grants. The Mech source runs used the repository’s unlimited work settings.

From the repository root, set `MECH_ROOT` to the compiler checkout at the revision above and build its release `mech` and `hosted_jit` with the `cranelift_build` feature. Then run

```sh
MECH="$MECH_ROOT/target/release/mech"
mkdir -p target/day-01
"$MECH" build --offline --backend cranelift --profile release --config day-01/run.mcfg --workspace-root "$MECH_ROOT" --out target/day-01/both day-01/both.mec
"$MECH" build --offline --backend cranelift --profile release --config day-01/run.mcfg --workspace-root "$MECH_ROOT" --host thin --out target/day-01/both-thin day-01/both.mec
rustc +nightly-2026-03-03 --edition=2024 -O -C lto=fat -C codegen-units=1 -C strip=symbols --cfg both_parts day-01/raw.rs -o target/day-01/rust-both
python3 -B day-01/benchmark_both.py --mech "$MECH" --jit "$MECH_ROOT/target/release/examples/hosted_jit" --managed target/day-01/both --thin target/day-01/both-thin --rust target/day-01/rust-both --input day-01/input.txt --rounds 40 --samples target/day-01/two-part-timings.json
```

The puzzle input contained 2,012 IDs and 500 distinct values. Every implementation printed `208811148` followed by `36672000`. [Raw samples, hashes and commands](two-part-timings.json) · [Mech correctness checks across execution modes](../two-part-checks.json)
