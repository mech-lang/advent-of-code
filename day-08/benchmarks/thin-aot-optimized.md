# Thin AOT indexed string joins

Cranelift now emits checked byte loads and stores for an eligible empty-separator
join of indexed characters from one immutable ASCII string. The generated entry
classifies the source once. It grows the output as needed. Other strings use
grapheme-aware indexing, including combining marks, emoji and CRLF.

Both builds use the same Day 8 source. The optimized binary was fastest to exit
on all four cases. The 4,096-letter case went from 1.549 ms to 1.355 ms at launch
and from 354.457 µs to 148.445 µs with the input in memory.

## Medians

The paired run shuffled programs on the same Apple M1 Mac mini. Each launch
median uses 101 invocations and ten warmups. Each preloaded median uses 31
measured batches in each of three fresh processes. Both windows include
puzzle parsing, solving and producing a formatted answer. Launch also includes
the process lifetime and real stdio. Each Mech memory host links its respective
standalone build's Cranelift object.

### Launch to exit (ms)

| Input | Mech before | Mech after | Rust expansion | Rust indexed | Nim | Mech speedup |
|---|---:|---:|---:|---:|---:|---:|
| Example | 1.173 | 1.176 | 1.428 | 1.430 | 2.061 | 1.00× |
| Puzzle | 1.176 | 1.174 | 1.433 | 1.433 | 2.053 | 1.00× |
| Start 1,000,000 | 1.189 | 1.178 | 1.634 | 1.441 | 2.094 | 1.01× |
| Length 4,096 | 1.549 | 1.355 | 1.447 | 1.498 | 2.109 | 1.14× |

### Preloaded text (µs)

| Input | Mech before | Mech after | Rust expansion | Rust indexed | Nim | Mech speedup |
|---|---:|---:|---:|---:|---:|---:|
| Example | 0.812 | 0.503 | 0.443 | 0.176 | 0.554 | 1.61× |
| Puzzle | 1.607 | 0.828 | 1.971 | 0.330 | 0.561 | 1.94× |
| Start 1,000,000 | 2.062 | 1.219 | 105.130 | 0.555 | 0.648 | 1.69× |
| Length 4,096 | 354.457 | 148.445 | 3.713 | 62.741 | 20.599 | 2.39× |

Fadi88's Rust prefix expansion is still fastest for the long window with input
in memory. Its work is shared across the contiguous output. Mech's source
computes each output position independently. [Original profile](README.md) ·
[Unchanged shared solver](https://github.com/mech-lang/advent-of-code/blob/c3da63d/day-08/password.mec) · [Paired samples](thin-aot-optimized.json)
