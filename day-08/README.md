# Day 8 · Word Pass

The compact and adaptive solvers each read the seed, start, and length from
stdin and print both passwords. Part 2 adds 100,000,000,000,000 to the start.
[Compact solver](compact.mec) · [Adaptive solver](both.mec)

The compact solver parses the two numeric fields with a typed generator and
checks that both were present. The adaptive solver matches each optional
result from `number/parse-u64`. The separate Part 1 and Part 2 entries use the
adaptive algorithm. [Part 1](part1.mec) · [Part 2](part2.mec) · [Shared solver](password.mec)

Build from this directory with a Mech v0.4 integration compiler that supports
typed String generators and optional `number/parse-u64`. Use the supplied
stdin and stdout grants.

```sh
mech build both.mec --backend cranelift --host thin --offline --config run.mcfg -o day8
./day8 < example.txt
```

```text
dceacbed
edebcaac
```

The latest Part 1 timings measure launch to exit and preloaded raw text to a
formatted answer. They include independent confirmation runs against adaptive C.
[Benchmark report](benchmarks/thin-aot-line-publication.md) ·
[Earlier results and C reference](benchmarks) ·
[Interpreter and hosted JIT](benchmarks/hosted-runtime-optimization.md)
