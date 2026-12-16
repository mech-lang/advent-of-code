# Reading the three densest entries

Compare the [source inventory](../../footprint.csv) with the three reading
copies below. These files account for 60 of the 74 original lines longer
than 100 characters. They retain every operation in the same order.
Only whitespace outside strings changes.

| Day | Timed entry | Reading copy | Maximum width of reading copy |
| --- | ---: | ---: | ---: |
| 5 | [40](../../../day-05/short.mec) | [89](day-05.mec) | 95 |
| 9 | [40](../../../day-09/short.mec) | [77](day-09.mec) | 96 |
| 12 | [40](../../../day-12/short.mec) | [70](day-12.mec) | 100 |

Replacing these three entries alone takes the total from 424 to **540
nonblank lines**. The timed entries contain 26,262 bytes. The study
counts all local imports and excludes standard libraries for each language.
A separate dependency count includes whole library files, even unused code.
The compiler, flags and program object hashes for the timed entries are in
the [original plan](../original/plan.json).

## Day 5

Follow the button decoding, then `walk`. The queue stores a visited flag per
value, a list of discovered values and temporary space for the small values.
A new value contributes to the sum once. The program saves the sum after
the third layer and continues until a layer adds nothing. Part one can
exceed the four-digit limit, so the final expression uses `advance` on
the unbounded cases.

## Day 9

Each trace has four possible directions. The low four bits record
candidates and the next four record confirmed connections. The lookup
table `pick` resolves a cell with two confirmed or two remaining edges.
The first phase propagates local constraints. Then `walk` and `trim` rule
out closing a short loop. When this stalls, `solve` tries the remaining
shapes and checks that a complete loop visits every site.

## Day 12

`expand` joins child ports at shared seams. When the connectivity and
port alignment checks justify a fixed route, `apply` updates its cost
at subsequent levels. Otherwise the program keeps searching the weighted
graph. The proof and the fallback are visible in the Mech entry.

## Recheck

The [rebuild log](check.csv) records the object digests. The
[checker](../../check_listing.py) verifies content, width and configuration,
then compares each compiled `program.o` by SHA-256 with the
corresponding timed object digest. The copies have no separate timing credit.

```sh
python3 -B concise/check_listing.py --workspace "$MECH_SOURCE" --mech "$MECH" | cmp - concise/field/reading/check.csv
```
