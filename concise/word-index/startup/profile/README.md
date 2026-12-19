# Where the time goes

All probes here are development measurements. The [qualification](../README.md) uses the original collector, original timing boundaries and normal release executables. No entry stamps, logging flags, markers or byte counters appear in the scored images. Time is wall time. The parent and child run concurrently.

## Before main

In [one instrumented 34-program visit](visit/summary.csv), the old Day 1 executable took 2,084.854 µs from the parent starting the launch to entering main. The launch API returned at 1,083.749 µs. The median interval from its return to main was 997.812 µs. This interval includes scheduling. The first timestamp in [entry.c](entry.c) comes from a wrapper around main. The wrapper also measures return, collects process statistics after the answer and writes 64 diagnostic bytes on stderr. Instrumentation adds imports and changes exit time. The modified diagnostic reader checks those bytes separately and keeps the exact answer check. The [archived plan](visit/plan.json) and [raw records](visit/events.ndjson.gz) belong to this one probe.

| Old Mech, 128 launches per position | Mech first | C first |
|---|---:|---:|
| Parent launch call returns | 1,096.042 µs | 1,075.104 µs |
| Parent launch begins to main entry | 2,105.062 µs | 2,070.312 µs |
| Main entry to return | 11.792 µs | 11.833 µs |

The C program's parent launch call also cost more in first position. Its binary was unmodified. These are medians of separately observed intervals. They need not add up. The effect is large enough that a single overall ratio can obscure a weak launch order.

[Loader marker runs](marker-summary.csv) compared Mech with a separate byte-count command. The parent timestamped receipt of the loader's messages. With initializer logging on, the first initializer message arrived around 1.60 ms and the last around 1.92 ms for Mech. Logging changes the measurement. These timestamps give a rough sequence of events and cannot assign a precise duration to an individual initializer.

## Storage and loading

The [byte counter](count.c) was also linked with and without an otherwise unused writable segment. In the [layout probe](shape-summary.csv), 8 bytes of zero-initialized storage added 16.480 µs to paired median entry time. A 65,664-byte reservation added 15.812 µs. Padding read-only text by three pages alone added 4.271 µs. A separate [file-backed comparison](backing-summary.csv) found a cost for initialized storage too. That exploratory test overlapped the third allocation screen. Those results are evidence about these images on this machine.

Changing the release host removed the writable segment from Day 1. Both executable files are 83,096 bytes. A zero-fill region costs no bytes on disk. The dynamic imports remain `__error`, `dlsym`, `read`, `sigaction` and `write`. Day 11 still has 48 bytes of unrelated writable hash state. The optimization cannot remove every program's writable data.

## What we tried

[Raw direct comparisons](comparisons.txt) give the individual-pair bounds and median delta in µs for each input and each timing window. These are exploratory comparisons with the previous Mech host. The retained direct-comparison scripts use their own smaller families and schedules. They cannot establish a C win.

| Evidence | Change |
|---|---|
| [First](first.txt) · [entry](entry-summary.csv) · [A](compare-A/pilot.json) | Remove the global arena and use the system allocator. Compare fresh allocation, resizing, zeroing and optimizing for smaller code. The system and fill arms produced the same Day 1 image. Compact code made resident execution substantially slower. |
| [Second](second.txt) | Resolve read, signal handling, release or resizing on demand. Also measure immediate process exit. Resolving more often can add work in the program. |
| [Third](third.txt) | Vary binding of allocation, release and growth separately. This screen overlapped the extra backing probe. |
| [Fourth](fourth.txt) · [entry](fourth-summary.csv) · [B](compare-B/pilot.json) | Prototype storage owned by the invocation. Compare eager heap spill with deferred spill. The original prototype was an engineering experiment. Use the reviewed compiler commit to build the release. |
| [C](compare-C/pilot.json) · [entry](ship-summary.csv) | Previous versus new release during other compilation. Both summary and raw observations retained. |
| [D](compare-D/pilot.json) · [entry](quiet-summary.csv) | Same two release images after the competing build finished. The [load record](machine.log) shows the pre-run compilation checks. This is a shared workstation. |

