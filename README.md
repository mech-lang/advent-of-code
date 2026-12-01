# Advent of Code in Mech

The `2026` branch contains this year's solutions. Start future years from `main`.

## Day 1

Count the occurrences of each integer, sort the counts from highest to lowest,
and multiply the three highest counts. The list must contain at least three
distinct integers.

- [Raw Mech](day-01/raw.mec) finds the distinct keys and counts the matching entries for each key with comprehensions.
- [Library solution](day-01/library.mec) uses `map/histogram` and `sequence/sort-indices`.

Both versions use exact decimal strings as keys because `map/histogram` takes a
String matrix on this branch.

### Run

Build Mech from `integration/v0.4`. These solutions were verified at commit
`b195551e263a777df5dc8d37855427d0b9000d54`. Build the CLI from that checkout.

```sh
cargo +1.98.0 build --locked --bin mech --features i64
```

Put that checkout's `target/debug` directory first on `PATH`. Run both
solutions from the Advent of Code repository.

```sh
test -e day-01/input.mec || cp day-01/example.mec day-01/input.mec
mech run day-01/raw.mec
mech run day-01/library.mec
```

Both print `24` for the sample (`4 × 3 × 2`). For a different list, edit
`day-01/input.mec` and use `i64` literals, such as `-4i64`. Git ignores this
file.

Mech's resident runtime enforces a comparison-work limit. A stress test with
1,000 entries and 120 distinct values exceeded that limit on this revision.
