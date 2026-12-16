# Balanced replay of twelve Advent submissions

Mech cleared **24 of 24 windows on each of four input sets** and **100 of 100**
in the separate 50-layout Day 10 challenge against Nim. The auditor's
24 additional layouts gave **47 of 48**. Nim was faster on one after-startup
measurement. This compares these tuned programs with 22 retained submissions
on one Apple M1 running macOS 26B131. It does not establish a language ranking.

[Study plan](PLAN.md) · [Exact build and input checks](REPLAY.md) · [Every visit](passes.csv) · [Day 10 search work](capacity.csv)

The [independent replay](../replication/README.md) reproduced these decisions
and the same Nim win. With 64-round grouping, 91 of the 96 daily wins held
in both sessions. All five exceptions were on Day 8. The replay report
also covers 24 new layouts and a direct test against the previous Mech build.

## What changed

The [only change to the Mech tree](https://github.com/mech-lang/mech/commit/097f77d577c2b1a92e3cd14e9a028cb6c023b95a)
was in the existing Mech standard library for searching synchronous graph products.
It preserves search progress when the frontier grows, packs table indices for
more products, uses the existing bit count primitive and records vertex metadata
on discovery. The compiler passes, host, all twelve entry sources, flags and all
22 peers stayed fixed. Eleven Mech executables are byte-identical to the prior
study. The improvement in statistical resolution on those days cannot be
credited to a faster binary.

The entry files still total [424 nonblank lines](../footprint.csv), including
all local dependencies. [Day 10](../../day-10/fast.mec) uses 36 of those.
Its shared [graph module](https://github.com/mech-lang/mech/blob/097f77d577c2b1a92e3cd14e9a028cb6c023b95a/src/stdlib/source/graph/search/product.mec)
went from 704 to 708 nonblank lines including documentation. As before,
the entry count excludes the standard library. Three [reading copies](../field/reading/README.md)
take the entry total to 540 lines.

## All twelve days

The [previous study](../field/README.md) gave 24/24 on the original input at
2,048 rounds, and 19/24 on the changed input at 192 rounds. The independent
replay gave 24/24 and 20/24. This time **all four sets received 2,048 rounds
per window**, split into eight shuffled passes. The original and changed sets
were known during development. We reserved [two more perturbations](../reserved.py)
before optimization and generated them only after freezing the library. Each
day has four distinct equal-length inputs. All 24 reserved cases changed the
expected output. The four inputs per day still share puzzle structure.

Each cell shows **launch / after startup**. Each number divides the Mech
median by the lowest individual peer median for that day, set and window.
Ratios below 1 favor Mech. The interval tests use the within-round ratios
against every retained peer.

| Day | [Original](daily/original.csv) | [Changed](daily/changed.csv) | [Reserved A](daily/blind-a.csv) | [Reserved B](daily/blind-b.csv) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.9923× / 0.6179× | 0.9936× / 0.6194× | 0.9922× / 0.6473× | 0.9908× / 0.5937× |
| 2 | 0.9893× / 0.9766× | 0.9884× / 0.9802× | 0.9890× / 0.9784× | 0.9895× / 0.9837× |
| 3 | 0.8637× / 0.9421× | 0.8669× / 0.9518× | 0.8668× / 0.9513× | 0.8682× / 0.9522× |
| 4 | 0.9373× / 0.8883× | 0.9384× / 0.9191× | 0.9379× / 0.9532× | 0.9338× / 0.9755× |
| 5 | 0.9924× / 0.8818× | 0.9913× / 0.8843× | 0.9899× / 0.8855× | 0.9884× / 0.8843× |
| 6 | 0.8882× / 0.9530× | 0.8865× / 0.9477× | 0.8899× / 0.9495× | 0.8901× / 0.9463× |
| 7 | 0.8433× / 0.9583× | 0.8428× / 0.9699× | 0.8422× / 0.9561× | 0.8398× / 0.9615× |
| 8 | 0.9929× / 0.9909× | 0.9948× / 0.9892× | 0.9925× / 0.9910× | 0.9940× / 0.9963× |
| 9 | 0.9030× / 0.9401× | 0.9078× / 0.9555× | 0.9067× / 0.9543× | 0.9055× / 0.9517× |
| 10 | 0.7398× / 0.6161× | 0.6595× / 0.5476× | 0.7157× / 0.6116× | 0.7789× / 0.6511× |
| 11 | 0.8997× / 0.8183× | 0.9229× / 0.6224× | 0.9104× / 0.6207× | 0.9191× / 0.6169× |
| 12 | 0.9569× / 0.9844× | 0.9567× / 0.9842× | 0.9570× / 0.9840× | 0.9587× / 0.9871× |

## How close were the small differences?

When comparing with the fastest peer by median, the order split crossed parity
on launch for Days 1, 2, 5 and 8 in **all four sets**. Day 8 after startup
crossed in the other direction. Each program preceded that peer in 1,024
measured rounds. The table shows the previously changed inputs. The links
above include the absolute medians and both order splits for every case.

| Day and window | Peer | Mech µs | Peer µs | Difference µs | Median paired ratio, Mech first | Peer first |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 launch | 01/ednl/c | 2,346.125 | 2,361.125 | 15.000 | 1.0093× | 0.9775× |
| 2 launch | 02/extractedtarball/c | 2,322.625 | 2,349.791 | 27.166 | 1.0048× | 0.9729× |
| 5 launch | 05/ednl/c | 2,526.354 | 2,548.438 | 22.084 | 1.0021× | 0.9801× |
| 8 launch | 08/ednl/c | 2,359.854 | 2,372.271 | 12.416 | 1.0046× | 0.9820× |
| 8 after startup | 08/ednl/c | 22.833 | 23.083 | 0.250 | 0.9773× | 1.0042× |

The Day 1 C program passed all timed inputs. It failed a [two-digit example](../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up).
The narrowest reserved B median gap was Day 8 after startup, 22.791 µs versus
22.875 µs. A difference of 84 ns warrants caution.

Day 1 illustrates why the two ratio columns differ. On the original input
after startup, dividing the medians gives 24.4585 µs / 39.5830 µs or 0.6179×.
Taking the median of the 2,048 matched Mech/C ratios gives 0.8395×.
Both measurements include transport and scheduling. The prior Mech median
was 34.1255 µs on the same binary. The timing shift alone demonstrates no
compiler speedup.

## Day 10 against p88h’s Nim submission

The published result on seed `2111382367245354537` was open after startup.
The independent replay favored Nim at **3.6372 ms for Mech versus 3.5228 ms**
for Nim, with a paired interval of **1.0095–1.0395**. The table below records
the new session. The separate auditor layouts stay in their own denominator.

| Layout | Window | Mech ms | Nim ms | Median ratio | Paired interval |
| --- | --- | ---: | ---: | ---: | ---: |
| `new-2111382367245354537` | launch | 5.6523 | 6.5032 | 0.8692× | 0.8565–0.8772 |
| `new-2111382367245354537` | after startup | 2.9460 | 3.6344 | 0.8106× | 0.8031–0.8289 |
| `wilson-523122017896603402` | launch | 5.3809 | 5.6341 | 0.9551× | 0.9407–0.9593 |
| `wilson-523122017896603402` | after startup | 2.6210 | 2.7390 | 0.9569× | 0.9449–0.9694 |
| `wilson-9318045225968458554` | launch | 5.1623 | 5.2332 | 0.9864× | 0.9758–0.9940 |
| `wilson-9318045225968458554` | after startup | 2.4846 | 2.3609 | 1.0524× | 1.0379–1.0772 |

The [50-layout study](mazes/comparisons.csv) retained the old loss, region
reorderings and earlier challenges. The [24 auditor layouts](extra/comparisons.csv)
gave 15/16 for Wilson, 16/16 for Kruskal and 16/16 for depth-first generation.
Nim had the lower after-startup median in all four passes for the last Wilson
layout in the table. Its launch comparison became open under mirrored grouping.
These are related cases at fixed dimensions and density.

### How capacity affects work

The two-tree search starts each bucket at the number of transitions in one
largest factor, `base * directions_length`. A four-label expansion can push
four successors. Four spare entries let the expansion finish before the size
check. Interleaving the three stacks keeps every live index stable when the
storage doubles. The solver resumes at the same priority with its pending
states and closed bitmap intact. The size controls memory and copying. It
does not limit how many states can be reached. The separate general search
outside this two-tree path retains its previous growth policy.

The [untimed probes](../capacity_probe.py) count non-goal expansions in each
layout's two-factor region. On the prior loss the old search restarted once,
doing **31,880** expansions. The current one expanded **17,946** states, a
43.7% reduction. Starting at one slot forced eleven growths and still took
17,946 expansions. On the new Wilson loss both revisions expanded **2,779**
states with no growth. That case spent no time restarting, so more initial capacity cannot recover the gap. Across all [77 layouts](capacity.csv)
the one-slot and default probes had identical expansion counts. Six layouts
had a restart in the old search. Probes changed the return value to report
counters and never supplied performance samples. Multiple improvements
went into the library, so the timing change cannot be attributed solely to
the reduction in expansions.

## Sensitivity to the analysis

| Inputs | Primary | Mirrored rounds | All 324 comparisons | Groups of 32 | Groups of 64 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| Changed | 24/24 | 24/24 | 24/24 | 24/24 | 23/24 |
| Reserved A | 24/24 | 24/24 | 24/24 | 24/24 | 23/24 |
| Reserved B | 24/24 | 24/24 | 24/24 | 23/24 | 23/24 |
| Earlier layouts | 100/100 | 100/100 | 100/100 | — | — |
| Auditor layouts | 47/48 | 46/48 | 47/48 | — | — |

The daily block checks left Day 8 launch open on the changed input and
Day 8 after startup open on reserved A and B at 64 rounds per block. The
32-round grouping also left the latter window open on B. The other daily
comparisons remained clear. These checks address timing dependence only
partially.

Launch starts before creating the process and runs through exit. After startup
starts when sending the remaining input after one consumed byte and ends
on the final output read. Both include transport and scheduling. They launch
separate processes. The study uses unadjusted elapsed times. Both Day 10
programs may use multiple cores. The machine was shared, with no CPU or
energy isolation. I ran lightweight validation checks and monitored progress
during collection. Builds and the expansion-count probes ran separately.

The primary decision uses two-sided 95% sign intervals with Bonferroni divisors
44 per daily set, 100 for the 50 layouts and 48 for the additional layouts.
A clear Mech win requires every upper endpoint below one. A lower endpoint
above one for any peer gives a loss. Otherwise the comparison stays open.
The sensitivity checks use geometric means of reversed pairs, a joint divisor
of 324, and median ratios within contiguous 32- and 64-round blocks.
The exact sign calculation assumes independent observations. Order effects,
shared load and tuning on earlier inputs limit extrapolation.

[All 608,384 events](REPLAY.md#raw-record-layout) passed verification.
Of those, 13,440 were warmups and 594,944 were measured. The 272 preflight
checks are separate. [Build identities](identities.txt), [the correctness log](checks.txt),
[non-maze graph tests](graph-cases.txt), [forced growth checks](growth.txt)
and the [independent projection check](projections.txt) are included. The
historical Reddit survey uses other programs and timing rules.
