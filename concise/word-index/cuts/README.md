# Testing independent lookup scheduling on Apple M1

**Day 8 still has 10/16 clear wins in the [last peer replay](../field/TABLES.md).** This development experiment compares Mech builds against one another. It did not change the submitted program, runtime or shipping compiler. Four of 20 launch comparisons and zero of 20 resident comparisons established a gain. The remaining intervals all included parity.

## What changed

The compiler already groups independent lookups that produce characters for a local string. We tried moving the checks for failed speculation or separating independent lookups into basic blocks. All variants retain the original checked scalar path. The [temporary patch generator](experiment.py) applies to Mech `455c95774795e5007ac629c3270239412be06dde`. The control reproduces the previous release object and executable exactly.

| Variant | Change | Static instructions | Static stack references | Clear launch gains | Clear resident gains |
|---|---|---:|---:|---:|---:|
| stock | Existing grouping | 1,131 | 310 | — | — |
| select | Test each selected arm immediately | 1,139 | 271 | 1/4 | 0/4 |
| lane | Test after each lookup | 1,090 | 250 | 0/4 | 0/4 |
| pair | Test after two lookups | 1,123 | 291 | 0/4 | 0/4 |
| split | Start a new block after each lookup | 1,139 | 316 | 3/4 | 0/4 |
| halves | Start a new block after two lookups | 1,138 | 313 | 0/4 | 0/4 |

Each comparison uses 1,024 paired rounds after four warmups with a family of 40 comparisons. Launch runs through process exit. Resident starts after the single readiness byte and ends on the read completing the answer. The [49,344 process records](visit/samples.ndjson.gz) include warmups. See the [full intervals](comparisons.csv), [application objects and linked identities](images.csv) and [40 generated checks per build](checks.txt).

## Where the time went

We instrumented copies of the six programs, verified their application objects and uninstrumented links, then measured from EOF to the first output call. This interval includes validation, computation and formatting performed after EOF. It excludes pipe delivery and reading the answer. Each build and input has 384 scored processes and four warmups. The interval family covers 20 comparisons.

| Input | Stock median | Split median | Paired difference | Paired split / stock |
|---|---:|---:|---:|---:|
| Original | 1,625 ns | 1,459 ns | −126 ns | 0.912× |
| Changed | 1,667 ns | 1,458.5 ns | −166 ns | 0.902× |
| A | 1,625 ns | 1,459 ns | −125 ns | 0.916× |
| B | 1,666 ns | 1,458 ns | −125 ns | 0.909× |

The split version improved this short interval on all four inputs. The complete resident interval was about 23 µs. Neither its gain nor a causal link between this small change and the larger launch differences was established. The version with the fewest static stack references had no clear end-to-end wins. [Raw probes](profile.csv) · [All measured stages](profile-summary.csv)

## Transfer and remaining compiler gap

The [direct](direct.mec) and [named](tiers.mec) programs use integer ranks to select symbols, then print the legend. A separate integer square-root oracle checks 96 cases per build including Unicode and lengths across the group boundary. All 1,152 checks passed. The [direct version](direct.csv) produced a single object across the six settings. Adding `legend := labels` and using that name produced [five distinct objects](tiers.csv). The direct stock object contained one square-root instruction and the named form contained five. This indicates sensitivity to an equivalent source rewrite. We have no transfer timing claim.

[Verification and reproduction](REPLAY.md)
