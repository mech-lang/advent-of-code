# Darwin I/O bindings on the M1

The [last probe](../project/README.md) found no clear change to the Day 1 command in either window. The [earlier stage profiles](../stages/README.md) attributed most elapsed time to startup, scheduling and transport on several short commands. An [independent pipe counter](../guards/screens/caps.txt) suggested a possible benefit to reducing loader imports. Resolving an error accessor after failed I/O risks clobbering errno. Resolve it before I/O here.

## Development experiment

Keep the [same compiler-generated objects](../records/builds.json), sources, input bytes, validation, flags and link commands. Select all applications using the three prebuilt inline, invocation-local host variants small, stream and line_small by their host hashes. Compare these five host builds in the same randomized schedule.

| Build | Change |
|---|---|
| base | Identical relink of the existing host |
| direct | Store direct read, write and error-accessor function pointers with each invocation |
| error | Resolve the error accessor in advance with dlsym |
| calls | Also resolve read and write at invocation startup |
| signals | Also resolve sigaction for the existing SIGPIPE setup |

Use libSystem APIs. Preserve signal handling, validation, the fallback for growing streams, full output and error handling. Do no work on any input before it arrives. The recorded controls include all four inputs, broken I/O, invalid UTF-8 and spill. An image or answer mismatch blocks its measurement.

Use the original private input for each of the six applications in the timing screen and the same collector with both windows. The one-byte readiness handshake precedes the resident window. The seed is 207791. Mirror positions, four warmup rounds and 256 measured rounds per build and window. Keep 15,600 observations. Compare each variant to base within rounds. Use the existing simultaneous sign intervals across 48 comparisons. Start with no compiler or linker activity. Keep the first complete schedule, all unsuccessful attempts and all regressions.

Count a timing improvement only when the upper bound is below 1. A single isolated gain cannot promote a new default. Investigate a host revision further for startup if it improves launch on at least two of the three short commands with open comparisons and regresses neither window on any measured program under the same rule. Any new release build still requires full correctness checks, an independent workload and a separate before/after comparison on the four stored datasets. Only a new field replay can change the score against other submissions.
