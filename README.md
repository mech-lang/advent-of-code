# Advent of Code in Mech

The `2026` branch contains this year's solutions. Start future years from `main`.

## Day 1

Count the occurrences of each integer, sort the counts from highest to lowest,
and multiply the three highest counts. The list must contain at least three
distinct integers.

- [Raw Mech](day-01/raw.mec) finds the distinct keys and counts the matching entries with a comprehension.
- [Library solution](day-01/library.mec) uses `map/histogram` and `sequence/sort-indices`.

Both programs read all of stdin through EOF and split the text into lines. Use
one canonical decimal integer per line, such as `-4` or `9`. The lines are the
histogram keys.

### Build

Build the Mech CLI from `integration/v0.4` with `cranelift_build`. The tested
revision is `b195551e263a777df5dc8d37855427d0b9000d54`. The `RUSTFLAGS` override
below allows an unused import in vendored Cranelift on Apple Silicon.

```sh
CARGO_PROFILE_DEV_DEBUG=0 RUSTFLAGS='-D warnings -A unused-imports' \
  cargo +1.98.0 build --locked --bin mech --features cranelift_build
```

From this Advent of Code repository, set `MECH_SOURCE` to that checkout and
build both executables.

```sh
MECH_SOURCE=/absolute/path/to/mech
mkdir -p target/day-01
for solution in raw library; do
  RUSTUP_TOOLCHAIN=1.98.0 CARGO_PROFILE_DEV_DEBUG=0 \
    "$MECH_SOURCE/target/debug/mech" build --no-config --backend cranelift \
    --profile debug --workspace-root "$MECH_SOURCE" \
    --out "target/day-01/$solution" "day-01/$solution.mec"
done
```

### Run

The [launch policy](day-01/launch.json) grants `cli/stdin/text` read access and
`cli/stdout/line` write access. It sets execution and library work budgets to
`u64::MAX`, the native unlimited setting.

```sh
target/day-01/raw day-01/launch.json - -- < day-01/example.txt
target/day-01/library day-01/launch.json - -- < day-01/example.txt
```

Both print `24` for the sample (`4 × 3 × 2`). Redirect `day-01/input.txt` to run
the same executables with your own list. Git ignores `input.txt`.
