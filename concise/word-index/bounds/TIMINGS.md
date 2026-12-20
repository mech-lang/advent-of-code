# Mech and each retained submission by launch order

Times are separate medians in microseconds. Ratios are medians of Mech time divided by the other program's time within each pair. Values below one favor Mech. The two upper bounds use individual pairs and groups of 32. Both must clear parity before rounding. Open means inconclusive. A and B are familiar inputs. The [CSV](timings.csv) includes both lower bounds.


## Day 1

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 01/ednl/c | Original | Mech | launch | 2429.5000 | 2439.7710 | 0.996865 | 1.000669 | 1.002699 | open |
| 01/ednl/c | Original | Mech | resident | 23.3750 | 40.1250 | 0.629328 | 0.677376 | 0.718426 | win |
| 01/ednl/c | Original | Peer | launch | 2389.5005 | 2472.2080 | 0.965722 | 0.970379 | 0.970072 | win |
| 01/ednl/c | Original | Peer | resident | 23.2500 | 39.9170 | 0.594638 | 0.610763 | 0.619997 | win |
| 01/ednl/c | Changed | Mech | launch | 2420.2710 | 2436.6460 | 0.994909 | 1.000000 | 1.001897 | open |
| 01/ednl/c | Changed | Mech | resident | 23.5415 | 40.1670 | 0.638825 | 0.710894 | 0.750338 | win |
| 01/ednl/c | Changed | Peer | launch | 2388.3960 | 2472.1665 | 0.965088 | 0.969963 | 0.971731 | win |
| 01/ednl/c | Changed | Peer | resident | 23.2910 | 40.1250 | 0.593116 | 0.606069 | 0.616157 | win |
| 01/ednl/c | A | Mech | launch | 2427.8750 | 2436.6040 | 0.996398 | 1.000477 | 1.001323 | open |
| 01/ednl/c | A | Mech | resident | 23.2085 | 40.2920 | 0.611736 | 0.650292 | 0.746577 | win |
| 01/ednl/c | A | Peer | launch | 2391.7080 | 2471.0205 | 0.967383 | 0.970955 | 0.973206 | win |
| 01/ednl/c | A | Peer | resident | 23.2090 | 40.0410 | 0.591736 | 0.609658 | 0.621021 | win |
| 01/ednl/c | B | Mech | launch | 2419.7920 | 2438.5210 | 0.995307 | 0.999277 | 1.000133 | open |
| 01/ednl/c | B | Mech | resident | 23.4375 | 40.1670 | 0.621835 | 0.673194 | 0.700124 | win |
| 01/ednl/c | B | Peer | launch | 2387.2505 | 2465.9375 | 0.966627 | 0.971159 | 0.973881 | win |
| 01/ednl/c | B | Peer | resident | 23.2500 | 40.0410 | 0.594672 | 0.610509 | 0.619981 | win |
| 01/p88h/nim | Original | Mech | launch | 2423.1040 | 2562.5415 | 0.946572 | 0.950363 | 0.953003 | win |
| 01/p88h/nim | Original | Mech | resident | 23.3330 | 64.5000 | 0.369165 | 0.382425 | 0.393464 | win |
| 01/p88h/nim | Original | Peer | launch | 2392.6665 | 2592.5840 | 0.921780 | 0.925942 | 0.927875 | win |
| 01/p88h/nim | Original | Peer | resident | 23.2910 | 64.1875 | 0.366449 | 0.377649 | 0.380545 | win |
| 01/p88h/nim | Changed | Mech | launch | 2420.0000 | 2561.1875 | 0.946303 | 0.950046 | 0.951391 | win |
| 01/p88h/nim | Changed | Mech | resident | 23.6250 | 64.5830 | 0.374648 | 0.390801 | 0.397753 | win |
| 01/p88h/nim | Changed | Peer | launch | 2389.3125 | 2590.9790 | 0.920580 | 0.923784 | 0.924302 | win |
| 01/p88h/nim | Changed | Peer | resident | 23.2500 | 64.2915 | 0.366384 | 0.373350 | 0.378144 | win |
| 01/p88h/nim | A | Mech | launch | 2422.9790 | 2564.1670 | 0.944575 | 0.949333 | 0.949974 | win |
| 01/p88h/nim | A | Mech | resident | 23.4580 | 64.4590 | 0.376014 | 0.396305 | 0.409625 | win |
| 01/p88h/nim | A | Peer | launch | 2393.1455 | 2592.6045 | 0.920652 | 0.923983 | 0.924330 | win |
| 01/p88h/nim | A | Peer | resident | 23.1250 | 64.2500 | 0.364348 | 0.370588 | 0.374912 | win |
| 01/p88h/nim | B | Mech | launch | 2419.6250 | 2562.6455 | 0.946098 | 0.950109 | 0.952413 | win |
| 01/p88h/nim | B | Mech | resident | 23.4580 | 64.5415 | 0.372650 | 0.387367 | 0.395009 | win |
| 01/p88h/nim | B | Peer | launch | 2387.9795 | 2589.7295 | 0.920670 | 0.924975 | 0.924267 | win |
| 01/p88h/nim | B | Peer | resident | 23.2090 | 64.3340 | 0.365937 | 0.373563 | 0.376695 | win |

