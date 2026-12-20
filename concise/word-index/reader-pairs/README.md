# Days 1 and 8 on Apple M1, December 20

**25 of 32 comparisons against ednl's C entries cleared both bounds before and after the change.** The other seven are inconclusive. All 32 paired median ratios favor Mech after the change. The direct comparison between Mech builds established no end-to-end speedup or slowdown in any individual cell. The [12-day result](../bounds/README.md) is unchanged. No new full qualification was run.

[All input sets, both orders and both windows](TIMINGS.md) · [Unrounded results](results.csv) · [Plan committed before timing](https://github.com/mech-lang/advent-of-code/blob/c0c3b7241a452b59436e2d89f9d99bf66c071471/concise/word-index/reader-pairs/PLAN.md) · [Compiler diff](https://github.com/mech-lang/mech/commit/a4147a71539bcce19f9554db243ea6b8fefa9bee) · [Replay](REPLAY.md)

| Day | Window | Before vs C | After vs C | Still open after the change |
|---|---|---:|---:|---|
| 1 | Launch | 5/8 | 5/8 | C first, changed input and A and B |
| 1 | Resident | 8/8 | 8/8 | None |
| 8 | Launch | 8/8 | 8/8 | None |
| 8 | Resident | 4/8 | 4/8 | C first on every input |

The open Day 1 launch on the original input became a win. The changed input moved the other way. C's Day 1 program historically failed the published example. Both C programs passed on all four timed inputs. These comparisons describe individual programs and familiar data. The two-program order differs from the broader release's shuffled field. Its order effects cannot be extrapolated to that field.

## What changed in Mech

The [Day 1](../../../day-01/fast.mec) and [Day 8](../../../day-08/compact.mec) programs remain at 26 and 23 nonblank lines. No application, standard library, algorithm or Cranelift lowering changed. The prebuilt host now accumulates a bitwise OR of the bounded inline input before testing the high bit. This gives the compiler independent lanes. Every non-ASCII input still undergoes UTF-8 validation. The unbounded reader retains its early exit. The bounded check may read more bytes than the previous check when the first non-ASCII byte occurs early. The second change shares error handling across inline helpers. [Line accounting](lines.tsv) is +7/−1 in two runtime templates and +20 test lines.

The build reused the exact release CLI to regenerate both application objects and ran the production prebuild script separately for the updated runtime. It relinked each program with the old and new host. The original executables had to reproduce byte for byte. See [build hashes](images.json), [link log](links.txt) and [binary sizes](sizes.csv). Day 8 dropped from 99,608 to 83,096 bytes. Day 1 stayed at 83,096 bytes with 1,272 fewer bytes of machine code. The full compiler workspace and CLI test suite were not rebuilt.

## Timing interpretation

Day 8's launch paired median differences favor the new build by 2.1–7.6 µs across the eight order/input combinations. On Day 1 the launch differences range from −1.15 to +1.08 µs and the resident differences from −0.167 to −0.042 µs. No direct comparison cleared both bounds. Running the unchanged C program twice under the same design also yielded 32 inconclusive comparisons. Individual timing gains remain too small to support an end-to-end speed claim.

Each cell contains 1,024 paired observations for its order. Launch runs from process creation through exit. Resident starts when the parent sends the remaining bytes after a consumed readiness byte and ends at receipt of the last stdout byte. Ratios use medians of within-round ratios. This can differ appreciably from dividing separate medians. The decision also requires agreement with 32 consecutive groups of 32 pairs under the [fixed rule](PLAN.md).

### Separating the changes

The [unmodified-process screen](screen-3/comparisons.csv) measured each change separately and together. Its intervals all reached parity. Earlier tests include a [resident regression from machine outlining](screen-1/comparisons.csv) and a [test of eliminating unused scratch slots](screen-2/comparisons.csv). Neither approach shipped.

Separate diagnostic executables wrapped input and output with timestamp calls. These altered the memory layout and timing. They are excluded from the comparison with C. The first [two-build trace](trace-summary.csv) and a [four-way repeat](attribution/results.csv) used 512 pairs per window on the original inputs. Setup covers main entry to the first read. Work covers EOF to the first write, including validation and formatting. Negative values below indicate a saving, in nanoseconds.

| Day | Resident diagnostic phase | Both changes, first trace | Both changes, repeat | Cold paths alone, repeat | ASCII change alone, repeat |
|---|---|---:|---:|---:|---:|
| 1 | Setup | −917 | −917 | −959 | −41.5 |
| 1 | Work | −292 | −292 | +1 | −416 |
| 8 | Setup | −876 | −792 | −833 | −21 |
| 8 | Work | −83 | +0.5 | −1 | −84 |

The repeat confirms the setup benefit and the Day 1 work reduction. Setup occurs before the resident timer. Adding the cold paths to the scan alone increased measured post-EOF work by 125 ns on Day 1 and 84 ns on Day 8 in the repeat. Day 8's first apparent post-EOF gain disappeared. Its original 56-byte input is too short to enter the new 64-byte vector loop. No credit for executing that loop is assigned to Day 8.

## Checks and records

Both builds passed 1,692 executions each, including 192 generated Advent cases, 630 unrelated fields and text-selection cases and 870 invalid UTF-8 rejections. The updated CLI regression test covers invalid bytes in the vector body, tail and at the spill boundary. The [checks](checks.csv.gz) used the linked executables, including a build of the test program itself. They are separate from the five [verifier tests](tests.txt).

The [64 preflights](preflight.ndjson) passed. The [raw log](samples.ndjson.gz) contains 2,048 warmups and 131,072 scored observations. An [independent recount](recount.txt) matched all 128 estimates and decision labels. The [activity log](run.log) records reservation and visit boundaries. It cannot rule out all scheduling interference. The [two-build probes](traces.csv.gz) and [four-build probes](attribution/traces.csv.gz) have separate hashes and logs. Private inputs and third-party source and executables are excluded.
