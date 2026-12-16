"""Check retained log bytes and the test identities the original logs recorded."""
from hashlib import sha256
import json
import re


# These digests cover the original reports, independently of the timing streams.
LOGS = {
    'results': {
        'checks.txt': '76438f877269a8d484e5be92b1d663653dd1cadbfd171ec5d9a49f9605465e8d',
        'variants.txt': 'fb4f7a1f19be491e3d88c22f097d791c1b0ec11528933f433c385259cf72ceca',
    },
    'paired/initial': {'checks.txt': 'a7355d559fc21e217f4ea22d78e5360a57af1c85fbc03915ea141b540082913e'},
    'paired/first': {'checks.txt': 'a2edbe0ef6d37a627f15e05486259d0c1a4710c7b40ceb845580387c6cbac0e7'},
    'paired/second': {
        'checks.txt': '496648be9cb3a6977b1905c2dbbb248897b4f914fb56e186ab87b2f197a127ca',
        'compiler-tests.txt': 'd1c0cc88d497fb2c3c13a230e2cd2325e8786bc6d513f0327e01f9b34b7faca0',
        'microwave.txt': 'bab703fb5b2b02fdef0b28755d1733559bfcf442aa1554f6188053818b7c6e21',
        'routes.txt': 'c666fa1d4d52b656f89fc6a8ace046c9735c5a01eec8163cb51b81375b8f9649',
        'variants.txt': 'c5405fa5ba3f71895a74fe63641bb78a2d386896229b6b856955f52a285dbc86',
    },
}
GENERATED = {(1, 'inventory'), (1, 'trials'), (2, 'colors'), (5, 'microwave'),
             (6, 'grid'), (7, 'places'), (8, 'password'), (10, 'robots')}
SUMMARIES = {'solver passed 68 Day 9 cases', '129 programs passed for both parts',
             'Day 3 passed 71 cases', 'Day 4 passed 116 cases', 'Day 12 passed 32 cases'}


def verify_checks(raw, builds):
    """Only eight groups in the historical log have per-image checksums."""
    expected = {f"{key} {b['loc']} nonblank lines" for key, b in builds.items()}
    missing = GENERATED.copy()
    summaries = SUMMARIES.copy()
    for line in raw.decode().splitlines():
        if line in expected:
            expected.remove(line)
        elif line in summaries:
            summaries.remove(line)
        elif line.startswith('{'):
            row = json.loads(line)
            key = (row['day'], row['check'])
            if (key not in missing or row['count'] != 40 or row['seed'] != 100341 + key[0]
                    or row['exe'] != builds[f'{key[0]:02}-short']['exe']
                    or not re.fullmatch('[a-f0-9]{64}', row['ordered_sha256'])):
                raise ValueError('wrong or duplicate correctness group')
            missing.remove(key)
        else:
            raise ValueError('unexpected correctness log entry')
    if expected or missing or summaries:
        raise ValueError('incomplete correctness log')


def verify_archive(folder, name, cases):
    for file, digest in LOGS[name].items():
        if not (folder / file).is_file():
            raise ValueError(f'missing evidence in {name}/{file}')
        raw = (folder / file).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f'changed evidence in {name}/{file}')
        if file == 'checks.txt':
            verify_checks(raw, {k: c['build'] for k, c in cases.items() if c['lang'] == 'Mech'})


def check_digest(raw, builds):
    """Bind new logs to the complete build set, including checks with text-only summaries."""
    verify_checks(raw, builds)
    images = {k: b['exe'] for k, b in builds.items()}
    return sha256(json.dumps(images, sort_keys=True).encode() + b'\n' + raw).hexdigest()


def check_replay(folder, report):
    log = (folder / 'checks.txt').read_bytes()
    if check_digest(log, report['cases']) != report.get('checks'):
        raise ValueError('test log or executable changed after checks')
    return log


def verify_replay(folder, plan):
    builds = {k: c['build'] for k, c in plan['cases'].items() if c['lang'] == 'Mech'}
    check_replay(folder, {'cases': builds, 'checks': plan.get('checks')})
