# Day 8, split by launch order

**Mech was faster on all four inputs when it went first. C was faster on all four when it went first.** Both results also hold for groups of 64 consecutive rounds. The updated host has a smaller binary. The data do not establish that it made Day 8 faster.

This comparison uses the [23-line program](../../day-08/compact.mec) and ednl's retained C executable on the Apple M1 running macOS build 26B131. We [published the plan](https://github.com/mech-lang/advent-of-code/blob/505302445bb949ad170237a46b325d37b0739b15/concise/launch/PLAN.md) before collecting the scored observations. We used all four inputs from the [prior comparison](../focus/README.md). These were known inputs with the same password length. This is a comparison of two specific programs on one machine.

## Results

Each entry counts **Mech wins / unresolved / C wins**. The last two columns count the two orders separately. Each includes eight comparisons. No timing adjustment was applied.

| Host | Window | Mech first | C first | Both splits | Groups of 64 |
|---|---|---:|---:|---:|---:|
| before | launch | 4/0/0 | 0/0/4 | 4/0/4 | 4/0/4 |
| before | resident | 4/0/0 | 2/2/0 | 6/2/0 | 4/4/0 |
| after | launch | 4/0/0 | 0/0/4 | 4/0/4 | 4/0/4 |
| after | resident | 4/0/0 | 2/2/0 | 6/2/0 | 4/4/0 |

The numbers below are medians of paired Mech / C durations with simultaneous 95% sign intervals across the 32 cells. Each cell has 2,048 ratios. An upper bound equal to 1 is unresolved. Use the [unrounded comparisons](comparisons.csv) for decisions. A smaller value favors Mech.

| Input | Window | Mech first | C first |
|---|---|---:|---:|
| original | launch | 0.9561× [0.9547, 0.9576] | 1.0082× [1.0063, 1.0098] |
| original | resident | 0.9695× [0.9653, 0.9739] | 0.9945× [0.9893, 0.9982] |
| changed | launch | 0.9580× [0.9560, 0.9599] | 1.0075× [1.0056, 1.0096] |
| changed | resident | 0.9709× [0.9657, 0.9750] | 0.9964× [0.9926, 1.0018] |
| blind-a | launch | 0.9582× [0.9562, 0.9600] | 1.0077× [1.0056, 1.0097] |
| blind-a | resident | 0.9700× [0.9660, 0.9735] | 0.9964× [0.9910, 1.0000] |
| blind-b | launch | 0.9595× [0.9573, 0.9617] | 1.0071× [1.0050, 1.0086] |
| blind-b | resident | 0.9691× [0.9640, 0.9744] | 0.9929× [0.9890, 0.9981] |

These are the separate time medians, in microseconds. Dividing separate medians can differ from taking the median of the ratios.

| Input | First | Mech launch, µs | C launch, µs | Mech resident, µs | C resident, µs |
|---|---|---:|---:|---:|---:|
| original | Mech | 2,300.500 | 2,408.146 | 22.542 | 23.250 |
| original | C | 2,365.688 | 2,341.084 | 22.916 | 22.959 |
| changed | Mech | 2,304.229 | 2,402.459 | 22.583 | 23.250 |
| changed | C | 2,360.459 | 2,342.104 | 22.917 | 22.917 |
| blind-a | Mech | 2,290.854 | 2,390.729 | 22.541 | 23.209 |
| blind-a | C | 2,347.854 | 2,330.438 | 22.916 | 22.875 |
| blind-b | Mech | 2,309.042 | 2,408.791 | 22.500 | 23.209 |
| blind-b | C | 2,364.271 | 2,349.292 | 22.875 | 22.917 |

Launch starts immediately before process creation and ends after waiting for process exit. The resident window starts when the supervisor sends the remaining input after the solver has consumed a readiness byte. It ends when the last answer byte arrives. Both windows include pipe and scheduling costs. Each window uses a separate fresh process. The collector requires exact full stdout, empty stderr and a clean exit.

## What changed

The [host change](https://github.com/mech-lang/mech/commit/bc98d2743064b1735a406ef5d2c210c7c998d584) applies to the existing Apple Silicon host with inline stdin storage and direct line output. That host has space for its handles on the stack and can hand the result directly to the output writer. It now allocates overflow storage through the system allocator, without reserving the global arena. It no longer keeps writable caches for the rarely needed functions. The host is built for size and the linker places the entry points together. Darwin command hosts now check the result of installing their broken-pipe handler with `sigaction`.

The [executable](layout.csv) shrank from 99,640 to 83,272 bytes. The entry offset fell from 23,116 to 1,408 bytes. The previous 81,920-byte writable segment was a virtual reservation. Resident memory was not measured in this experiment. All twelve generated program objects matched the prior builds. The build does not inspect names, constants, sample sizes or input content to select the host.

Each block placed the two Mech builds in adjacent visits against the same C binary using identical order schedules. The older and newer builds alternated which went first. Across all 16 matched comparisons of the new and old ratios to C, [none cleared the interval threshold](changes.csv). For a breakdown by pass, see [visits.csv](visits.csv). The correction for these 16 diagnostic comparisons is separate from the primary comparison. The intervals rely on independence at the stated level of grouping. Scheduling effects can persist for longer than a group.

## How much did execution order matter?

After the primary run, we tested two copies of the same program in the two positions. The [first controls](controls/summary.csv) had a smaller order effect than the primary run. To see the effect in the same session as the real comparison, we interleaved all five pairs below in 16 shuffled passes over the original input. Only the first row compares the two solvers. The last two programs return their input through stdout after EOF. They do no puzzle work. All ratios divide the left program's time by the right program's time.

| Left / right | Left runs first | Left runs second |
|---|---:|---:|
| Mech / C | 0.9805× | 0.9971× |
| C / identical C | 0.9908× | 1.0092× |
| Mech / identical Mech | 0.9894× | 1.0104× |
| [I/O with error handling](controls/stream.c) / C | 0.9734× | 0.9912× |
| [Minimal I/O](controls/passthrough.c) / C | 0.9730× | 0.9892× |

![Launch ratio for each of the 16 passes, split by position. The identical-copy comparisons also separate in the last three passes.](joint/order.svg)

In this [diagnostic session](joint/summary.csv), the full program cleared both orders on one input. For the C-first split the upper bound was 0.99986. The order effect itself changed within the session. In [passes 13–15](joint/passes.csv), both identical-copy comparisons showed about a 3% penalty for going second. In those same three passes, both echo commands and the full Mech program took longer than C when run second. This split was noticed after measurement. All 16 passes are included in the table.

These controls demonstrate position effects even with identical executables. They cannot isolate the kernel, scheduler or supervisor as the individual cause. The echo commands have different output lengths and system calls. They are not a mathematical limit on the possible speed of a solver. The diagnostic result does not replace the four-input test, and we applied no correction for position.

## Evidence and verification

* [Machine-readable plans and collection](../launch_study.py), [32 preflight records](preflight.ndjson) and [133,120 observations](samples.ndjson) including 2,048 warmups.
* [Twelve solver builds](builds.json), [correctness log](checks.txt), [Day 8 boundary checks](text.txt), [101 maze checks](layouts.txt), [18 CLI tests](cli-check.txt) and [three native arithmetic tests](bits-check.txt).
* [Diagnostic runner](../launch_controls.py), [initial controls](controls/records.ndjson) and [interleaved controls](joint/records.ndjson), with 33,280 and 83,200 observations respectively.
* [Offline verification and fresh replay](REPLAY.md). Source code for other people's solutions, private inputs and executables are excluded.
