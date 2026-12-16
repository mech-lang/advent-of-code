"""Stage and verify a focused Day 10 comparison. Never publish the staged directories."""
import argparse
import csv
import io
import json
from math import sqrt
from pathlib import Path
import shutil
from statistics import median

from check import ROOT, source
from evidence import check_replay, verify_checks
from parity import RECORDED
from permutations import layouts, fixtures
from timing import TOOLS, pt

HERE = ROOT / 'concise/order'
BEFORE = ROOT / 'concise/paired/second'
AFTER, PRIOR, PEER = '10-short', 'published', 'p28'
CHALLENGE = ROOT / 'concise/frontier'
ROUNDS = 64
CHALLENGE_ROUNDS = 128
FRONTIER_SEAL = '3a398aa0464a940a41ae421725133e986d7a1456189e9b7de6efcc786eb71d36'
FRONTIER_FILES = {
    'plans.json': 'd0f0c72cb2b8c7cb451bec164bc65e5dd42a004203bd905d4ad9ab73e041d97e',
    'builds.json': '90eb608ac6f371710e53fcbafd709f8ed7a5ac87ecf5109c9dfbb2eb2992537f',
    'samples.ndjson': '9d0d41287c3db8bc4c36b809b0596ea3bff9887cde93371ac3f090cb8a7bd597',
    'anchors.txt': 'fdc8c95290c4e321f9c85f03a196d060a65bdd61bda67818e56c030181bad4a7',
    'checks.txt': '135cf7bb070b5e470db67cd6e8c9879a1b10718f2bd534e9842f0d07c2026c1e',
}
WARMUPS = 4


def day_protocol():
    # Restrict the existing schedule to one day. All admission rules stay in force.
    old = 'set(groups) == set(range(1, 13))'
    src = TOOLS['protocol.py'].read_text()
    pt.require(src.count(old) == 1, 'unexpected schedule')
    return src.replace(old, 'set(groups) == {10}').encode()


def recorded():
    p = json.loads((BEFORE / 'plan.json').read_bytes())
    pt.require(pt.seal(p) == RECORDED['second'][0], 'unrecognized original plan')
    pt.require(all(pt.file_digest(f) == p['tools'][k] for k, f in TOOLS.items()), 'changed tools')
    return p


def plans(build, sources, challenge=False):
    prior = recorded()
    old = prior['cases'][AFTER]
    case = old['build']
    new = build['cases'][AFTER]
    pt.require(set(build['cases']) == {f'{n:02}-short' for n in range(1, 13)}, 'missing solver')
    for key, other in build['cases'].items():
        if key != AFTER:
            pt.require(other == prior['cases'][key]['build'], f'unrelated change to {key}')
    for k in set(case) | set(new):
        if k not in ('exe', 'dependencies', 'obj', 'object_sha256'):
            pt.require(case[k] == new[k], f'changed {k}')
    module = 'mech:std/graph/search/product'
    deps = dict(case['dependencies'])
    deps[module] = new['dependencies'][module]
    pt.require(new['dependencies'] == deps and new['object_sha256'] == new['obj']
               and new['exe'] != case['exe'] and new['source'] == pt.file_digest(source(10))
               and new['config'] == pt.file_digest(source(10).with_name('run.mcfg')), 'build mismatch')
    tools = dict(prior['tools'], **{'protocol.py': pt.digest(day_protocol())})
    if challenge:
        previous = json.loads((HERE / 'plans.json').read_bytes())
        pt.require(pt.seal(previous) == '9eac833a612c13016a3be417e11224c131c73d128ee9e8ca61e5ff8a227ec94b',
                   'unexpected order study')
    for j, (key, layout) in enumerate(layouts(challenge).items()):
        data, answer = sources[key]
        if isinstance(layout, list):
            pt.require(answer == old['stdout'], 'changed answer under permutation')
        if key == 'pair0-first8':
            pt.require(data == old['input'], 'original not included')
        cases = {
            AFTER: dict(old, build=new, exe=new['exe']),
            PRIOR: dict(old, key=PRIOR),
            PEER: dict(prior['cases'][PEER]),
        }
        if challenge:
            del cases[PRIOR]
            if key in previous:
                fixed = previous[key]['cases'][PEER]
                pt.require((data, answer) == (fixed['input'], fixed['stdout']), 'changed challenge input or answer')
        for c in cases.values():
            c.update(input=data, stdout=answer)
        evidence = {'checks': build['checks']} if 'checks' in build else {}
        yield key, dict(prior, **evidence, compiler=build['compiler'], previous_compiler=prior['compiler'],
                        tools=tools, seed=(2026121900 if challenge else 2026121700)+j,
                        rounds=CHALLENGE_ROUNDS if challenge else ROUNDS, warmups=WARMUPS,
                        cases=cases, layout=layout)


