# Balanced replay after the independent field audit

The [preceding publication](../field/README.md) retained a single unresolved
after-startup comparison against Nim on Day 10, seed 2111382367245354537.
In the December 16 independent replay, Nim won it. The audit measured
3.6372 ms for Mech and 3.5228 ms for Nim, a median ratio of 1.0325×
and a simultaneous paired interval of 1.0095–1.0395. Keep both results.
The same audit repeated 24/24 on the original inputs and 20/24 on
the changed inputs. The original Day 1 launch lead was 12.4 µs. Its
64-round block interval crossed parity, and launch order mattered for
Days 1, 2, 5 and 8. Splitting original data into 192-round sets gave
18–21 clear windows. Comparing counts from 192 and 2,048 rounds alone
cannot establish an input effect.

## Fixed before further optimization

Use [the existing submissions](../field/original/plan.json), exact adapters,
input windows and unadjusted wall times. Keep the 12 Mech sources and
their settings. Build once after development. Use the same binaries for
every timed case. Keep the originals, the prior changed inputs, and all
50 prior maze layouts including the loss. These are now development data.

Reserve two more inputs for each day via [reserved.py](../reserved.py).
Do not generate them until the compiler and library are committed.
The script reuses the prior perturbation methods, draws two different
single-button replacements, reflects the circuit in each axis, and
permutes room floors within classes of identical doorway connectivity.
Check distinctness and size for every day, verify any room boundary
assumption in the independent reference and check every output.
An unchanged answer is allowed. These are perturbations of known tasks.

## Schedule and scoring

* Four daily sets, each with **2,048 paired rounds per window**. Split
  into eight passes of 256, with four warmups each. Shuffle set order
  each pass. Record the seed stream using Python Random(2026121641).
* Repeat the [50 layouts](../field/mazes/inputs.json) in four shuffled
  passes of 32 paired rounds each, with four warmups per pass.
  Use Random(2026121642). Separately repeat the independent auditor's
  24 additional layouts in the same format using Random(2026121643).
  In each study, start with sorted labels, shuffle in place per pass and
  draw a 63-bit seed per visit, in visit order.
* Keep the randomized, mirrored round pairs from the [collector](../../benchmarks/post-advent/qualification/protocol.py).
  Record absolute medians, median ratios, paired ratios, order strata
  and sample counts. Use the two-sided 95% sign interval with Bonferroni
  correction over 44 comparisons per daily set, 100 for the original
  layout study and 48 for the auditor extensions. A clear daily win
  requires an upper endpoint below one against every peer. A lower
  endpoint above one establishes a loss. Other cases remain open.
* Report mirrored-pair geometric means and the joint 324-comparison
  adjustment as sensitivity checks. Include contiguous 32- and 64-round
  median blocks for each daily set. Keep results separate and retain
  misses and interruptions. No selective reruns, solver substitutions,
  timing normalization or post-result changes to the candidate.
  A validation failure is a failure and never a win. Report missing
  comparisons explicitly. No individual submission stands for a language.
