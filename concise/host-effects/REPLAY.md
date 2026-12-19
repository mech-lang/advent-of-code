# Repeat the Day 8 host comparison on a second Mac

This is a separate experiment on another Apple Silicon machine. Keep the results by machine and preserve the [M1 plan](https://github.com/mech-lang/advent-of-code/blob/c4ab780f3387386121e5082619c9a16dc2c76ee9/concise/host-effects/PLAN.md). Only the worker profile, a reviewer-issued challenge and the measured durations can vary. Keep the same five executables, four inputs and answers, collector, window schedules, analysis, control tolerance and all observations. No recompilation is needed.

## Verify the public M1 results

In the full Advent checkout, run these commands from the repository root. They check the archived results offline without executing any of the solvers. This step uses data outside the small private kit.

```sh
python3 -B concise/test_host_effects.py
python3 -B concise/test_host_return.py
python3 -B concise/host_report.py
```

The reporter validates the fixed schedule, preflight records and all 16 compressed passes. It checks a SHA-256 digest of the concatenated uncompressed records together with the canonical JSON manifest digests and the exact run ID and preflight file digests, then compares all five generated tables byte for byte.

## Prepare a second machine

The private kit contains the retained binaries, reader, fixtures and required public files. Treat it like the original private input. Keep the complete kit and trial directory off GitHub. It requires a Mac capable of running the signed arm64 images and the read-only macOS sandbox. Use a native Python 3.14 installation outside the home folder, as on the M1. Reserve 2 GB of scratch space and about an hour of quiet machine time. Record the machine label, Python version, power settings and any competing workloads in the session notes. Use an empty working directory and the same Python throughout.

First compare the SHA-256 of the ZIP with the digest supplied separately by its owner. After verifying the ZIP, check the extracted files and inspect the worker profile. If the OS refuses to execute an image, stop and retain the failure.

```sh
umask 077
shasum -a 256 Day8-replay-private.zip
unzip -q Day8-replay-private.zip
cd Day8-replay
shasum -a 256 -c SHA256SUMS
unset PYTHONPATH
python3 --version
python3 -B concise/host_study.py --identify
```

Have an independent reviewer record the second machine's profile and the 64-character digest on the last line. The profile includes CPU, model, OS build, dynamic loader cache UUID and the Python executable digest. It can be identical across two machines, so have the reviewer independently confirm which physical machine is in use. The reviewer should generate a fresh challenge with `python3 -c 'import secrets; print(secrets.token_hex(16))'` and save it and the worker digest **before** staging. Use the values they provide for the two variables below. A challenge detects accidental reuse and cannot by itself certify execution.

```sh
set -eu
printf 'Approved worker SHA-256 > '
read -r WORKER
printf 'Fresh 32-character challenge > '
read -r CHALLENGE
WORK=$(mktemp -d /private/tmp/day8-host.XXXXXXXX)
echo "$WORK"
python3 -B concise/host_transfer.py prepare payload "$WORK/trial" \
  --worker-pin "$WORKER" --challenge "$CHALLENGE"
python3 -B concise/host_transfer.py execute "$WORK/trial" \
  --worker-pin "$WORKER" --challenge "$CHALLENGE" > "$WORK/session.log" 2>&1
tail -6 "$WORK/session.log"
```

The collector checks the worker and each visit, then launches under the read-only sandbox with networking disabled. It checks the running process image, the exact stdout, empty stderr, exit status and image identity before and after. It records 288 preflights first, then 1,152 visits. A complete run includes 1,198,080 processes in the timing stream, counting the 18,432 warmups. Each process starts fresh. The resident interval starts when sending the remaining input after consumption of the readiness byte. The launch interval includes creation through wait for exit.

Keep failed sessions and report the reason. Never repeat a run because of the measured outcome. If interrupted, preserve the trial and obtain a new challenge before restarting.

## Return and verify the evidence

Save the final `Verified` digest and the `Evidence` ZIP digest separately with the reviewer. Only `$WORK/trial/evidence.zip` is intended for return. It contains the two manifests, run ID, preflights, raw samples, five tables and verification digest. It omits all private fixtures, expected output text, binaries and solver directories.

Use a trusted public checkout for verification. Obtain the ZIP and seal digests separately from the reviewer, together with the original worker pin and unused challenge. Use one persistent ledger per review team, outside the returned data. Keep this ledger across sessions. Use this check even when testing on a Mac with the original worker profile.

```sh
python3 -B concise/host_return.py evidence.zip \
  --worker-pin "$WORKER" --challenge "$CHALLENGE" \
  --zip-sha256 "$ZIP_DIGEST" --seal "$SEAL" \
  --ledger "$HOME/.local/share/mech/day8-reviewed"
```

The checker verifies the ZIP digest before unpacking its fixed list of 11 data files. It recalculates every event and all five tables, verifies both copies of the seal and records a single acceptance for this challenge. A failed check leaves the challenge available for inspection. A ledger detects reuse only within its own history. The reviewer still needs to confirm challenge issuance and physical machine identity.

The lower-level `host_report.py --replay DIR --worker-pin "$WORKER" --challenge "$CHALLENGE"` requires all tables and the seal. Use `--raw` explicitly when diagnosing incomplete exports. That mode cannot accept a returned session. Keep results by worker and session separate.

## Rebuild the private payload

Only the original custodian needs this step. Use the prior staged timing-window trial and the four verified builds generated by `concise/host_variants.py`. The packer copies distinct pinned blobs into a new directory. Each blob's filename is its SHA-256 digest.

```sh
python3 -B concise/host_transfer.py pack "$WORK/payload" "$WINDOW_TRIAL" "$HOST_BUILDS"
```
