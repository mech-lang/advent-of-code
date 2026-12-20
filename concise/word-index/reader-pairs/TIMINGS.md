# Paired timings on Apple M1

The ratio is the median of the paired ratios. Each cell uses 1,024 pairs. An open result includes parity in at least one of the two tests or fails to agree on direction. A and B are familiar inputs. Every displayed time is in microseconds.

| Day | Window | Order | Before vs C | After vs C | After vs before | C repeat vs C |
|---|---|---|---:|---:|---:|---:|
| 1 | launch | Mech first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 1 | launch | C first | 1 / 3 / 0 | 1 / 3 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 1 | resident | Mech first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 1 | resident | C first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 8 | launch | Mech first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 8 | launch | C first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 8 | resident | Mech first | 4 / 0 / 0 | 4 / 0 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |
| 8 | resident | C first | 0 / 4 / 0 | 0 / 4 / 0 | 0 / 4 / 0 | 0 / 4 / 0 |

Counts in each cell read faster / open / slower. The C repeat compares the two executions of the same executable. Each C measurement is paired with its own Mech launch. The last value in each ratio cell below is the larger upper bound. See [results.csv](results.csv) for both intervals and unrounded ratios.

## Launch

| Day | Input | First | Before µs | C µs | Before / C | After µs | C µs | After / C | After − before µs¹ | After / before |
|---|---|---|---:|---:|---|---:|---:|---|---:|---|
| 1 | Original | Mech | 2271.938 | 2337.166 | 0.97299× (faster, 0.97669) | 2269.812 | 2340.667 | 0.97165× (faster, 0.97639) | +0.521 | 1.00023× (open, 1.00448) |
| 1 | Original | C | 2301.541 | 2306.541 | 0.99733× (open, 1.00110) | 2301.666 | 2308.021 | 0.99495× (faster, 0.99966) | +0.062 | 1.00003× (open, 1.00426) |
| 1 | Changed | Mech | 2275.541 | 2343.000 | 0.97339× (faster, 0.97772) | 2273.062 | 2340.979 | 0.97317× (faster, 0.97756) | -0.104 | 0.99995× (open, 1.00396) |
| 1 | Changed | C | 2303.584 | 2309.604 | 0.99557× (faster, 0.99935) | 2304.584 | 2308.834 | 0.99584× (open, 1.00270) | -0.479 | 0.99979× (open, 1.00324) |
| 1 | A | Mech | 2270.771 | 2343.250 | 0.97158× (faster, 0.97631) | 2271.750 | 2343.063 | 0.97077× (faster, 0.97575) | -1.145 | 0.99950× (open, 1.00465) |
| 1 | A | C | 2305.709 | 2306.688 | 0.99612× (open, 1.00133) | 2304.771 | 2305.583 | 0.99879× (open, 1.00382) | +0.854 | 1.00037× (open, 1.00318) |
| 1 | B | Mech | 2272.896 | 2337.521 | 0.97454× (faster, 0.97748) | 2272.354 | 2339.312 | 0.97260× (faster, 0.97669) | +1.083 | 1.00047× (open, 1.00705) |
| 1 | B | C | 2299.834 | 2307.291 | 0.99521× (open, 1.00007) | 2303.438 | 2308.209 | 0.99598× (open, 1.00144) | +0.688 | 1.00030× (open, 1.00273) |
| 8 | Original | Mech | 2262.271 | 2333.084 | 0.97106× (faster, 0.97541) | 2254.875 | 2332.834 | 0.96822× (faster, 0.97234) | -6.167 | 0.99731× (open, 1.00132) |
| 8 | Original | C | 2291.000 | 2300.291 | 0.99427× (faster, 0.99803) | 2287.584 | 2302.729 | 0.99248× (faster, 0.99565) | -3.438 | 0.99850× (open, 1.00156) |
| 8 | Changed | Mech | 2264.479 | 2337.938 | 0.97186× (faster, 0.97743) | 2261.292 | 2334.271 | 0.97052× (faster, 0.97402) | -4.646 | 0.99795× (open, 1.00227) |
| 8 | Changed | C | 2294.500 | 2306.104 | 0.99362× (faster, 0.99782) | 2290.354 | 2305.626 | 0.99211× (faster, 0.99705) | -4.792 | 0.99790× (open, 1.00251) |
| 8 | A | Mech | 2265.625 | 2336.104 | 0.97134× (faster, 0.97581) | 2255.938 | 2334.771 | 0.96758× (faster, 0.97107) | -7.646 | 0.99660× (open, 1.00000) |
| 8 | A | C | 2292.624 | 2302.917 | 0.99364× (faster, 0.99968) | 2290.209 | 2303.751 | 0.99166× (faster, 0.99614) | -4.292 | 0.99811× (open, 1.00116) |
| 8 | B | Mech | 2263.042 | 2334.375 | 0.97075× (faster, 0.97403) | 2258.437 | 2332.604 | 0.96892× (faster, 0.97401) | -6.375 | 0.99718× (open, 1.00367) |
| 8 | B | C | 2292.709 | 2304.041 | 0.99384× (faster, 0.99787) | 2287.646 | 2304.583 | 0.99220× (faster, 0.99650) | -2.103 | 0.99908× (open, 1.00187) |

