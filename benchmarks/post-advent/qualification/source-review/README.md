# Days 3, 4 and 12 with the compiler held fixed

15 December 2026 · Apple M1 · macOS 26B131 · Cranelift thin AOT

The three new **Mech programs** took less time in both windows than the six
retained peer programs in this replay. This is a comparison on three
development inputs. We used these inputs for tuning, including a short pilot
with earlier source variants. The result applies to these implementations,
machine and timing boundaries. The [earlier 12-day study](../README.md)
stays separate.

## Against the lowest peer median in each window

For each day and window we selected the individual peer program with the
lowest median time across 180 measured runs. We did not aggregate
submissions by language. Day 4 has a different fastest peer in each window.

A smaller ratio favors Mech. Each paired estimate is the median over 90
blocks of two rounds. Within each block we take the geometric mean of
the two Mech/peer time ratios. The raw times are ordinary medians, so
dividing the time columns can give a slightly different number.

| Day | Window | Mech | Lowest peer | Mech / peer | Simultaneous interval |
|---:|---|---:|---:|---:|---:|
| 3 | Launch | 2.696 ms | Rust 3.126 ms | 0.862× | 0.855–0.869 |
| 3 | Resident | 371.1 µs | Rust 395.0 µs | 0.938× | 0.925–0.952 |
| 4 | Launch | 2.476 ms | Nim 2.676 ms | 0.926× | 0.910–0.938 |
| 4 | Resident | 186.2 µs | Go 225.7 µs | 0.823× | 0.815–0.831 |
| 12 | Launch | 3.604 ms | Nim 4.124 ms | 0.871× | 0.864–0.880 |
| 12 | Resident | 1.170 ms | Nim 1.496 ms | 0.783× | 0.778–0.787 |

The [full results](replay/results.csv) include both Day 3 peers, all three
Day 4 peers and the Day 12 peer. Their identities, executable digests,
input routes and output adapters match the [prior plan](../plan.json).
The [new plan](replay/plan.json) identifies the actual builds. Codes starting
with `p` are peers, `b` the previous Mech source, `s` the new source under the
standard compiler and `g` the new source under the restricted compiler.
The new variants are local rewrites of the solutions. The survey's author
keys identify their lineage. Historical Reddit entries and LOC stay unchanged.

## What changed in the programs

| Day | Previous source | New source | Previous resident | New resident | Previous / new |
|---:|---|---|---:|---:|---:|
| 3 | [Edges](../../../../day-03/both.mec) | [Rays](../../../../day-03/fast.mec) | 2,807.4 µs | 371.1 µs | 7.56× |
| 4 | [Slots](../../../../day-04/compact.mec) | [Windows](../../../../day-04/fast.mec) | 498.8 µs | 186.2 µs | 2.68× |
| 12 | [Indexed graph](../../../../day-12/compact.mec) | [Checked path reuse](../../../../day-12/fast.mec) | 33.949 ms | 1.170 ms | 29.02× |

- **Day 3** packs the rays pointing east, south and southeast at each cell.
  Each intersection checks up to 64 possible edge lengths. The width is
  unrestricted by the word size. Longer rays take multiple words.
- **Day 4** derives short-row costs from the seven possible conflict
  distances within a byte. Longer rows use the ordinary residue test.
  The joined search checks eight slots at once. Its high guard bits
  keep subtraction independent within each byte.
- **Day 12** reads the actual openings. A simple path can be reused when
  the relevant door components are trees, each axis has one common
  interior offset, the active ports form one connected group per tile
  and the reachable pairs stay unchanged. Only the topology is reused.
  The program recalculates costs at every level. Other layouts use the
  weighted graph solver, which can take seconds on layouts with many
  openings. The auditor's displaced row gives `98414` under both profiles.

The before and after images use exactly the same **compiler executable,
prebuilt host and policy** per day. No compiler, runtime or library changes
were needed for this comparison. The algorithms and the checks selecting
them are visible in the submitted files. This costs additional source lines.
The restricted compiler produced identical executable bytes on Days 3 and 4.
Day 12 produced different bytes, with 1.172 ms resident and 3.618 ms launch
under the restricted profile. Its paired intervals against the standard
profile contain parity. All six new images [relinked exactly](relinked.json)
from the retained objects and hosts.

## Measurement and limits