## Day 2

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 02/ednl/c | Original | Mech | launch | 2402.5000 | 2432.0830 | 0.988162 | 0.991857 | 0.996125 | win |
| 02/ednl/c | Original | Mech | resident | 22.5415 | 23.6250 | 0.933775 | 0.953668 | 0.967642 | win |
| 02/ednl/c | Original | Peer | launch | 2369.0415 | 2465.6040 | 0.959056 | 0.963157 | 0.964660 | win |
| 02/ednl/c | Original | Peer | resident | 23.0420 | 23.8340 | 0.930918 | 0.965935 | 0.973967 | win |
| 02/ednl/c | Changed | Mech | launch | 2401.3960 | 2427.8750 | 0.990196 | 0.994987 | 0.995712 | win |
| 02/ednl/c | Changed | Mech | resident | 22.5830 | 23.7090 | 0.927999 | 0.950294 | 0.963642 | win |
| 02/ednl/c | Changed | Peer | launch | 2364.9380 | 2466.9375 | 0.957654 | 0.963100 | 0.964221 | win |
| 02/ednl/c | Changed | Peer | resident | 23.0410 | 24.1455 | 0.910410 | 0.949794 | 0.956398 | win |
| 02/ednl/c | A | Mech | launch | 2398.0830 | 2429.3960 | 0.988970 | 0.993435 | 0.993769 | win |
| 02/ednl/c | A | Mech | resident | 22.4795 | 23.5830 | 0.931457 | 0.949759 | 0.951658 | win |
| 02/ednl/c | A | Peer | launch | 2373.2500 | 2469.1040 | 0.957735 | 0.962827 | 0.963494 | win |
| 02/ednl/c | A | Peer | resident | 23.0830 | 23.8955 | 0.926749 | 0.957024 | 0.963419 | win |
| 02/ednl/c | B | Mech | launch | 2401.9170 | 2430.4370 | 0.990892 | 0.994852 | 0.995794 | win |
| 02/ednl/c | B | Mech | resident | 22.5830 | 23.6045 | 0.925155 | 0.950997 | 0.953608 | win |
| 02/ednl/c | B | Peer | launch | 2369.0830 | 2467.4375 | 0.957376 | 0.960884 | 0.962715 | win |
| 02/ednl/c | B | Peer | resident | 23.0840 | 24.0625 | 0.926379 | 0.960630 | 0.956672 | win |
| 02/extractedtarball/c | Original | Mech | launch | 2404.3540 | 2423.1875 | 0.993378 | 0.996605 | 0.999468 | win |
| 02/extractedtarball/c | Original | Mech | resident | 22.5420 | 42.6250 | 0.518859 | 0.531993 | 0.538602 | win |
| 02/extractedtarball/c | Original | Peer | launch | 2369.5210 | 2461.4790 | 0.960021 | 0.964169 | 0.964340 | win |
| 02/extractedtarball/c | Original | Peer | resident | 23.0420 | 44.7295 | 0.488307 | 0.517520 | 0.528714 | win |
| 02/extractedtarball/c | Changed | Mech | launch | 2401.3960 | 2424.6875 | 0.991542 | 0.996537 | 0.998201 | win |
| 02/extractedtarball/c | Changed | Mech | resident | 22.5420 | 42.5415 | 0.513586 | 0.529718 | 0.538891 | win |
| 02/extractedtarball/c | Changed | Peer | launch | 2365.6040 | 2457.6875 | 0.961434 | 0.964942 | 0.968352 | win |
| 02/extractedtarball/c | Changed | Peer | resident | 23.0420 | 46.5630 | 0.479291 | 0.505058 | 0.529930 | win |
| 02/extractedtarball/c | A | Mech | launch | 2401.2710 | 2425.0005 | 0.992448 | 0.996242 | 0.998123 | win |
| 02/extractedtarball/c | A | Mech | resident | 22.5000 | 42.5830 | 0.511602 | 0.526265 | 0.530883 | win |
| 02/extractedtarball/c | A | Peer | launch | 2370.1665 | 2457.8330 | 0.962588 | 0.966627 | 0.969051 | win |
| 02/extractedtarball/c | A | Peer | resident | 23.0835 | 45.7080 | 0.484747 | 0.513126 | 0.516846 | win |
| 02/extractedtarball/c | B | Mech | launch | 2403.2495 | 2426.0415 | 0.992243 | 0.996699 | 0.996705 | win |
| 02/extractedtarball/c | B | Mech | resident | 22.5420 | 42.3750 | 0.513605 | 0.526905 | 0.532487 | win |
| 02/extractedtarball/c | B | Peer | launch | 2368.2920 | 2459.5835 | 0.960290 | 0.964512 | 0.966710 | win |
| 02/extractedtarball/c | B | Peer | resident | 23.0840 | 46.9795 | 0.475626 | 0.509093 | 0.519573 | win |

## Day 3

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 03/maneatingape/rust | Original | Mech | launch | 2753.4375 | 3229.6045 | 0.854507 | 0.858468 | 0.857182 | win |
| 03/maneatingape/rust | Original | Mech | resident | 370.5835 | 397.9585 | 0.931405 | 0.939119 | 0.946912 | win |
| 03/maneatingape/rust | Original | Peer | launch | 2794.8125 | 3213.5205 | 0.868723 | 0.872170 | 0.873562 | win |
| 03/maneatingape/rust | Original | Peer | resident | 370.9580 | 397.5830 | 0.935427 | 0.943525 | 0.950018 | win |
| 03/maneatingape/rust | Changed | Mech | launch | 2749.1460 | 3222.2080 | 0.855609 | 0.858975 | 0.862413 | win |
| 03/maneatingape/rust | Changed | Mech | resident | 368.6250 | 390.7915 | 0.946187 | 0.955763 | 0.959285 | win |
| 03/maneatingape/rust | Changed | Peer | launch | 2785.4165 | 3201.5830 | 0.869295 | 0.872476 | 0.873424 | win |
| 03/maneatingape/rust | Changed | Peer | resident | 369.1670 | 389.4375 | 0.947028 | 0.955655 | 0.957324 | win |
| 03/maneatingape/rust | A | Mech | launch | 2751.6660 | 3220.2500 | 0.856994 | 0.861055 | 0.862631 | win |
| 03/maneatingape/rust | A | Mech | resident | 366.4165 | 391.1460 | 0.941354 | 0.950491 | 0.951650 | win |
| 03/maneatingape/rust | A | Peer | launch | 2788.9790 | 3207.5835 | 0.868223 | 0.871200 | 0.871854 | win |
| 03/maneatingape/rust | A | Peer | resident | 366.6665 | 389.7290 | 0.942062 | 0.949976 | 0.953663 | win |
| 03/maneatingape/rust | B | Mech | launch | 2755.6250 | 3226.5625 | 0.855036 | 0.859396 | 0.861402 | win |
| 03/maneatingape/rust | B | Mech | resident | 373.5620 | 396.3750 | 0.941585 | 0.951771 | 0.955436 | win |
| 03/maneatingape/rust | B | Peer | launch | 2793.0420 | 3205.4165 | 0.870930 | 0.874275 | 0.875127 | win |
| 03/maneatingape/rust | B | Peer | resident | 372.5205 | 398.2080 | 0.935965 | 0.944393 | 0.946682 | win |
| 03/p88h/nim | Original | Mech | launch | 2777.7290 | 3379.8335 | 0.822087 | 0.827372 | 0.827998 | win |
| 03/p88h/nim | Original | Mech | resident | 370.8330 | 672.8335 | 0.549075 | 0.551852 | 0.552362 | win |
| 03/p88h/nim | Original | Peer | launch | 2778.3120 | 3378.6040 | 0.820432 | 0.823979 | 0.826230 | win |
| 03/p88h/nim | Original | Peer | resident | 370.6250 | 674.9170 | 0.547983 | 0.550860 | 0.553181 | win |
| 03/p88h/nim | Changed | Mech | launch | 2773.5625 | 3342.2085 | 0.831686 | 0.835540 | 0.838035 | win |
| 03/p88h/nim | Changed | Mech | resident | 368.7500 | 637.8330 | 0.576969 | 0.579729 | 0.580421 | win |
| 03/p88h/nim | Changed | Peer | launch | 2770.9585 | 3348.0835 | 0.825948 | 0.830125 | 0.830667 | win |
| 03/p88h/nim | Changed | Peer | resident | 368.7910 | 640.3960 | 0.575306 | 0.579117 | 0.581821 | win |
| 03/p88h/nim | A | Mech | launch | 2772.4580 | 3345.5210 | 0.829535 | 0.835338 | 0.837606 | win |
| 03/p88h/nim | A | Mech | resident | 366.3335 | 634.1250 | 0.576963 | 0.579948 | 0.581838 | win |
| 03/p88h/nim | A | Peer | launch | 2774.5835 | 3339.2290 | 0.829067 | 0.832940 | 0.833471 | win |
| 03/p88h/nim | A | Peer | resident | 366.7500 | 637.0000 | 0.575249 | 0.578156 | 0.580317 | win |
| 03/p88h/nim | B | Mech | launch | 2779.3125 | 3371.8750 | 0.823610 | 0.828592 | 0.832402 | win |
| 03/p88h/nim | B | Mech | resident | 372.8540 | 660.2710 | 0.563577 | 0.566130 | 0.567218 | win |
| 03/p88h/nim | B | Peer | launch | 2777.9375 | 3375.1460 | 0.822498 | 0.826746 | 0.827694 | win |
| 03/p88h/nim | B | Peer | resident | 373.3750 | 659.8545 | 0.563186 | 0.566903 | 0.569357 | win |

