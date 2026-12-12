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

## Rerun the recovered entries

Stage the files in [the recovery dependency list](recovery-dependencies.json) under the local `helpers/` directory. The list records the upstream Git blob for each helper. For the entries that use only part of a helper, assemble the listed declarations in the local file. Keep the helpers and third-party runtimes in scratch storage.

- Set `AOC_DAY1_EXTRA_RUST_LIBS` to a release dependency directory built with the runner's Rust 1.98.1 toolchain. The extra crates are itertools 0.15.0, tap 1.0.1, fxhash 0.2.1, rustc-hash 2.1.4, and aoc-parse 0.2.18. Keep `AOC_DAY1_RUST_LIBS` for the earlier Rust entries.
- Set `AOC_DAY1_GHC_PACKAGE_DB` to a local GHC 9.6.7 package database containing unordered-containers 0.2.20 and its dependencies. This run used base-orphans 0.9.2, os-string 2.0.2, and hashable 1.4.4.0.
- Set `AOC_DAY1_PYTHON_LIBS` to the installed NumPy 2.5.5 and pandas 3.1.2 wheels for CPython 3.14. Expose the locally staged binaries for GNU Bash 5.3.20, GNU dc 1.5.2, SWI-Prolog 11.0.2, PHP CLI 8.6.0, and [CBQN](https://github.com/dzaima/CBQN/tree/bce2dbafd8cc6c0e2197b2dc713e4bca37358141). The PHP build used `--disable-all --enable-cli --disable-cgi --disable-phpdbg --without-pear`. The CBQN build used `REPLXX=0 FFI=0`.
- For the Perl script that requires a newer interpreter, make Perl 5.44 available as `perl5.44` and set `AOC_DAY1_PERL_LIBS` to its local core module directories joined by colons. The remaining Perl entries use their existing interpreter selections.
- To run the Easylang entry, stage `easyw.js` and `easyw.wasm` in a directory and set `AOC_DAY1_EASYLANG_RUNTIME` to it. The local loader runs the published interpreter under Node and feeds the current fixture through stdin. [Easylang runtime](https://easylang.online/apps/) · [Local loader](easylang-runner.mjs)
- Set `AOC_DAY1_MECH_CONTROL` to the optimized thin AOT executable built from the combined Day 1 solution with its run configuration. The timing data records its executable digest. [Mech source](../../../day-01/both.mec) · [Run configuration](../../../day-01/run.mcfg) · [Compiler comparison](thin-aot-cpp.md)

The five APL entries use Dyalog constructs such as the key operator and native file functions. GNU APL 2.0 starts with shared variables disabled in the sandbox, then rejects those programs at the language level. The Dyalog download requires acceptance of its distribution terms. [Dyalog download and terms](https://dyalog.com/download-zone.htm)

## Regenerate the benchmark charts

```sh
python3 day1-distributions.py expanded-timings.json /tmp/day-01-report day1-language-colors.json
swift ../render-chart.swift /tmp/day-01-report/day-01-launch-time.svg \
    /tmp/day-01-report/day-01-peak-memory.svg /tmp/day-01-report/day-01-loc.svg
```

The charts use the benchmark site's colors for languages present there, GitHub Linguist colors for additional languages with a defined color, and distinct supplemental colors for the remaining languages. The charts share a language order and cover the timed variants. Each scale divides its values by the smallest value for that metric. Runtime and memory use medians. The LOC chart uses the nonblank source-line count. [Benchmark site](https://mech-lang.org/benchmarks/) · [Linguist color definitions](https://github.com/github-linguist/linguist/blob/main/lib/linguist/languages.yml)