Each of 15 entries ran 180 measured rounds after four warmups per window.
Each pair of rounds uses a shuffled order and its reverse, with the order of
day/window groups also randomized. All 5,520 processes, including warmups,
are in the [raw record](replay/samples.ndjson). There are no control-based
timing adjustments.

- **Launch** starts before process creation and ends when the parent
  observes exit. It includes the running-image check.
- **Resident** uses a fresh process, waits for it to consume one byte,
  times delivery of the remaining input through the read containing the
  final stdout byte and validates the complete stream after exit. This
  includes scheduling and pipe transfer. Both windows use the same binary.
- **Admission** checks the running path and hashes the image before and
  after each invocation. It requires the exact expected bytes, successful
  exit and empty stderr. Go on Day 4 uses the predeclared space separator.
- The sign intervals target 95% familywise coverage using Bonferroni over
  all 24 contrasts against the standard programs, including the old sources
  and restricted builds, across both windows. Independent blocks are an
  assumption. The machine was shared. Selection of the peers and tuning
  history limit inference beyond this replay.

## Check the evidence

Use Python 3.11 or later and a trusted copy of the updated verifier. From
the Advent checkout, run the offline verification and its negative controls.

```sh
D=benchmarks/post-advent/qualification/source-review
python3 -I -B "$D/verify.py"
python3 -I -B "$D/test_verify.py" -v
```

The original verifier accepted two deliberate edits in disposable copies.
Matching false answers could be substituted in both profiles, and someone
could change a warmup and recompute its row hash. The timing and answer
files in this study are unchanged. The new checks address both issues.

- The [release manifest](release.sha256) pins 28 files from
  [the original study at 252a594](https://github.com/mech-lang/advent-of-code/commit/252a594a751aa672e3ae93e31f471d4c6fdff286).
  The [verifier](verify.py) checks the manifest's SHA-256 before reading
  its paths. It checks the complete timing stream, including warmups,
  before recomputing the paired estimates and intervals.
- The verifier regenerates the 219 inputs and reference answers using
  the pinned [generators](check.py), [oracles](../oracles.py) and
  [workshop example](../../../../day-12/example.txt). It compares each
  profile's 219 records with the expected cases in order, including the
  executable, input, expected answer and stdout digests.
- The [regression tests](test_verify.py) recreate both substitutions.
  They also check the regenerated answers independently of the file hashes.

A checkout containing the original commit can additionally compare every
manifest entry directly with its Git blob.

```sh
python3 -I -B "$D/verify.py" --check-revision
```

The offline checks establish correspondence with the published evidence.
They assume a trusted verifier and Python environment. They cannot establish
what ran historically or repeat a timing experiment without the executables
and inputs. To audit the original verifier itself, use the original revision.

For a new correctness run, use an absolute path to the Mech compiler and
its v0.4 checkout. The standard build uses Cargo feature `cranelift_build`.
The restricted build adds `thin-general`. The [relinker](../generality/relink.py)
checks a retained program object and prebuilt host against the binary hash.
Use a fresh output directory for each profile. New builds may have different
digests from the recorded compiler snapshots.

```sh
OUT=$(mktemp -d)
for d in 03 04 12; do
  "$MECH" build --backend cranelift --host thin --keep-project --offline \
    --workspace-root "$MECH_ROOT" --config "day-$d/run.mcfg" \
    --out "$OUT/day-$d" "day-$d/fast.mec" || exit 1
  python3 -B "$D/check.py" "$d" "$OUT/day-$d" > "$OUT/$d.ndjson" || exit 1
done
```

The [checks](check.py) cover 71 boards, 116 barcode documents and 32
workshops per profile. They use a diagonal-based square counter, closed
forms, residue maps and constructed workshops with independently known
answers. Both profiles also passed the 24 earlier audit inputs per day and
the stored example and puzzle comparisons. The six NDJSON probe files
beside this report contain the 438 reproducible checks.

The [collector](replay/collect.py), [schedule](replay/protocol.py),
[reader](../reader.c) and [sandbox policy](replay/case.sb) describe the
measurement run. Repeating the timings requires the private inputs, exact
native executables and measurement library recorded in the plan. These
files and third-party sources are excluded. The sandbox path is specific
to the retained run. Moving it requires a new policy digest and plan.
