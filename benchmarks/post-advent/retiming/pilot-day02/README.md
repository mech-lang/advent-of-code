# Day 2 retiming development pilot

This preliminary dataset is a run of the new full-field collection workflow on December 20, 2026. It covers the original Day 2 input only. It is retained for inspection and must not be mixed into the qualified explorer timings.

The roster contains 352 historically timed submissions. The preparation pass rebuilt 71 submissions and retained the already qualified Mech executable. The remaining 280 need runtime, source, build, parser, or adapter recovery. The status table retains each submission.

The measurement pass admitted all 72 prepared programs. It used one discarded warmup and seven measured rounds, with randomized serial order across eligible program and window combinations. All 72 completed seven launch samples. Of those, 68 also completed seven resident samples; four could not establish equivalent resident input readiness. There are 1,120 sample rows including warmups and 1,312 individual process observations, with separate parts counted together at the sample boundary.

Output was checked against an independent Day 2 oracle using a strict numeric-output parser and a declared output order. The native reader from the latest release replay timed pipe delivery and stdout receipt. File-based entries used their regular-file launch path, with a FIFO readiness protocol for resident samples where supported. Program file hashes were checked before and after each observation. This pilot did not capture the running process image or all nested dependencies, so the collector has since been tightened to bind those records. It is not a substitute for a final, frozen survey run.

The files published here contain outcome metadata, durations, input and stdout digests, and sanitized executable/source file fingerprints. The private originals preserve the local paths and environment. Historical and full-field qualification results are unchanged.
