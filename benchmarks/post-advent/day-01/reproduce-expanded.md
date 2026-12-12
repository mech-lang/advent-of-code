# Reproducing the Day 1 study

The frozen inventory has a permalink, a SHA-256 digest and a collection status for each archived comment or source file. The expanded timing file records the fixture hashes, the adapters used, the outputs checked and every sample retained. The submission ledger gives an outcome for every tagged implementation and lists verified single parts separately. The source cache is local to the collection workspace.

## Regenerate the tables and charts

From this directory, use the published inventory and samples.

```sh
python3 report-expanded.py --timings expanded-timings.json --out /tmp/day-01-report
```

The counts use explicit tags on top-level comments. A post can contribute multiple independently written implementations. The shared review ledger associates each implementation with its files and author replies. Keep `submission_reviews.py` and `submission-reviews.json` one directory above the Day 1 scripts.

## Rerun the programs

1. Copy the collector, runner, and `recovery_adapters.py` to a scratch directory with the frozen `archive-tree.json`, `archive-post.json`, and `source-fetch.json` from the local source cache. Run `python3 collect-expanded.py` to reconstruct `sources/`. Copy recovered files from the private cache or their recorded upstream locations. Match the file hashes against the inventory.
2. Place the normalized public example and your Day 1 puzzle input in `execution/example.txt` and `execution/puzzle.txt`. Use one decimal ID per line. The summary files include fixture hashes.
3. Make the available compilers and interpreters accessible to the runner. For Rust, put the toolchain's `bin` directory on PATH when Rustup's home-directory shims are unavailable to the subprocess. Set `AOC_DAY1_GHC` and `AOC_DAY1_NIM` to the actual compiler binaries. This run used GHC 9.6.7, Nim 2.4.2, Go 1.27.5, and .NET SDK 10.0.405. The extended comparisons also used Ruby 3.4.13, Temurin 25, PowerShell 7.7.1, OCaml 5.5.2, Babashka 1.13.231, Uiua 0.19.1, Zig 0.17.1, Xcode Swift, the December 2026 Odin build, Elixir 1.20.5 with OTP 29, Kotlin 2.5, SBCL 2.6.11, R 4.6.2, and DuckDB 2.0.1. The recovery pass also included additional portable compilers and interpreters. The per-variant ledger records the adapter used for each program. Set `AOC_DAY1_DOTNET` to the SDK's `dotnet` executable for the C# and F# submissions. On macOS, use the compiler binaries and SDK from the same Xcode toolchain. The local helper directory contains the posted helpers used by individual adapters and the optional Mech control.
4. For the Rust entrants with library dependencies, build compatible optimized rlibs for `itertools` 0.14.0, `anyhow` 1.0.105 and their dependencies. Set `AOC_DAY1_RUST_LIBS` to their directory. For relocated runtimes, set the usual toolchain environment variables such as `JAVA_HOME`, `OCAMLLIB`, `R_HOME`, and `ERL_ROOTDIR`. The Elixir runs set `ERL_FLAGS="+S 2:2 +A 2"` to fix the number of scheduler and async threads.
5. Run `python3 benchmark-expanded.py --suffix=-new` inside a process sandbox with network access disabled and access limited to the scratch directory and required runtimes. Review the adapter and validation results in `execution/expanded-timings-new.json`.
6. Pass that file to `report-expanded.py --timings` to regenerate the report for the new run.

The measurement includes one process launch per submitted program or one per separately launched part. Output verification and ahead-of-time builds run outside that window. Source loading and any runtime compilation stay inside it. Every timed run checks both puzzle answers before retaining its sample.

The archived programs and fixture contents stay in the private scratch directory. The published report contains source links, hashes, and measurements. It filters diagnostic text that may quote a submission.

The runner measures peak resident set size with `wait4` in a separate pass using identical inputs and validation. Use `--memory-rounds` to set the number of peak RSS samples per fixture. For multiple sequential programs, the runner retains the largest invocation peak. The CSV files report bytes and the Markdown table reports MiB.
