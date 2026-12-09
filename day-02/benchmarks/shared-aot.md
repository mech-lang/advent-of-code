# Day 2 hosted execution using thin AOT lowering

The hosted JIT uses the thin AOT proof and vector scan for the adjacent lookup and count. The interpreter uses the scalar scan of the same lowered program. Both hosted modes use the joined-text metrics reduction for Part 2. That reduction applies whether the length or the first position is queried first.

The hosted runs read the source and permission configuration. Each invocation captures stdin and publishes stdout through the hosted transaction. The thin executables bind the same input and output grants during their build.

Apple M1 Mac mini. Each cell is the median of 31 fresh processes after 3 warmups. Run order was randomized within each fixture and window. The Lua reference makes one pass over waypoint offsets for Part 1 and uses a plain byte search for the first present color in Part 2. The measured inputs use ASCII waypoint letters. Full output was checked against an independent oracle. The puzzle input is represented by its hash in the samples.

Launch includes source work, all stdin and stdout, and process exit. The stdin window starts after confirming the process consumed its first input byte and ends at the complete answer. Interpreter ratios use LuaJIT `-joff`. Both JIT strategies use LuaJIT `-jon`.

## Part 1

| Instructions | Interpreter launch | Low-latency JIT launch | Throughput JIT launch | Interpreter stdin | Low-latency JIT stdin | Throughput JIT stdin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 2.64× | 2.85× | 2.88× | 1.16× | 1.19× | 1.18× |
| 100 | 2.78× | 2.79× | 2.97× | 1.24× | 0.71× | 0.72× |
| 1,000 | 2.69× | 2.74× | 2.83× | 1.01× | 0.67× | 0.72× |
| 1,086 (puzzle) | 2.67× | 2.82× | 2.94× | 1.05× | 0.66× | 0.66× |
| 10,000 | 2.39× | 2.68× | 2.80× | 0.69× | 0.43× | 0.42× |
| 100,000 | 1.34× | 1.97× | 2.04× | 0.61× | 0.13× | 0.13× |
| 1,000,000 | 0.71× | 0.57× | 0.58× | 0.60× | 0.06× | 0.05× |

## Part 2

| Instructions | Interpreter launch | Low-latency JIT launch | Throughput JIT launch | Interpreter stdin | Low-latency JIT stdin | Throughput JIT stdin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 2.65× | 2.65× | 2.75× | 1.23× | 1.27× | 1.23× |
| 100 | 2.50× | 2.66× | 2.70× | 1.20× | 1.19× | 1.17× |
| 1,000 | 2.57× | 2.60× | 2.66× | 1.21× | 1.24× | 1.26× |
| 1,086 (puzzle) | 2.63× | 2.67× | 2.72× | 1.20× | 1.29× | 1.19× |
| 10,000 | 2.56× | 2.67× | 2.62× | 1.16× | 1.26× | 1.34× |
| 100,000 | 2.55× | 2.60× | 2.58× | 1.16× | 1.22× | 1.20× |
| 1,000,000 | 2.36× | 2.44× | 2.46× | 1.08× | 1.10× | 1.08× |

## Preparation on the 10-instruction input

Both builds use identical source and permission configuration. These medians time native lowering and JIT preparation or interpreter preparation after Mech source compilation.

| Part | Mode | Previous (ms) | Shared lowering (ms) |
| --- | --- | ---: | ---: |
| 1 | Interpreter | 0.547 | 0.365 |
| 1 | Low-latency JIT | 0.770 | 0.724 |
| 1 | Throughput JIT | 0.992 | 1.062 |
| 2 | Interpreter | Source declined | 0.227 |
| 2 | Low-latency JIT | 0.794 | 0.334 |
| 2 | Throughput JIT | 1.559 | 0.397 |

The full samples include the previous Mech binaries and thin AOT in both timing windows. The benchmark uses the v0.4 integration worktree and the release hosted runner. The source and executable hashes record the exact inputs to the comparison.

- [Raw samples](shared-aot-timings.json)
- [Preparation samples](shared-aot-phases.json)
- [Benchmark driver](bench-day2-shared.py)
- [Lua reference](robot-reference.lua)
