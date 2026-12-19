# Choosing a local frame after linking on Apple M1

The [release compiler](https://github.com/mech-lang/mech/commit/a9d25b9aafdddcc8ae124354e6d9269b99556900) changed just one of the twelve Advent executables, Day 5. All twelve Mech sources, application objects and line counts exactly match [the comparison-proof build](../guards/builds.json). The Day 7 executable is byte-identical too. Applying the allocator unconditionally had cost Day 7 [8.2–8.6%](../guards/README.md) in resident time.

This development test compares **three Mech builds**. It leaves the [scored field](../startup/README.md) at 334 wins, 18 inconclusive and zero losses out of 352. A new field replay will be necessary to assess the C comparisons.

## Day 5 tradeoff

The table gives the median paired time difference in microseconds. Negative means faster. `base` is the [ordered-index build](../ordered/builds.json), `guard` adds the [check reuse proof](../guards/README.md), and `frame` adds link-time selection. The first two columns of numbers measure both changes together. The last two isolate the host decision.

| Known input | Launch vs base | Resident vs base | Launch vs guard | Resident vs guard |
|---|---:|---:|---:|---:|
| Original | −23.81 | −2.40 | −27.40 | +3.90 |
| Changed | −24.67 | −2.02 | −22.56 | +4.04 |
| Reserved A | −25.96 | −1.94 | −24.10 | +3.88 |
| Reserved B | −20.25 | −2.37 | −23.23 | +3.54 |

[All 24 ratios and intervals](comparison.csv) use 1,024 paired rounds per input and window with the same sign interval procedure corrected over the 24 development comparisons. The archived warmups are excluded from the estimates. Both changes together improved both windows on all four inputs. The new frame alone traded approximately 2.1–2.4% resident time for 0.9–1.1% in launch time. We retained the launch gain since the [prior field result](../startup/by-order.csv) had the narrowest margin in that window. These estimates use both launch orders together. They cannot prove a win in either order against another program.

## Decision and costs

The prebuilt Darwin host for stack-sized, queued output programs can reuse the short host's 16 KiB stdin prefix and 64 KiB invocation-local word allocator. The compiler first checks the stdin grant, entry, slot class, output capacity and native resource settings. It then inspects the final Mach-O segment permissions, accounting for the dynamic linker sealing read-only segments. If it still needs global writable storage, the compiler relinks with the existing process arena. That path incurs **an extra link** at build time. The probe runs no application code, sees no input, and has no benchmark identifier, symbol list or measured-time threshold. Larger inputs spill to owned storage. The selected host digest is kept with the program object digest.

[Source accounting](lines.tsv) relative to the check-reuse commit includes 30 lines for the independent image test within `link_thin.rs`. Build and linker code add 62 lines and remove 11, the runtime template adds 4 and removes 2, and dependency metadata adds 4 and removes 1. There are no Mech program or standard library edits. The compiler reuses the existing Cranelift object reader. The optional host object increases compiler package size.

## Checks

- [736 suite cases](checks.txt), [811 reviewer checks](additional.txt), [48 exact private replays](private.csv). The suites may overlap.
- [Three independent C executables and truncated images](permissions.txt) exercise the actual image predicate. The phase used the production function and its test with the release dependencies. It did not build the full Cargo test suite.
- [Unrelated Mech text replacements](letters.mec) used the frame with ordinary limits and the previous host at a [reduced stack budget](limits.json). The [22 cases on each of three builds](spill.txt) cover oversized stdin, buffer boundaries, multibyte graphemes, CRLF and malformed UTF-8.
- [Build identities](builds.json) · [Image differences](layout.txt) · [All 24,672 process observations](samples.ndjson.gz) · [Replay](REPLAY.md)
