## Results by day

| Day | Retained peers | Launch | Resident | Both windows | Previous total |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 12/16 | 16/16 | 28/32 | 28/32 |
| 2 | 2 | 16/16 | 16/16 | 32/32 | 27/32 |
| 3 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 4 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 5 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 6 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 7 | 2 | 16/16 | 15/16 | 31/32 | 32/32 |
| 8 | 1 | 6/8 | 8/8 | 14/16 | 14/16 |
| 9 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 10 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 11 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 12 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| All | 22 | 170/176 | 175/176 | 345/352 | 341/352 |

## All comparisons without a clear win

Ratios divide Mech time by peer time. The final two columns are simultaneous upper bounds. Both must be strictly below one before rounding. Input labels A and B denote the two formerly reserved inputs.

| Day | Input | Peer | Window | First | Previous | Now | Median | Individual upper | Grouped upper |
|---:|---|---|---|---|---|---|---:|---:|---:|
| 1 | Original | 01/ednl/c | launch | Mech | open | open | 0.996865 | 1.000669 | 1.002699 |
| 1 | Changed | 01/ednl/c | launch | Mech | open | open | 0.994909 | 1.000000 | 1.001897 |
| 1 | A | 01/ednl/c | launch | Mech | open | open | 0.996398 | 1.000477 | 1.001323 |
| 1 | B | 01/ednl/c | launch | Mech | open | open | 0.995307 | 0.999277 | 1.000133 |
| 7 | Changed | 07/erikade/go | resident | Mech | win | open | 0.994589 | 1.001073 | 1.001988 |
| 8 | Changed | 08/ednl/c | launch | Mech | win | open | 0.991266 | 0.997994 | 1.000317 |
| 8 | A | 08/ednl/c | launch | Mech | win | open | 0.993318 | 0.999328 | 1.002143 |

## Original input against the closest retained peer

Times are separate medians in microseconds. The last column is the median of the paired ratios, which can differ from the ratio of medians. Both orders are included. The closest peer has the smallest time median for that day and window.

| Day | Window | Peer | Mech µs | Peer µs | Paired ratio |
|---:|---|---|---:|---:|---:|
| 1 | launch | 01/ednl/c | 2404.125 | 2452.604 | 0.98063× |
| 1 | resident | 01/ednl/c | 23.292 | 40.000 | 0.60500× |
| 2 | launch | 02/extractedtarball/c | 2383.188 | 2439.834 | 0.97775× |
| 2 | resident | 02/ednl/c | 22.875 | 23.708 | 0.93255× |
| 3 | launch | 03/maneatingape/rust | 2778.188 | 3224.396 | 0.86226× |
| 3 | resident | 03/maneatingape/rust | 370.709 | 397.854 | 0.93300× |
| 4 | launch | 04/p88h/nim | 2583.062 | 2805.063 | 0.92025× |
| 4 | resident | 04/erikade/go | 187.458 | 226.645 | 0.82541× |
| 5 | launch | 05/ednl/c | 2579.979 | 2643.125 | 0.97631× |
| 5 | resident | 05/maneatingape/rust | 175.625 | 201.270 | 0.87382× |
| 6 | launch | 06/ywgdana/c | 2565.021 | 2887.792 | 0.88886× |
| 6 | resident | 06/erikade/go | 120.041 | 122.875 | 0.97661× |
| 7 | launch | 07/p88h/nim | 2717.521 | 3246.124 | 0.83872× |
| 7 | resident | 07/erikade/go | 226.229 | 231.583 | 0.97733× |
| 8 | launch | 08/ednl/c | 2407.124 | 2462.791 | 0.97927× |
| 8 | resident | 08/ednl/c | 22.667 | 23.292 | 0.95809× |
| 9 | launch | 09/maneatingape/rust | 3468.688 | 3844.000 | 0.90187× |
| 9 | resident | 09/maneatingape/rust | 1011.583 | 1081.938 | 0.93485× |
| 10 | launch | 10/p88h/nim | 5217.896 | 7506.250 | 0.69361× |
| 10 | resident | 10/p88h/nim | 2591.250 | 4671.479 | 0.54229× |
| 11 | launch | 11/p88h/nim | 2468.104 | 2760.542 | 0.89455× |
| 11 | resident | 11/maneatingape/rust | 96.542 | 121.875 | 0.77424× |
| 12 | launch | 12/p88h/nim | 4018.000 | 4269.542 | 0.94517× |
| 12 | resident | 12/p88h/nim | 1411.313 | 1481.292 | 0.95004× |
