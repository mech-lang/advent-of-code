"""Exercise both input paths for every image on the new inputs before admitting any timings."""
import json
from pathlib import Path
import signal
import sys

# Run from within the staged, sandboxed trial with its sealed collector.
from collect import check_image, measure, shared_cache, start_meter, timeout
from protocol import WINDOWS, file_digest, require, seal


def main(pin):
    plan = json.loads(Path('plan.json').read_bytes())
    require(seal(plan) == pin and plan['dyld_uuid'] == shared_cache(), 'unapproved plan or system cache')
    require(plan['python'] == file_digest(sys.executable), 'another supervisor')
    for key, expected in plan['tools'].items():
        require(file_digest(key) == expected, 'collector changed')
    signal.signal(signal.SIGALRM, timeout)
    meter = start_meter()
    passed = True
    require(len(plan['cases']) == 34, 'incomplete program list')
    for key, case in sorted(plan['cases'].items()):
        root = Path.cwd() / key
        check_image(case, root / 'solver')
        for window in WINDOWS:
            record = dict(key=key, window=window, case=seal(case), plan=pin)
            try:
                _, output = measure(meter, window, root, case)
                record.update(output=output, ok=True)
            except (ValueError, RuntimeError, TimeoutError, OSError) as exc:
                record.update(ok=False, error=str(exc))
                passed = False
            print(json.dumps(record, separators=(',', ':')), flush=True)
    require(passed, 'unexpected output or failed process in preflight')


if __name__ == '__main__':
    main(sys.argv[1])
