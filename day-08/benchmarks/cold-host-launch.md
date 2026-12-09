# Hosted execution startup

The Apple Silicon executable uses chained fixups for its load-time relocations. Cranelift resolves hosted helpers on demand and caches the symbols the program uses. The in-memory store builds validation and reservation indexes only for records present in the commit.

A paired trace split the startup cost at entry to Rust. The empty case launches the same instrumented executable and exits immediately from its argument route. That case isolates process startup and exit. The two links used identical Rust code.

| Diagnostic run | Classic launch to entry (ms) | Chained launch to entry (ms) | Classic launch to exit (ms) | Chained launch to exit (ms) |
| --- | ---: | ---: | ---: | ---: |
| empty executable | 3.720 | 3.264 | 3.910 | 3.453 |
| Day 2 Part 1 JIT | 3.747 | 3.244 | 8.096 | 7.643 |
| Day 2 Part 2 interpreter | 3.765 | 3.230 | 7.427 | 6.958 |
| Day 8 JIT | 3.785 | 3.144 | 12.407 | 11.914 |
| Day 8 interpreter | 3.629 | 3.116 | 11.735 | 11.394 |

## Fresh source runs

Each cell shows the previous Mech median, the current Mech median, and the current ratio to LuaJIT. Launch-to-exit includes the source and configuration reads, parsing and compilation, stdin, stdout, and process exit. Interpreter ratios use LuaJIT `-joff`. Both JIT strategies use LuaJIT `-jon`. The stdin window starts after the first input byte has been consumed. All timed answers were checked in full.

