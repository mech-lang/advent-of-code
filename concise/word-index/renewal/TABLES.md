## Results by day

| Day | Retained peers | Launch | Resident | Both windows | Previous total |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 12/16 | 16/16 | 28/32 | 30/32 |
| 2 | 2 | 13/16 | 14/16 | 27/32 | 27/32 |
| 3 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 4 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 5 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 6 | 3 | 24/24 | 24/24 | 48/48 | 48/48 |
| 7 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 8 | 1 | 8/8 | 6/8 | 14/16 | 10/16 |
| 9 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 10 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| 11 | 2 | 16/16 | 16/16 | 32/32 | 32/32 |
| 12 | 1 | 8/8 | 8/8 | 16/16 | 16/16 |
| All | 22 | 169/176 | 172/176 | 341/352 | 339/352 |

## All comparisons without a clear win

Ratios divide Mech time by peer time. The final two columns are simultaneous upper bounds. Both must be strictly below one before rounding. Input labels A and B denote the two formerly reserved inputs.

| Day | Input | Peer | Window | First | Previous | Now | Median | Individual upper | Grouped upper |
|---:|---|---|---|---|---|---|---:|---:|---:|
| 1 | Original | 01/ednl/c | launch | Mech | win | open | 0.994080 | 0.998849 | 1.002076 |
| 1 | Changed | 01/ednl/c | launch | Mech | win | open | 0.997262 | 1.001443 | 1.002486 |
| 1 | A | 01/ednl/c | launch | Mech | open | open | 0.996354 | 1.000569 | 1.003358 |
| 1 | B | 01/ednl/c | launch | Mech | open | open | 0.997844 | 1.001276 | 1.001225 |
| 2 | Original | 02/extractedtarball/c | launch | Mech | open | open | 0.994662 | 0.998444 | 1.001104 |
| 2 | A | 02/extractedtarball/c | launch | Mech | open | open | 0.993607 | 0.997961 | 1.001077 |
| 2 | B | 02/extractedtarball/c | launch | Mech | win | open | 0.994210 | 0.998874 | 1.001294 |
| 2 | Original | 02/ednl/c | resident | Peer | win | open | 0.992634 | 0.998206 | 1.005479 |
| 2 | A | 02/ednl/c | resident | Peer | open | open | 0.990958 | 0.998216 | 1.008915 |
| 8 | Original | 08/ednl/c | resident | Peer | win | open | 0.998144 | 1.005474 | 1.011893 |
| 8 | A | 08/ednl/c | resident | Peer | open | open | 0.992734 | 1.003271 | 1.013637 |

## Original input against the closest retained peer

Times are separate medians in microseconds. The last column is the median of the paired ratios, which can differ from the ratio of medians. Both orders are included. The closest peer has the smallest time median for that day and window.

| Day | Window | Peer | Mech µs | Peer µs | Paired ratio |
|---:|---|---|---:|---:|---:|
| 1 | launch | 01/ednl/c | 2391.375 | 2438.584 | 0.97997× |
| 1 | resident | 01/ednl/c | 23.042 | 39.833 | 0.59664× |
| 2 | launch | 02/extractedtarball/c | 2371.229 | 2424.062 | 0.97862× |
| 2 | resident | 02/ednl/c | 22.834 | 23.312 | 0.97511× |
| 3 | launch | 03/maneatingape/rust | 2760.688 | 3203.271 | 0.86373× |
| 3 | resident | 03/maneatingape/rust | 368.209 | 394.479 | 0.94012× |
| 4 | launch | 04/p88h/nim | 2577.417 | 2797.667 | 0.92221× |
| 4 | resident | 04/erikade/go | 185.167 | 226.896 | 0.81924× |
| 5 | launch | 05/ednl/c | 2560.209 | 2623.146 | 0.97699× |
| 5 | resident | 05/maneatingape/rust | 174.084 | 199.250 | 0.87443× |
| 6 | launch | 06/ywgdana/c | 2557.541 | 2880.979 | 0.88572× |
| 6 | resident | 06/erikade/go | 117.542 | 123.458 | 0.95882× |
| 7 | launch | 07/p88h/nim | 2708.396 | 3231.437 | 0.83723× |
| 7 | resident | 07/erikade/go | 224.542 | 232.625 | 0.96684× |
| 8 | launch | 08/ednl/c | 2389.812 | 2448.000 | 0.97680× |
| 8 | resident | 08/ednl/c | 22.791 | 23.167 | 0.98126× |
| 9 | launch | 09/maneatingape/rust | 3449.146 | 3830.166 | 0.90095× |
| 9 | resident | 09/maneatingape/rust | 1010.417 | 1080.250 | 0.93548× |
| 10 | launch | 10/p88h/nim | 5183.750 | 7680.480 | 0.67681× |
| 10 | resident | 10/p88h/nim | 2496.667 | 4843.270 | 0.52361× |
| 11 | launch | 11/p88h/nim | 2452.771 | 2743.354 | 0.89347× |
| 11 | resident | 11/maneatingape/rust | 96.500 | 120.750 | 0.77744× |
| 12 | launch | 12/p88h/nim | 3997.896 | 4207.812 | 0.95013× |
| 12 | resident | 12/p88h/nim | 1413.500 | 1477.167 | 0.95800× |
