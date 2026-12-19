# Replay on Apple Silicon

## Public verification

From the Advent checkout with Python 3.14.6, run

```sh
set -eu
Q="$PWD/concise/word-index"
P="$Q/frame"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
ROOT=$(mktemp -d /private/tmp/mech-frame.XXXXXXXX)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/verify.py" > "$ROOT/comparison.csv"
cmp "$P/comparison.csv" "$ROOT/comparison.csv"
```

This verifies all four input and answer identities against the existing daily manifest, all 48 private check records, every arm's recorded source, host, object and executable fingerprints against the three build manifests, the visit seals, expected samples, positive durations and complete record count. It recomputes all three pairings. The hardware, inputs and submitted sources were already known during development.

## Rebuild

Use macOS on the M1, Rust 1.98.0 and the pinned nightly-2026-03-03 for the runtime with dependencies cached. Set NEW to the [compiler checkout](https://github.com/mech-lang/mech/commit/a9d25b9aafdddcc8ae124354e6d9269b99556900). The following commands reuse the variables above.

```sh
export CARGO_TARGET_DIR="$ROOT/target"
export RUSTUP_TOOLCHAIN=1.98.0 RUSTFLAGS="-D warnings -A unused-imports"
(cd "$NEW" && cargo build --release --offline --locked --features cranelift_build --bin mech -j1)
MECH="$CARGO_TARGET_DIR/release/mech"
python3 -B concise/check.py --work "$ROOT/frame" --mech "$MECH" --workspace "$NEW"
python3 -B "$P/permissions.py" "$NEW" "$CARGO_TARGET_DIR"
cp "$P/letters.mec" "$ROOT/"
for name in normal tight
do
  set --
  if test "$name" = tight; then set -- --native-compile-limits "$P/limits.json"; fi
  "$MECH" build --backend cranelift --host thin --keep-project --offline --workspace-root "$NEW" \
    --config "$PWD/day-01/run.mcfg" --out "$ROOT/$name" "$@" "$P/letters.mec"
done
python3 -B "$P/spill_test.py" "$ROOT" normal tight
```

To include the earlier build, use the same command to build the same program with the guard compiler and add the binary name to the end of the test command. The original [guard compiler build](../guards/REPLAY.md) used a diagnostic optimization setting for the compiler's GPU crate. The selected new release uses the ordinary release profile. The twelve application objects match between those two builds. Different checkout paths may change the compiler digest. Verify the rebuilt runtime and application identities before a timing replay.

## Private checks and development panel

Set AUDIT to the independent review files, PRIVATE to the retained experiment root, and TRIAL to the matching signed collector. Use the [earlier build recipes](../guards/REPLAY.md) for `$ROOT/bytes` and `$ROOT/guard`. The recorded manifest checks below are for the retained builds.

```sh
python3 -B -c 'from pathlib import Path; import audit_cases,sys; audit_cases.BUILD=audit_cases.pt.file_digest(Path(sys.argv[1])/"builds.json"); audit_cases.run(Path(sys.argv[2]),Path(sys.argv[3]))' "$P" "$AUDIT" "$ROOT/frame"
python3 -B -c 'from pathlib import Path; import private_checks,sys; private_checks.check(*map(Path,sys.argv[1:]))' "$ROOT/frame" "$PRIVATE/daily" "$P"
for pair in bytes:ordered guard:guards frame:frame
do
  cmp "$ROOT/${pair%:*}/builds.json" "$Q/${pair#*:}/builds.json"
done
python3 -B "$P/build_pilot.py" "$ROOT/comparison" "$ROOT" "$TRIAL" "$PRIVATE" 5 bytes guard frame
```

The collector uses the existing read-only macOS sandbox and validates exact stdout. The fresh pilot gets a new identifier. The quick console summary gives the two comparisons with the base. The published `verify.py` uses all three pairings and the larger family size. These commands do not run the 352-comparison field study.
