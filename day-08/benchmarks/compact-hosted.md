# Day 8 compact solver in the hosted interpreter and JIT

The compact solver computes both passwords and publishes them together
through stdout. Its native plan also contains an ordinary unsigned result.
The hosted text paths now accept that result alongside the stdout effect.
The program still computes and checks ordinary outputs before delivering
the effect. Earlier runs had to use the general JIT and the text
interpreter declined the compact program.

The typed comprehension uses the same text-row parsing helpers as thin
AOT. The hosted symbol registry now includes the helpers declared by
the AOT host templates' macros. The JIT checks the private imports
against that registry before linking an entry.

## Launch to exit (ms)

| Input | Interpreter | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 11.103 | 5.489× | 14.828 → 11.744 | 5.665× | 23.872 → 12.755 | 6.153× | 1.624 |
| Puzzle | 11.103 | 5.454× | 15.025 → 11.592 | 5.479× | 24.129 → 12.847 | 6.073× | 1.635 |
| Start 1,000,000 | 11.130 | 5.490× | 14.966 → 11.638 | 5.408× | 24.157 → 12.707 | 5.905× | 1.638 |
| Length 4,096 | 19.335 | 2.841× | 123.714 → 13.096 | 4.082× | 130.208 → 13.164 | 4.103× | 2.011 |

## Stdin to both answers (µs)

| Input | Interpreter | Interpreter / LuaJIT -joff | Low-latency JIT before → after | JIT / LuaJIT -jon | Throughput JIT before → after | Throughput / LuaJIT -jon | Thin AOT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Example | 163.417 | 1.515× | 743.500 → 149.000 | 0.902× | 778.000 → 143.208 | 0.867× | 52.750 |
| Puzzle | 177.417 | 1.520× | 972.125 → 144.583 | 0.790× | 983.292 → 147.917 | 0.808× | 50.542 |
| Start 1,000,000 | 176.666 | 1.464× | 972.292 → 147.417 | 0.745× | 984.750 → 137.959 | 0.697× | 52.500 |
| Length 4,096 | 8440.209 | 1.724× | 110136.791 → 1579.916 | 1.227× | 107183.250 → 532.291 | 0.413× | 451.334 |

## Measurement and verification

The Apple M1 Mac mini ran 61 measurements per mode in randomized order
after five warmups. Each process received the same input and printed
both answers. The LuaJIT comparison uses the same per-character index
recurrence as the compact Mech solver. Its timings cover the same four
ASCII inputs. Every process run checked both output lines against an
independent integer reference.

The stdin window starts after a witness byte is consumed and ends
when both answers are present. Launch to exit includes source admission,
compilation, stdin, and stdout. Thin AOT does its compilation during
the build.

The interpreter and both JIT policies passed 43 independent compact
solver cases, including Unicode seeds, CRLF, and a zero-length window.
Invalid inputs and missing stdin or stdout grants produced errors
without publishing an answer. The hosted regression tests also check
arithmetic failure in an ordinary output and unsigned typed-row conversion.

[Mech source](../compact.mec) · [LuaJIT reference](compact-indexed.lua) · [Raw timings](compact-hosted.json)
