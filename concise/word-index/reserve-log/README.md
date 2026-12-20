# Reserve space for Advent observations before launch

The [December 20 attempt](../precision/README.md) failed on the eighth panel. Disk space had been checked before launch, but the collector could no longer extend the log partway through. A free-space check alone gives the collector no claim to those blocks.

[reserve.py](reserve.py) uses macOS `F_PREALLOCATE` with `F_ALLOCATEALL` on both files that receive the child processes' stdout. It checks the bytes allocated, filesystem block accounting, file position and logical size. Both allocations must succeed before the first preflight process. The files start logically empty. Each child still writes directly to its inherited file descriptor under the same sandbox, with the same verifier, record format, hashes and timing windows. No work was added to either timer.

The reservation is computed from every scheduled event's encoded length, including all warmups, three 64-character digests and a 20-digit unsigned nanosecond count. The preflight budget covers successful records with extra space for diagnostics. A preflight with an unusually long error can exceed that separate allowance. Archiving, reports and later publication require additional space. The primary raw file stays in place through archive creation and verification. Any interruption or failed report still invalidates that panel. Storage reservation does not prevent hardware failure, quota changes, process termination or concurrent activity.

## Evidence

[All 11 tests passed](tests.txt) on the M1. The inherited stdout test wrote all 565,760 saved observations of [panel 1](../precision/p01/results) through 32 child processes. The filesystem backed 142,307,328 bytes throughout. The 134,655,271 actual bytes matched the original SHA-256. A separate archived-data test exercised the parent driver with recorded child stdout and required all four generated tables to match byte for byte. Other tests forced short, unbacked and failed allocations, a partial write, an archive failure and an attempted overwrite. [layout.c](layout.c) checks the constants and structure layout against the local SDK.

No new solver times were collected. No compiler, runtime, library or Advent source changed. These tests neither fill the missing events nor alter the last complete score.

## Reproduce

Run from the Advent root on macOS with Python 3.14.6 and the system C compiler. Allow about 350 MiB free in `/private/tmp` for the archived logs and temporary files.

~~~sh
set -eu
Q="$PWD/concise/word-index"
export PYTHONPATH="$Q/host:$Q:$PWD/concise:$PWD/concise/host-replay:$Q/startup:$Q/ordered"
(cd "$Q/reserve-log" && shasum -a 256 -c SHA256SUMS)
python3 -B "$Q/reserve-log/test_reserve.py" -v
~~~

A future experiment can call `reserve.collect(work, replay)` after the study verifies the new schedule, prior inventories and own pinned inputs. Use a fresh private work directory for each panel. The driver rejects pre-existing output. Keep each plan, every error, every partial observation and the full raw archive. Release the plain scratch copy only after confirming the archive and verification results.
