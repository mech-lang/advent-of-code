# Follow-up on the 352 Advent comparisons

One full replay on the Apple M1 with macOS 26B131. Use [compiler 4ffdf7f55c](https://github.com/mech-lang/mech/commit/4ffdf7f55c8d27d9ec7e0bbbfcd2daa292e26445) and the same 12 Mech sources, dependencies, compile options, 22 competing executables, four known inputs per day and expected outputs as the [previous replay](../startup/PLAN.md). Check all program and collector identities against the schedule. Correctness and preflight failures invalidate the comparison. Preserve the C control's historical example failure in the report.

## Decision fixed before launch

Keep the two original windows, raw measurements and both orders. Launch spans process start through exit. Resident spans delivery of the first input byte through the read that completes the answer. Use 32 visits with four warmups and 256 scored rounds in each. Keep warmups outside the estimates and in the archive. This gives 565,760 process records across 34 programs and both windows, plus 272 preflights.

The target is 352/352. There are 22 comparisons of programs times four datasets, two windows and two relative launch orders. For each split require both upper bounds below one. Use the paired time ratios and the medians of 32 consecutive groups of 32 ratios, with the [existing interval calculation](../../balanced_report.py) and family size 352 in each analysis. Both lower bounds above one mean a loss. Otherwise an unresolved comparison is inconclusive. Report the 96 balanced windows separately and account for every changed decision from the previous 334 wins, 18 inconclusive and no losses.

Run the schedule once. Start when no compiler job is visible. Keep all misses, regressions and slow rounds including periods of background activity. Record observable interference. No extra samples, post hoc adjustments, repeat for a better outcome or switching back to an earlier winner. Retain any technical interruption separately. Use the [same collector](../replay.py) and original sandbox policy.

These are familiar inputs. This run compares a fixed group of builds on one machine. It cannot identify the causal impact of individual changes, qualify unseen inputs or rank languages. The controlled compiler experiments remain separate in the [ordered count](../ordered/README.md), [integer checks](../guards/README.md), [local storage](../frame/README.md), [text output](../transfers/README.md) and [input reader](../reader/README.md) directories.

## Frozen identifiers

| Item | SHA-256 |
|---|---|
| [Build inventory](builds.json) | `32e1dbe1f13247445bef27178d5e956cfda022fa4192dcc5d25463ddc810271b` |
| [Schedule](schedule.json) | `22b91551f9ebf830db3347c935b5d6987b1613f52915c0ac0a604a50075a7fc9` |
| [Input and answer manifest](../../balanced/inputs.json) | `3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861` |
| CLI | `f41b4cd530a07f65ba27fab5cdad457b9fe510b6ed55aca43ba1d7e9d95e2c8b` |

The CLI is built from the stated change. [The inventory verifier](panel.py) pins its digest with all twelve program identities. [The tests](test_panel.py) compare every prior visit and exercise changes to the input or answer digest for a competitor and a Mech program on each dataset. A legitimate fresh replay must use a fresh ID and recomputed schedule seals while retaining the fixed experiment.
