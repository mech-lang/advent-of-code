# Verification and replay on the M1

The tables and raw records here are public. The trial directories, puzzle inputs, answers, C, Go, Nim, Rust and Odin implementations and executables stay private. No executable or library from another submission is needed for offline verification. Commands start at the Advent checkout root. Use Python 3.14.6. The timing and code-generation commands require the original toolchain and private inputs.

## Offline verification

```sh
P="$PWD/concise/host-replay"
Q="$PWD/concise/coordinate-maps"
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/test_replay.py"
python3 -B "$P/daily_panel.py"
python3 -B "$P/compare.py" ascii check "$P/ascii"
python3 -B "$P/compare.py" schedule check "$P/schedule"
python3 -B "$P/position.py"
python3 -B "$P/diagnostics.py"
(cd "$Q" && shasum -a 256 -c SHA256SUMS)
python3 -B "$Q/panel.py"
python3 -B "$Q/prior_mazes.py"
python3 -B "$Q/diagnostics.py"
python3 -B "$Q/test_panel.py"
```

The daily verifier reconstitutes each visit from the December plan, the four input manifests, the old compiler inventory and the pinned candidate inventory. It verifies the complete sequence, including each event's slot, input and answer bindings, case ID, duration, result digest, preflight and visit seal before it scores a sample. It requires a unique published run ID and compares the generated tables byte for byte. Changing a manifest and recomputing its own digest is insufficient. The included mutation tests cover both fields of all 136 daily cases. These records can detect accidental drift and substitutions. The hashes do not independently attest to a physical machine or prove that a trusted collector ran.

The scored daily and width sessions used the December 17 reviewer's driver with the new host builds substituted, fresh run IDs and the existing sandbox. The public readers use the existing Advent protocol and implement replay without the private driver. Given the reviewer's output directory for this same run, pass `--compare-review DIR` to daily_panel.py. It checks the raw stream and schedule, 1,408 visit results, 176 pooled comparisons, 352 order splits, the closest peers and all 96 window classifications.

## Private runs

Use new scratch directories. PRE is a December 17 build at `2b73aed8c4`, ASCII is `c0bdb34916`, and FINAL is `e7a33a7b76`. See [the build instructions](../coordinate-maps/README.md) and [CLI tests](../coordinate-maps/VERIFYING.md). TRIAL is the retained 34-image qualification directory with sealed collector, tools, aliases and peer applications. PRIVATE is the balanced study's private fixture directory. Run on macOS 26B131 with the pinned system cache and Python. Every preflight and timed peer runs in a separate macOS sandbox, with the same stdin route, stdout and stderr checks, process checks and timer. Only the supervisor writes the logs.

```sh
umask 077
ROOT=$(mktemp -d /private/tmp/host-replay.XXXXXXXX)
python3 -B "$P/daily_panel.py" --run "$ROOT/daily" --build "$FINAL" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$Q/prior_mazes.py" --stage "$ROOT/prior" "$FINAL" "$TRIAL" "$PRIVATE"
python3 -B "$Q/prior_mazes.py" --collect "$ROOT/prior"
python3 -B "$P/position.py" --stage "$ROOT/order" "$FINAL" "$TRIAL" "$PRIVATE"
python3 -B "$P/position.py" --collect "$ROOT/order"
python3 -B "$P/compare.py" ascii stage "$ROOT/ascii" --build "$ASCII" --before "$PRE" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$P/compare.py" ascii collect "$ROOT/ascii"
python3 -B "$P/compare.py" schedule stage "$ROOT/schedule" --build "$FINAL" --before "$PRE" --trial "$TRIAL" --private "$PRIVATE"
python3 -B "$P/compare.py" schedule collect "$ROOT/schedule"
```

The direct A/B panels use the same day-restricted schedule with the previous Mech executable included. Each panel has four inputs, four independently shuffled visits per input, four warmups and 64 scored rounds per visit. The directions in the CSV are relative to the updated Mech build. They preserve the 352-way adjustment for each two-sided, 95% sign interval. Changing the participant count changes the timing environment. Treat these panels separately from the 34-image daily run. For reproduction of the additional correctness tests supply the original December 17 review directory surrounded by the earlier audits it imports.

```sh
python3 -B "$P/audit_cases.py" "$REVIEW" "$FINAL" > "$ROOT/additional.txt"
cmp "$P/additional.txt" "$ROOT/additional.txt"
```

## Development measurements

These diagnostics use Mech images only. They do not alter any qualification score. EARLY_RUNTIME and FINAL_RUNTIME are the prebuilt host source directories for ASCII and FINAL. Each lives under the corresponding Cargo target directory at release/build/mech-*/out/thin-runtime. Its parent contains the host objects. Use a separate build directory per revision, Rust 1.98.0 for the projection check and nightly-2026-03-03 for the host toolchain. Keep the local compiler projects, including program.o. Run from a new scratch directory with all input paths absolute.

```sh
export PYTHONPATH="$PWD/concise"
cd "$ROOT"
RUSTUP_TOOLCHAIN=1.98.0 python3 -B "$P/lookup/probe.py" "$EARLY_RUNTIME/src/flow.rs"
./translate > traces.csv 2> projection-check.txt
python3 -B "$P/linker/relink.py" "$ASCII" "$ROOT/links" "$EARLY_RUNTIME/.." > variants.txt
python3 -B "$P/linker/trial.py" "$ROOT/links" "$PRIVATE/daily/original" base chains front both > linker.csv
mkdir -p dispatch/profile
ln -s "$ASCII" bytes
python3 -B "$P/dispatch/instrument.py" "$EARLY_RUNTIME/src/flow.rs"
python3 -B "$P/dispatch/edits.py" "$EARLY_RUNTIME"
python3 -B "$P/dispatch/host.py" "$EARLY_RUNTIME" base profile early reuse both
dispatch/links/profile/12-short/solver < "$PRIVATE/daily/original/input/12" > local-answer 2> trace.txt
cmp local-answer "$PRIVATE/daily/original/answers/12-short"
python3 -B "$P/dispatch/pilot.py" "$ROOT/dispatch/pilot" "$ROOT/dispatch/links" "$TRIAL" "$PRIVATE" 12 base early reuse both
python3 -B "$P/startup/build.py" "$FINAL_RUNTIME" "$FINAL" "$ROOT/size" > builds.txt
python3 -B "$P/linker/trial.py" "$ROOT/size/links" "$PRIVATE/daily/original" base s z 3 > size.csv
python3 -B "$P/startup/main_cost.py" "$ROOT/size/links/instrumented" "$PRIVATE/daily/original" > main.csv
```

The lookup check extracts both projection paths from the real host and randomizes no parameters. It times batches with two warmups, 16 scored rounds, alternating order and identical output buffers. The dispatch pilot runs the qualification meter on four pre-release edits in 128 measured rounds per input, in addition to four warmups, and uses a 24-way interval family. The final compiler hoists the range calculation and adds checked arithmetic. Instrumented programs are excluded from scored results.

The standalone linker and size probes time Python process creation through communicate, including I/O, with four warmups and 256 launches per arm on the original inputs. They check stdout, stderr and exit status on every call. The launch-only probe records the image hash before invocation. It lacks the qualification meter's live PID and post-run image checks. Its timings cannot be substituted into the daily comparison. Compare only within a given probe. The main cost diagnostic has a different image with two clock reads and reports its internal duration after measuring. Its additional stderr output is required in that diagnostic alone.
