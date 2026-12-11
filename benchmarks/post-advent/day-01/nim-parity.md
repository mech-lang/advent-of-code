# Day 1 thin AOT versus p88h’s Nim

For the faster Mech entry, build the checked-in [both.mec](../../../day-01/both.mec)
with the v0.4 Cranelift thin host at revision
`8b794d82bd2c5835b9cb9929c7f879359ccddf1f`. This source triggers the
compiler’s ranked-histogram lowering. The arm64 artifact was 50,368
bytes. The [library entry](../../../day-01/library-thin.mec) from the
first corpus run built to 116,928 bytes.

| Input | Nim | Earlier Mech library | Mech both.mec | Mech / Nim, paired | Paired 95% bootstrap interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Puzzle | 5.294 ms | 4.886 ms | 5.130 ms | 0.938× | 0.917–0.963× |
| Example | 3.987 ms | 3.928 ms | 3.847 ms | 0.942× | 0.927–0.957× |

Each absolute time is a median. The paired ratio is the median of the
ratios between entries in the same shuffled round. Machine load varied
during testing, so those two summaries can differ. Both Mech entries
and Nim received identical normalized LF bytes through stdin. The runner
verified both outputs on every run. Process creation, parsing, solving,
output and exit are timed. Compilation is outside that window. There
were four warm-up rounds followed by 301 measured rounds. A prior
101-round run also put Mech below Nim by the median paired ratio on both
inputs. The compiler-generated executable also passed 96 generated
histograms with LF, CRLF and both final-newline cases.

Nim ran the [pinned p88h solution](https://github.com/p88h/aoc2026/blob/32ff41cc661c86413dd07b7722e9397a428b2052/src/day01.nim)
built with Nim 2.4.2 and `-d:release`. It used a small stdin wrapper that
calls `parse`, `part1` and `part2` once. The native Mech build uses the
existing Day 1 [capability configuration](../../../day-01/run.mcfg).

[Raw 301-round samples](nim-parity.json) ·
[Raw 101-round samples](nim-parity-first.json) · [Runner](nim-parity.py)

From a scratch directory containing `nim-parity.py` and `measure.py`,
run the comparison with the three previously built executables.

```sh
python3 nim-parity.py /path/to/private/input.txt /path/to/day-01/example.txt   nim=./nim-day1 library=./mech-library compiled=./mech-both --rounds 301
```
