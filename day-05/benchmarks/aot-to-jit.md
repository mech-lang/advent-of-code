# Day 5 hosted JIT and thin AOT

Both hosted JIT policies now use the thin AOT control lowering for this two-answer program. The interpreter runs the same lowered control as bytecode. This comparison uses the same Mech entry before and after the compiler edits. Its button parser handles the fallible decimal conversion through the existing checked helper. [Mech entry](../fast.mec)

The general matrix reader used to intercept reads from flat unsigned rows. Routing those reads through the existing private-row proof keeps the backing pointer and length available across the loops. The compiler emits the checked ordinal calculation directly. The emitted Day 5 AOT object has 38 static call sites for the length helper, down from 102. Data helper sites fell from 54 to 22 and matrix index helper sites fell from 32 to zero.

## Fresh processes

Times are median milliseconds on the same arm64 macOS host. Each row used 31 shuffled trials per executable after three warmup trials. The stdin timer starts after the child consumes the first input byte and ends on the complete second answer line. The launch timer covers process creation through exit.

| Input | Window | Thin AOT before | Thin AOT after | JIT before | JIT with shared entry | JIT after | JIT throughput | Interpreter | LuaJIT `-joff` | LuaJIT `-jon` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 buttons | Launch to exit | 2.305 | 2.364 | 113.052 | 46.034 | 45.922 | 51.994 | 43.783 | 2.894 | 2.706 |
| 2 buttons | Stdin to both answers | 0.112 | 0.110 | 0.824 | 0.169 | 0.171 | 0.167 | 0.180 | 0.085 | 0.100 |
| 6 buttons | Launch to exit | 2.952 | 2.492 | 116.183 | 48.465 | 46.539 | 52.403 | 48.153 | 6.904 | 5.143 |
| 6 buttons | Stdin to both answers | 0.653 | 0.185 | 3.654 | 2.776 | 0.600 | 0.256 | 4.561 | 4.078 | 2.377 |
| 9 buttons | Launch to exit | 3.165 | 2.478 | 117.371 | 50.066 | 46.996 | 52.170 | 50.105 | 8.670 | 6.795 |
| 9 buttons | Stdin to both answers | 0.928 | 0.213 | 4.783 | 4.103 | 0.791 | 0.278 | 6.463 | 5.820 | 3.957 |

## Preloaded input

Each sample is a batch of 32 fresh solves. The harness alternates the original and rotated button orders, keeping both inputs in memory. The timed work still parses the button list and produces both answer strings. Each mode ran 21 batches after warmup across three shuffled rounds. The first shared JIT entry is the intermediate build before the matrix reader change.

| Input | JIT with shared entry (ms) | JIT after (ms) | Throughput JIT (ms) | Interpreter (ms) | LuaJIT `-joff` (ms) | LuaJIT `-jon` (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 buttons | 0.0068 | 0.0062 | 0.0064 | 0.0114 | 0.0017 | 0.0010 |
| 6 buttons | 2.5870 | 0.4288 | 0.0789 | 4.3503 | 3.9434 | 2.6892 |
| 9 buttons | 3.8924 | 0.6202 | 0.1096 | 6.2806 | 5.7607 | 4.1654 |

## Mech time divided by LuaJIT time

| Input | JIT launch vs `-jon` | JIT stdin vs `-jon` | JIT preloaded vs `-jon` | Throughput JIT preloaded vs `-jon` | Interpreter launch vs `-joff` | Interpreter stdin vs `-joff` | Interpreter preloaded vs `-joff` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 buttons | 16.97× | 1.71× | 6.23× | 6.42× | 15.13× | 2.11× | 6.61× |
| 6 buttons | 9.05× | 0.25× | 0.16× | 0.03× | 6.97× | 1.12× | 1.10× |
| 9 buttons | 6.92× | 0.20× | 0.15× | 0.03× | 5.78× | 1.11× | 1.09× |

Thin AOT, both JIT policies and the interpreter agreed with an independent oracle on 13 fixtures. The three timed fixtures have 11, 34 and 50 input bytes. They produce 369 and 3,702, 4,268 and 35,332,647, and 23,141 and 40,354,128 respectively. The shorter combined entry also ran under thin AOT and the hosted JIT. The hosted interpreter still declines the standalone Part 1 source and the shorter combined source. A separate dynamic signed-index check passed in both JIT policies and remains outside the hosted interpreter’s coverage. [Shorter combined entry](../both.mec)

The LuaJIT baseline uses a queue of newly found values, parses stdin for each solve, and takes both answers from the same search when all operations can stay within the display limit for the first three presses. These are matching input and output windows for independently implemented solvers. [LuaJIT source](microwave.lua) · [Raw samples](aot-to-jit.json)
