# Blocked confirmation on eight generated maze sets

We [published the stopping rule and analysis](https://github.com/mech-lang/advent-of-code/blob/9c051ae071fe8ed8cddfcc0afe535abd8340329e/concise/frontier/replay/PLAN.md) before this run. We then ran one schedule with the same Mech and Nim executables as the [first study](../README.md). There were 16/16 lower Mech medians and 16/16 upper bounds below parity. The sensitivity checks gave 16/16 using mirrored rounds and 16/16 using whole blocks.

This is a second measurement of the same inputs. The first study's unresolved result remains part of the record. Each column below uses the [same pinned binaries and answer contracts](../plans.json). Times are medians in milliseconds on the same Apple M1. The ratio divides the Mech median by the Nim median. “Paired” and the confidence interval describe the median of individual paired ratios. Seeds ending in 02–05 were used for tuning. Seeds ending in 12–15 were held out for the first study and reused here.

| Seed | Window | Mech | Nim | Ratio | Paired | Simultaneous interval | Mirrored upper | Block upper |
|---|---|---:|---:|---:|---:|---|---:|---:|
| 2026121602 | launch | 11.4329 | 16.9420 | 0.6748× | 0.6738× | 0.6720×–0.6755× | 0.6756× | 0.6758× |
| 2026121602 | resident | 8.7382 | 14.0600 | 0.6215× | 0.6218× | 0.6213×–0.6225× | 0.6247× | 0.6233× |
| 2026121603 | launch | 7.0259 | 7.5899 | 0.9257× | 0.9222× | 0.9179×–0.9268× | 0.9263× | 0.9319× |
| 2026121603 | resident | 4.3828 | 4.7683 | 0.9192× | 0.9246× | 0.9173×–0.9349× | 0.9319× | 0.9449× |
| 2026121604 | launch | 28.3029 | 40.5173 | 0.6985× | 0.6984× | 0.6977×–0.6992× | 0.7004× | 0.7000× |
| 2026121604 | resident | 25.5074 | 37.4896 | 0.6804× | 0.6809× | 0.6805×–0.6814× | 0.6838× | 0.6816× |
| 2026121605 | launch | 7.2911 | 7.5990 | 0.9595× | 0.9539× | 0.9495×–0.9592× | 0.9604× | 0.9642× |
| 2026121605 | resident | 4.6436 | 4.7767 | 0.9721× | 0.9763× | 0.9693×–0.9852× | 0.9865× | 0.9938× |
| 2026121612 | launch | 7.6497 | 7.9114 | 0.9669× | 0.9584× | 0.9545×–0.9627× | 0.9621× | 0.9657× |
| 2026121612 | resident | 4.9745 | 5.0602 | 0.9831× | 0.9830× | 0.9816×–0.9844× | 0.9863× | 0.9858× |
| 2026121613 | launch | 6.8826 | 7.5725 | 0.9089× | 0.9030× | 0.8988×–0.9071× | 0.9073× | 0.9116× |
| 2026121613 | resident | 4.2323 | 4.7533 | 0.8904× | 0.8958× | 0.8890×–0.9060× | 0.9031× | 0.9143× |
| 2026121614 | launch | 6.7974 | 7.5674 | 0.8983× | 0.8930× | 0.8890×–0.8972× | 0.8985× | 0.9007× |
| 2026121614 | resident | 4.1515 | 4.7507 | 0.8739× | 0.8765× | 0.8717×–0.8853× | 0.8871× | 0.8918× |
| 2026121615 | launch | 6.7219 | 7.5646 | 0.8886× | 0.8858× | 0.8809×–0.8903× | 0.8895× | 0.8949× |
| 2026121615 | resident | 4.0776 | 4.7251 | 0.8630× | 0.8681× | 0.8624×–0.8748× | 0.8750× | 0.8838× |

## How to read the result

Launch runs from process creation through exit. After startup (resident) runs from delivery of the remaining stdin through the complete answer in a fresh process. Both include scheduling and I/O. The paired sign interval uses one time ratio per round. The mirrored check groups adjacent reversed orders. The block check uses one median per block, making it less sensitive to correlation within each block. Lower is faster for Mech. Values ≥1 in either upper-bound column indicate that the corresponding sensitivity check did not establish a lead.

## Verification

The [36,864 records](samples.ndjson) include 4,096 warmups. The [16 comparisons](comparisons.csv) use 1,024 paired rounds per window split across 32 shuffled blocks. The two-sided simultaneous 95% sign intervals use the prespecified divisor of 112. The results of this study were collected with the [published driver](https://github.com/mech-lang/advent-of-code/blob/9c051ae071fe8ed8cddfcc0afe535abd8340329e/concise/maze_replay.py). The [current driver](../../maze_replay.py) also checks the archive digest and reconstructed CSV.

From the Advent checkout, verify all schedules, sample bindings and intervals offline.

The [arithmetic cross-check](../../crosscheck.py) uses only Python’s standard library. It regroups raw samples by round and calculates the sign interval ranks independently of the collector.

```sh
python3 -B concise/crosscheck.py
python3 -B concise/maze_replay.py | cmp - concise/frontier/replay/comparisons.csv
```

A new measurement needs the private stage directory from the [Day 10 challenge](../README.md#evidence-and-verification) with exactly the same executable images.

```sh
python3 -B concise/maze_replay.py --stage "$work/replay" "$work/focus"
(cd "$work/replay" && sandbox-exec -f case.sb "$(command -v python3)" -B run.py > samples.ndjson)
python3 -B concise/maze_replay.py --report "$work/replay"
```
