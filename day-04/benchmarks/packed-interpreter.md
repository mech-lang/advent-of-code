# Day 4 packed text interpreter

The hosted interpreter now executes the packed byte operations emitted
for the Day 4 programs. It uses the shared Cranelift control lowering
that already runs in thin AOT and the hosted JIT. The interpreter
applies vector comparisons lane by lane, handles unsigned division and
remainder, and clears the bounded temporary buffers used by the
compiled search. AArch64 uses NEON for the packed byte primitives.

Both parts previously stopped at interpreter preparation. The JIT was
already able to execute both parts. The paired JIT samples capture its
current timings alongside the previous release.

## Ratios against LuaJIT

The interpreter uses LuaJIT `-joff` as its baseline. Both JIT policies
use LuaJIT `-jon`. Each row uses the same raw input and answer across all
modes.

| Part | Barcode characters | Interpreter launch | Interpreter stdin | Interpreter preloaded | JIT launch | JIT stdin | JIT preloaded | Throughput launch | Throughput stdin | Throughput preloaded |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 10 | 3.632× | 1.227× | 0.434× | 3.918× | 1.257× | 0.167× | 4.394× | 1.242× | 0.138× |
| 1 | 100 | 3.634× | 0.996× | 0.111× | 3.479× | 0.291× | 0.032× | 3.924× | 0.300× | 0.022× |
| 1 | 1,000 | 3.321× | 0.404× | 0.080× | 2.944× | 0.125× | 0.013× | 3.291× | 0.132× | 0.006× |
| 1 | 10,000 | 1.947× | 0.125× | 0.080× | 1.836× | 0.049× | 0.011× | 2.078× | 0.047× | 0.005× |
| 1 | 100,000 | 0.450× | 0.088× | 0.080× | 0.659× | 0.032× | 0.020× | 0.729× | 0.023× | 0.011× |
| 1 | 1,000,000 | 0.125× | 0.084× | 0.081× | 0.111× | 0.027× | 0.022× | 0.112× | 0.018× | 0.012× |
| 1 | 20,000 (puzzle) | 1.321× | 0.123× | 0.097× | 1.501× | 0.045× | 0.014× | 1.668× | 0.040× | 0.005× |
| 2 | 10 | 4.519× | 1.309× | 0.604× | 4.726× | 1.377× | 0.263× | 5.127× | 1.316× | 0.212× |
| 2 | 100 | 4.465× | 1.260× | 0.175× | 4.502× | 0.704× | 0.058× | 4.849× | 0.654× | 0.037× |
| 2 | 1,000 | 4.238× | 0.621× | 0.106× | 4.297× | 0.454× | 0.020× | 4.638× | 0.431× | 0.009× |
| 2 | 10,000 | 2.983× | 0.159× | 0.078× | 3.421× | 0.134× | 0.011× | 3.704× | 0.119× | 0.004× |
| 2 | 100,000 | 1.388× | 0.833× | 0.823× | 1.358× | 0.493× | 0.473× | 1.402× | 0.445× | 0.426× |
| 2 | 1,000,000 | 0.715× | 0.656× | 0.651× | 0.479× | 0.383× | 0.371× | 0.455× | 0.349× | 0.341× |
| 2 | 20,000 (puzzle) | 2.055× | 0.153× | 0.110× | 2.515× | 0.088× | 0.015× | 2.738× | 0.071× | 0.005× |
## Measurement and verification

The Apple M1 Mac mini ran both builds with the published source,
stdin bytes, and unlimited-work capability configuration. Launch to
exit includes process startup, source compilation, preparation, and the
full I/O path. Stdin to answer starts once the child consumes a witness
byte. The preloaded runs alternate two raw inputs and include parsing,
solving, and formatting the answer. They prepare execution before timing.

The process runs used 31 shuffled samples per mode through 20,000
characters and 13 at 100,000 and 1,000,000 characters. The preloaded
runs used 31 measured batches in each of three fresh processes with
matched batch sizes across modes. The benchmark checked the answers
against an independent barcode oracle.

Both parts passed 79 oracle cases across the hosted interpreter and
both JIT policies. Those cases include empty input, all wildcards,
LF and CRLF, and byte-width boundaries. Separate tests checked invalid
UTF-8, malformed barcodes, denied grants, and finite interpreter
settings. The packed byte tests passed on the NEON and portable
implementations. Nine hosted tests also passed, including dynamic
division, remainder, and zero-divisor handling. Rebuilding both thin
AOT objects produced identical bytes to the previous compiler.

## Remaining gaps

All measured preloaded comparisons finished below 1×. Cold launch
remains above parity for the smaller inputs and the puzzle. At 10 barcode
characters, stdin latency is still above parity in both parts and all
three hosted modes.

A separate check used one valid 20,027-character row. Both the interpreter
and low-latency JIT reached a five-second deadline. That row exceeds the
current 64-character packed row buffer, so the compiler uses the original
period search. The comparison table uses the standard short-row
fixtures and the original puzzle. The raw data records the wide-row
check and the Day 8 preloaded regression comparison.

[Part 1 Mech source](../part1.mec) · [Part 2 Mech source](../part2.mec) · [LuaJIT reference](../raw.lua) · [Raw paired samples](packed-interpreter.json)