## Day 4

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 04/erikade/go | Original | Mech | launch | 2554.4995 | 3639.0000 | 0.703019 | 0.705971 | 0.707694 | win |
| 04/erikade/go | Original | Mech | resident | 186.9585 | 226.2500 | 0.825588 | 0.830352 | 0.830238 | win |
| 04/erikade/go | Original | Peer | launch | 2694.2505 | 3650.8330 | 0.730663 | 0.742863 | 0.744164 | win |
| 04/erikade/go | Original | Peer | resident | 187.8750 | 227.1875 | 0.825085 | 0.829578 | 0.832315 | win |
| 04/erikade/go | Changed | Mech | launch | 2566.9165 | 3642.5210 | 0.705460 | 0.707756 | 0.709505 | win |
| 04/erikade/go | Changed | Mech | resident | 198.0830 | 229.4160 | 0.861736 | 0.868629 | 0.869061 | win |
| 04/erikade/go | Changed | Peer | launch | 2712.5205 | 3658.8335 | 0.735896 | 0.743832 | 0.743990 | win |
| 04/erikade/go | Changed | Peer | resident | 198.1875 | 230.8540 | 0.860191 | 0.866080 | 0.866182 | win |
| 04/erikade/go | A | Mech | launch | 2569.9585 | 3641.2080 | 0.707169 | 0.709792 | 0.711909 | win |
| 04/erikade/go | A | Mech | resident | 202.0415 | 226.7500 | 0.890949 | 0.897196 | 0.901047 | win |
| 04/erikade/go | A | Peer | launch | 2696.4795 | 3657.8540 | 0.731832 | 0.745421 | 0.746652 | win |
| 04/erikade/go | A | Peer | resident | 202.5000 | 227.5000 | 0.891221 | 0.897066 | 0.898024 | win |
| 04/erikade/go | B | Mech | launch | 2581.9790 | 3646.3955 | 0.708605 | 0.711638 | 0.713922 | win |
| 04/erikade/go | B | Mech | resident | 208.4585 | 227.5000 | 0.915510 | 0.922497 | 0.923847 | win |
| 04/erikade/go | B | Peer | launch | 2697.2295 | 3650.1255 | 0.735903 | 0.747497 | 0.747013 | win |
| 04/erikade/go | B | Peer | resident | 209.1670 | 228.2500 | 0.915549 | 0.919830 | 0.925026 | win |
| 04/morphon/odin | Original | Mech | launch | 2588.9170 | 2947.6040 | 0.876027 | 0.882907 | 0.885792 | win |
| 04/morphon/odin | Original | Mech | resident | 187.9585 | 426.1875 | 0.440676 | 0.443414 | 0.444213 | win |
| 04/morphon/odin | Original | Peer | launch | 2580.6040 | 2975.4380 | 0.867205 | 0.875254 | 0.874868 | win |
| 04/morphon/odin | Original | Peer | resident | 186.9170 | 425.4585 | 0.438485 | 0.441494 | 0.442490 | win |
| 04/morphon/odin | Changed | Mech | launch | 2599.3750 | 2967.8745 | 0.873251 | 0.880900 | 0.887413 | win |
| 04/morphon/odin | Changed | Mech | resident | 198.7500 | 442.5420 | 0.448929 | 0.451443 | 0.451531 | win |
| 04/morphon/odin | Changed | Peer | launch | 2592.7295 | 2983.3335 | 0.868822 | 0.875884 | 0.878973 | win |
| 04/morphon/odin | Changed | Peer | resident | 197.4170 | 441.7910 | 0.446758 | 0.448771 | 0.450269 | win |
| 04/morphon/odin | A | Mech | launch | 2607.2915 | 2954.2500 | 0.880385 | 0.886884 | 0.895920 | win |
| 04/morphon/odin | A | Mech | resident | 202.7080 | 430.9375 | 0.470828 | 0.473175 | 0.474313 | win |
| 04/morphon/odin | A | Peer | launch | 2591.7920 | 2974.0210 | 0.870695 | 0.876807 | 0.878184 | win |
| 04/morphon/odin | A | Peer | resident | 201.9795 | 429.3750 | 0.470776 | 0.473498 | 0.475157 | win |
| 04/morphon/odin | B | Mech | launch | 2615.7915 | 2960.1245 | 0.883603 | 0.892124 | 0.893458 | win |
| 04/morphon/odin | B | Mech | resident | 208.9580 | 435.1670 | 0.479888 | 0.482191 | 0.482851 | win |
| 04/morphon/odin | B | Peer | launch | 2600.3540 | 2976.5625 | 0.873966 | 0.880988 | 0.883115 | win |
| 04/morphon/odin | B | Peer | resident | 208.6875 | 434.4580 | 0.479245 | 0.482198 | 0.482443 | win |
| 04/p88h/nim | Original | Mech | launch | 2604.6460 | 2792.5210 | 0.930342 | 0.939814 | 0.939635 | win |
| 04/p88h/nim | Original | Mech | resident | 187.9585 | 232.7920 | 0.806468 | 0.810215 | 0.812282 | win |
| 04/p88h/nim | Original | Peer | launch | 2572.9795 | 2822.1460 | 0.910942 | 0.918718 | 0.921071 | win |
| 04/p88h/nim | Original | Peer | resident | 186.8750 | 233.0840 | 0.800197 | 0.804300 | 0.805268 | win |
| 04/p88h/nim | Changed | Mech | launch | 2610.2920 | 2798.3960 | 0.929111 | 0.939250 | 0.949792 | win |
| 04/p88h/nim | Changed | Mech | resident | 198.5420 | 235.1670 | 0.844112 | 0.848503 | 0.850641 | win |
| 04/p88h/nim | Changed | Peer | launch | 2585.1665 | 2818.1250 | 0.914649 | 0.923240 | 0.923901 | win |
| 04/p88h/nim | Changed | Peer | resident | 197.5840 | 235.3340 | 0.837235 | 0.841938 | 0.844661 | win |
| 04/p88h/nim | A | Mech | launch | 2611.5210 | 2812.2915 | 0.924294 | 0.932735 | 0.938933 | win |
| 04/p88h/nim | A | Mech | resident | 202.7295 | 276.2500 | 0.739362 | 0.746460 | 0.752446 | win |
| 04/p88h/nim | A | Peer | launch | 2587.5830 | 2840.9165 | 0.910782 | 0.918669 | 0.925977 | win |
| 04/p88h/nim | A | Peer | resident | 201.8955 | 276.3750 | 0.739051 | 0.746531 | 0.750040 | win |
| 04/p88h/nim | B | Mech | launch | 2619.3960 | 2827.6665 | 0.924772 | 0.932154 | 0.936009 | win |
| 04/p88h/nim | B | Mech | resident | 208.9580 | 280.6670 | 0.742288 | 0.745471 | 0.747922 | win |
| 04/p88h/nim | B | Peer | launch | 2596.4795 | 2848.3335 | 0.910967 | 0.918239 | 0.920770 | win |
| 04/p88h/nim | B | Peer | resident | 208.6250 | 282.0000 | 0.737835 | 0.741938 | 0.743167 | win |

