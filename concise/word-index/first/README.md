# Stopping a checked search at the first result

On the M1, the [compiler change](https://github.com/mech-lang/mech/commit/455c95774795e5007ac629c3270239412be06dde) cut launch-to-exit time for a search over ten million integers from **12.23 to 2.54 ms** with a match at the beginning. The [Day 2 comparisons](comparisons.csv) against the prior Mech compiler were inconclusive. No new peer wins are claimed.

## What is safe to skip

~~~mech
  crossings := [i | i <- 1..=limit, i > bound]
  first := crossings[1]
~~~

The value and the possibility of an empty answer are observable. The number of later matches is irrelevant to this consumer. The compiler first checks that the only use selects index one. It still admits the full range, validates captures and checks the first value. It ends the loop at the first match only if all later operations are total. The proof accepts comparisons, Boolean logic and membership on captured sets. Reads from packed rows must use the generator ordinal with statically safe endpoints. Checked arithmetic, arbitrary indices and other potentially failing operations keep all visits.

When a preceding projection has already validated the entire ASCII input, the generated loop can request individual membership probes as needed. Unicode handling retains eager validation. No new runtime helper, application code, Mech library or input-dependent tuning was introduced. The [change](lines.tsv) comprises +79/−16 compiler lines and 47 optimizer test lines, including whitespace.

## Independent transfer tests

These ranges are supplied on stdin. Both programs parse the same input and emit the exact same answer. Each cell uses 128 balanced pairs of fresh processes after four warmups per build. Ratios divide candidate time by previous Mech time.

| Range | Match at start | Halfway | Last |
|---:|---:|---:|---:|
| 64 | 1.002× | 1.000× | 1.000× |
| 1,000,000 | 0.720× | 0.817× | 0.908× |
| 10,000,000 | 0.207× | 0.472× | 0.736× |

Six of 15 intervals excluded parity in favor of early exit. All three short cases and six signal cases included parity. The last-position cases visit every element. The changed loop also removes the extra test and count update for keeping the first value. The experiment measures the transformation together. [All 15 intervals](summary.csv) · [3,960 process records](times.csv) · [Queries](compile_queries.py) · [Oracles](cases.py)

## Day 2

This development run compares release `0e5e121666` with `455c957747`. It covers all four known inputs with 1,024 paired rounds per window plus four warmups. The tool, input, expected-output and scheduling checks match the [host comparison](../stages/README.md). Timing begins at process launch or, in resident mode, when sending the remaining input after the untimed readiness byte. Differences are medians of candidate minus previous time in microseconds.

| Input | Launch change | Resident change | Launch ratio | Resident ratio |
|---|---:|---:|---:|---:|
| Original | −3.417 | −0.334 | 0.9986× | 0.9802× |
| Changed | −10.063 | −0.021 | 0.9960× | 0.9991× |
| A | −8.770 | −0.104 | 0.9964× | 0.9948× |
| B | +1.063 | −0.334 | 1.0004× | 0.9793× |

All eight intervals include one. These are paired intervals combining orders in a development experiment. They cannot substitute for the two per-order checks against C. [16,448 process records](paired/samples.ndjson.gz) · [Rebuilt intervals](comparisons.csv) · [Replay instructions](REPLAY.md)

## Correctness and scope

Only Day 2's [application object and executable](builds.json) changed among the 12 submissions. The host, program text, configuration and library dependencies remained unchanged. The optimizer tests and all 736 repository, 811 additional and 48 private checks passed. The [230 query runs](query-checks.ndjson) also check late overflow, division by zero, indexing failures, empty results and combining marks that cross line boundaries. The [800 signal runs](early-controls.ndjson) check exact output, status and errors with and without an extra use of the raw input. This is evidence for these cases on the shared M1.
