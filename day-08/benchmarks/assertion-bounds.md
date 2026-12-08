# Day 8 integrity assertion timings

Thin AOT uses the successful `supplied!` check to prove the positions in the
fallback parser. It reads the packed row's offsets directly after the check.
A wrong field count still exits with status 1 and an integrity error before
publishing a password. [Mech source](https://github.com/mech-lang/advent-of-code/blob/c3da63d/day-08/password.mec)

| Input | Launch before (ms) | Launch after (ms) | Preloaded before (µs) | Preloaded after (µs) |
|---|---:|---:|---:|---:|
| Example, three lines | 1.153 | 1.157 | 0.171 | 0.170 |
| Example, blank lines | 1.162 | 1.164 | 0.427 | 0.423 |
| Puzzle, blank lines | 1.158 | 1.161 | 0.539 | 0.525 |

Both builds use the same source, input bytes, configuration, and formatting.
The blank-line inputs force the fallback parser. The three-line input uses
the ordinary parser. Launch medians use 101 shuffled pairs and ten warmups.
Preloaded medians use 31 measured batches in each of three fresh processes,
including parsing and the formatted answer. [Raw samples](assertion-bounds-paired.json)
