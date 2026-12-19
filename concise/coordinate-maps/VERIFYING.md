The Day 10 compiler commits are 2b73aed8c4 (before), 1dac9891ed (packed maps), and e7a33a7b76 (final scheduling build). The pinned before and after images supply the direct controls. The third image ran its own 56 visits because its dispatch helper also changed. Each collection includes every warmup. No pass was dropped. The before, after and release folders each include the check log that binds the compiler build to its solver configurations.

For the CLI tests, the published builds use the standard compiler plus cranelift_build. The canonical test crate normally requires the full compiler. To exercise the same standard CLI against those checks, build the test crate separately as in cli-tests.sh. Set CARGO_TARGET_DIR to the directory with the pinned release CLI and its dependencies. Run from a scratch directory.

```sh
export RUSTUP_TOOLCHAIN=1.98.0
bash "$ADVENT/concise/coordinate-maps/cli-tests.sh" "$MECH"
./test-cli --ignored --test-threads=1 \
  public_thin_host_projects_ascii_byte_rows public_thin_host_fuses_private_joined_ascii_text \
  public_thin_host_checks_coordinate_bitmap_boundaries public_thin_host_indexes_and_replaces_scalar_coordinate_maps \
  public_thin_host_ranks_partial_word_maps public_thin_host_replaces_coordinate_map_sets \
  public_thin_host_partitions_pure_record_broadcasts public_thin_host_flushes_each_private_batch_of_records
```

The standalone flags apply only to the test driver. They do not alter the compiler, program objects, or linked runtime. The timing comparisons were run separately. The ordinary full-feature test build can instead use the repository's Cargo integration test.

## Candidate checks

The final binary passed the [same 101 layout checks](release/validation.txt), the exhaustive small cases and 235 reversible automata against an independent breadth-first search at both normal and small capacities. The [eight CLI tests](release/queue-tests.txt) exercise scalar and coordinate maps, replacement, ASCII boundaries, output and parallel ranges.

The final binary repeated the 24 generated checks from the first map build. The answer digests agree in [both](extra.csv) [runs](release/extra.csv). A second namespace generated after the final compiler build added 24 [new local cases](release/additional-layouts.csv). Both executables passed the separate C++ oracle checks. The reviewer did not control these seeds. To reconstruct the second set, use the command in the README with the final solver in place of POST and seed `1034fd4b8d7395ef65a12668f0a92bf3`.
