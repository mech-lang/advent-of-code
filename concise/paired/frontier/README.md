# All twelve days with the shared frontier

We froze [the compiler and graph library](https://github.com/mech-lang/mech/commit/35e46041ca6345f3ca00954468f1e02302cd7b23) before this comparison on December 16, 2026. All twelve Mech entries use the same sources and settings as the [previous replay](../graph/comparisons.csv). Day 10 was the only solver whose binary changed. [Its separate comparison](../../frontier/README.md) uses the same executable.

## Results

The Mech median was lower than every retained peer in 24/24 windows. **24/24 cleared the simultaneous interval test** against all competitors for their day. Grouping adjacent reversed rounds gave 24/24. This is one run on the original inputs. The [earlier 128-round run](../README.md#graph-search-replay) had 18 clear leads. The six newly resolved windows were all on days with unchanged binaries. The larger sample and different session affect precision and timing. The graph search update cannot explain those six changes.

Each row compares the Mech median to the lowest individual median among the retained peers for that day and timing window. “Ratio” divides the two displayed time medians. “Paired” takes the median of the per-round ratios against the named peer. The interval estimates the latter, so it can exclude the ratio of medians. A clear lead requires the simultaneous upper endpoint to be below 1 against **every** retained peer, including any with higher raw medians. The last column checks the same rule after grouping reversed rounds.

| Day | Window | Fastest peer | Mech (ms) | Peer (ms) | Ratio | Paired | Simultaneous 95% interval | All peers | Grouped |
|---:|---|---|---:|---:|---:|---:|---:|---|---|
| 1 | launch | ednl · c | 2.377937 | 2.387479 | 0.9960× | 0.9961× | 0.9928×–0.9991× | clear | clear |
| 1 | resident | ednl · c | 0.034854 | 0.039875 | 0.8741× | 0.8791× | 0.8526×–0.9025× | clear | clear |
| 2 | launch | extractedtarball · c | 2.347146 | 2.375042 | 0.9883× | 0.9879× | 0.9847×–0.9914× | clear | clear |
| 2 | resident | ednl · c | 0.022667 | 0.023875 | 0.9494× | 0.9211× | 0.8964×–0.9394× | clear | clear |
| 3 | launch | maneatingape · rust | 2.753604 | 3.172896 | 0.8679× | 0.8673× | 0.8642×–0.8698× | clear | clear |
| 3 | resident | maneatingape · rust | 0.376750 | 0.401896 | 0.9374× | 0.9382× | 0.9324×–0.9440× | clear | clear |
| 4 | launch | p88h · nim | 2.564979 | 2.744458 | 0.9346× | 0.9334× | 0.9288×–0.9393× | clear | clear |
| 4 | resident | erikade · go | 0.206167 | 0.227063 | 0.9080× | 0.9072× | 0.9036×–0.9114× | clear | clear |
| 5 | launch | ednl · c | 2.561667 | 2.582021 | 0.9921× | 0.9925× | 0.9889×–0.9961× | clear | clear |
| 5 | resident | maneatingape · rust | 0.179250 | 0.200750 | 0.8929× | 0.8913× | 0.8886×–0.8936× | clear | clear |
| 6 | launch | ywgdana · c | 2.523958 | 2.833146 | 0.8909× | 0.8901× | 0.8845×–0.8951× | clear | clear |
| 6 | resident | erikade · go | 0.120021 | 0.124292 | 0.9656× | 0.9672× | 0.9614×–0.9729× | clear | clear |
| 7 | launch | p88h · nim | 2.674125 | 3.181625 | 0.8405× | 0.8398× | 0.8342×–0.8455× | clear | clear |
| 7 | resident | erikade · go | 0.228334 | 0.234500 | 0.9737× | 0.9752× | 0.9708×–0.9793× | clear | clear |
| 8 | launch | ednl · c | 2.382249 | 2.399167 | 0.9929× | 0.9918× | 0.9880×–0.9956× | clear | clear |
| 8 | resident | ednl · c | 0.022791 | 0.023292 | 0.9785× | 0.9605× | 0.9469×–0.9733× | clear | clear |
| 9 | launch | maneatingape · rust | 3.425083 | 3.795854 | 0.9023× | 0.9008× | 0.8987×–0.9029× | clear | clear |
| 9 | resident | maneatingape · rust | 1.022812 | 1.083209 | 0.9442× | 0.9439× | 0.9426×–0.9451× | clear | clear |
| 10 | launch | p88h · nim | 6.973521 | 7.683041 | 0.9077× | 0.9009× | 0.8974×–0.9038× | clear | clear |
| 10 | resident | p88h · nim | 4.340729 | 4.873563 | 0.8907× | 0.8923× | 0.8887×–0.8963× | clear | clear |
| 11 | launch | p88h · nim | 2.424791 | 2.695791 | 0.8995× | 0.8991× | 0.8959×–0.9030× | clear | clear |
| 11 | resident | maneatingape · rust | 0.098250 | 0.120605 | 0.8146× | 0.8138× | 0.8113×–0.8162× | clear | clear |
| 12 | launch | p88h · nim | 4.022042 | 4.210354 | 0.9553× | 0.9590× | 0.9537×–0.9639× | clear | clear |
| 12 | resident | p88h · nim | 1.470146 | 1.488063 | 0.9880× | 0.9848× | 0.9820×–0.9881× | clear | clear |

## Measurement and limitations

On an Apple M1 running macOS 26B131, we used 2,048 randomized paired rounds after four warmups per timing window. This larger fixed sample was chosen to resolve small differences in the previous run. The [plan](plan.json) specifies all 34 executables, 12 inputs, 22 retained individual competitors, expected outputs, commands and the order seed. The [139,536 process records](samples.ndjson) include warmups. The [44 comparisons](comparisons.csv) exclude them. The collector verifies the path, executable hash, stdout, stderr and exit status.

The [first collection attempt](interruption.md) ran out of disk space. Its 97,811 records are excluded. The figures here come from a complete restart of the identical schedule.

Launch covers process start through exit. Resident covers the remaining stdin and full answer after a readiness byte in a fresh process. Both include transport and scheduling. We use raw, unadjusted times. Reversing each adjacent pair of rounds balances first and last position. The two-sided sign intervals use Bonferroni adjustment across the 44 comparisons. The grouped check first takes the geometric mean of the two ratios in each reversed pair.

The inputs were used for tuning. The machine was shared and CPU cores were not isolated. Timing intervals do not adjust for selection of entrants, past tuning, machine drift or correlations between rounds. The [Day 1 C entrant](../../../benchmarks/post-advent/qualification/seven-days/README.md#day-1-follow-up) passed the timed input but failed the two-digit example. These data describe the retained submissions on these inputs.

## Reproduction

Run the following from the Advent checkout to verify this archive and the other saved runs. The [correctness log](checks.txt) is bound to the executable set. The audit also compares the build records with the [Day 10 manifest](../../frontier/builds.json).

The [arithmetic cross-check](../../crosscheck.py) uses only Python’s standard library. It regroups raw samples by round and calculates the sign interval ranks independently of the collector.

```sh
python3 -B concise/crosscheck.py
python3 -B concise/parity.py concise/paired/frontier --blocks | cmp - concise/paired/frontier/comparisons.csv
python3 -B concise/audit_pairs.py | cmp - concise/paired/validation.txt
```

Follow the [same build procedure](../../frontier/README.md#evidence-and-verification) to create a fresh build directory. New timings require the private fixture and peer directory described in the [replay notes](../README.md#reproduction).

```sh
python3 -B concise/parity.py "$work/build" --fixtures "$FIXTURES" --rounds 2048 --seed 2026121621
(cd "$work/build/trial" && sandbox-exec -f case.sb "$(command -v python3)" -B collect.py "$(cat pin)" > samples.ndjson)
python3 -B concise/parity.py "$work/build/trial" --blocks
```
