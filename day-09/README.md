# Day 9 circuit repair

[Compact](compact.mec) and [grid](grid.mec) store possible connections in four bits. [Map](map.mec) indexes those masks by coordinate. [Propagation](propagation.mec) uses sets of neighboring points. The [set-based solver](sets.mec) has an independent search. Separate [Part 1](part1.mec) and [Part 2](part2.mec) entries print one answer each.

Part 1 scores only the traces fixed by local deductions. Part 2 must produce one circuit. If deductions stall, the [shared search](circuit.mec) tries each possible pair of ports at an unresolved trace, returning to the last choice when a branch fails. Before scoring, it follows reciprocal edges back to the start and checks the number of traces against the original board.

## Verify the thin AOT programs

From the repository root, point `MECH_ROOT` at the [compiler checkout](https://github.com/mech-lang/mech/tree/8ed06da48bd24fc48f59160cb71000b6f9d68f2d) with a release build of Mech.

```sh
mkdir -p target/day-09
for name in compact grid map propagation sets part2; do
  "$MECH_ROOT/target/release/mech" build --offline --backend cranelift --host thin \
    --workspace-root "$MECH_ROOT" --config day-09/run.mcfg \
    --out "target/day-09/$name" "day-09/$name.mec" || exit 1
done
python3 day-09/verify-compact.py target/day-09/compact target/day-09/grid \
  target/day-09/map target/day-09/propagation target/day-09/sets
python3 day-09/verify-compact.py --part-two target/day-09/part2
```

The [test runner](verify-compact.py) checks 68 cases per executable. It enumerates all loops for five small layouts and uses them to test 60 partially hidden boards. If a board admits several solutions, the runner accepts any price from a compatible loop. The remaining eight cases cover two examples, the last legal edge, a failed first guess, a complete loop and three impossible boards.

The example prints `290521` and `662985`. The full puzzle prints `7966856582` and `8632973240`.