## Day 5

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 05/ednl/c | Original | Mech | launch | 2598.0835 | 2632.5625 | 0.989245 | 0.993939 | 0.995931 | win |
| 05/ednl/c | Original | Mech | resident | 176.0000 | 219.3955 | 0.800615 | 0.803601 | 0.805207 | win |
| 05/ednl/c | Original | Peer | launch | 2569.0835 | 2659.7500 | 0.965115 | 0.969475 | 0.972175 | win |
| 05/ednl/c | Original | Peer | resident | 175.3340 | 219.6045 | 0.797965 | 0.801749 | 0.801128 | win |
| 05/ednl/c | Changed | Mech | launch | 2590.6255 | 2627.8120 | 0.987918 | 0.992716 | 0.995535 | win |
| 05/ednl/c | Changed | Mech | resident | 176.0415 | 219.3750 | 0.801544 | 0.805485 | 0.805672 | win |
| 05/ednl/c | Changed | Peer | launch | 2565.2290 | 2659.7085 | 0.962281 | 0.968731 | 0.969796 | win |
| 05/ednl/c | Changed | Peer | resident | 175.5000 | 219.8955 | 0.796834 | 0.801083 | 0.802407 | win |
| 05/ednl/c | A | Mech | launch | 2597.0830 | 2630.3130 | 0.990561 | 0.995041 | 0.997067 | win |
| 05/ednl/c | A | Mech | resident | 175.4580 | 220.8750 | 0.795184 | 0.798538 | 0.800282 | win |
| 05/ednl/c | A | Peer | launch | 2567.1455 | 2662.3125 | 0.961617 | 0.967997 | 0.970289 | win |
| 05/ednl/c | A | Peer | resident | 174.8125 | 220.2080 | 0.792641 | 0.796580 | 0.797503 | win |
| 05/ednl/c | B | Mech | launch | 2597.9995 | 2631.8330 | 0.988922 | 0.994804 | 0.996940 | win |
| 05/ednl/c | B | Mech | resident | 176.0210 | 220.0625 | 0.800366 | 0.804041 | 0.806022 | win |
| 05/ednl/c | B | Peer | launch | 2569.8960 | 2663.9995 | 0.962458 | 0.967519 | 0.968460 | win |
| 05/ednl/c | B | Peer | resident | 175.2080 | 219.7500 | 0.796748 | 0.800587 | 0.801796 | win |
| 05/maneatingape/rust | Original | Mech | launch | 2574.9165 | 2945.2495 | 0.874257 | 0.877469 | 0.880789 | win |
| 05/maneatingape/rust | Original | Mech | resident | 176.0000 | 200.9590 | 0.876190 | 0.880608 | 0.881916 | win |
| 05/maneatingape/rust | Original | Peer | launch | 2583.9795 | 2967.1460 | 0.869085 | 0.871903 | 0.872400 | win |
| 05/maneatingape/rust | Original | Peer | resident | 175.2500 | 201.5415 | 0.871483 | 0.874781 | 0.876626 | win |
| 05/maneatingape/rust | Changed | Mech | launch | 2570.2290 | 2941.1665 | 0.875084 | 0.878467 | 0.878773 | win |
| 05/maneatingape/rust | Changed | Mech | resident | 176.2705 | 201.4580 | 0.876307 | 0.880266 | 0.882311 | win |
| 05/maneatingape/rust | Changed | Peer | launch | 2576.7295 | 2961.8120 | 0.868920 | 0.872699 | 0.874612 | win |
| 05/maneatingape/rust | Changed | Peer | resident | 175.2915 | 201.7920 | 0.869559 | 0.872913 | 0.873917 | win |
| 05/maneatingape/rust | A | Mech | launch | 2576.3125 | 2944.1250 | 0.876095 | 0.879671 | 0.880468 | win |
| 05/maneatingape/rust | A | Mech | resident | 175.3335 | 200.8545 | 0.874039 | 0.878191 | 0.880656 | win |
| 05/maneatingape/rust | A | Peer | launch | 2579.9380 | 2968.3965 | 0.868244 | 0.871167 | 0.873101 | win |
| 05/maneatingape/rust | A | Peer | resident | 174.7915 | 200.8750 | 0.871387 | 0.874898 | 0.876052 | win |
| 05/maneatingape/rust | B | Mech | launch | 2576.9375 | 2946.6875 | 0.875236 | 0.879057 | 0.882030 | win |
| 05/maneatingape/rust | B | Mech | resident | 176.0630 | 201.3340 | 0.875157 | 0.879576 | 0.879855 | win |
| 05/maneatingape/rust | B | Peer | launch | 2580.7085 | 2967.9165 | 0.868954 | 0.871921 | 0.872652 | win |
| 05/maneatingape/rust | B | Peer | resident | 175.2080 | 201.8750 | 0.867941 | 0.872578 | 0.873648 | win |

