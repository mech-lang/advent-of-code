# Short text operations on M1

Use the [published Day 7 build](../bounds/builds.json) as the baseline. This is an exploratory development comparison. No compiler, library, solver or published score is changed.

First, profile the instrumented copy separately. Sample only column extraction, distinct key construction, matrix operations and I/O boundaries. Retain 128 observations after four warmups for each of four familiar inputs. The intervals include probes and gaps can contain multiple calls.

Then compare the following four runtime objects using the identical program object and host profile. Recompile the control, checking for a byte-identical image. Keep the original count of cache slots, probe bounds, fallback for long keys, dimension checks, final sort and equality checks.

* **base** uses the shipped runtime.
* **compact** writes a candidate word to the next position, then advances only on a cache miss. A duplicate reuses the same position on the next iteration. The buffer is truncated before sorting.
* **slots** complements the key so an all-zero slot is vacant. Packed string lengths never exceed seven bytes. A valid complemented key cannot be zero. The ordinal remains zero-based.
* **both** uses both changes together.

Check all four programs against all four expected outputs before timing. Collect every launch and resident observation with the [existing paired development runner](../dispatch/tools/build_pilot.py). Use the original seeds, four warmups and 1,024 scored rounds per dataset. Compare each experimental build to base using the same simultaneous paired sign intervals across 24 comparisons. Report all 32,896 executions. A clear improvement requires an upper bound below 1. A lower bound above 1 is a regression.

Consider an individual change for promotion only if it benefits resident execution across all four inputs without a clear regression. Require independent correctness cases including long strings, collisions and duplicates, and tests on unrelated workloads before any production change. An interaction in the combined variant alone cannot justify a performance claim for either individual change.
