# Fixed comparison for the text and map changes

Use Mech 5e55032, the unchanged 23-line Day 8 and 36-line Day 10 sources,
the two retained peers and the prior Mech executables from the balanced
study. Require identical program objects for all 12 Mech days. Check the
new build against the fixed build manifest. All inputs are known regression
tests, including the two earlier audit panels. No new holdout is claimed.

Use the same native collector, first-byte handshake, full output checks,
alternating mirrored pairs, four warmups per visit and two windows.
[The schedule](../focus_study.py) fixes the shuffle seeds, visit counts,
round counts and family sizes. Collect the panels in the order listed.

| Panel | Opponent | Inputs | Rounds per window | Family |
| --- | --- | ---: | ---: | ---: |
| extra | p88h, Nim | First audit 24 | 4 × 32 | 48 |
| day8 | ednl, C | All four | 8 × 256 | 44 |
| holdout | p88h, Nim | Second audit 24 | 4 × 32 | 48 |
| control | Prior Mech | Previously lost Wilson layout | 4 × 32 | 2 |
| mazes | p88h, Nim | Earlier 50, including original | 4 × 32 | 100 |
| text | Prior Mech | All four | 8 × 256 | 44 |
| variants | p88h, Nim | Other three daily inputs | 4 × 32 | 44 |

Use the same paired median point estimate and two-sided 95% Bonferroni
sign intervals as the balanced study. Keep the conservative daily divisor
of 44 even for the smaller daily subset. Count a win only with the entire
interval below 1, a loss only with the entire interval above 1, otherwise
report inconclusive. Also report mirrored geometric pairs, both orders,
64-round median groups for Day 8, and a joint check over all 220 comparisons.
Keep all windows. Compare changes against previous Mech in separate direct
trials. No adjustment to raw times or pooling across runs.
