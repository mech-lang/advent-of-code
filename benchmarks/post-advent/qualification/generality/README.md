# Compiler transfer checks

These tests exercise seven small programs outside Advent of Code. They also
run the current [Day 12 solver](../../../../day-12/compact.mec) on the published
example, a traversable workshop with off-center doors and a disconnected one.
Every case requires the exact stdout bytes, an empty stderr and exit status zero.

| Program | Reference calculation |
| --- | --- |
| [Coordinate pairs](pairs.mec) | Python set cardinality and a reverse lookup on the original sequence, including duplicates and both unsigned extremes |
| [Packed flags](bitmap.mec) | Direct indexed reads with repeated positions and both endpoints |
| [Sensor readings](readings.mec) | Count differences between samples spaced three observations apart |
| [Message network](network.mec) | Independent breadth-first search over undirected links with cycles, duplicates, separate components and sparse labels |
| [Fitted group means](categories.mec) | Direct arithmetic averages for a least-squares model with a categorical predictor |
| [Node potentials](flows.mec) | Known signed potential differences over connected graphs with repeated observations |
| [Weighted routes](routes.mec) | Heap-based Dijkstra with zero weights, parallel edges and disconnected vertices |

## Reproduce

Run from the Advent repository root with `MECH_ROOT` set to the v0.4
compiler checkout. Each profile uses a different directory for the retained
programs. Save a copy of each compiler before building the other one.

```sh
export RUSTUP_TOOLCHAIN=1.98.0
export RUSTFLAGS="-D warnings -A unused-imports"
BASE=$(mktemp -d)
T=benchmarks/post-advent/qualification/generality
for PROFILE in standard thin-general-indexed-v2; do
  FEATURES=cranelift_build
  if [ "$PROFILE" = thin-general-indexed-v2 ]; then
    FEATURES=cranelift_build,thin-general
  fi
  (cd "$MECH_ROOT" && cargo build --release --offline --locked --features "$FEATURES" --bin mech -j 4) || exit 1
  cp "$MECH_ROOT/target/release/mech" "$BASE/mech-$PROFILE"
  python3 -B "$T/run.py" "$BASE/mech-$PROFILE" "$MECH_ROOT" "$PWD" "$BASE/$PROFILE" "$PROFILE" || exit 1
done
```

For a release build on Apple Silicon, add `--hosts PATH` to the Python
command. Use the compiler build's `target/release/build/mech-*/out` directory
with its ten active host objects. [The relinker](relink.py) checks the linked
host hash separately from the application object and requires the full binary
to reproduce byte for byte. Use a matching Apple toolchain.

[The oracles](verify.py) generate 32 inputs per program. To rerun them on
existing images, use `python3 -B "$T/verify.py" "$BASE/standard"`. The comparisons
cover specific shapes and sizes. A profile changes several passes at once.

The off-center check has one open row above the center in each five-cell
tile. With nine levels of three tiles across, a horizontal path has
`5 * 3^9 - 1 = 98414` steps. Earlier versions incorrectly printed
`unreachable` for this layout. The blocked case is a separate negative control.

## How to interpret the profiles

The standard and restricted builds both omit the old square counter,
period finder and rectangle shortcut. The restricted build omits several
other optimizations, including sparse indicator matrices and graph indexing.
A speed difference between profiles measures the combined effect of those
passes. Inspect the retained program objects before attributing a difference
to any one pass. These tests are for standalone Cranelift builds. The separate
`mech run` interpreter currently rejects the formatted output comprehension in
`pairs.mec` with `UnsupportedControlLayout` on both the older and current CLI.