## Day 6

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 06/erikade/go | Original | Mech | launch | 2532.9785 | 3608.0205 | 0.703299 | 0.706736 | 0.708465 | win |
| 06/erikade/go | Original | Mech | resident | 120.0830 | 122.6455 | 0.978621 | 0.988565 | 0.992975 | win |
| 06/erikade/go | Original | Peer | launch | 2702.8545 | 3619.5415 | 0.739915 | 0.747893 | 0.747586 | win |
| 06/erikade/go | Original | Peer | resident | 119.9580 | 123.0420 | 0.974507 | 0.983424 | 0.986081 | win |
| 06/erikade/go | Changed | Mech | launch | 2530.0000 | 3605.7500 | 0.703179 | 0.705906 | 0.707211 | win |
| 06/erikade/go | Changed | Mech | resident | 119.8750 | 122.7915 | 0.978712 | 0.987429 | 0.988706 | win |
| 06/erikade/go | Changed | Peer | launch | 2672.6460 | 3622.0000 | 0.735754 | 0.746176 | 0.744661 | win |
| 06/erikade/go | Changed | Peer | resident | 119.6670 | 123.1660 | 0.973863 | 0.983268 | 0.990849 | win |
| 06/erikade/go | A | Mech | launch | 2531.3125 | 3608.9165 | 0.702801 | 0.705873 | 0.707349 | win |
| 06/erikade/go | A | Mech | resident | 120.1670 | 122.9590 | 0.975537 | 0.986774 | 0.991991 | win |
| 06/erikade/go | A | Peer | launch | 2707.9580 | 3627.0420 | 0.741262 | 0.747150 | 0.748038 | win |
| 06/erikade/go | A | Peer | resident | 119.5000 | 123.7295 | 0.968452 | 0.978110 | 0.982865 | win |
| 06/erikade/go | B | Mech | launch | 2533.1670 | 3610.8540 | 0.702597 | 0.705962 | 0.707460 | win |
| 06/erikade/go | B | Mech | resident | 120.0420 | 122.8330 | 0.978174 | 0.988821 | 0.989880 | win |
| 06/erikade/go | B | Peer | launch | 2694.2915 | 3622.7710 | 0.738065 | 0.747776 | 0.747966 | win |
| 06/erikade/go | B | Peer | resident | 119.7920 | 123.8540 | 0.969165 | 0.978368 | 0.983731 | win |
| 06/maneatingape/rust | Original | Mech | launch | 2559.6670 | 2928.6455 | 0.871549 | 0.878315 | 0.879894 | win |
| 06/maneatingape/rust | Original | Mech | resident | 120.3340 | 160.4170 | 0.749839 | 0.754465 | 0.756679 | win |
| 06/maneatingape/rust | Original | Peer | launch | 2569.2920 | 2945.2295 | 0.873028 | 0.879087 | 0.882348 | win |
| 06/maneatingape/rust | Original | Peer | resident | 119.5625 | 160.9170 | 0.742317 | 0.746491 | 0.748835 | win |
| 06/maneatingape/rust | Changed | Mech | launch | 2553.6670 | 2924.0205 | 0.873991 | 0.880428 | 0.884901 | win |
| 06/maneatingape/rust | Changed | Mech | resident | 120.2290 | 160.3750 | 0.749306 | 0.753484 | 0.756551 | win |
| 06/maneatingape/rust | Changed | Peer | launch | 2563.8750 | 2941.1875 | 0.869660 | 0.877066 | 0.878403 | win |
| 06/maneatingape/rust | Changed | Peer | resident | 119.3125 | 160.7290 | 0.741167 | 0.746299 | 0.747016 | win |
| 06/maneatingape/rust | A | Mech | launch | 2566.0210 | 2925.9375 | 0.873748 | 0.880966 | 0.883825 | win |
| 06/maneatingape/rust | A | Mech | resident | 120.0420 | 160.5830 | 0.749096 | 0.753363 | 0.754814 | win |
| 06/maneatingape/rust | A | Peer | launch | 2567.2495 | 2947.0415 | 0.872938 | 0.879054 | 0.880594 | win |
| 06/maneatingape/rust | A | Peer | resident | 119.5000 | 160.7090 | 0.743243 | 0.747730 | 0.749369 | win |
| 06/maneatingape/rust | B | Mech | launch | 2551.4160 | 2925.6670 | 0.870534 | 0.878352 | 0.885716 | win |
| 06/maneatingape/rust | B | Mech | resident | 120.0840 | 160.7500 | 0.748588 | 0.753686 | 0.753655 | win |
| 06/maneatingape/rust | B | Peer | launch | 2570.7080 | 2941.2290 | 0.872263 | 0.878745 | 0.878818 | win |
| 06/maneatingape/rust | B | Peer | resident | 119.6670 | 160.5000 | 0.742857 | 0.748581 | 0.749631 | win |
| 06/ywgdana/c | Original | Mech | launch | 2583.6250 | 2878.6870 | 0.897740 | 0.907204 | 0.914134 | win |
| 06/ywgdana/c | Original | Mech | resident | 120.1875 | 388.7920 | 0.308502 | 0.310149 | 0.310868 | win |
| 06/ywgdana/c | Original | Peer | launch | 2556.0205 | 2907.9165 | 0.881724 | 0.889489 | 0.893121 | win |
| 06/ywgdana/c | Original | Peer | resident | 119.7920 | 389.7500 | 0.306094 | 0.307856 | 0.309574 | win |
| 06/ywgdana/c | Changed | Mech | launch | 2573.3125 | 2870.2915 | 0.896271 | 0.904716 | 0.912866 | win |
| 06/ywgdana/c | Changed | Mech | resident | 120.0415 | 388.1250 | 0.308943 | 0.310583 | 0.311093 | win |
| 06/ywgdana/c | Changed | Peer | launch | 2549.8960 | 2901.7500 | 0.878261 | 0.886893 | 0.892401 | win |
| 06/ywgdana/c | Changed | Peer | resident | 119.5000 | 388.9590 | 0.305966 | 0.308278 | 0.308263 | win |
| 06/ywgdana/c | A | Mech | launch | 2579.4790 | 2870.1250 | 0.897556 | 0.907637 | 0.907047 | win |
| 06/ywgdana/c | A | Mech | resident | 120.1045 | 389.4585 | 0.308287 | 0.310103 | 0.311330 | win |
| 06/ywgdana/c | A | Peer | launch | 2554.8125 | 2892.1250 | 0.882360 | 0.890045 | 0.892067 | win |
| 06/ywgdana/c | A | Peer | resident | 119.5000 | 389.6250 | 0.305902 | 0.307518 | 0.308721 | win |
| 06/ywgdana/c | B | Mech | launch | 2575.2915 | 2877.8750 | 0.894417 | 0.902830 | 0.908273 | win |
| 06/ywgdana/c | B | Mech | resident | 120.1455 | 389.2090 | 0.308487 | 0.310339 | 0.310684 | win |
| 06/ywgdana/c | B | Peer | launch | 2557.8955 | 2904.0410 | 0.879913 | 0.889436 | 0.889393 | win |
| 06/ywgdana/c | B | Peer | resident | 119.5420 | 389.8335 | 0.306090 | 0.307789 | 0.308390 | win |

