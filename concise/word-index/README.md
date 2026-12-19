# Day 1 on the M1 with the revised integer index

**This candidate won 4/8 launch splits against C and 8/8 resident splits in the main replay.** It does not establish a launch win in both orders. This is an optimization experiment on four known inputs using retained programs, including the ednl C entry that failed a historical example. The C entry passed the exact checks on every timed input here.

[Compiler change](https://github.com/mech-lang/mech/commit/d6e66f7ba19a06e3a1c164b174c0d6ede42dd173) · [Unchanged solver](../../day-01/fast.mec) · [Plan recorded before timing](PLAN.md) · [Replay](REPLAY.md) · [Previous experiment](../host-replay/README.md)

## Main outcome

The 34-program study used the same platform, inputs, answers, program order, tools and flags as its predecessor. Only the Day 1 solver executable changed. Each split has 1,024 paired measurements. Entries below are the median of the paired Mech time divided by C time. The signed difference is the median of the paired differences in µs. Negative favors Mech. Each win must clear parity in the individual-pair analysis and the check using groups of 32.

| Input | Launch, Mech first | Difference | Launch, C first | Difference | Resident, Mech first | Resident, C first |
|---|---:|---:|---:|---:|---:|---:|
| Original | 1.0032× | +8.00 | 0.9747× | −62.44 | 0.8957× | 0.6399× |
| Changed | 1.0058× | +14.13 | 0.9737× | −64.54 | 0.8832× | 0.6363× |
| Reserved A | 1.0026× | +6.35 | 0.9756× | −60.33 | 0.8955× | 0.6321× |
| Reserved B | 1.0055× | +13.52 | 0.9754× | −60.58 | 0.8805× | 0.6407× |

Both tests cleared every C-first launch. With Mech first, the individual-pair intervals showed losses on Changed and Reserved B. The other two were unresolved. All four were unresolved with grouping. Neither grouping nor averaging away order can turn those into four wins.

[Day 1 times, differences and bounds](day-one.csv) · [All 352 order splits](daily/by-order.csv) · [All 176 comparisons](daily/by-peer.csv) · [All 96 windows](daily/by-window.csv) · [Visit summaries](daily/by-visit.csv) · [Raw records](daily/samples.ndjson.gz)

The complete replay verified 565,760 timed processes including warmups. Balancing orders gave 96/96 winning windows. Requiring both orders against every retained peer gave 78 wins, 16 open and two losses using individual pairs. Grouping gave 75 wins and 21 open. Eleven Mech executables remained byte identical, yet the overall counts differ from the preceding run. The two runs sampled different times on this machine.

## Controls and attribution

The [two-program study](pairs/pairs.csv) verified a separate [332,800 measurements](pairs/samples.ndjson.gz). The mixed schedule alternates timing windows according to the pinned plan. The grouped schedule keeps launches and resident measurements in separate groups. Each score below requires agreement of both interval calculations.

| Pair | Mixed launch | Grouped launch | Mixed resident | Grouped resident |
|---|---:|---:|---:|---:|
| Revised Mech vs C | 4 wins, 4 losses | 8 wins | 8 wins | 8 wins |
| Previous Mech vs C | 4 wins, 4 losses | 8 wins | 8 wins | 7 wins, 1 open |
| Revised vs previous Mech | 4 wins, 4 losses | 4 open, 4 losses | 4 wins, 4 open | 8 open |

In the mixed two-program test, the **second** program was slower even for two copies of C or two copies of the same Mech executable. In each of the 16 identical-copy launch splits the effect exceeded the predeclared 0.5% tolerance. It was roughly 59–68 µs. Here Mech lost with C first. The [earlier 34-program controls](controls/all-phases.csv) showed the opposite direction, with a 38–49 µs penalty for first position on the original input. In the grouped two-program run just 2/8 Mech and 4/8 C identical-copy launch splits established equivalence inside the band. The other ten were inconclusive. No bias adjustment was applied.

The [paired main diagnostic](controls/main-summary.csv) measured 1,024 pairs on each input after the scored studies. Median time between entry and return from main, including I/O, fell from 11.625–11.666 µs to 11.250 µs. All four paired intervals favored the revised code. Median savings of 334–376 ns cannot explain the tens of microseconds separating launch positions. In direct grouped launches the revised executable still took 8–13 µs longer when run second. These distinctions matter when deciding whether to adopt this candidate.

## Implementation and checks

The [index experiment](index/README.md) changes code generated for reusable integer indices. The compiler counts occupied counters in parallel, joins equal insertions only after proving all keys in a group agree, stops distinct output when complete and batches independent queries. There are no checks of input identity, puzzle name or solver constants. The checked-in source still has 26 nonblank lines. Compiler production code changed by +147/−54 lines, compiler tests by +23/−1. Solver, library and runtime changes for this candidate were zero. The Day 1 program object grew by 400 bytes while the executable stayed at 83,224 bytes.

* [736 repository cases](daily/checks.txt) and [811 independent review cases](additional.txt) passed. [640 generated executions](check-queries.csv) checked five Mech programs against independent answers. The two targeted emitter tests and six replay regression tests passed.
* [Earlier startup investigations](screen/README.md) retain failed and inconclusive alternatives. A later loader experiment is separate from all results above.
* These are development results from one Apple M1 on macOS 26B131. The two reserved datasets had already been observed. The results measure the specific programs and schedules listed here.
