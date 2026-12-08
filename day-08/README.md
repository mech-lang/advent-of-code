# Day 8 · Word Pass

[both.mec](both.mec) reads the seed, start, and length from stdin once. It
prints the Part 1 password, then the Part 2 password with the start shifted
by 100,000,000,000,000. The separate [Part 1](part1.mec) and [Part 2](part2.mec)
entries share [the same solver](password.mec).

From this directory, build with the Mech v0.4 integration compiler and
the Day 8 stdin and stdout grants.

```sh
mech build both.mec --backend cranelift --host thin --offline --config run.mcfg -o day8
./day8 < example.txt
```

```text
dceacbed
edebcaac
```

The [benchmark report](benchmarks/thin-aot-prefix.md) measures Part 1
from launch to exit and from preloaded raw text to a formatted answer.
The [benchmark directory](benchmarks) includes the raw timing samples
and the C reference.
