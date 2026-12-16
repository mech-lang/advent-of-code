# Development measurements

The [seven-day study](../README.md) reports two fixed runs and two Day 1 follow-ups.
The exploratory observations here document how the candidates were chosen.
They do not contribute to the reported ratios or intervals.

| Batch | Days | Measured rounds per window | Records including warmups | Build |
|---|---|---:|---:|---|
| [Initial](pilot/results.csv) | 1 | 160 | 984 | Earlier compiler |
| [Small inputs](versus/results.csv) | 1, 2 | 300 | 3,648 | Experimental relink |
| [Seven days](pilotall/results.csv) | 1, 2, 5, 6, 7, 8, 10 | 148 | 6,080 | Experimental relink |

Each batch includes its plan, collector source, exact timing stream and
computed table. The experimental relinks used development host objects
with retained program objects. Their results do not establish how an
unmodified compiler build performs. Run `python3 -I -B verify.py` here
to check the files and recalculate the three paired tables offline.

The [diagnostics](diagnostics/) contain 18,316 additional Mech-only
durations in nanoseconds. Each JSON key identifies a development variant
and a timing window. These vectors have no per-observation executable
attestation. The two text files are summaries in microseconds from
instrumented hosts. Instrumentation changes the measured workload, and
individual phase medians need not sum to the total median.

| File | Question |
|---|---|
| [First](diagnostics/first-raw.json) | Process exit and scratch allocation |
| [Links](diagnostics/links-raw.json) | Linker options |
| [Micro](diagnostics/micro-raw.json) | Sorting, selection and row handling |
| [Arena](diagnostics/arena-raw.json) | Allocation and text handling |
| [Keys](diagnostics/keys-raw.json) | Short string deduplication |
| [Zeros](diagnostics/zeros-raw.json) | Sparse elimination and repeated keys |
| [Graph](diagnostics/cg-raw.json) | Compact adjacency storage |
| [Day 1 source](diagnostics/day1source-raw.json) | Full column, scalar indexing or slicing positions before gathering |
