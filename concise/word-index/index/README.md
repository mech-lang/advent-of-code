# Independent integer-index measurements

The [release harness](release.rs) loads both versions of the Cranelift emitter in one process. It calls the generated operations on a high unsigned base (2⁶³), checking the results against a sorted, deduplicated list and separately counted multiplicities. The timing window covers batched calls with preallocated buffers. The process and CLI results live in the parent directory.

The harness crosses six lengths, six distributions and two workloads. Kind 0 draws from the entire 2,048-slot page. Kind 1 cycles through 32 positions. Kind 2 repeats one key. Kind 3 draws from 512 positions. Kind 4 uses runs of 32 equal keys. Kind 5 draws from four positions. Each arm gets four warmups and 32 scored blocks, with first position alternating by block. The `repeats` field converts each recorded batch to cost per call.

* `full=true` constructs the index, emits the distinct keys in ascending order, and probes every distinct key. The new version was faster in all **36/36** comparisons. At length 2,048 with full-page random keys, median cost went from 4,031.6 to 3,140.9 ns per call. The median paired ratio was 0.7789.
* `full=false` constructs the index and returns the number of distinct keys. It won **32/36**. At length 256 the full pass over the page cost 17–41 ns extra on kinds 0, 1, 3 and 5. This isolated stage omits consumers. The compiler selects this index only for a shared immutable sequence with two or more eligible uses. Small probe lists can still expose that cost. The full workload here does not cover every possible sequence of consumers.

These are individual paired sign intervals with a correction over 72 comparisons. This was a development exercise with repeated, warm data and alternating order. The winning counts describe these measurements, with no independence assumption about neighboring runs established by this experiment. The CLI results determine whether the optimization changes the outcome against C.

[All batches](release.csv) · [Times and intervals](release-summary.csv) · [Emitter tests](package-test.log) · [Direct tests](direct-test.log) · [Toolchain inputs](rlibs.sha256) · [Reproduction](../REPLAY.md)

## What changed

Previous code updated a scalar distinct count during insertion. The new code compares eight counters with zero at a time. Every empty slot contributes −1 to the sum. Adding the page width yields the exact number of occupied slots. The maximum page width and input length separately bound that sum and each unsigned counter. Cardinality is independent of the counter's high bit.

Eight consecutive, in-range keys can share a single update only when their bitwise AND equals their bitwise OR. That proves all eight offsets agree at each bit. Mixed groups still update sequentially so repeated keys see preceding writes. Distinct projection stops as soon as the known number of keys has been emitted. Four independent reads can overlap during lookup. Each address stays within the page and an out-of-range probe returns zero.

The compiler's eligibility rule, original page size, length bounds and general fallback stay in force. Programs without shared consumers never take this path. The solver, CLI host, source parser and library are unchanged.

## Development screens

Five earlier screens are retained in [screen](screen). Each included the original implementation and three alternatives. These are exploratory comparisons. They overlap, so adding their speedups would double-count the same work.

| Raw file | Changes under test |
| --- | --- |
| `results.csv.gz` | Wide insertion alone, separate vector counting, and their combination |
| `bench2.csv.gz` | Grouping empty-lane masks in the reduction |
| `bench3.csv.gz` | Coalescing uniform groups or a repeated prefix |
| `bench4.csv.gz` | Packing presence masks, overlapping independent lookups |
| `bench5.csv.gz` | Early completion of distinct output, then vector page clearing |

To regenerate the development sources, use a fresh directory containing `word_index.rs` from the previous compiler, `bench.rs` from screen and an empty `thin` subdirectory. Run `variants.py`, `faster.py`, `repeat.py`, `probe.py` and `cap.py` in that order from this directory. They produce `bench2.rs` through `bench5.rs`. Compile the harnesses with the same Rust flags as [build.sh](build.sh). Use `gzip -dc` on each archived CSV and pass the resulting file to [summary.py](summary.py) to recover every exploratory interval. The original screens preceded the release harness and can use a different build of the same Cranelift dependency. The release measurements use the exact compiler sources and pinned dependencies above.
