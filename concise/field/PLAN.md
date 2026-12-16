# Frozen comparison on original and changed inputs

We froze [the graph library, scheduler and tests](https://github.com/mech-lang/mech/commit/5425a1e623b12153bd51f38e2dcc961c63c92406)
on December 16, 2026. The 12 entry programs retain their prior bytes.
The [34-image plan](original/plan.json) and its [seal](original/pin)
identify a single build per entry for both windows and every input.
They include 22 individual submissions. None were selected again after this change.
The [correctness log](original/checks.txt) is bound to the executable identities.
The original trial started before this document was written.
This plan precedes collecting the changed-input trials.

## What we will measure

1. **Known inputs.** Repeat the all-day comparison with the same original inputs
   and 2,048 paired rounds per window. Keep all four warmups in the raw stream.
   Use the original analysis including 44 comparisons and the reversed-pair check.
2. **One perturbation per day.** Use the [generator](../changed_inputs.py) and
   the frozen revision to change each input at the same byte length. Check all
   34 images against the [reference answers](../../benchmarks/post-advent/qualification/oracles.py)
   before collecting 192 rounds per window with four warmups and 44 comparisons.
   The generators were designed with knowledge of the original data.
   The Day 9 and 12 transformations are half-turns. Some transformations can
   preserve answers or change difficulty substantially. This tests sensitivity
   within known problems. Generalization to new problems remains untested.
3. **Day 10 versus p88h's Nim submission.** Keep all 18 permutations and eight
   Kruskal variants from the [previous challenge](../frontier). Reproduce the
   eight region-two and eight full Wilson replacements from the follow-up
   review using seeds 69121600 through 69121607. Add eight full replacements
   generated from the first 64 bits of SHA-256 of
   `mech-whole-maze-v1/<full compiler commit>/<index>`, indices 0 through 7.
   This is separate from the changed all-day input. Use the
   [generation rules](../whole_gen.py) and [independent reference](../../benchmarks/post-advent/day-10/reference.py).
   Check the 42 prior input and answer digest pairs against the audit.
   Run four separately randomized passes through the 50 layouts, each with
   four warmups and 32 measured rounds per window. Pool 128 paired rounds
   per layout and window. Use all 100 comparisons for this study.

## Decision rules

The [protocol](../../benchmarks/post-advent/qualification/protocol.py) balances order
by reversing each successive pair. For every comparison publish both the ratio
of medians and the median of the per-round Mech/peer ratios. A clear lead
requires the upper two-sided sign interval endpoint to be below one,
with 95% simultaneous coverage under the sign-test assumptions and
Bonferroni adjustment within each of the three studies. A clear loss
requires the lower endpoint to exceed one. Everything else stays unresolved.
A daily window requires a clear lead over **every** included peer.
Also group adjacent reversed rounds by geometric mean, evaluate
32- and 64-round blocks on the original data and show a more conservative
adjustment over 188 comparisons. Do not combine measurements across studies.

A wrong answer, stderr, changed executable, abnormal exit or timeout is a failure.
Keep a record of any such case. A failed entrant cannot contribute a timing or
be counted as a win for another entrant. Report incomplete comparisons.
No new seeds or implementation changes in response to results.
The machine is shared. These are wall times including transport and scheduling.
Order balancing cannot remove every effect of system load, serial correlation,
development on the inputs, prior peer selection or asymmetrical tuning.
