# Startup and resident experiments on Apple M1

These are comparisons between builds of Mech. The [last complete comparison against other submissions](../startup/README.md) had 334 wins, 18 inconclusive comparisons and no confirmed losses. Development trials do not update those counts. They used the same four familiar inputs and unchanged submitted programs. All times below are paired median differences in microseconds, candidate minus [previous compiler](../frame/README.md). Negative values favor the candidate.

## Direct calls

We emitted direct branches to functions in the same executable on Darwin arm64. On Days 1, 2, 5 and 8 the count of indirect `blr` instructions fell from 37, 8, 180 and 17 to 1, 0, 0 and 0 respectively. These are static counts from the application object. The [launch screen](screens/call-screen.txt) found no clear change on any of the twelve days. All 24 [follow-up intervals](comparisons.csv) on Days 1, 2 and 8 included one. The production compiler retains its prior call convention.

## Day 8

Three runtime builds used local short copies and resolved heap symbols on demand. All held the application object fixed. The first used the size setting, the second used optimization level 3, and the third used the common optimization level 2 and separated the growable input path. We retained the trial where size optimization made two resident results worse.

| Host | Launch range | Resident range | Resolved faster launch | Resolved slower resident |
|---|---:|---:|---:|---:|
| Size | −18.25 to −15.94 | −0.04 to +0.33 | 4/4 | 2/4 |
| Level 3 | −9.71 to −7.38 | −0.08 to +0.15 | 4/4 | 0/4 |
| Level 2 with separate growable reader | −17.75 to −13.56 | −0.04 to +0.08 | 4/4 | 0/4 |

The [launch screen](screens/line-policy.txt) also includes plain level 2, size-minimized and allocator-only alternatives. The [earlier controls](../guards/README.md) include allocation and short copies separately. The three options here are combinations. These comparisons cannot assign all of the difference to one setting.

We changed the number of independent searches in a text gather and the alignment of a 4 KiB read-only lookup table, holding the prebuilt host constant. The baseline uses four independent searches. Two reduced the [application instruction count](gather.csv) from 1,131 to 821, and stack references from 310 to 171. This improved two launch comparisons. No resident improvement was conclusive on any input. Eight searches made one resident result worse. Page alignment increased the executable by 16,512 bytes. We kept the original width and alignment. The [diagnostic code](tools/gather_pilot.py) is separate from the production compiler.

## Storage and sorting

We changed the position of the word allocator's cursor and, separately, put the input prefix next to it. The [initial screen](screens/residency.txt) also tests outlining the multi-column comparison from the fallback sort. Outlining reduced the Day 1 binary from 83,096 to 66,584 bytes but did not resolve the timing question. Putting the input prefix next to the cursor slowed Day 1. The Day 2 follow-up had 16 inconclusive comparisons. The verifier was run on another saved dataset for part of this Day 2 follow-up. Machine load was not controlled.

## Evidence

[Paired estimates](comparisons.csv) · [Verification and rebuilds](REPLAY.md) · [Verifier](verify.py)

The launch screens have 256 measured rounds per arm after four warmups. The follow-ups have 1,024 per input and timing window after four warmups, using the original collector and read-only sandbox. We retained the warmups and excluded them from estimates. Each trial uses the existing sign interval at its own family size. The three direct-call trials share a family of 24 comparisons. The host trial uses 24, the gather trial 40 and the Day 2 layout trial 16. These intervals combine launch orders. They do not account for choosing candidates across experiments. A finding that includes parity does not establish equality. The archive contains fingerprints and measured records only for the retained workloads. It includes no puzzle inputs or third-party solver code.
