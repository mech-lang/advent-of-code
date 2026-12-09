# Day 4 growable scratch for packed barcode searches

Thin AOT, hosted JIT, and the hosted interpreter share the lowering for
the packed period search. The same lowering now switches to growable
scratch when a row exceeds 64 bytes or the joined input exceeds the
32 KiB stack buffer. The source and capability configuration are
identical in both Mech releases.

## Hosted Mech divided by LuaJIT

Both JIT policies use LuaJIT `-jon`. The interpreter uses LuaJIT
`-joff`. Each cell divides the Mech time by the LuaJIT time for the
same input and measurement window.

| Part | Barcode characters | Interpreter launch | Interpreter stdin | Interpreter preloaded | JIT launch | JIT stdin | JIT preloaded | Throughput launch | Throughput stdin | Throughput preloaded |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 10 | 3.560× | 1.236× | 0.453× | 3.885× | 1.266× | 0.170× | 4.367× | 1.129× | 0.139× |
| 1 | 100 | 3.571× | 1.061× | 0.112× | 3.467× | 0.317× | 0.033× | 3.825× | 0.314× | 0.023× |
| 1 | 1,000 | 3.273× | 0.427× | 0.080× | 2.894× | 0.160× | 0.013× | 3.224× | 0.141× | 0.006× |
| 1 | 10,000 | 1.949× | 0.126× | 0.079× | 1.869× | 0.054× | 0.011× | 2.100× | 0.049× | 0.005× |
| 1 | 100,000 | 0.457× | 0.089× | 0.080× | 0.665× | 0.033× | 0.020× | 0.745× | 0.025× | 0.011× |
| 1 | 1,000,000 | 0.126× | 0.084× | 0.081× | 0.113× | 0.027× | 0.022× | 0.114× | 0.018× | 0.012× |
| 1 | 20,000 (puzzle) | 1.353× | 0.125× | 0.097× | 1.505× | 0.046× | 0.014× | 1.680× | 0.042× | 0.005× |
| 2 | 10 | 4.499× | 1.290× | 0.580× | 4.689× | 1.377× | 0.267× | 5.106× | 1.321× | 0.214× |
| 2 | 100 | 4.463× | 1.232× | 0.174× | 4.646× | 0.731× | 0.058× | 5.052× | 0.667× | 0.037× |
| 2 | 1,000 | 4.331× | 0.642× | 0.106× | 4.412× | 0.459× | 0.020× | 4.797× | 0.424× | 0.009× |
| 2 | 10,000 | 2.989× | 0.158× | 0.078× | 3.372× | 0.131× | 0.011× | 3.660× | 0.123× | 0.004× |
| 2 | 100,000 | 0.740× | 0.081× | 0.068× | 0.993× | 0.026× | 0.009× | 1.064× | 0.021× | 0.003× |
| 2 | 1,000,000 | 0.132× | 0.063× | 0.058× | 0.114× | 0.013× | 0.007× | 0.118× | 0.008× | 0.002× |
| 2 | 20,000 (puzzle) | 2.105× | 0.145× | 0.109× | 2.595× | 0.070× | 0.015× | 2.810× | 0.059× | 0.005× |

## Part 2 at 100,000 characters

| Execution | Previous launch | Current launch | Previous preloaded | Current preloaded |
| --- | ---: | ---: | ---: | ---: |
| Mech interpreter | 25.875 ms | 13.827 ms | 12.889 ms | 1.068 ms |
| Mech JIT | 18.492 ms | 13.512 ms | 5.039 ms | 0.092 ms |
| Mech JIT throughput | 19.128 ms | 14.476 ms | 4.580 ms | 0.030 ms |
| LuaJIT `-joff` | — | 18.677 ms | — | 15.690 ms |
| LuaJIT `-jon` | — | 13.607 ms | — | 10.583 ms |
| Mech thin AOT | — | 2.473 ms | — | — |

The low-latency JIT was at or below LuaJIT in 10 of the
13 shuffled launch rounds. Throughput launch and the
smaller-input launches still exceed parity.

A separate instrumented run of the low-latency JIT spent 4.62 ms
admitting source and preparing the runtime configuration, 2.38 ms
compiling Mech source, and 2.12 ms lowering and compiling
native code. Reading stdin, executing, and publishing took 0.80 ms.
The raw data includes the same diagnostic for the interpreter and
throughput policy.

## Part 1 with one 20,027-character row

The previous release reached a five-second deadline in the interpreter
and low-latency JIT. The current release returned `7` in all modes.

| Execution | Median launch to exit |
| --- | ---: |
| Mech interpreter | 10.918 ms |
| Mech JIT | 11.103 ms |
| Mech JIT throughput | 12.397 ms |
| Mech thin AOT | 2.373 ms |

## Measurement and verification

The Apple M1 Mac mini ran all versions with the same bytes and checked
each answer against an independent barcode oracle. Launch to exit
includes process startup, source compilation where applicable, and
complete I/O. Stdin to answer starts once the child consumes a witness
byte. Preloaded runs alternate raw input buffers and include parsing,
solving, and formatting the answer. They prepare execution before
timing.

Launch and stdin measurements use 31 shuffled samples through 20,000
characters and 13 at 100,000 and 1,000,000 characters. Preloaded
measurements use 31 batches in each of three fresh processes, with
the same batch size across modes. The wide-row medians use 31 samples.
Thin AOT was built from the published source using the thin
Cranelift host. Process timings include its stdin and stdout work.

Both parts passed 49 buffer-boundary cases across thin AOT, the hosted
interpreter, and both JIT policies. The tests covered growth past the
stack buffers, row-to-row reuse, CRLF, and an invalid barcode after
growth. The combined thin program retained its shared prefix and
scratch lifetime. Numeric period searches also passed at widths
32,768, 32,769, and 65,537. Both parts passed
the existing 79-case oracle suite and the capability and error checks.
All nine hosted tests passed.

[Part 1 Mech source](../part1.mec) · [Part 2 Mech source](../part2.mec) · [LuaJIT reference](../raw.lua) · [Raw paired samples](growable-period-scratch.json)