| Input | Interpreter launch (ms) | Low-latency JIT launch (ms) | Throughput JIT launch (ms) | Interpreter stdin (ms) | Low-latency JIT stdin (ms) | Throughput JIT stdin (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day 2 Part 1, 10 | 8.007 → 7.494 (2.51×) | 8.423 → 7.863 (2.63×) | 8.648 → 8.111 (2.71×) | 0.122 → 0.120 (1.25×) | 0.126 → 0.129 (1.30×) | 0.122 → 0.118 (1.18×) |
| Day 2 Part 1, 100 | 7.956 → 7.212 (2.41×) | 8.410 → 7.842 (2.53×) | 8.425 → 8.246 (2.66×) | 0.118 → 0.119 (1.17×) | 0.117 → 0.117 (0.72×) | 0.117 → 0.117 (0.72×) |
| Day 2 Part 1, 1,000 | 7.914 → 7.520 (2.51×) | 8.318 → 7.635 (2.51×) | 8.652 → 8.153 (2.68×) | 0.136 → 0.139 (0.99×) | 0.115 → 0.113 (0.65×) | 0.115 → 0.115 (0.66×) |
| Day 2 Part 1, 1,086 (puzzle) | 7.901 → 7.319 (2.46×) | 8.111 → 7.817 (2.58×) | 8.531 → 8.147 (2.69×) | 0.147 → 0.158 (1.07×) | 0.117 → 0.119 (0.66×) | 0.118 → 0.118 (0.66×) |
| Day 2 Part 1, 10,000 | 8.338 → 7.833 (2.21×) | 8.298 → 7.802 (2.42×) | 8.552 → 8.190 (2.54×) | 0.432 → 0.434 (0.70×) | 0.133 → 0.122 (0.41×) | 0.131 → 0.128 (0.43×) |
| Day 2 Part 1, 100,000 | 11.182 → 10.798 (1.29×) | 8.491 → 7.888 (1.79×) | 8.734 → 8.239 (1.87×) | 3.297 → 3.305 (0.61×) | 0.187 → 0.184 (0.13×) | 0.178 → 0.173 (0.12×) |
| Day 2 Part 1, 1,000,000 | 39.720 → 39.378 (0.70×) | 8.978 → 8.530 (0.54×) | 9.339 → 8.751 (0.56×) | 31.826 → 31.858 (0.60×) | 0.762 → 0.766 (0.06×) | 0.688 → 0.671 (0.05×) |
| Day 2 Part 2, 10 | 7.656 → 7.274 (2.41×) | 7.726 → 7.383 (2.48×) | 7.894 → 7.312 (2.45×) | 0.114 → 0.113 (1.20×) | 0.114 → 0.117 (1.28×) | 0.116 → 0.116 (1.28×) |
| Day 2 Part 2, 100 | 7.449 → 7.257 (2.38×) | 7.847 → 7.351 (2.46×) | 7.788 → 7.252 (2.43×) | 0.115 → 0.115 (1.26×) | 0.120 → 0.123 (1.27×) | 0.122 → 0.118 (1.22×) |
| Day 2 Part 2, 1,000 | 7.690 → 7.040 (2.39×) | 7.724 → 7.261 (2.45×) | 7.909 → 7.318 (2.47×) | 0.116 → 0.117 (1.19×) | 0.117 → 0.117 (1.25×) | 0.115 → 0.116 (1.24×) |
| Day 2 Part 2, 1,086 (puzzle) | 7.739 → 7.323 (2.43×) | 7.908 → 7.433 (2.47×) | 7.936 → 7.401 (2.46×) | 0.116 → 0.123 (1.27×) | 0.116 → 0.124 (1.32×) | 0.116 → 0.119 (1.27×) |
| Day 2 Part 2, 10,000 | 7.573 → 7.107 (2.41×) | 7.795 → 7.308 (2.47×) | 7.776 → 7.293 (2.47×) | 0.118 → 0.120 (1.22×) | 0.130 → 0.125 (1.25×) | 0.123 → 0.118 (1.18×) |
| Day 2 Part 2, 100,000 | 7.798 → 7.320 (2.37×) | 7.931 → 7.320 (2.36×) | 8.032 → 7.525 (2.43×) | 0.175 → 0.173 (1.14×) | 0.177 → 0.181 (1.19×) | 0.174 → 0.176 (1.16×) |
| Day 2 Part 2, 1,000,000 | 8.333 → 7.949 (2.18×) | 8.491 → 7.933 (2.19×) | 8.435 → 8.011 (2.21×) | 0.657 → 0.640 (1.06×) | 0.668 → 0.656 (1.10×) | 0.652 → 0.664 (1.11×) |
| Day 8 compact, example | 11.088 → 10.596 (5.35×) | 11.769 → 11.308 (5.76×) | 12.675 → 12.111 (6.17×) | 0.142 → 0.136 (1.30×) | 0.137 → 0.130 (0.83×) | 0.139 → 0.142 (0.90×) |
| Day 8 compact, puzzle | 10.976 → 10.421 (5.32×) | 11.680 → 11.027 (5.41×) | 12.516 → 12.121 (5.95×) | 0.151 → 0.144 (1.25×) | 0.139 → 0.132 (0.75×) | 0.139 → 0.145 (0.83×) |
| Day 8 compact, start-1m | 11.066 → 10.607 (5.37×) | 11.502 → 11.192 (5.43×) | 12.583 → 12.099 (5.87×) | 0.146 → 0.143 (1.23×) | 0.133 → 0.132 (0.69×) | 0.134 → 0.140 (0.74×) |
| Day 8 compact, length-4096 | 14.599 → 14.212 (2.10×) | 12.505 → 11.844 (3.75×) | 12.869 → 12.327 (3.91×) | 3.680 → 3.674 (0.75×) | 0.892 → 0.889 (0.69×) | 0.402 → 0.410 (0.32×) |

## JIT preparation

The middle build uses chained fixups and the store changes with eager helper registration. Every cell starts after source compilation and ends when the JIT entry is ready.

| Input | JIT policy | Previous (ms) | Link and store changes (ms) | On-demand imports (ms) |
| --- | --- | ---: | ---: | ---: |
| Day 2 Part 1 | Low latency | 0.727 | 0.749 | 0.723 |
| Day 2 Part 1 | Throughput | 1.057 | 1.079 | 1.053 |
| Day 2 Part 2 | Low latency | 0.337 | 0.365 | 0.337 |
| Day 2 Part 2 | Throughput | 0.397 | 0.420 | 0.396 |
| Day 8 compact | Low latency | 2.155 | 2.183 | 2.182 |
| Day 8 compact | Throughput | 3.103 | 3.136 | 3.150 |

## In-memory commit

The isolated measurement prepares valid commit records and times their insertion into fresh stores. The before and after executables use the same linker settings. The raw samples also contain the isolated parser experiments, which measured the cost of changing how its journal keeps events.

| Events per commit | Previous (ns) | Empty work lists skipped (ns) |
| --- | ---: | ---: |
| 0 | 231 | 200 |
| 1 | 270 | 236 |
| 3 | 325 | 290 |
| 6 | 406 | 373 |

Borrowing pending event ranges moved isolated parser medians by about 1% in either direction. Giving the active event page exclusive storage increased those medians by roughly 2–3%. The launch measurements use the established parser.

Eight hosted tests and five store checks passed. Independent oracles checked 50 Day 2 fixtures in four execution modes and 43 compact Day 8 cases in the three hosted modes. The checks also exercised malformed input and denied stdin and stdout. The thin AOT objects for Day 2 Part 1 and compact Day 8 matched the previous objects byte for byte.

The Apple M1 Mac mini ran paired, randomized builds with the same release features and capability configuration on each input. The raw data contains the complete samples, both thin AOT controls, and Day 8 preloaded results.

[Raw paired samples](cold-host-launch.json)
