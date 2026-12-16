# Incomplete run, excluded from every comparison

The first invocation of the all-day schedule stopped during output on December 16, 2026. The collector raised `OSError: [Errno 28] No space left on device` in `collect.py` while printing a sample. The supervisor exited with status 120. The [retained prefix](interrupted.ndjson) has 97,811 complete records out of 139,536 required. Its SHA-256 is `06c649d4a550ecd1d6d25f46239092b8bae433c317326389019f675ac876eb20`. The verifier rejects it for missing data.

We preserved the incomplete stream, cleared stale build artifacts, and restarted with the identical [plan](plan.json) from the first warmup. The supervisor buffered the collector's stdout outside the timers until it could save the complete stream. No record from the interrupted attempt was used to fill in the new run. Since the plan and event identifiers are the same on both attempts, the separate stream digests distinguish them. The [offline audit](../../audit_pairs.py) verifies both digests and the rejection.

The collector used the same read-only network-disabled sandbox, executable hashes, case order, answers, timing boundaries and validation rules for both attempts. The machine was shared. Concurrent work and disk pressure may have influenced latencies.
