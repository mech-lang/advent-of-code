# Day 1 thin AOT against the fastest community entry

Mech thin AOT took 0.934× and 0.935× the launch-to-exit time of TCH69’s C++ entry in two runs on the M1 Mac mini. Both executables processed the 2,012 puzzle IDs and returned `208811148` and `36672000` on every measurement. [Mech source](../../../day-01/both.mec) · [TCH69’s submission](https://www.reddit.com/r/adventofcode/comments/1y9uelt/2026_day_1_solutions/19thc4vpt8bgh/)

| Session | Program | Median launch to exit (ms) | Paired time / C++ | Median peak RSS (MiB) |
| --- | --- | ---: | ---: | ---: |
| First run | TCH69 C++ | 2.404 | 1.000× | 1.656 |
| First run | Mech before | 2.250 | 0.936× | 1.609 |
| First run | Mech optimized | 2.246 | 0.934× | 1.594 |
| Repeat run | TCH69 C++ | 2.440 | 1.000× | 1.656 |
| Repeat run | Mech before | 2.285 | 0.936× | 1.609 |
| Repeat run | Mech optimized | 2.280 | 0.935× | 1.594 |

Each session used eight warmup rounds, 501 measured rounds with shuffled order, and 31 separate peak RSS measurements via Darwin `wait4`. The timer starts before process launch and stops after the process exits. C++ reads the input by filename using its original interface. Mech reads the same bytes on stdin. Both builds precede the timing passes. The C++ build used Clang with `-O3 -std=c++2b -mcpu=apple-m1`.

The paired column takes the median of the ratios within each session. The primary Mech/C++ ratio was 0.93375× with a bootstrap 95% interval of 0.93225–0.93495×. The repeat was 0.93467× with an interval of 0.93314–0.93625×. Optimized Mech took 0.99746× and 0.99833× the previous Mech build’s time in those same sessions.

The thin host can use vectorized byte searches when the histogram proves all counters are at most 31. A positive count occupies one byte of its 32-bit counter, so the byte position identifies the corresponding bin. Forward and backward searches preserve key ordering among equal counts. In a separate 301-round instrumented profile, the median rank and result staging time dropped from 1.875 µs to 1.167 µs.

Both Mech executables were rebuilt from `both.mec` using the Day 1 v0.4 compiler stack. The compiler base was `8b794d82bd2c5835b9cb9929c7f879359ccddf1f` and the optimized revision was `730c6b3ff97eadb9c2f6d62e97f88e37eaf01c4e`. They emitted byte-identical Cranelift objects. The standalone binaries were checked against reference results on 118 fixtures, including repeated counts, tie ordering, CRLF, partial final rows, variable widths, and invalid input.

[Raw launch, memory, and profile samples](thin-aot-cpp.json)
