# Where the speed changes came from

Three changes in the prebuilt thin runtime affect general operations. The compiler checkout starts at `2b73aed8c4cba55a3af56f956302f53f8154f8b1`. The production diff is entirely in `src/cli/commands/templates/thin_flow.rs.in`. There are no solver or library edits. The 12 programs still contain 424 nonblank lines, counting imports and prose. The solver objects, compiler flags, configuration, source and dependency digests all matched. Nine linked executables stayed byte-identical. The three listed below changed.

| Compiler commit | Change | Runtime lines added / removed | Net nonblank | Changed executables from preceding commit |
|---|---|---:|---:|---|
| `1dac9891edc6ac4b930c1857298bdd291c7eef2e` | Rank lookup for partially occupied integer maps | 64 / 32 | +31 | 10, 12 |
| `c0bdb34916aa34cbf820e12b002f5fc086136f04` | Vectorize the ASCII-to-byte projection | 38 / 2 | +35 | 4 |
| `e7a33a7b7629dab32670621339d19597a1ddd274` | Schedule longer contiguous ranges first | 8 / 4 | +4 | 10, 12 |

The net runtime change is 72 physical lines, 70 nonblank. Compiler analysis and code generation, shared Mech libraries and application sources each changed by zero lines. The CLI tests in `tests/canonical_native_build.rs` changed by +145/−4 lines, net 132 nonblank. Measurement scripts, documentation and evidence live in the separate Advent repository. None ship in a solver.

## Coordinate maps

The [Day 10 study](../coordinate-maps/README.md) compares the initial change with the prior compiler, keeping the application exact. A second run verifies the final image after the scheduling change. The index chooses among three layouts using the key span and the number of words the layouts would require. The presence bits identify valid keys. The count of lower set bits in a block is the offset from that block's first packed value. This permits arbitrary values, including zero, and empty areas without a value slot for every hole. The earlier code switched to binary search as soon as direct addressing grew past its memory budget. The new representation is never larger in words than the old choice. The complete key range and very sparse maps still have separate paths.

## One-byte text projection

The prebuilt ARM64 host can already receive an ASCII mapping and allocate a checked byte result. It now loads two 64-byte tables into NEON registers. It writes groups of 16 bytes only when every lookup completed. A CR, non-ASCII byte, absent key, value exceeding 255 or literal 255 returns the entire uncommitted vector and remaining tail to the existing checked routine. Short inputs skip table construction. This preserves CRLF handling even across vector boundaries. The choice inspects no workload-specific letters or values.

The [differential check](lookup/probe.rs) covered 10,794 projections including output sentinels, overflows, CRLF and block ends. In the [isolated probe](lookup/summary.csv), 32 KiB of ordinary text took 35.49 µs scalar and 2.09 µs with the vector path. A 64-byte text probe went from 113 to 128 ns and a 128-byte CRLF probe from 125 to 164 ns. The latter pays for the table then hands back to the scalar routine almost immediately.

In the separate [Day 4 comparison](ascii/results.csv), resident time was 0.886–0.899× the previous Mech build. Four of four pooled resident intervals and all eight order splits cleared parity. The four pooled launch comparisons against the previous build were inconclusive. All 24 comparisons with the three peer programs cleared parity, also all 48 when split by order. On reserved B the resident medians were 198.33 µs for Mech, 220.96 µs for the previous build and 224.40 µs for Go. The paired Mech/Go median was 0.889×.

## Scheduling disjoint ranges

The [diagnostic trace](dispatch/trace.txt) records the work split and clock ticks of two parallel operations in an instrumented copy. In both, the last worker started later and received a longer range. The old partition used successive fractions of the count. The replacement divides the count by the available workers, gives the first remainder workers one additional item each and computes checked starting indices. Concatenation still follows input order. The range lengths differ by at most one. Actual execution order remains up to the scheduler. No worker count or application-specific size was selected.

In a [four-way pilot](dispatch/summary.csv), giving the earlier ranges the extra item reduced the four resident medians to 0.971–0.989× the unchanged host with the map change already present. Reusing result allocation alone left every interval overlapping parity. The compiler retains only the range change. The final version moves the shared arithmetic outside the loop and checks the starting index for overflow.

The [final Day 12 comparison](schedule/results.csv) includes both the map and scheduling changes relative to the original Mech executable. The final image reached 0.973–0.981× its predecessor after startup. All eight pooled comparisons versus the predecessor cleared parity. Five of the 16 separate order comparisons remained unresolved. Against Nim it cleared eight of eight pooled windows and all 16 order splits. The resident ratios ranged from 0.959 to 0.964×.

## Launch experiments

The [linker experiment](linker/summary.csv) alternated four link recipes on Days 1, 2, 5, 8 and 12. The default relink reproduced the starting images. Chained fixups alone cost 0.77–1.26% across all five. Entry clustering alone gave five inconclusive results. Combining both gave five slowdowns. The default direct-line host already clusters its entry. The duplicate treatment on Day 8 stayed in the experiment. No linker change was selected.

A [second experiment](startup/PLAN.md) covered every image using the three affected host classes (Days 1, 2, 3, 4, 5, 7, 8 and 11). All eight default relinks matched their original executable digests. Of 24 comparisons with the stock host, [five were slower and 19 inconclusive](startup/summary.csv). The compiler kept the stock settings. Day 1 at size level s shrank from 83,224 to 66,728 bytes. Its launch ratio of 0.9993× had an interval of 0.9950–1.0027. More aggressive size optimization at z made it slower. The additional s build of the direct-line host already using s was byte-identical.

In a separate [instrumented run](startup/main.csv) on the original inputs, time inside main, including input and output, had medians of 11.71 µs for Day 1, 3.88 µs for Day 2, 142.02 µs for Day 5 and 5.12 µs for Day 8. For scale, the uninstrumented Day 1 process took about 2,409 µs in the daily launch comparison. The two runs have different harnesses and executables. The instrumented figures indicate little time inside main to optimize for three of these four programs. They do not isolate the cause of the order effect.
