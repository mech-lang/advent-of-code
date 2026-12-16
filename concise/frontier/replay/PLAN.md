# Confirmation plan for Day 10

We set this plan on December 16, 2026 after the [first comparison](../README.md). Its last development input had an unresolved result after startup. This is a separate, higher precision check of repeatability. We will keep the previous decision visible. We will run the schedule once, without tuning either executable or changing any inputs. A technical failure invalidates the affected collection and must be reported.

## Pre-collection correction

The [initial plan](https://github.com/mech-lang/advent-of-code/blob/c65080c3fa9ff4712e4eaaca351e7df56deada53/concise/frontier/replay/PLAN.md) was rejected before the first event. Its 16 measured rounds per block violated the [collector minimum](../../../benchmarks/post-advent/qualification/protocol.py#L92) of 32. It raised `ValueError: unbalanced trial` and recorded zero samples. We increased the rounds per block to 32, retained the same 32 blocks, input order, seeds, binaries and analysis, and added preflight of every plan. The corrected schedule was published before any observations.

## Frozen protocol

- Include every generated set from the previous study, four development sets and four previously held out. Keep all eight no matter how they perform. Both executables and both output contracts are pinned to the original plans.
- In each of 32 blocks, shuffle the eight sets. For each set and timing window run four warmups followed by 32 measured paired rounds with adjacent orders reversed. Use seed `2026121622`. The [schedule](schedule.json) pins 256 plans. The [driver](../../maze_replay.py) regenerates them using the pinned original challenge.
- Each window has 1,024 paired measurements. The primary result is the two-sided paired sign interval. Use a Bonferroni divisor of 112, covering the counts from the 52 layout comparisons, 44 all-day comparisons and 16 confirmations. This choice makes the confirmation stricter. Earlier intervals retain their original corrections.
- A clear win requires an upper endpoint below 1. An interval including 1 is unresolved. Report two sensitivity checks using the geometric means of adjacent reversed rounds and the medians of the 32 blocks. Do not substitute either for the primary calculation.
- Keep the original challenge, the 12-day study and this confirmation separate. This second look cannot turn the eight known inputs into new holdouts.
