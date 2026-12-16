# Day 12

[Part 1](part1.mec) prints the minimum number of steps from any west entrance
to any east exit after eight recursive expansions.

Each room is represented by shortest distances between its reachable
boundary doorways. At the next level, the solver reuses those distances
for every copy of a room and adds one step where two adjacent doorways
line up. It then measures the new boundary distances. This preserves the
shortest paths through each room and avoids allocating the full grid.

## Build and run

From the Advent repository root, set `MECH_ROOT` to the v0.4 compiler
checkout with a release build of Mech. This version uses the Advent v0.4 compiler
updates for chained set unions and dynamic string slices, based on
revision `730c6b3ff9`.

```sh
mkdir -p target/day-12
RUSTUP_TOOLCHAIN=1.98.0 "$MECH_ROOT/target/release/mech" build --offline \
  --backend cranelift --host thin --profile release --workspace-root "$MECH_ROOT" \
  --config day-12/run.mcfg --out target/day-12/part1 day-12/part1.mec
target/day-12/part1 < day-12/example.txt
```

The [published example](example.txt) prints `19472200`. Redirect your
puzzle input to the same executable to solve your own schematic. The
[capability policy](run.mcfg) grants stdin and stdout and sets the runtime
budgets to unlimited.

## Reuse paths after checking the graph

[The faster program](fast.mec) reads the door offsets and checks whether a tree
connects each relevant group of openings. In a tree there is only one simple
path between two connected doors. Its length can change at each expansion, so
the program walks that path with the current child costs and checks that the
same pairs remain reachable. A cycle, incompatible offsets, split connections
or a topology change sends the calculation to the general weighted graph solver.

Use the build command above with `day-12/fast.mec` as the source and
`target/day-12/fast` as the output. The [paired comparison and tests](../benchmarks/post-advent/qualification/source-review/README.md)
include both compiler profiles and the off-center case.

## Indexed solver

[The indexed version](compact.mec) reads the actual position of each
door. At every level it keeps the reachable routes grouped by room type.
A child uses offsets into this list to copy only its own routes. Neighboring
doors connect only at equal offsets along a shared wall. At the top level,
zero-cost edges from a new vertex allow a single shortest-path search to
start at every west door. The least distance among the east doors is the
answer. A disconnected workshop prints `unreachable`.

The number of boundary connections can grow with the room layouts. This
version and the [reference](part1.mec) both support off-center openings.
The former center-only implementation failed a case with a 98,414-step
route. The old timings apply only to that version.

Use the same build command with `day-12/compact.mec` as the source and
`target/day-12/compact` as the output. The example prints `19472200`.