In the quieter 512-pair release probe, the median change in time before main was −15.938 µs. Main changed by −0.042 µs and total launch by −20.270 µs. Direct uninstrumented measurements D put median launch savings at 8.480–16.334 µs. All four launch intervals included parity. Resident medians improved by 1.270–1.791 µs and all four intervals favored the new build. Measurement C was much noisier. No observed saving is subtracted from either participant's time.

The first four screens used 256 scored rounds and four warmups per arm per program. The outputs in the text files are program, arm, rounds, baseline µs, paired change in µs and the lower bound, median and upper bound for the paired ratio. The corresponding .csv.gz files retain each observation. Each compare directory contains an immutable inventory and compressed raw samples. These trials influenced development, and none of the four inputs is new evaluation data.

## Reproduction notes

Set up [the verification environment](../REPLAY.md). The standalone host sources and command-line experiments ran from a private scratch directory. For a direct release comparison, let OLD point at the previous private build directory with builds.json and the 12 retained project directories. Let OLDHOST and NEWHOST point at the old and new build-script output directories containing thin-small.o and thin-runtime.

```sh
mkdir "$ROOT/profile"
cp "$P/profile/"*.py "$P/profile/"*.c "$P/profile/scratch.rs" "$ROOT/profile/"
cd "$ROOT/profile"
mkdir toolchain
cp "$OLDHOST/thin-small.o" toolchain/
rsync -a --exclude target "$OLDHOST/thin-runtime" toolchain/
python3 -B shipping.py ship "$NEWHOST/thin-runtime" "$OLD"
cp compare_entry.py markers.py ship/
cp "$PRIVATE/daily/original/input/1" ship/input
cp "$PRIVATE/daily/original/answers/01-short" ship/answer
python3 -B -c 'from field_study import policy; from pathlib import Path; policy(Path("ship").resolve())'
(cd ship && /usr/bin/sandbox-exec -f case.sb python3 -B compare_entry.py . base scoped) > entry.csv
python3 -B entry_report.py entry.csv
mkdir pilot
ln -s "$OLD" pilot/bytes
(cd pilot && python3 -B "$P/../screen/follow-up/pilot.py" "$ROOT/profile/new-direct" "$ROOT/profile/ship" "$TRIAL" "$PRIVATE" 1 base scoped)
```

For the 34-program diagnostic, use OLDVISIT pointing at the previous study's staged first original-input visit, with its read-only sandbox and all pinned tools. Only the copied Mech applications get instrumented.

```sh
python3 -B profile.py stage "$ROOT/profile/probe" "$ROOT/profile/ship/base" "$OLDVISIT"
python3 -B profile.py run "$ROOT/profile/probe"
gzip -cn probe/events.ndjson > probe/events.ndjson.gz
python3 -B profile.py report "$ROOT/profile/probe"
```

For the development screens, use the same private working directory. The names below identify the experimental options in each script. Keep them separate from any release build.

```sh
F="$PRIVATE/daily/original"
python3 -B variants.py first toolchain/thin-runtime "$OLD" "$F" base system fill size heap heap-fill
python3 -B more.py second toolchain/thin-runtime "$OLD" "$F" base late-arena late free late-free late-free-dynamic late-free-finish
python3 -B third.py third toolchain/thin-runtime "$OLD" "$F" base m-r m-rf m-f m-rfs r-s
python3 -B local.py fourth toolchain/thin-runtime "$OLD" "$F" base local scoped
for s in first second third fourth
do
    python3 -B "$P/../screen/summarize.py" "$s/timing.csv"
done
```

The development scripts are specific to the archived source layout. The earliest profile staging attempts stopped on relinking or path checks before any timing records were taken. A later prototype failed to build because temporary vectors and heap vectors had different types. The final release includes tests for these transfers. The allocation-count probes used temporary wrappers [calls.c](calls.c) and [bytes.c](bytes.c) on private copies of the system host object. They were never timed.