¹ Median of the differences within the same round. It can differ from subtracting the two medians.

## Resident

| Day | Input | First | Before µs | C µs | Before / C | After µs | C µs | After / C | After − before µs¹ | After / before |
|---|---|---|---:|---:|---|---:|---:|---|---:|---|
| 1 | Original | Mech | 23.333 | 38.625 | 0.71886× (faster, 0.81670) | 23.250 | 38.667 | 0.66613× (faster, 0.77617) | -0.084 | 0.99632× (open, 1.01018) |
| 1 | Original | C | 23.333 | 39.167 | 0.64416× (faster, 0.70563) | 23.292 | 38.708 | 0.64462× (faster, 0.70566) | -0.042 | 0.99817× (open, 1.01855) |
| 1 | Changed | Mech | 23.333 | 38.625 | 0.67046× (faster, 0.74978) | 23.292 | 38.562 | 0.66531× (faster, 0.74567) | -0.125 | 0.99466× (open, 1.01630) |
| 1 | Changed | C | 23.458 | 38.541 | 0.66526× (faster, 0.70414) | 23.333 | 38.958 | 0.63770× (faster, 0.68506) | -0.084 | 0.99635× (open, 1.01566) |
| 1 | A | Mech | 23.334 | 38.917 | 0.65470× (faster, 0.71095) | 23.250 | 38.667 | 0.65511× (faster, 0.74626) | -0.062 | 0.99729× (open, 1.02051) |
| 1 | A | C | 23.417 | 38.834 | 0.63642× (faster, 0.67670) | 23.292 | 39.167 | 0.63112× (faster, 0.66481) | -0.167 | 0.99283× (open, 1.00898) |
| 1 | B | Mech | 23.333 | 38.459 | 0.68655× (faster, 0.78443) | 23.208 | 38.480 | 0.67229× (faster, 0.79963) | -0.084 | 0.99638× (open, 1.01571) |
| 1 | B | C | 23.375 | 38.958 | 0.63968× (faster, 0.68534) | 23.250 | 38.938 | 0.63931× (faster, 0.68920) | -0.084 | 0.99633× (open, 1.00646) |
| 8 | Original | Mech | 23.125 | 23.541 | 0.97658× (faster, 0.99081) | 23.167 | 23.458 | 0.98215× (faster, 0.99287) | +0.042 | 1.00183× (open, 1.02865) |
| 8 | Original | C | 23.291 | 23.500 | 0.99291× (open, 1.00496) | 23.292 | 23.458 | 0.99466× (open, 1.00629) | +0.021 | 1.00090× (open, 1.01128) |
| 8 | Changed | Mech | 23.125 | 23.500 | 0.97307× (faster, 0.98832) | 23.167 | 23.542 | 0.97814× (faster, 0.99539) | +0.126 | 1.00559× (open, 1.02032) |
| 8 | Changed | C | 23.333 | 23.458 | 0.99393× (open, 1.00737) | 23.334 | 23.541 | 0.99465× (open, 1.00547) | +0.041 | 1.00172× (open, 1.01716) |
| 8 | A | Mech | 23.125 | 23.458 | 0.98042× (faster, 0.99729) | 23.125 | 23.500 | 0.97623× (faster, 0.99101) | +0.000 | 1.00000× (open, 1.01272) |
| 8 | A | C | 23.250 | 23.375 | 0.99243× (open, 1.00640) | 23.208 | 23.417 | 0.99068× (open, 1.00093) | -0.042 | 0.99819× (open, 1.01591) |
| 8 | B | Mech | 23.125 | 23.500 | 0.97882× (faster, 0.98950) | 23.125 | 23.542 | 0.97140× (faster, 0.99154) | -0.042 | 0.99820× (open, 1.01742) |
| 8 | B | C | 23.250 | 23.458 | 0.98931× (open, 1.00179) | 23.250 | 23.500 | 0.98954× (open, 1.00000) | +0.000 | 1.00000× (open, 1.02204) |

¹ Median of the differences within the same round. It can differ from subtracting the two medians.
