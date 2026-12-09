# Day 5 timing results

The Day 5 thin AOT solver printed **23,141** and **40,354,128** on the 50-byte puzzle input. These are medians on an Apple Silicon Mac mini. Each multiplier divides the optimized Mech median by the C median from the same run.

| Window | Posted C | Previous Mech | Optimized Mech | Optimized / C |
| --- | ---: | ---: | ---: | ---: |
| Launch to exit | 1.995208 ms | 2.004250 ms | 1.989042 ms | 0.9969× |
| Stdin to both answers | 243.083 µs | 237.625 µs | 214.541 µs | 0.8826× |
| Compute with input already read | 144.621 µs | 129.695 µs | 108.163 µs | 0.7479× |

[One-shot samples](one-shot.json) · [One-shot repeat](one-shot-repeat.json) · [Compute samples](compute-only.json) · [Earlier Day 5 runs](../../benchmarks/archive/day-05)

The one-shot measurements used 1,001 shuffled rounds per executable in each run. Both solvers consumed stdin and printed both answers. The launch window waited for process exit. The stdin window started after the child consumed the first input byte and ended when it returned the complete answer. The repeat gave 0.9971× C for launch to exit and 0.8756× C for stdin to both answers.

The compute measurement used 31 interleaved batches of 1,000 solves. The posted C timer and a measurement copy of the generated Mech host read the input before starting their timers. Each Mech solve started with a fresh invocation context, and the host published stdout after the timed batch.

The [Mech source](../fast.mec) reuses plain and zero-padded two-digit replacement tables across each replacement pass. The compiler build used direct zeroed allocation for fresh work rows and a smaller Apple Silicon host. The posted C reference reads stdin and expects nine buttons. [Posted C source](https://github.com/ednl/adventofcode/blob/main/2026/05.c)

[Hosted JIT and interpreter comparison](aot-to-jit.md)
