# Independent replay of the balanced Advent measurements

16 December 2026 · Apple M1 · macOS 26B131 · [Advent 6516095](https://github.com/mech-lang/advent-of-code/tree/6516095025635a46988c24b2b448f8a59f6fb4ed/concise/balanced) · [Mech 097f77d](https://github.com/mech-lang/mech/commit/097f77d577c2b1a92e3cd14e9a028cb6c023b95a)

**The same 96 daily comparisons cleared the planned test in both sessions.**
Day 8 was sensitive to how rounds were grouped. **Nim won the same Day 10
layout after startup both times.** The auditor also generated 24 more layouts
after the build was frozen. Mech cleared both windows on all 24.

These are measurements of [12 tuned Mech programs](../footprint.csv) against
[22 retained submissions](replay/plan.json) on the same shared computer.
The auditor rebuilt the Mech executables byte for byte and reused the verified
peer images. All four daily inputs for a given day have the same length. Each
Day 5 perturbation changes just one byte, and all three Day 7 variants give
the same answers as each other. [Input coverage](input-coverage.csv)

## Which comparisons repeated?

Each cell counts Mech wins, inconclusive comparisons and peer wins, in that
order. A daily win requires a clear result against every peer for that day.
Each layout compares just Mech and p88h's Nim submission. The 50 layouts
include the original Day 10 input, so the panels overlap.

| Inputs | Paired rounds per window | [Published](../balanced/README.md) | Independent replay |
| --- | ---: | ---: | ---: |
| Original | 2,048 | 24 / 0 / 0 | [24 / 0 / 0](replay/daily/original.csv) |
| Changed | 2,048 | 24 / 0 / 0 | [24 / 0 / 0](replay/daily/changed.csv) |
| Reserved A | 2,048 | 24 / 0 / 0 | [24 / 0 / 0](replay/daily/blind-a.csv) |
| Reserved B | 2,048 | 24 / 0 / 0 | [24 / 0 / 0](replay/daily/blind-b.csv) |
| Earlier 50 layouts | 128 | 100 / 0 / 0 | [100 / 0 / 0](replay/mazes/comparisons.csv) |
| First 24 audit layouts | 128 | 47 / 0 / 1 | [47 / 0 / 1](replay/extra/comparisons.csv) |
| New 24 audit layouts | 128 | — | [48 / 0 / 0](holdout.csv) |

Launch runs from before process creation through exit. After startup
(`resident` in the files) begins when sending the remaining input after the
first byte has been consumed and ends at the final output read. These separate
processes include transport and scheduling. Both Day 10 solvers can use
multiple cores.

The [planned rule](../balanced/PLAN.md) uses paired ratios, Mech time divided
by peer time. A Mech win requires every upper endpoint below 1. A peer win
requires at least one lower endpoint above 1. The two-sided 95% sign intervals
use Bonferroni divisors of 44 per daily set, 100 for the 50 layouts and 48 for
each 24-layout panel. Tables also report the ratio of the two medians. This
can differ from the median of the paired ratios.

## How stable are the daily wins?

Each day has eight comparisons across four inputs and two windows. Each
count below requires the **same** comparison to meet the condition in both
sessions against all peers. [Download the day table](day-summary.csv)

| Day | Planned | 64-round groups | Both orders | Over 1% | Over 5% |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 8 | 4 | 4 | 4 |
| 2 | 8 | 8 | 4 | 4 | 0 |
| 3 | 8 | 8 | 8 | 8 | 4 |
| 4 | 8 | 8 | 8 | 8 | 6 |
| 5 | 8 | 8 | 4 | 4 | 4 |
| 6 | 8 | 8 | 8 | 8 | 4 |
| 7 | 8 | 8 | 8 | 8 | 4 |
| 8 | 8 | 3 | 0 | 0 | 0 |
| 9 | 8 | 8 | 8 | 8 | 5 |
| 10 | 8 | 8 | 8 | 8 | 8 |
| 11 | 8 | 8 | 8 | 8 | 8 |
| 12 | 8 | 8 | 8 | 7 | 0 |
| **Total** | **96** | **91** | **76** | **75** | **47** |

* **Grouping.** Using the median ratio of each 64 consecutive rounds gave
  93 wins per session. Only 91 coincided. The five differences were all on
  Day 8. On reserved B after startup, Mech led by 84 ns in the first session
  and 291.5 ns in the second. Both grouped intervals included parity.
* **Execution order.** When the programs are split by which ran first,
  the paired median against the fastest peer changed sides on Days 1, 2, 5
  and 8 at launch, and on Day 8 after startup, on all four inputs. The
  order columns use point estimates. The schedule balanced the order.
* **Margins.** The last two columns require all primary upper bounds below
  0.99 or 0.95. These are additional checks. Using reversed pairs or a
  joint adjustment for the original 324 comparisons still gave 96/96.
* **Peer scope.** The Day 1 C program passed all timed inputs but failed
  [a two-digit example](../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up).
  Selection, shared load and repeated use of known inputs limit generalization.

## Where the graph library helped

After startup on `wilson-9318045225968458554`, the replay measured **2.4814 ms
for Mech and 2.3785 ms for Nim**, or 1.0432× by medians. The paired interval
was 1.0350–1.0703. The [capacity probe](../balanced/capacity.csv) counted
2,779 expansions and no restart with either graph implementation. This gives
no reason to raise the initial queue capacity.

On `new-2111382367245354537` the previous library restarted. Preserving the
frontier cut expansions from 31,880 to 17,946. The new executable ran in
2.8788 ms against Nim's 3.5885 ms in the replay. A [separate head-to-head
comparison](control.csv) of the two Mech versions measured 2.9045 ms versus
3.5036 ms, a 17.1% reduction.

