# Day 10 against Nim on all 14 widths

Apple M1, macOS 26B131, Mech compiler `e7a33a7b76`. Each timing column is a median in milliseconds on the final build. Each ratio is the median of paired Mech/Nim ratios, followed by its simultaneous 95% interval. Smaller is faster. The family contains all 28 comparisons. [Raw table and mirrored check](release/results.csv) · [Protocol and controls](README.md) · [Exact padding](layouts.csv)

Plain means the original width. The numbered variants redistribute 294 additional wall characters. The number is the count of additional wall columns in the largest region. Every traversable cell stays in place within its region.

| Graph | Padding | Mech launch | Nim launch | Launch ratio [interval] | Mech resident | Nim resident | Resident ratio [interval] |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | Plain | 5.132 | 7.403 | 0.690× [0.680, 0.702] | 2.448 | 4.561 | 0.542× [0.531, 0.546] |
| Original | +0 | 5.163 | 7.367 | 0.698× [0.690, 0.706] | 2.448 | 4.611 | 0.538× [0.525, 0.546] |
| Original | +1 | 5.153 | 7.397 | 0.693× [0.686, 0.701] | 2.456 | 4.598 | 0.541× [0.530, 0.547] |
| Original | +2 | 5.150 | 7.338 | 0.694× [0.687, 0.701] | 2.457 | 4.605 | 0.544× [0.526, 0.549] |
| Original | +3 | 5.163 | 7.401 | 0.693× [0.686, 0.702] | 2.457 | 4.636 | 0.539× [0.529, 0.547] |
| Original | +4 | 5.186 | 7.432 | 0.696× [0.689, 0.706] | 2.467 | 4.601 | 0.546× [0.532, 0.552] |
| Original | +6 | 5.157 | 7.337 | 0.695× [0.687, 0.706] | 2.466 | 4.586 | 0.544× [0.536, 0.551] |
| Wilson | Plain | 4.594 | 4.951 | 0.926× [0.918, 0.934] | 1.966 | 2.187 | 0.906× [0.886, 0.922] |
| Wilson | +0 | 4.602 | 4.933 | 0.932× [0.925, 0.941] | 1.975 | 2.180 | 0.912× [0.895, 0.923] |
| Wilson | +1 | 4.604 | 4.934 | 0.929× [0.920, 0.937] | 1.971 | 2.167 | 0.914× [0.891, 0.928] |
| Wilson | +2 | 4.600 | 4.929 | 0.928× [0.919, 0.938] | 1.978 | 2.157 | 0.914× [0.897, 0.930] |
| Wilson | +3 | 4.598 | 4.939 | 0.928× [0.920, 0.938] | 1.981 | 2.157 | 0.920× [0.907, 0.932] |
| Wilson | +4 | 4.624 | 4.949 | 0.933× [0.922, 0.940] | 1.986 | 2.169 | 0.927× [0.906, 0.939] |
| Wilson | +6 | 4.619 | 4.926 | 0.930× [0.920, 0.940] | 1.982 | 2.163 | 0.919× [0.903, 0.931] |