def stage(folder, build_dir, original, challenge=False):
    pt.require(folder.is_relative_to('/private/tmp') and folder.parent.is_dir(), 'use private scratch space')
    folder.mkdir(mode=0o700)
    original_plan = recorded()
    for k, h in original_plan['tools'].items():
        pt.require(Path(k).name == k and pt.file_digest(original / k) == h, k)
    shutil.copyfile(build_dir / 'builds.json', folder / 'builds.json')
    build = json.loads((folder / 'builds.json').read_bytes())
    (folder / 'checks.txt').write_bytes(check_replay(build_dir, build))
    raw = (original / 'input/10').read_bytes()
    pt.require(pt.digest(raw) == original_plan['cases'][AFTER]['input'], 'wrong input')
    inputs = {k:(data, ans) for k, data, ans in fixtures(raw, challenge)}
    hashes = {k:(pt.digest(d), pt.digest(a)) for k, (d, a) in inputs.items()}
    pt.require(len(set(d for d, a in hashes.values())) == len(layouts(challenge)), 'duplicate fixture')
    manifest = dict(plans(build, hashes, challenge))
    for key, p in manifest.items():
        root = folder / key
        root.mkdir()
        for name in ('input', 'answers'):
            (root / name).mkdir()
        data, answer = inputs[key]
        (root / 'input/10').write_bytes(data)
        for name in p['tools']:
            if name == 'protocol.py':
                (root / name).write_bytes(day_protocol())
            else:
                shutil.copyfile(original / name, root / name)
        for code, c in p['cases'].items():
            binary = (build_dir if code == AFTER else original) / (AFTER if code == PRIOR else code) / 'solver'
            pt.require(pt.file_digest(binary) == c['exe'], 'changed image')
            dest = root / code
            dest.mkdir()
            shutil.copyfile(binary, dest / 'solver')
            (dest / 'solver').chmod(0o555)
            for alias in c['stdin_aliases']:
                pt.require(Path(alias).name == alias, 'unsafe alias')
                (dest / alias).symlink_to('/dev/stdin')
            (root / 'answers' / code).write_bytes(answer)
        (root / 'plan.json').write_text(json.dumps(p))
    (folder / 'plans.json').write_text(json.dumps(manifest, indent=2)+'\n')
    (folder / 'pin').write_text(pt.seal(manifest)+'\n')
    (folder / 'case.sb').write_text(f"""(version 1)
(allow default)
(deny network*)
(deny file-write* (require-not (literal "/dev/null")))
(deny file-read* (subpath "/Users"))
(deny file-read-data (require-all (subpath "/private/tmp") (require-not (subpath {json.dumps(str(folder))}))))
""")
    tasks = [(key, pt.seal(p)) for key, p in manifest.items()]
    (folder / 'run.py').write_text('import subprocess, sys\nfor k, pin in '+repr(tasks)+
        ':\n    subprocess.run([sys.executable, "-B", "collect.py", pin], cwd=k, check=True)\n')
    print('frozen', len(manifest), 'plans', pt.seal(manifest), flush=True)


