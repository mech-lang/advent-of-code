# Day 1 two-part scaling

The raw two-part Mech, Rust and Lua programs received identical input bytes, ranked the IDs once and printed both products. Each implementation ran in a fresh process for one warmup and 40 measured rounds per input and timing window. The harness shuffled input order and implementation order each round. [Raw samples and checked inputs](large-two-part.json) · [Raw Mech](../both.mec) · [Rust](../raw.rs) · [Lua](../raw.lua)

The executable and source hashes match the earlier Mech `db94eb1415` run. The harness gained explicit input-size options. Each generated ID occupies four bytes including the newline, so 120 and 500 distinct IDs give identical byte counts at fixed input size. Changing the number of distinct IDs also changes their frequencies. [Earlier measurements](startup-set-row.md) · [Timing harness](../benchmark_both.py)

## Process launch through exit

Timing starts before launching the child and ends on process exit. The Python subprocess implementation on this machine fed the input pipe in writes of up to 512 bytes. The stdin-response window used bulk writes. All seven programs used the same writer within each window. Subtracting the two windows therefore includes a difference in input delivery as well as startup and exit.

Times are medians in milliseconds. Parentheses divide each Mech median by the named raw reference. A multiple above 1 means Mech took longer.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | LuaJIT on ms | Mech JIT ms (× LuaJIT on) | LuaJIT off ms | Mech interp. ms (× LuaJIT off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100,000 | 120 | 8.796 | 7.204 (0.82×) | 9.269 (1.05×) | 37.900 | 20.445 (0.54×) | 127.996 | 24.034 (0.19×) |
| 100,000 | 500 | 13.300 | 7.339 (0.55×) | 9.460 (0.71×) | 57.241 | 20.648 (0.36×) | 427.761 | 23.936 (0.06×) |
| 1,000,000 | 120 | 60.104 | 42.551 (0.71×) | 46.752 (0.78×) | 384.659 | 60.802 (0.16×) | 1283.821 | 89.372 (0.07×) |
| 1,000,000 | 500 | 102.786 | 43.522 (0.42×) | 46.188 (0.45×) | 576.640 | 60.355 (0.10×) | 4282.460 | 88.636 (0.02×) |
| 2,012 (puzzle) | 500 | 3.404 | 3.453 (1.01×) | 5.230 (1.54×) | 4.708 | 16.117 (3.42×) | 12.149 | 16.640 (1.37×) |

## First stdin read through the second answer

Timing starts after the child consumes the first input byte. The parent sends the rest of stdin and EOF, then stops on the second newline-terminated answer. This includes pipe I/O. Mech JIT compiles before its first read. LuaJIT may compile loops while processing the input.

Times are medians in milliseconds. Parentheses divide each Mech median by the named raw reference. A multiple above 1 means Mech took longer.

| IDs | Distinct | Rust ms | Thin AOT ms (× Rust) | Managed AOT ms (× Rust) | LuaJIT on ms | Mech JIT ms (× LuaJIT on) | LuaJIT off ms | Mech interp. ms (× LuaJIT off) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100,000 | 120 | 3.401 | 1.839 (0.54×) | 2.539 (0.75×) | 32.343 | 2.898 (0.09×) | 122.592 | 5.367 (0.04×) |
| 100,000 | 500 | 7.891 | 1.976 (0.25×) | 2.721 (0.34×) | 51.670 | 3.118 (0.06×) | 422.116 | 5.469 (0.01×) |
| 1,000,000 | 120 | 35.512 | 17.708 (0.50×) | 20.631 (0.58×) | 360.727 | 24.155 (0.07×) | 1260.322 | 48.609 (0.04×) |
| 1,000,000 | 500 | 77.794 | 18.680 (0.24×) | 20.067 (0.26×) | 555.951 | 23.735 (0.04×) | 4259.398 | 47.898 (0.01×) |
| 2,012 (puzzle) | 500 | 0.250 | 0.162 (0.65×) | 0.877 (3.51×) | 1.535 | 0.888 (0.58×) | 8.942 | 0.853 (0.10×) |

## Effect of input size and distinct IDs

Each cell divides two medians from the same implementation and timing window. The first two columns hold distinct IDs fixed and increase input tenfold. The last two hold input size fixed and increase distinct IDs from 120 to 500 (4.17×).

| Window | Implementation | 1M / 100k at 120 distinct | 1M / 100k at 500 distinct | 500 / 120 distinct at 100k | 500 / 120 distinct at 1M |
| ---: | ---: | ---: | ---: | ---: | ---: |
| Launch | Rust | 6.83× | 7.73× | 1.51× | 1.71× |
| Launch | Thin AOT | 5.91× | 5.93× | 1.02× | 1.02× |
| Launch | Managed AOT | 5.04× | 4.88× | 1.02× | 0.99× |
| Launch | LuaJIT on | 10.15× | 10.07× | 1.51× | 1.50× |
| Launch | Mech JIT | 2.97× | 2.92× | 1.01× | 0.99× |
| Launch | LuaJIT off | 10.03× | 10.01× | 3.34× | 3.34× |
| Launch | Mech interpreter | 3.72× | 3.70× | 1.00× | 0.99× |
| Stdin to answer | Rust | 10.44× | 9.86× | 2.32× | 2.19× |
| Stdin to answer | Thin AOT | 9.63× | 9.45× | 1.07× | 1.05× |
| Stdin to answer | Managed AOT | 8.13× | 7.38× | 1.07× | 0.97× |
| Stdin to answer | LuaJIT on | 11.15× | 10.76× | 1.60× | 1.54× |
| Stdin to answer | Mech JIT | 8.34× | 7.61× | 1.08× | 0.98× |
| Stdin to answer | LuaJIT off | 10.28× | 10.09× | 3.44× | 3.38× |
| Stdin to answer | Mech interpreter | 9.06× | 8.76× | 1.02× | 0.99× |

The report checks every input size, distinct count, byte digest, both expected answers, all seven commands and every recorded timing value. Each timed process must print both expected lines. The puzzle control returned **208811148** and **36672000**. [Baseline verification](startup-set-row-diagnostics.json)

## Reproduce

Use the same release binaries as the earlier benchmark and set `BUILD` to their directory. [Build instructions](two-part-timings.md)

```sh
python3 -B day-01/benchmark_both.py --mech "$BUILD/mech" --jit "$BUILD/hosted_jit" \
  --managed "$BUILD/both" --thin "$BUILD/both-thin" --rust "$BUILD/rust-both" \
  --input day-01/input.txt --case 100000 120 --case 100000 500 \
  --case 1000000 120 --case 1000000 500 --rounds 40 --samples large-two-part.json
```

The raw Rust and Lua implementations scan the input once per distinct ID. On these consecutive-ID fixtures, thin AOT recognizes the equality-count comprehension and emits a single counting pass. These elapsed times include each implementation’s generated or handwritten algorithm.

The generated fixtures use consecutive three-digit IDs and a seeded, approximately uniform distribution. The puzzle row uses the original input and its observed frequencies.

## Input-pipe control

At one million IDs, the launch measurement includes enough input-pipe overhead to affect the comparison. A separate run changed only the maximum size of each write the parent offered to stdin, using the same binaries and the same captured two-line answers. Each program ran 24 times per setting in randomized adjacent pairs. The last column gives the median of the differences within pairs. [Control samples and procedure](large-input-transport.json)

| One million IDs, 500 distinct | 512-byte writes (ms) | 64 KiB writes (ms) | Paired saving (ms) |
| --- | ---: | ---: | ---: |
| Rust | 102.715 | 81.426 | 21.753 |
| Thin AOT | 43.490 | 22.206 | 21.283 |
| Mech JIT | 60.300 | 39.276 | 21.064 |

On 100,000 IDs at 500 distinct, the paired savings ranged from 2.04 to 2.23 ms. At 10 IDs the whole input fits in a single write under both policies.