## Day 7

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 07/erikade/go | Original | Mech | launch | 2664.8960 | 3680.5215 | 0.724444 | 0.727328 | 0.730119 | win |
| 07/erikade/go | Original | Mech | resident | 226.5830 | 231.1045 | 0.981046 | 0.986502 | 0.988139 | win |
| 07/erikade/go | Original | Peer | launch | 2856.4585 | 3675.5415 | 0.770490 | 0.776369 | 0.777185 | win |
| 07/erikade/go | Original | Peer | resident | 225.8330 | 232.0625 | 0.973747 | 0.982116 | 0.985563 | win |
| 07/erikade/go | Changed | Mech | launch | 2664.3545 | 3681.2080 | 0.724549 | 0.727885 | 0.727654 | win |
| 07/erikade/go | Changed | Mech | resident | 226.3960 | 228.6880 | 0.994589 | 1.001073 | 1.001988 | open |
| 07/erikade/go | Changed | Peer | launch | 2860.2915 | 3665.0005 | 0.774591 | 0.779130 | 0.781940 | win |
| 07/erikade/go | Changed | Peer | resident | 225.7080 | 229.5840 | 0.987364 | 0.993732 | 0.998424 | win |
| 07/erikade/go | A | Mech | launch | 2668.2085 | 3683.8130 | 0.725438 | 0.728232 | 0.729418 | win |
| 07/erikade/go | A | Mech | resident | 226.2080 | 232.0625 | 0.977840 | 0.985918 | 0.986527 | win |
| 07/erikade/go | A | Peer | launch | 2856.7500 | 3677.1460 | 0.773440 | 0.778119 | 0.779366 | win |
| 07/erikade/go | A | Peer | resident | 225.7500 | 232.0830 | 0.972809 | 0.979989 | 0.983550 | win |
| 07/erikade/go | B | Mech | launch | 2658.6250 | 3682.4580 | 0.723619 | 0.726577 | 0.730634 | win |
| 07/erikade/go | B | Mech | resident | 225.7500 | 230.5835 | 0.980304 | 0.985929 | 0.987822 | win |
| 07/erikade/go | B | Peer | launch | 2862.2495 | 3677.7715 | 0.774943 | 0.779773 | 0.781233 | win |
| 07/erikade/go | B | Peer | resident | 225.2290 | 231.4790 | 0.974971 | 0.982693 | 0.984945 | win |
| 07/p88h/nim | Original | Mech | launch | 2754.7080 | 3229.0005 | 0.843621 | 0.856074 | 0.858670 | win |
| 07/p88h/nim | Original | Mech | resident | 226.3125 | 627.5830 | 0.359760 | 0.361226 | 0.362487 | win |
| 07/p88h/nim | Original | Peer | launch | 2704.9170 | 3277.7915 | 0.834249 | 0.841977 | 0.847359 | win |
| 07/p88h/nim | Original | Peer | resident | 226.0205 | 628.5000 | 0.358718 | 0.360395 | 0.361572 | win |
| 07/p88h/nim | Changed | Mech | launch | 2772.0830 | 3221.1875 | 0.846886 | 0.862522 | 0.859919 | win |
| 07/p88h/nim | Changed | Mech | resident | 226.3750 | 627.0625 | 0.360438 | 0.361597 | 0.362738 | win |
| 07/p88h/nim | Changed | Peer | launch | 2706.7705 | 3268.7505 | 0.834492 | 0.841483 | 0.844580 | win |
| 07/p88h/nim | Changed | Peer | resident | 225.6250 | 628.5830 | 0.358015 | 0.359751 | 0.360854 | win |
| 07/p88h/nim | A | Mech | launch | 2779.7710 | 3229.4170 | 0.848117 | 0.860935 | 0.862953 | win |
| 07/p88h/nim | A | Mech | resident | 226.0420 | 627.9590 | 0.359520 | 0.360885 | 0.361056 | win |
| 07/p88h/nim | A | Peer | launch | 2702.6040 | 3297.1040 | 0.833941 | 0.842432 | 0.846715 | win |
| 07/p88h/nim | A | Peer | resident | 226.0205 | 629.2915 | 0.358229 | 0.360159 | 0.360707 | win |
| 07/p88h/nim | B | Mech | launch | 2730.5625 | 3232.9585 | 0.837884 | 0.849990 | 0.857928 | win |
| 07/p88h/nim | B | Mech | resident | 225.6665 | 627.3330 | 0.359167 | 0.360715 | 0.361390 | win |
| 07/p88h/nim | B | Peer | launch | 2708.7090 | 3272.7705 | 0.835111 | 0.844147 | 0.845921 | win |
| 07/p88h/nim | B | Peer | resident | 225.4160 | 629.2500 | 0.358127 | 0.359864 | 0.360599 | win |

## Day 8

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 08/ednl/c | Original | Mech | launch | 2421.6665 | 2458.3545 | 0.989746 | 0.995254 | 0.997134 | win |
| 08/ednl/c | Original | Mech | resident | 22.3750 | 23.3330 | 0.949373 | 0.962947 | 0.971068 | win |
| 08/ednl/c | Original | Peer | launch | 2399.7085 | 2472.8750 | 0.966450 | 0.971452 | 0.973537 | win |
| 08/ednl/c | Original | Peer | resident | 22.9580 | 23.2500 | 0.974998 | 0.996267 | 0.999084 | win |
| 08/ednl/c | Changed | Mech | launch | 2419.1250 | 2450.8960 | 0.991266 | 0.997994 | 1.000317 | open |
| 08/ednl/c | Changed | Mech | resident | 22.3750 | 23.4590 | 0.936608 | 0.952439 | 0.961498 | win |
| 08/ednl/c | Changed | Peer | launch | 2397.1875 | 2472.0625 | 0.966302 | 0.972976 | 0.975683 | win |
| 08/ednl/c | Changed | Peer | resident | 22.9590 | 23.4160 | 0.963999 | 0.983333 | 0.991624 | win |
| 08/ednl/c | A | Mech | launch | 2434.4790 | 2458.8120 | 0.993318 | 0.999328 | 1.002143 | open |
| 08/ednl/c | A | Mech | resident | 22.3750 | 23.5000 | 0.941190 | 0.957432 | 0.964106 | win |
| 08/ednl/c | A | Peer | launch | 2400.5210 | 2474.5835 | 0.967248 | 0.973719 | 0.977527 | win |
| 08/ednl/c | A | Peer | resident | 23.0000 | 23.4795 | 0.957106 | 0.980614 | 0.993511 | win |
| 08/ednl/c | B | Mech | launch | 2424.8125 | 2456.0835 | 0.992646 | 0.996703 | 0.997329 | win |
| 08/ednl/c | B | Mech | resident | 22.3750 | 23.5420 | 0.942820 | 0.959132 | 0.962200 | win |
| 08/ednl/c | B | Peer | launch | 2400.6250 | 2472.0205 | 0.965686 | 0.972386 | 0.972486 | win |
| 08/ednl/c | B | Peer | resident | 23.0410 | 23.3955 | 0.967683 | 0.988947 | 0.993699 | win |

