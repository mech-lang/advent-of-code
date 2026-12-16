# Verifying the balanced study

## Published data

The offline checks need Python 3.11 or later and a checkout of the Advent repository. Run these from the root.

```sh
python3 -B concise/test_field.py
python3 -B concise/test_balanced.py
python3 -B concise/field_report.py
python3 -B concise/balanced_report.py
(cd benchmarks/post-advent && python3 -B -m unittest qualification.test_admission)
```

The [study plan](PLAN.md) precedes the [Mech library revision](https://github.com/mech-lang/mech/commit/097f77d577c2b1a92e3cd14e9a028cb6c023b95a).
The [manifests and preflight results](https://github.com/mech-lang/advent-of-code/tree/39f6be2ca2571ec82492acdb144ce303dbc9121c/concise/balanced)
precede the timing run. Each of the four daily datasets uses all 34 images.
The two Day 10 studies use the same Mech and Nim images as the all-day run.
[inputs.json](inputs.json) binds each program to its input and complete expected stdout.
The [base plan](plan.json) records the original cases, compiler, host objects, tools,
supervisor, system cache, configuration and source identities. The round count there
is the all-day total. Each recorded visit has its own plan and digest.

The [schedule builder](../balanced_study.py) independently reconstructs the 328 visits.
Each study freezes a digest of the ordered list of visit names and normalized plan hashes.
Only the run identifier is removed for that check. Each visit also has its own exact
plan hash including the run identifier. The collector checks each solver and its live
process path, takes the input and expected output from the private directory, checks
their digests, and requires exact stdout, empty stderr and successful exit. The
[reporter](../balanced_report.py) checks the schedule, every sample binding, order,
output digest, positive duration and completeness before recalculating the CSVs.
Hashes detect differences from committed records. They cannot establish by
themselves that a process actually ran.

### Raw record layout

Each NDJSON line contains the event, case hash, elapsed nanoseconds, stdout hash
and a digest binding them to the exact visit plan. An event records round, day,
window, ordinal within that round and program ID. The four warmup rounds have
negative numbers. The two windows each start a new process.

| Study | Visit order | Events per visit | Archived stream |
| --- | --- | ---: | --- |
| Four daily sets | [32 visits](daily/schedule.json) | 17,680 | [daily](daily/) has one file per pass from `00.ndjson` through `07.ndjson` |
| Earlier layouts | [200 visits](mazes/schedule.json) | 144 | [mazes/samples.ndjson](mazes/samples.ndjson) |
| Auditor layouts | [96 visits](extra/schedule.json) | 144 | [extra/samples.ndjson](extra/samples.ndjson) |

Concatenating the eight daily files in numeric order gives the original stream.
All files keep collection order. The CSVs include median times in nanoseconds,
the difference of the two medians in `saved_ns` (positive favors Mech), their
ratio, the median of within-round ratios and two-sided sign intervals.
`mech_first` and `peer_first` refer to the relative order of those two programs
even when additional peers ran in the same round. [passes.csv](passes.csv)
also reports each visit separately. The estimates use no cross-batch adjustment.

## Fresh replay on the original host

The private [input and peer package](../paired/README.md#reproduction) is required
for a new run. It contains the exact retained binaries and inputs. The public
archive contains neither those files nor other authors’ solution sources.
Use the original M1 environment, native arm64, macOS 26B131, matching compiler
toolchain and Python executable. Run third-party programs only on an approved
machine. The macOS profile denies network access, home directory reads and
writes except to `/dev/null`. It is less isolated than a dedicated machine.

Check out [Mech 097f77d577](https://github.com/mech-lang/mech/tree/097f77d577c2b1a92e3cd14e9a028cb6c023b95a)
in `MECH_SOURCE`. Set `FIXTURES` to the retained private package. Run the
following in the Advent repository. A changed build or environment that breaks
the manifest needs a separate study.

```sh
set -eu
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports" CARGO_NET_OFFLINE=true
(cd "$MECH_SOURCE" && cargo build --release --offline --locked --features cranelift_build --bin mech -j 5)
MECH="$MECH_SOURCE/target/release/mech"
work=$(mktemp -d /private/tmp/mech-balanced.XXXXXXXX)
python3 -B concise/check.py --mech "$MECH" --workspace "$MECH_SOURCE" --work "$work/build"
python3 -B day-10/verify-compact.py "$work/build/10-short/solver"
python3 -B concise/graph_cases.py --trees --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/balanced/graph-cases.txt
python3 -B concise/check_growth.py --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/balanced/growth.txt
python3 -B concise/check_anchors.py --squared --mech "$MECH" --workspace "$MECH_SOURCE" | cmp - concise/balanced/pairs.txt
python3 -B concise/parity.py "$work/build" --fixtures "$FIXTURES" --rounds 2048 --seed 2026121641
python3 -B concise/check_balanced_build.py "$MECH_SOURCE" "$work/build"
python3 -B concise/balanced_inputs.py "$work/build/trial" "$work/private"
cmp "$work/private/inputs.json" concise/balanced/inputs.json
python3 -B concise/balanced_study.py "$work/build/trial" "$work/private" "$work/trials"
bash concise/balanced_preflight.sh "$work/trials"
```

The private input generator independently recomputes expected answers.
Staging and reporting both enforce the fixed input and answer digest even
if the same faulty generator supplied both programs. The original Day 12
and half-turn answers agree. Both reserved cases change the answer. All
four pass the additional doorway check. The [separate C++ oracle](projections.txt)
used to check Day 10 takes one region at a time. Its source SHA-256 was
`04cebe59b5d0e2c1667808a6c5bf3dbb69d113658387007bf1ea0466d0e7f8b1`.
With this separately supplied trusted binary, use
`python3 -B concise/verify_projections.py --balanced "$work/private" "$ORACLE"`
to repeat the check on the 77 distinct layouts.

### Collection

```sh
python3 -B concise/balanced_collect.py "$work/trials"
python3 -B concise/balanced_report.py --replay --save "$work/trials"
python3 -B concise/balanced_report.py --replay "$work/trials"
```

A fresh replay uses a new nonce and accepts fresh measurements. It keeps
the entire daily stream in one file. The reporter refuses to write fresh
results inside the repository. Each collection opens a new stream exclusively.
Keep any interrupted directory separate.

### Checking work independently of time

The [capacity probe](../capacity_probe.py) inserts counters into temporary copies
of both library revisions. It isolates each two-factor region, counts non-goal
expansions including repeats, and counts restarts or growths. The one-slot
probe forces growth while preserving order. The probe binaries do not enter
the timing directories. Run this check separately after any performance run.

```sh
git -C "$MECH_SOURCE" show 5425a1e623b12153bd51f38e2dcc961c63c92406:src/stdlib/source/graph/search/product.mec > "$work/old.mec"
python3 -B concise/capacity_probe.py --prior "$work/old.mec" --workspace "$MECH_SOURCE" --mech "$MECH" --inputs "$work/private" | cmp - concise/balanced/capacity.csv
```

The published collector used [the preflight and schedules from 39f6be2](https://github.com/mech-lang/advent-of-code/tree/39f6be2ca2571ec82492acdb144ce303dbc9121c/concise).
The final verifier additionally pins the normalized schedule digests for new
run IDs. Both the private single stream and its archived split were checked.
