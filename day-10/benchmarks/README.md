# Day 10 • Icy Expanse

[Pinned compiler](https://github.com/mech-lang/mech/tree/8ed06da48bd24fc48f59160cb71000b6f9d68f2d) · [Graph search and reductions](../library) · [Exhaustive checks](../verify-compact.py)

Both parts run in one thin AOT process. The [entry](../compact.mec) is 22 code lines, or 43 physical lines. The new `graph/search/product` module adds 449 lines of Mech code including five exports. These counts omit imports, capability bindings, prose, and blank lines.

Every occupied component in this input has one robot and one shelter. The entry checks that layout. Part 1 sums individual shortest distances. Part 2 searches for a shortest sequence of shared moves, including moves that take a robot back out of a shelter. The graph library uses exact pair distances on small factors and bounds from mandatory path subsequences on larger trees. It also supports cyclic graphs and state rows too wide for a machine word.

## Fastest comparison

Medians over [51 shuffled rounds](fast.json) on an Apple M1 running macOS 27.2.1. The single-threaded Mech executable produced both answers in under 7 ms after startup in 51 of 51 runs.

| Program | Stdin to both (ms) | Launch to exit (ms) |
| --- | ---: | ---: |
| Mech compact | 5.467 | 8.754 |
| Nim single | 8.154 | 13.137 |
| Nim parallel | 5.977 | 11.018 |

## Wider comparison

[These nine rounds](compact.json) include the slower references. Each row uses the same five regions and returns the same two products. Timing differences between programs include algorithm choice.

| Program | Stdin to both (ms) | Launch to exit (ms) |
| --- | ---: | ---: |
| Mech compact | 5.482 | 9.102 |
| Nim single | 8.187 | 13.546 |
| Nim parallel | 6.108 | 11.695 |
| Mech original | 1,008.801 | 1,024.955 |
| Mech generic updated | 633.335 | 630.151 |
| Mech previous fast | 14.427 | 17.832 |
| Rust priority | 184.933 | 205.057 |
| Rust scan | 262.815 | 300.384 |
| Python | 1,060.753 | 1,097.509 |

- Mech original and Mech generic updated run the same [31-line program](../generic.mec) with the earlier and current compiler and standard library. [Mech previous fast](fast-both.mec) extends the earlier standalone search to produce both answers. Mech compact uses the new product search.
- The [Nim driver](both10.nim) runs [Staszek Pasko’s Day 10 solution](https://github.com/p88h/aoc2026/blob/0bd219924b2fcbe86f581bd875d2378e9a3ce423/src/day10.nim) with Nim 2.4.2, `--mm:orc --threads:on -d:danger`, and `-d:single` for the single-threaded run. The parallel build distributes regions across workers.
- The local [Rust comparison](row_search.rs) uses the original program’s row states and maximum individual distance, with a priority map or a set scan. Python is a local two-answer adaptation of the posted Python in Excel search, run with CPython 3.14.6.

## Compile time

[Five shuffled rounds per program](compile.json) on the same Mac. Each build ran alone, with installed toolchains and normal OS caches. The timer covers the compiler process from launch through a linked release executable. The [build harness](compile_bench.py) checked each result against the example and all five puzzle regions after stopping the timer.

| Source | Median | Range | Compact Mech time / row time |
| --- | ---: | ---: | ---: |
| Mech compact | 11.885 s | 11.585–12.177 s | 1.00× |
| Mech generic | 11.771 s | 11.480–12.077 s | 1.01× |
| Mech previous fast | 11.896 s | 11.595–12.555 s | 1.00× |
| Nim single | 1.665 s | 1.518–2.055 s | 7.14× |
| Nim parallel | 1.589 s | 1.524–1.642 s | 7.48× |
| Rust priority | 0.574 s | 0.375–0.931 s | 20.70× |
| Rust scan | 1.001 s | 0.363–1.210 s | 11.87× |

Compact Mech took **224 ms** from process launch to writing `program.o` and **11.664 s** afterward. The latter includes generating the rest of the host project, building dependencies and the Rust host with full LTO, linking, copying the executable and cleanup. The stage medians are independent. The object boundary uses its file modification time. Total time uses a monotonic clock.

All three Mech sources used the current v0.4 compiler, Cranelift, the thin host and `run.mcfg`. The original and updated generic runtime rows above share one source. Only the current toolchain is timed here. Each Mech build creates a fresh Cargo target. Nim 2.4.2 uses fresh C output and object caches with the flags above. Rust 1.98.0 uses `rustc -O` with `--cfg scan` for the scan variant.

CPython 3.14.6 runs the script directly. An optional `python3 -m py_compile` took 49.7 ms including Python startup and writing the bytecode file. It produces no native executable.

To remeasure the main comparisons, run this from `day-10` with the compiler checkout, the Nim executable, the pinned Nim solution checkout and the full input file. The harness also accepts `--standalone` and `--python-source` for the earlier two-answer reference sources.

```sh
python3 benchmarks/compile_bench.py --day . --mech-root "$MECH_ROOT" \
  --nim "$NIM" --nim-repo "$NIM_REPO" --input "$INPUT" --standalone benchmarks/fast-both.mec --output builds.json
```

## Measurement

[The harness](../benchmark.py) checks the example and the full input before shuffling the programs and timing windows. Each timed run receives the original 6,951 bytes over a pipe. The stdin measurement starts after the process consumes the first byte, and ends when both lines arrive. The launch measurement starts before spawning and ends after exit. Both include input parsing, search and formatting. Every run must consume all input, print exactly the expected lines, leave stderr empty and exit successfully. The JSON records the input hash and each sample in milliseconds.

From `day-10`, use the v0.4 integration checkout with `graph/search/product` available. Set `MECH_ROOT` to that checkout and `INPUT` to the private input file. Add further `--program NAME PATH` pairs for interleaved comparisons.

```sh
"$MECH_ROOT/target/release/mech" build --offline --backend cranelift --host thin \
  --workspace-root "$MECH_ROOT" --config "$PWD/run.mcfg" --out "$PWD/day10" "$PWD/compact.mec"
python3 verify-compact.py ./day10
python3 benchmark.py "$INPUT" --answers 36457574400 745915392 --rounds 51 \
  --output day10-results.json --program 'Mech compact' ./day10
```