## Day 9

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 09/maneatingape/rust | Original | Mech | launch | 3444.1455 | 3849.9375 | 0.896878 | 0.901016 | 0.902757 | win |
| 09/maneatingape/rust | Original | Mech | resident | 1011.5830 | 1082.0000 | 0.934853 | 0.936640 | 0.937284 | win |
| 09/maneatingape/rust | Original | Peer | launch | 3477.5835 | 3831.3125 | 0.905736 | 0.908425 | 0.909464 | win |
| 09/maneatingape/rust | Original | Peer | resident | 1011.5840 | 1081.9170 | 0.934838 | 0.936435 | 0.937377 | win |
| 09/maneatingape/rust | Changed | Mech | launch | 3452.1455 | 3837.4790 | 0.901157 | 0.905871 | 0.907093 | win |
| 09/maneatingape/rust | Changed | Mech | resident | 1023.9795 | 1073.2705 | 0.953529 | 0.955436 | 0.956659 | win |
| 09/maneatingape/rust | Changed | Peer | launch | 3484.2705 | 3821.6045 | 0.910309 | 0.913763 | 0.913993 | win |
| 09/maneatingape/rust | Changed | Peer | resident | 1022.7920 | 1073.9590 | 0.951979 | 0.954285 | 0.954878 | win |
| 09/maneatingape/rust | A | Mech | launch | 3456.0000 | 3848.8960 | 0.900716 | 0.904260 | 0.904541 | win |
| 09/maneatingape/rust | A | Mech | resident | 1031.5000 | 1085.0205 | 0.950607 | 0.952524 | 0.952694 | win |
| 09/maneatingape/rust | A | Peer | launch | 3494.1045 | 3834.3545 | 0.908358 | 0.911494 | 0.912358 | win |
| 09/maneatingape/rust | A | Peer | resident | 1030.8745 | 1084.6875 | 0.950321 | 0.951963 | 0.952196 | win |
| 09/maneatingape/rust | B | Mech | launch | 3447.7710 | 3839.7085 | 0.899197 | 0.903236 | 0.906309 | win |
| 09/maneatingape/rust | B | Mech | resident | 1020.3750 | 1074.7500 | 0.949407 | 0.951119 | 0.951795 | win |
| 09/maneatingape/rust | B | Peer | launch | 3486.0210 | 3819.5830 | 0.910174 | 0.914055 | 0.914681 | win |
| 09/maneatingape/rust | B | Peer | resident | 1020.0415 | 1074.8750 | 0.949525 | 0.951503 | 0.951940 | win |

## Day 10

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 10/p88h/nim | Original | Mech | launch | 5114.0000 | 7502.0000 | 0.681467 | 0.683997 | 0.686461 | win |
| 10/p88h/nim | Original | Mech | resident | 2608.7085 | 4661.7500 | 0.550394 | 0.556746 | 0.558614 | win |
| 10/p88h/nim | Original | Peer | launch | 5296.7290 | 7509.6040 | 0.708523 | 0.711054 | 0.713276 | win |
| 10/p88h/nim | Original | Peer | resident | 2466.9375 | 4680.3750 | 0.534020 | 0.537247 | 0.539282 | win |
| 10/p88h/nim | Changed | Mech | launch | 5802.9165 | 9944.7080 | 0.584102 | 0.585691 | 0.586570 | win |
| 10/p88h/nim | Changed | Mech | resident | 3265.1250 | 7035.6665 | 0.464537 | 0.465218 | 0.465405 | win |
| 10/p88h/nim | Changed | Peer | launch | 6033.7500 | 9792.9790 | 0.614928 | 0.616428 | 0.616895 | win |
| 10/p88h/nim | Changed | Peer | resident | 3263.2920 | 7042.3750 | 0.463788 | 0.464516 | 0.464806 | win |
| 10/p88h/nim | A | Mech | launch | 5708.2710 | 9020.7285 | 0.633617 | 0.635460 | 0.636765 | win |
| 10/p88h/nim | A | Mech | resident | 3173.4585 | 6099.5210 | 0.520580 | 0.521499 | 0.521900 | win |
| 10/p88h/nim | A | Peer | launch | 5972.3335 | 8874.5420 | 0.671868 | 0.673511 | 0.673745 | win |
| 10/p88h/nim | A | Peer | resident | 3174.7500 | 6107.0830 | 0.520375 | 0.521442 | 0.521782 | win |
| 10/p88h/nim | B | Mech | launch | 4217.2915 | 6246.4585 | 0.673351 | 0.675997 | 0.676393 | win |
| 10/p88h/nim | B | Mech | resident | 1683.7915 | 3317.1460 | 0.507361 | 0.509398 | 0.511008 | win |
| 10/p88h/nim | B | Peer | launch | 4512.2915 | 6115.6040 | 0.735446 | 0.738203 | 0.740623 | win |
| 10/p88h/nim | B | Peer | resident | 1688.7915 | 3331.8330 | 0.506434 | 0.507984 | 0.509621 | win |

