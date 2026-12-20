# Advent 2026 timings on Apple M1

**[Last complete study, all 352 comparisons](../bounds/TIMINGS.md)** · [All separate tables in one CSV](timings.csv) · [Raw records and verification](../bounds/README.md)

The earlier complete study scored **345 clear wins, seven inconclusive comparisons and zero clear losses** across 22 specific peer programs, four familiar inputs, two timing windows and both orders. This covers the retained builds on one machine. The Day 1 C program by ednl passed the timed inputs but failed an earlier example.

## Original puzzle inputs in the last complete study

Launch covers process start through exit in milliseconds. Resident covers the remaining stdin after one readiness byte through receipt of the answer in microseconds. Both orders are combined here for description only. Ratios are medians of paired Mech time divided by peer time. The two time columns are separate medians, so dividing them may give a different number.

| Day | Submission | Mech launch ms | Peer ms | Ratio | Mech resident µs | Peer µs | Ratio |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | ednl · C | 2.4041 | 2.4526 | 0.9806× | 23.292 | 40.000 | 0.6050× |
| 1 | p88h · Nim | 2.4041 | 2.5739 | 0.9342× | 23.292 | 64.375 | 0.3674× |
| 2 | ednl · C | 2.3832 | 2.4456 | 0.9740× | 22.875 | 23.708 | 0.9326× |
| 2 | extractedtarball · C | 2.3832 | 2.4398 | 0.9778× | 22.875 | 43.250 | 0.5073× |
| 3 | maneatingape · Rust | 2.7782 | 3.2244 | 0.8623× | 370.709 | 397.854 | 0.9330× |
| 3 | p88h · Nim | 2.7782 | 3.3794 | 0.8211× | 370.709 | 673.583 | 0.5485× |
| 4 | erikade · Go | 2.5831 | 3.6438 | 0.7101× | 187.458 | 226.645 | 0.8254× |
| 4 | morphon · Odin | 2.5831 | 2.9585 | 0.8718× | 187.458 | 425.771 | 0.4398× |
| 4 | p88h · Nim | 2.5831 | 2.8051 | 0.9203× | 187.458 | 232.958 | 0.8030× |
| 5 | ednl · C | 2.5800 | 2.6431 | 0.9763× | 175.625 | 219.500 | 0.7996× |
| 5 | maneatingape · Rust | 2.5800 | 2.9547 | 0.8713× | 175.625 | 201.270 | 0.8738× |
| 6 | erikade · Go | 2.5650 | 3.6126 | 0.7130× | 120.041 | 122.875 | 0.9766× |
| 6 | maneatingape · Rust | 2.5650 | 2.9355 | 0.8722× | 120.041 | 160.625 | 0.7455× |
| 6 | ywgdana · C | 2.5650 | 2.8878 | 0.8889× | 120.041 | 389.250 | 0.3073× |
| 7 | erikade · Go | 2.7175 | 3.6786 | 0.7397× | 226.229 | 231.583 | 0.9773× |
| 7 | p88h · Nim | 2.7175 | 3.2461 | 0.8387× | 226.229 | 628.042 | 0.3592× |
| 8 | ednl · C | 2.4071 | 2.4628 | 0.9793× | 22.667 | 23.292 | 0.9581× |
| 9 | maneatingape · Rust | 3.4687 | 3.8440 | 0.9019× | 1011.583 | 1081.938 | 0.9348× |
| 10 | p88h · Nim | 5.2179 | 7.5062 | 0.6936× | 2591.250 | 4671.479 | 0.5423× |
| 11 | maneatingape · Rust | 2.4681 | 2.8120 | 0.8765× | 96.542 | 121.875 | 0.7742× |
| 11 | p88h · Nim | 2.4681 | 2.7605 | 0.8945× | 96.542 | 238.980 | 0.4003× |
| 12 | p88h · Nim | 4.0180 | 4.2695 | 0.9452× | 1411.313 | 1481.292 | 0.9500× |

## Later individual panels

The [follow-up](../precision/README.md) stopped during panel 8. There is no combined score. Every link below shows the absolute medians, ratios and both upper bounds for one complete panel. The CSV has 2,816 individually labeled rows, including the earlier complete study. Both absolute time columns in that file use microseconds. Keep the study, panel, day, peer, input, order and window in the key. Never select the best panel for each comparison.

| Timing table | Clear wins | Inconclusive | Clear losses |
|---|---:|---:|---:|
| [p01](p01.md) | 334 | 18 | 0 |
| [p02](p02.md) | 333 | 19 | 0 |
| [p03](p03.md) | 337 | 15 | 0 |
| [p04](p04.md) | 339 | 13 | 0 |
| [p05](p05.md) | 336 | 16 | 0 |
| [p06](p06.md) | 336 | 16 | 0 |
| [p07](p07.md) | 335 | 17 | 0 |

[Panel 8 partial evidence](../precision/p08/results/partial.ndjson.gz) · [Interruption details](../precision/interruption.txt) · [Storage fix and tests](../reserve-log/README.md)

Verify this export from the repository root with `python3 -B concise/word-index/timing-list/export.py`.