The auditor selected six cases with prior restarts and six without for that
direct comparison. Each received 64 paired rounds per window with an adjustment
for 24 comparisons. The current build won 15, seven were inconclusive and two
favored the previous build. Both slowdowns were after startup on reserved A
and `kruskal-5234641379789326753`. Both became inconclusive when reversed
pairs were grouped. The median time reduction across the six restart cases
was 16.3%, compared with 0.8% across the other six. Several library changes
shipped together. [Control plans](control-plans.json) · [Passes](control-passes.csv) · [Events](control.ndjson)

The [new layout panel](holdout-plans.json) used eight Wilson, eight Kruskal
and eight depth-first seeds determined from the published Advent commit.
The auditor fixed the plan locally without an external timestamp, replaced
all five regions at the original sizes and checked both answers independently.
The closest case was `wilson-5872088026081075012` after startup, 2.7598 ms
versus 2.7941 ms. Its paired interval was 0.9806–0.9906. All 48 comparisons
also cleared the reversed-pair check. These layouts are now known regression
cases. [Passes](holdout-passes.csv) · [Events](holdout.ndjson)

## Verify the evidence

Run from the Advent checkout with Python 3.11 or newer.

```sh
python3 -B concise/test_field.py
python3 -B concise/test_balanced.py
python3 -B concise/test_replication.py
python3 -B concise/replication_report.py
```

The [reporter](../replication_report.py) checks the published archive and
the independently collected [replay](replay/). Each session contains
608,384 process events including 13,440 warmups, plus 272 preflights. Each
session yields 324 comparisons and [2,000 rows by visit](replay/passes.csv).
The two additional panels contribute 13,824 and 3,456 events. The reporter
checks their schedules, program identities, input and output hashes, event
order, durations and summary tables. [SHA256SUMS](SHA256SUMS) lists the
auditor's original file digests. Verification expands the three replay
streams in a temporary directory using about 140 MiB. The archive contains
timings and hashes without private puzzle inputs, answers or peer programs.

The [preflight reader](../field_report.py) now requires a literal JSON
`true`. The old comparison also accepted numeric `1` and `1.0`. All 544
preflights already contained Boolean values. Tightening the check changed
no recorded result. The patched reader rejected 40 malformed replacements
across the two sessions.

The [layout checker](../check_layouts.py) regenerates 48 cases without
private files. Use `--reference` to recompute both answers with the
repository's Python solver and `--solver` to test a trusted executable
against the frozen output hashes. Add `--fixtures` with the private
[balanced input directory](../balanced/REPLAY.md#fresh-replay-on-the-original-host)
to cover all 101 distinct layouts, including reserved A. During publication
the Python reference and the Mech executable from the replay matched the
frozen outputs for all 101. These were correctness checks outside the timers.

```sh
python3 -B concise/check_layouts.py --reference
python3 -B concise/check_layouts.py --solver /path/to/day-10
```

A stronger test of scaling would freeze the executables and measurement
rules before a separate operator supplies different input sizes on another
machine. The present replay tests reproducibility on one M1.
