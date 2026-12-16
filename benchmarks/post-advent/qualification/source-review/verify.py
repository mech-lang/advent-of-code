"""Verify the frozen replay, source identity, checks and paired estimates offline."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from random import Random
from statistics import median
import subprocess
from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPLAY = HERE / 'replay'
REVISION = '252a594a751aa672e3ae93e31f471d4c6fdff286'
MANIFEST_SHA256 = 'd8ba81616e68fd19f8be7f6ed64dc4dfff9831c2fea524815c67d3392111940a'
PIN = '21762d7d8ad4953242f27c355677977bfce4fc153c241fb1e21dc3bf94e33399'
DAYS = {3: ('both', 71), 4: ('compact', 116), 12: ('compact', 32)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    return digest(path.read_bytes())


def check_release(check_revision):
    # The manifest belongs to the verifier, outside the original timing plan.
    # Check it before using any paths or importing the generator and protocol.
    manifest = (HERE / 'release.sha256').read_bytes()
    require(digest(manifest) == MANIFEST_SHA256, 'changed release manifest')
    for entry in manifest.decode('ascii').splitlines():
        expected, name = entry.split('  ', 1)
        if check_revision:
            blob = subprocess.check_output(
                ['git', '--no-replace-objects', 'cat-file', 'blob', f'{REVISION}:{name}'], cwd=ROOT)
            require(digest(blob) == expected, f'revision mismatch {name}')
        require(file_digest(ROOT / name) == expected, f'changed release file {name}')


def load_helper(path):
    # The season and this replay have different protocol.py files.
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def expected_probes(day, generator):
    # Recreate cases without consulting either profile's saved records.
    rng = Random(70031479 + day)
    cases = {3: generator.boards(rng), 4: generator.printer(rng), 12: generator.rooms()}
    probes = []
    for name, raw, answers in cases[day]:
        answer = digest(''.join(f'{x}\n' for x in answers).encode('ascii'))
        probes.append(dict(day=day, case=name, input=digest(raw), expected=answer, stdout=answer))
    require(len(probes) == len({p['case'] for p in probes}) == DAYS[day][1],
            f'incomplete or duplicate probe generation on Day {day}')
    return probes


def check_probes(code, exe, records, expected):
    require(len(records) == len(expected) > 0, f'incomplete probes {code}')
    for record, probe in zip(records, expected):
        require(record == dict(probe, exe=exe), f"probe mismatch {code} {probe['case']}")


def read(path):
    return json.loads(path.read_text())


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def check_sources(plan, generator):
    cases = plan['cases']
    peers = {k: v for k, v in read(HERE.parent / 'plan.json')['cases'].items()
             if v['day'] in DAYS and v['lang'] != 'Mech'}
    require(len(peers) == 6 and all(cases[k] == v for k, v in peers.items()), 'changed peers')
    require(set(cases) == set(peers) | {f'{p}{d:02}' for p in 'bsg' for d in DAYS}, 'wrong field')
    links = read(HERE / 'relinked.json')
    for day, (prior, _) in DAYS.items():
        folder = ROOT / f'day-{day:02}'
        std = cases[f's{day:02}']
        prev = cases[f'b{day:02}']
        for field in ('compiler', 'prebuilt_host_sha256', 'config', 'profile'):
            require(std['build'][field] == prev['build'][field], f'changed {field} on Day {day}')
        expected = expected_probes(day, generator)
        for prefix in 'bsg':
            code = f'{prefix}{day:02}'
            case = cases[code]
            build = case['build']
            src = folder / ((prior if prefix == 'b' else 'fast') + '.mec')
            require(file_digest(src) == build['source'] == case['source'], f'source mismatch {code}')
            require(file_digest(folder / 'run.mcfg') == build['config'], f'policy mismatch {code}')
            require(case['backend'] == 'native' and build['backend'] == 'cranelift'
                    and build['exe'] == case['exe'] and build['profile'] == case['profile']
                    and case['input'] == std['input'] and case['stdout'] == std['stdout'],
                    f'wrong build or data {code}')
            if prefix == 'b':
                continue
            link = links[code]
            require(link['exe'] == case['exe'] and link['profile'] == case['profile']
                    and link['program'] == build['object_sha256'] == build['obj']
                    and link['host_sha256'] == build['prebuilt_host_sha256'], f'relink {code}')
            tests = records(HERE / f'{code}.ndjson')
            check_probes(code, case['exe'], tests, expected)


def compare(plan, times, protocol):
    field = plan['cases']
    family = len(protocol.WINDOWS) * (len(field) - len(DAYS))
    with (REPLAY / 'results.csv').open() as handle:
        rows = list(csv.DictReader(handle))
    expected = {(k, w) for k in field for w in protocol.WINDOWS}
    require(len(rows) == len(expected) and {(r['code'], r['window']) for r in rows} == expected,
            'wrong result set')
    for row in rows:
        code, window = row['code'], row['window']
        case = field[code]
        day = case['day']
        require((row['key'], row['profile'], int(row['day'])) ==
                (case['key'], case['profile'], day), 'wrong label')
        a = times[f's{day:02}', window]
        b = times[code, window]
        require(len(a) == len(b) == plan['rounds'], 'wrong repetition count')
        pairs = [x/y for x, y in zip(a, b)]
        blocks = [math.sqrt(x*y) for x, y in zip(pairs[::2], pairs[1::2])]
        low, estimate, high = protocol.interval(blocks, family)
        fields = ('standard_ns', 'median_ns', 'low', 'standard_divided_by_other', 'high')
        require(tuple(float(row[key]) for key in fields) == (median(a), median(b), low, estimate, high),
                f'estimates changed for {code} {window}')
        if code.startswith('p'):
            print(f"{case['key']:29} {window:8} {estimate:.4f} [{low:.4f}, {high:.4f}]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-revision', action='store_true',
                        help=f'also compare the manifest with local Git objects from {REVISION}')
    args = parser.parse_args()
    check_release(args.check_revision)

    protocol = load_helper(REPLAY / 'protocol.py')
    check = load_helper(HERE / 'check.py')

    plan = read(REPLAY / 'plan.json')
    require(protocol.seal(plan) == PIN == (REPLAY / 'pin').read_text().strip(), 'changed plan')
    for name, folder in [('reader.c', HERE.parent), ('protocol.py', REPLAY),
                         ('collect.py', REPLAY), ('case.sb', REPLAY)]:
        require(file_digest(folder / name) == plan['tools'][name], f'changed collector {name}')
    check_sources(plan, check)
    rows = records(REPLAY / 'samples.ndjson')
    compare(plan, protocol.verify_samples(plan, rows, PIN), protocol)
    print(f'Verified {len(rows)} observations and {2*sum(n for _, n in DAYS.values())} checks.')


if __name__ == '__main__':
    main()
