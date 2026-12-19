## Results by day

| Day | Retained peers | Launch | Resident | Both windows | Previous total |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 14/16 | 16/16 | 30/32 | 28/32 |
| 2 | 2 | 14/16 | 13/16 | 27/32 | 30/32 |
| 3 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 4 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 5 | 2 | 16/16 | 16/16 | 32/32 | 28/32 |
| 6 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 7 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 8 | 1 | 5/8 | 5/8 | 10/16 | 8/16 |
| 9 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 10 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 11 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 12 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| All | 22 | 169/176 | 170/176 | 339/352 | 334/352 |

## All comparisons without a clear win

Ratios divide Mech time by peer time. The final two columns are simultaneous upper bounds. Both must be strictly below one before rounding. Input labels A and B denote the two formerly reserved inputs.

| Day | Input | Peer | Window | First | Previous | Now | Median | Individual upper | Grouped upper |
|---:|---|---|---|---|---|---|---:|---:|---:|
| 1 | A | 01/ednl/c | launch | Mech | open | open | 0.995585 | 0.999818 | 1.000556 |
| 1 | B | 01/ednl/c | launch | Mech | open | open | 0.994415 | 0.998470 | 1.000441 |
| 2 | Original | 02/extractedtarball/c | launch | Mech | win | open | 0.996036 | 1.000331 | 1.001941 |
| 2 | A | 02/extractedtarball/c | launch | Mech | win | open | 0.995189 | 0.998777 | 1.000567 |
| 2 | Changed | 02/ednl/c | resident | Peer | win | open | 0.987257 | 0.998252 | 1.006236 |
| 2 | A | 02/ednl/c | resident | Peer | open | open | 0.978816 | 0.994657 | 1.009017 |
| 2 | B | 02/ednl/c | resident | Peer | open | open | 0.989266 | 0.998258 | 1.006285 |
| 8 | Original | 08/ednl/c | launch | Mech | open | open | 0.991478 | 0.998067 | 1.000179 |
| 8 | Changed | 08/ednl/c | launch | Mech | open | open | 0.991013 | 0.996407 | 1.003016 |
| 8 | A | 08/ednl/c | launch | Mech | open | open | 0.995714 | 1.001659 | 1.010136 |
| 8 | Changed | 08/ednl/c | resident | Peer | open | open | 0.989031 | 1.001776 | 1.013615 |
| 8 | A | 08/ednl/c | resident | Peer | open | open | 0.995814 | 1.003635 | 1.014742 |
| 8 | B | 08/ednl/c | resident | Peer | open | open | 0.991242 | 1.001833 | 1.011675 |

## Original input against the closest retained peer

Times are separate medians in microseconds. The last column is the median of the paired ratios, which can differ from the ratio of medians. Both orders are included. The closest peer has the smallest time median for that day and window.

| Day | Window | Peer | Mech µs | Peer µs | Paired ratio |
|---:|---|---|---:|---:|---:|
| 1 | launch | 01/ednl/c | 2383.188 | 2436.229 | 0.97795× |
| 1 | resident | 01/ednl/c | 23.334 | 39.959 | 0.62639× |
| 2 | launch | 02/extractedtarball/c | 2375.666 | 2419.396 | 0.98082× |
| 2 | resident | 02/ednl/c | 23.000 | 23.541 | 0.95760× |
| 3 | launch | 03/maneatingape/rust | 2757.417 | 3202.938 | 0.86171× |
| 3 | resident | 03/maneatingape/rust | 367.646 | 396.375 | 0.92933× |
| 4 | launch | 04/p88h/nim | 2572.521 | 2787.146 | 0.92264× |
| 4 | resident | 04/erikade/go | 186.750 | 225.730 | 0.82776× |
| 5 | launch | 05/ednl/c | 2560.979 | 2623.625 | 0.97631× |
| 5 | resident | 05/maneatingape/rust | 174.833 | 201.145 | 0.87042× |
| 6 | launch | 06/ywgdana/c | 2548.562 | 2873.938 | 0.88750× |
| 6 | resident | 06/erikade/go | 118.750 | 122.584 | 0.96973× |
| 7 | launch | 07/p88h/nim | 2695.166 | 3213.292 | 0.83739× |
| 7 | resident | 07/erikade/go | 224.230 | 230.833 | 0.97354× |
| 8 | launch | 08/ednl/c | 2392.521 | 2444.916 | 0.97939× |
| 8 | resident | 08/ednl/c | 22.875 | 23.375 | 0.96579× |
| 9 | launch | 09/maneatingape/rust | 3450.125 | 3821.771 | 0.90111× |
| 9 | resident | 09/maneatingape/rust | 1009.292 | 1081.250 | 0.93389× |
| 10 | launch | 10/p88h/nim | 5184.458 | 7529.688 | 0.68824× |
| 10 | resident | 10/p88h/nim | 2560.791 | 4718.646 | 0.53629× |
| 11 | launch | 11/p88h/nim | 2457.188 | 2745.562 | 0.89516× |
| 11 | resident | 11/maneatingape/rust | 96.480 | 120.958 | 0.77774× |
| 12 | launch | 12/p88h/nim | 3992.521 | 4238.875 | 0.94517× |
| 12 | resident | 12/p88h/nim | 1412.917 | 1480.959 | 0.95293× |