def report(folder):
    """Reconstruct the protocol used by the single-day collector, then verify every record."""
    import runpy
    import tempfile
    from itertools import islice

    actual = json.loads((folder / 'plans.json').read_bytes())
    archived = folder.resolve() == HERE or pt.seal(actual) == '9eac833a612c13016a3be417e11224c131c73d128ee9e8ca61e5ff8a227ec94b'
    challenge = len(actual) == len(layouts(True))
    frontier = folder.resolve() == CHALLENGE or pt.seal(actual) == FRONTIER_SEAL
    if frontier:
        pt.require(challenge and pt.seal(actual) == FRONTIER_SEAL, 'changed challenge plan')
        for file, expected in FRONTIER_FILES.items():
            pt.require(pt.file_digest(folder / file) == expected, f'changed challenge {file}')
    if archived:
        verify_archive(folder)
    pt.require(list(actual) == list(layouts(challenge)) and pt.seal(actual) == (folder / 'pin').read_text().strip(),
               'plan mismatch')
    build = json.loads((folder / 'builds.json').read_bytes())
    if not archived:
        check_replay(folder, build)
    if frontier:
        product = build['cases'][AFTER]['dependencies']['mech:std/graph/search/product']
        pt.require((folder / 'anchors.txt').read_text().splitlines()[0] == 'library ' + product['sha256'],
                   'probe and timed code differ')
    hashes = {k: (p['cases'][AFTER]['input'], p['cases'][AFTER]['stdout']) for k, p in actual.items()}
    pt.require(actual == dict(plans(build, hashes, challenge)), 'inconsistent cases')
    pt.require(len({d for d, _ in hashes.values()}) == len(hashes), 'repeated layout')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'protocol.py'
        path.write_bytes(day_protocol())
        verify = runpy.run_path(str(path))['verify_samples']
    # The challenge keeps every old layout, adds four holdouts and
    # directly pairs the frozen candidate with the same Nim executable.
    peers = (PEER,) if challenge else (PRIOR, PEER)
    rounds = CHALLENGE_ROUNDS if challenge else ROUNDS
    # Report a sensitivity check combining adjacent, oppositely ordered rounds.
    family = len(actual) * len(pt.WINDOWS) * len(peers)
    size = (rounds + WARMUPS) * len(pt.WINDOWS) * (1 + len(peers))
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['layout', 'window', 'baseline', 'mech_ns', 'baseline_ns', 'median_ratio',
                     'low', 'paired', 'high', 'block_low', 'block_paired', 'block_high'])
    with (folder / 'samples.ndjson').open('rb') as stream:
        for key, p in actual.items():
            samples = verify(p, map(json.loads, islice(stream, size)), pt.seal(p))
            for w in pt.WINDOWS:
                a = samples[AFTER, w]
                for k in peers:
                    b = samples[k, w]
                    ratios = [x/y for x, y in zip(a, b, strict=True)]
                    blocks = [sqrt(x*y) for x, y in zip(ratios[::2], ratios[1::2], strict=True)]
                    writer.writerow([key, w, k, median(a), median(b), median(a)/median(b),
                                     *pt.interval(ratios, family), *pt.interval(blocks, family)])
        pt.require(not stream.read(1), 'trailing samples')
    table = output.getvalue()
    if folder.resolve() in (HERE, CHALLENGE):
        pt.require((folder / 'comparisons.csv').read_text() == table, 'changed summary')
    return table


def verify_archive(folder):
    expected = {
        'samples.ndjson': '0db690795abab87820546396758acedf8632cc110e7f313c73470a668b5b24fe',
        'plans.json': '9a2681314e5d3fd9b3824285915d04746ec460ac8a794584c715b91b218c9d46',
        'anchors.txt': '416e4476874d65310367670164903615d7e0827df87452a6aeab75a615023407',
        'checks.txt': 'e63ff3f14346ea245f18693d19a6c78f70ff7f10a8d4ec0b7461e153f38ac2b9',
        'builds.json': '7eb94598475b6c2fd80d19778b503211b01dce97407ca86081d481ca006c074f',
        'product.patch': 'd79493201db4b5424f2b8ebb9905c0b3c0c3d1aeb938dd9bcdbff831b7d77177',
    }
    for name, checksum in expected.items():
        pt.require(pt.file_digest(folder / name) == checksum, f'changed {name}')
    builds = json.loads((folder / 'builds.json').read_bytes())
    verify_checks((folder / 'checks.txt').read_bytes(), builds['cases'])
    module = builds['cases'][AFTER]['dependencies']['mech:std/graph/search/product']
    pt.require((folder / 'anchors.txt').read_text().splitlines()[0] == 'library ' + module['sha256'],
               'test and measured module differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', nargs=3, type=Path, metavar=('DESTINATION', 'BUILD', 'PUBLISHED_TRIAL'))
    parser.add_argument('--report', type=Path, help='summarize a new trial')
    parser.add_argument('--challenge', action='store_true', help='include the four holdouts and run only against Nim')
    args = parser.parse_args()
    if args.stage:
        stage(*(f.resolve() for f in args.stage), challenge=args.challenge)
    elif args.report:
        print(report(args.report), end='')
    else:
        print(report(CHALLENGE if args.challenge else HERE), end='')


if __name__ == '__main__':
    main()