## Day 11

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 11/maneatingape/rust | Original | Mech | launch | 2475.2085 | 2802.0000 | 0.883939 | 0.887883 | 0.889385 | win |
| 11/maneatingape/rust | Original | Mech | resident | 97.1665 | 121.5840 | 0.784169 | 0.794921 | 0.795673 | win |
| 11/maneatingape/rust | Original | Peer | launch | 2464.2915 | 2824.5625 | 0.871285 | 0.874438 | 0.875186 | win |
| 11/maneatingape/rust | Original | Peer | resident | 94.8545 | 122.0830 | 0.753994 | 0.773972 | 0.782266 | win |
| 11/maneatingape/rust | Changed | Mech | launch | 2460.0630 | 2780.6040 | 0.885739 | 0.889742 | 0.890735 | win |
| 11/maneatingape/rust | Changed | Mech | resident | 64.1875 | 104.7080 | 0.613224 | 0.616613 | 0.620055 | win |
| 11/maneatingape/rust | Changed | Peer | launch | 2452.3540 | 2811.7500 | 0.872983 | 0.875833 | 0.876236 | win |
| 11/maneatingape/rust | Changed | Peer | resident | 64.5830 | 105.6045 | 0.611449 | 0.615267 | 0.618649 | win |
| 11/maneatingape/rust | A | Mech | launch | 2469.2295 | 2783.9165 | 0.887994 | 0.891660 | 0.893603 | win |
| 11/maneatingape/rust | A | Mech | resident | 64.5000 | 104.7920 | 0.615123 | 0.620348 | 0.622856 | win |
| 11/maneatingape/rust | A | Peer | launch | 2461.6460 | 2811.4370 | 0.873764 | 0.877316 | 0.878364 | win |
| 11/maneatingape/rust | A | Peer | resident | 64.5415 | 106.2080 | 0.611265 | 0.616150 | 0.617843 | win |
| 11/maneatingape/rust | B | Mech | launch | 2463.7710 | 2781.6040 | 0.887402 | 0.891371 | 0.892060 | win |
| 11/maneatingape/rust | B | Mech | resident | 64.3340 | 105.8335 | 0.608534 | 0.612981 | 0.613236 | win |
| 11/maneatingape/rust | B | Peer | launch | 2458.6255 | 2811.5420 | 0.872875 | 0.876719 | 0.879513 | win |
| 11/maneatingape/rust | B | Peer | resident | 64.7080 | 106.6875 | 0.607784 | 0.612725 | 0.613395 | win |
| 11/p88h/nim | Original | Mech | launch | 2488.6460 | 2747.0000 | 0.907414 | 0.911406 | 0.911525 | win |
| 11/p88h/nim | Original | Mech | resident | 97.3330 | 238.8960 | 0.405052 | 0.407185 | 0.408137 | win |
| 11/p88h/nim | Original | Peer | launch | 2457.1875 | 2780.1250 | 0.882616 | 0.885974 | 0.886333 | win |
| 11/p88h/nim | Original | Peer | resident | 94.1875 | 239.0830 | 0.382886 | 0.397087 | 0.400171 | win |
| 11/p88h/nim | Changed | Mech | launch | 2477.0205 | 2677.0625 | 0.927272 | 0.931814 | 0.932521 | win |
| 11/p88h/nim | Changed | Mech | resident | 64.2080 | 170.7085 | 0.375497 | 0.377736 | 0.378228 | win |
| 11/p88h/nim | Changed | Peer | launch | 2443.5835 | 2702.7295 | 0.902632 | 0.906380 | 0.908280 | win |
| 11/p88h/nim | Changed | Peer | resident | 64.5835 | 171.0625 | 0.377604 | 0.379927 | 0.381270 | win |
| 11/p88h/nim | A | Mech | launch | 2485.7705 | 2711.6455 | 0.917762 | 0.921908 | 0.920873 | win |
| 11/p88h/nim | A | Mech | resident | 64.4580 | 206.3750 | 0.312207 | 0.314203 | 0.314525 | win |
| 11/p88h/nim | A | Peer | launch | 2450.8125 | 2747.5205 | 0.889458 | 0.893741 | 0.895382 | win |
| 11/p88h/nim | A | Peer | resident | 64.5830 | 206.6660 | 0.312734 | 0.314101 | 0.315036 | win |
| 11/p88h/nim | B | Mech | launch | 2484.1875 | 2679.7090 | 0.928053 | 0.933057 | 0.933047 | win |
| 11/p88h/nim | B | Mech | resident | 64.2500 | 171.5830 | 0.374556 | 0.377248 | 0.377706 | win |
| 11/p88h/nim | B | Peer | launch | 2446.6045 | 2711.8960 | 0.900493 | 0.904602 | 0.906416 | win |
| 11/p88h/nim | B | Peer | resident | 64.7500 | 171.8750 | 0.376033 | 0.378066 | 0.378625 | win |

## Day 12

| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 12/p88h/nim | Original | Mech | launch | 3965.4375 | 4309.0625 | 0.920187 | 0.923778 | 0.926425 | win |
| 12/p88h/nim | Original | Mech | resident | 1397.4170 | 1473.7710 | 0.946295 | 0.951106 | 0.953660 | win |
| 12/p88h/nim | Original | Peer | launch | 4045.0000 | 4167.2085 | 0.967908 | 0.971766 | 0.972740 | win |
| 12/p88h/nim | Original | Peer | resident | 1424.9170 | 1490.1250 | 0.953701 | 0.958705 | 0.961229 | win |
| 12/p88h/nim | Changed | Mech | launch | 3962.3335 | 4312.7290 | 0.920258 | 0.923800 | 0.924571 | win |
| 12/p88h/nim | Changed | Mech | resident | 1397.0840 | 1476.5835 | 0.943899 | 0.948553 | 0.949053 | win |
| 12/p88h/nim | Changed | Peer | launch | 4049.1875 | 4163.0205 | 0.970127 | 0.973322 | 0.973609 | win |
| 12/p88h/nim | Changed | Peer | resident | 1422.0420 | 1492.0625 | 0.953324 | 0.957119 | 0.959404 | win |
| 12/p88h/nim | A | Mech | launch | 3966.3755 | 4307.3955 | 0.921598 | 0.925187 | 0.925784 | win |
| 12/p88h/nim | A | Mech | resident | 1401.8125 | 1473.9795 | 0.948154 | 0.952935 | 0.956360 | win |
| 12/p88h/nim | A | Peer | launch | 4053.2080 | 4173.5835 | 0.968947 | 0.972616 | 0.973855 | win |
| 12/p88h/nim | A | Peer | resident | 1423.5210 | 1492.5830 | 0.951799 | 0.957183 | 0.957315 | win |
| 12/p88h/nim | B | Mech | launch | 3958.7495 | 4309.3955 | 0.919355 | 0.922696 | 0.922839 | win |
| 12/p88h/nim | B | Mech | resident | 1402.8120 | 1474.5000 | 0.948901 | 0.953605 | 0.955521 | win |
| 12/p88h/nim | B | Peer | launch | 4046.7085 | 4175.8750 | 0.966435 | 0.971330 | 0.972450 | win |
| 12/p88h/nim | B | Peer | resident | 1424.8125 | 1492.6455 | 0.953803 | 0.957644 | 0.959655 | win |
