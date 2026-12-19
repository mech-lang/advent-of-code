# Reusing integer checks in thin AOT

On the Apple M1, the [compiler change](https://github.com/mech-lang/mech/commit/9ce51f1ab7c93fdc9c1952eae0c0a3fc03b76943) reduced Day 5 resident time by **3.2–3.7%** across the four existing inputs. Its launch effect alone was inconclusive. An experimental invocation-local allocator combined with this change saved **31–34 µs at launch** and **2.3–3.0 µs resident**. Applying the same allocator to Day 7 would cost 8.2–8.6% resident. The compiler commit contains the comparison proof alone.

All measurements here compare Mech builds on known workloads. The [last scored panel](../startup/README.md) remains at 334/352 strict wins, 18 inconclusive and zero losses against the retained field. These development trials cannot add wins to it. No changes to the twelve Mech sources, competition inputs, other submissions or measured windows were used.

## What changed

One native loop loaded a word at an index and tested the same index against the same bound again before storing. The compiler now applies its existing proof for comparisons of immutable values to the thin entry after all incoming branches are known. It recognizes re-created numeric constants and equivalent additions modulo 2⁶⁴ **on each side separately**. It never moves an offset across an inequality. The original guard must hold on every path to the second check. A new load, different limit, signed comparison or bypass can invalidate the proof. Dynamic indices still have the portable selector cap.

This removed six materializations of the repeated length in the [Day 5](../../../day-05/short.mec) application object. The initial [seven-program launch check](screens/guard-pairs.txt) found no clear change. Days 1, 2, 6, 8 and 11 had byte-identical objects and executables.

| Day 5 input | Checks alone, launch | Checks alone, resident | Checks and local storage, launch | Checks and local storage, resident |
|---|---:|---:|---:|---:|
| Original | 0.9977× | 0.9632× | 0.9870× | 0.9871× |
| Changed | 0.9973× | 0.9627× | 0.9874× | 0.9828× |
| Reserved A | 0.9989× | 0.9677× | 0.9872× | 0.9852× |
| Reserved B | 1.0027× | 0.9683× | 0.9862× | 0.9859× |

Each value is the median of 1,024 ratios of candidate to earlier Mech, paired within round. [All pilot intervals and raw medians](pilots.csv) include the allocator-only arm. Launch includes the complete process. The resident reader releases the remaining bytes after observing consumption of one readiness byte and times through the final stdout read. Four warmups per input, build and window are retained separately. Intervals use the original sign procedure over eight comparisons per candidate within each pilot. These trials do not stratify by launch order. The same host and workload helped guide development.

## Other experiments

- `p2` tried local and batched allocations in the ASCII map fallback. The normal vectorized projection already bypassed this code. There was no reliable improvement.
- `p5` compared system allocation with an invocation-local word pool and borrowed input. `g5` crossed compiler proof off/on with original/local storage. Its `base` and `local` use the [ordered compiler](../ordered/README.md). Its `checks` and `pool` use the new compiler.
- `s7` tested that same host transition with the new compiler on Day 7. The local variant slowed resident work by 8.2–8.6%. Growing both scratch buffers still cost 3.2–4.0%. The linked image still required writable global storage.
- `p8` compared deferred allocation imports and local copying on the direct line host. Launch improved but the combined variant added 0.9–1.8% to the resident point estimates. Several intervals included parity.
- [Diagnostic intervals](screens/phases.txt) in nanoseconds span entry to signal setup, setup to read, data read, EOF, decoding, computation, staging, write through finish and the entire child main. These instrumented executables change the code layout. The ordinary launch screens in [screens](screens) keep their own timers and include unsuccessful experiments. The `errors` variant explores loader costs only. Looking up the error accessor after failed I/O can change errno, so that design is unsuitable for release.

## Correctness and scope

The [compiler build](builds.json) used a release CLI with the mech-gpu compiler crate built at optimization level zero to shorten edit cycles. It emits optimized Cranelift application objects. The old and diagnostic builds without the proof emitted identical objects on the four inspected days. A stock release and a complete paired field replay remain separate requirements.

- [736 suite cases](checks.txt), [811 reviewer cases](additional.txt) and [48 private input replays](private.csv) passed. These checks have different scopes and may overlap.
- [The isolated proof test](proof-checks.txt) performed 21,600 native calls with optimization on and off, including changed limits, changed inputs, writes, bypasses and rollover. The full Cargo test build was stopped with 282 MiB of disk space left during a math dependency rebuild. A direct build of all GPU tests against cached CLI dependencies encountered incompatible features. The focused runner compiles the actual comparison and test bodies against cached Cranelift.
- The [compiler diff](lines.tsv) adds 45 production lines and removes seven, plus 32 test lines and six deletions. The measured compiler commit has no library or runtime edits. The host prototypes in [tools](tools) are separate experiments.

[Replay commands](REPLAY.md) · [Per-process observations](pilots) · [Visit digests](visit-hashes.json) · [Archive digests](SHA256SUMS)
