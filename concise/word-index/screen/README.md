# Earlier launch experiments

These development measurements used the previous compiler. None of the changes below is part of the compiler candidate. They test whether startup or memory operations could move the result enough to overcome the observed first-position cost. The raw files retain slower variants and warmups.

We used the [existing process timer](../../host-replay/linker/trial.py) on the five short programs for Days 1, 2, 3, 4 and 11. The default relinks matched the original executable hashes. Each arm ran for four warmups and 256 scored rounds. Each CSV records the exact input, expected output and image hashes. To recover the paired differences in microseconds and interval tables from the Advent root, use the following commands.

```sh
export PYTHONPATH="$PWD/concise:$PWD/concise/host-replay"
P="$PWD/concise/word-index/screen"
TEMP=$(mktemp -d)
for group in exit alloc linkage memory block layout page
do
    gzip -dc "$P/$group.csv.gz" > "$TEMP/$group.csv"
    python3 -B "$P/summarize.py" "$TEMP/$group.csv"
done
```

| File | Alternatives |
| --- | --- |
| `exit` | Direct and late-bound exit |
| `alloc` | System allocation and alternate zeroing |
| `linkage` | Lazy binding, classic linker and both |
| `memory` | Local zero, fill and copy routines in combinations m2, m3 and m7 |
| `block` | Fixed-width ARM64 block routines |
| `layout` | Ordering entry points, size optimization, arena removal and combinations |
| `page` | Alternate small-buffer implementation with platform fallback |

The Day 1 screen favored m7 by 9.5 µs and compact-size by 8.4 µs in their respective trials. The intervals within one screen do not account for trying multiple screens or selecting alternatives afterward. The follow-up tested the block and page variants in the two timing windows with the previous executable and all four Day 1 inputs. None cleared parity consistently in [the follow-up](arm1.txt). Its [plans](pilot.json) and [raw records](samples.ndjson.gz) are included. It was separate from the first screens and from the two scored panels.

The four `*-micro*.csv.gz` files compare buffer operations, independent of the public application timings. [copycheck.c](copycheck.c) tests the alternatives against platform calls, including guarded boundaries. Use `bash micro.sh block` and `bash micro.sh aligned` in a scratch copy on the M1 to repeat those probes. An unfinished assembly prototype faulted in development, before measurement. Another prototype failed to assemble with a non-local conditional branch. Neither was eligible for timing. The corrected routines were development tests only. The saved source fragments document the alternatives and assume the original build layout. The checked-in public replay script for the final comparison uses neither these fragments nor any changes to the runtime.

## Follow-up after revising the integer index

After the full index replay finished, we tested five changes to the common host on every solver that used its original object. The program objects here include the revised index. We reproduced the five baseline executable hashes and checked exact stdout for every timed invocation.

* [Loader comparison](loader-summary.txt) and [all observations](loader.csv.gz) cover 7,800 launches. Each row of the summary gives the program, variant, scored rounds, baseline median and median paired difference in µs, followed by the lower, median and upper paired ratios. The correction covers 25 comparisons. All three resolved improvements were on Day 1. The estimated savings were 15.7 µs for page, 14.2 for together and 9.7 for together-size. The other 22 intervals included parity.
* [Sandboxed reader follow-up](follow-up/results.txt) used 1,024 rounds per input. It compared the two most promising variants to the index build. Both improved launch on all four inputs. The version labeled together had a resident regression on Changed. Page had four unresolved resident comparisons. We chose page for separate evaluation. Selection used these same inputs. The timing differences here describe Mech builds and cannot establish a result against C.

Page handles small transfers locally and resolves the platform memory routines on first large transfer. Defer resolves read and sigaction on demand. Together does both. The two size variants also optimize for code size. None of these alternatives is included in the index measurements in the parent directory.

To check these records offline, set the paths from above and run

```sh
python3 -B "$P/pilot_check.py" "$P" | cmp - "$P/arm1.txt"
python3 -B "$P/pilot_check.py" "$P/follow-up" | cmp - "$P/follow-up/results.txt"
gzip -dc "$P/loader.csv.gz" > "$TEMP/loader.csv"
python3 -B "$P/summarize.py" "$TEMP/loader.csv" | cmp - "$P/loader-summary.txt"
```

To rerun the follow-up, use the prebuilt thin-runtime directory from the index compiler as TEMPLATE. Use the private paths and the new build directory from the parent [replay instructions](../REPLAY.md).

```sh
python3 -B "$P/loader.py" "$TEMPLATE" "$ROOT/new" "$ROOT/loader" "$PRIVATE/daily/original"
(cd "$ROOT" && ln -s "$ROOT/new" bytes && python3 -B "$P/follow-up/pilot.py" "$ROOT/pilot" "$ROOT/loader" "$TRIAL" "$PRIVATE" 1 base page together)
```
