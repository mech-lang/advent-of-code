"""Reconcile the sealed records, public timing vectors and paired comparisons."""
import gzip
import hashlib
import json
import math
import random
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
WINDOWS = ('launch', 'resident')
if not __debug__:
    raise RuntimeError('Run with assertions enabled')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def seal(record):
    return digest(json.dumps(record, sort_keys=True, separators=(',', ':')).encode())


def interval(values, comparisons):
    values = sorted(values)
    n = len(values)
    rank = 0
    mass = 0
    while mass + math.comb(n, rank) / 2**n <= .05 / (2 * comparisons):
        mass += math.comb(n, rank) / 2**n
        rank += 1
    assert (n, rank) in ((128, 46), (1024, 468))
    return values[rank-1], median(values), values[-rank]


def check_run(name, run, manifest, protocol, survey):
    day = run['day']
    candidate = 'sweep' if day == 3 else 'worklist'
    case = manifest['checks'][candidate]
    is_survey = name.startswith('survey')
    order = run['order']
    a, b = order[-1] if len(order) == 3 else order[0], order[1]
    mech = f'{day:02}/cmontella/mech'
    peer = {3:'03/maneatingape/rust', 9:'09/gorbit99/c'}[day]
    for alias, key in [(a, mech), (b, peer)]:
        assert run['executables'][alias] == protocol['cases'][key]['artifact_sha256']
    assert run['executables'][a] == case['build']['artifact_sha256']
    assert run['rounds'] == (2048 if name == 'precision9' else 256)
    if is_survey:
        plan = json.loads((HERE / f'{name}-plan.json').read_text())
        assert run['plan'] == seal(plan) and run['seed'] == plan['seed']
        assert [r['key'] for r in plan['cases']] == order == [mech, peer]
        for key in order:
            assert run['identities'][key] == protocol['cases'][key]['identity']
    rng = random.Random(run['seed'])
    with gzip.open(HERE / f'{name}.ndjson.gz', 'rt') as file:
        for dataset in (['original'] if is_survey else ['original', 'changed']):
            samples = {(p, w): [] for p in order for w in WINDOWS}
            pos = {key: [] for key in samples}
            for i in range(-2, run['rounds']):
                if i % 2 == 0:
                    schedule = list(samples)
                    rng.shuffle(schedule)
                else:
                    schedule.reverse()
                for j, key in enumerate(schedule):
                    p, w = key
                    r = json.loads(next(file))
                    signature = r.pop('observation_sha256' if is_survey else 'seal')
                    assert seal(r) == signature and r['plan'] == run['plan']
                    assert r['round'] == i and r['window'] == w and r['ns'] > 0
                    assert r['identity'] == run['identities'][p]
                    assert r['input'] == case['frozen'][dataset]['input']
                    assert r['input'] == protocol['cases'][mech]['input' if dataset == 'original' else 'changed_input']
                    if is_survey:
                        assert r['key'] == p and r['planned_rounds'] == run['rounds']
                        assert r['transport'] == [['pipe', None]]
                        [ob] = r['observations']
                        assert ob['ns'] == r['ns'] and ob['peak_rss_bytes'] == r['peak_rss_bytes'] > 0
                        stdout = ob['stdout']
                        m = survey[p]['measurements'][w]
                        assert m['identity'] == r['identity'] and m['plan'] == r['plan']
                        launch = survey[p]['measurements']['launch']
                        assert m['files_sha256'] == launch['files_sha256']
                        assert run['executables'][p] in [art['sha256'] for art in launch['artifacts']]
                        if i < 0:
                            assert m['warmup_ns'][i+2] == r['ns']
                        else:
                            # The public seal covers the exported fields. Only launch publishes RSS.
                            public = dict(key=p, window=w, round=i, ns=r['ns'], identity=r['identity'],
                                          plan=r['plan'], input_sha256=r['input'], stdout=[stdout],
                                          peak_rss_bytes=r['peak_rss_bytes'] if w == 'launch' else None)
                            assert m['sample_seals'][i] == seal(public) and m['output_sha256'][i] == [stdout]
                            if w == 'launch':
                                assert m['peak_rss_bytes'][i] == r['peak_rss_bytes']
                    else:
                        assert (r['program'], r['dataset'], r['position']) == (p, dataset, j)
                        assert r['rss'] > 0
                        stdout = r['stdout']
                    assert stdout == manifest['stdout_by_artifact_and_input'][run['executables'][p]][r['input']]
                    if p != b:
                        assert stdout == case['frozen'][dataset]['output']
                    if i >= 0:
                        samples[key].append(r['ns'])
                        pos[key].append(j)
            for w in WINDOWS:
                x, y = samples[a,w], samples[b,w]
                if is_survey:
                    for p in order:
                        m = survey[p]['measurements'][w]
                        assert samples[p,w] == m['samples_ns'] and median(samples[p,w]) == m['median_ns']
                print(name, dataset, w, 'medians (µs)', {p: median(samples[p,w])/1000 for p in order},
                      f'ratio {median(x)/median(y):.5f}')
                if len(order) == 2:
                    for first in (True, False):
                        paired = [v/u for v,u,j,k in zip(x,y,pos[a,w],pos[b,w]) if (j < k) == first]
                        lo, mid, hi = interval(paired, 8 if name == 'precision9' else 32)
                        print(' ', 'Mech first' if first else 'peer first', f'{mid:.5f} [{lo:.5f}, {hi:.5f}]')
        assert next(file, None) is None


def main():
    manifest = json.loads((HERE/'manifest.json').read_text())
    for name, expected in manifest['sha256'].items():
        assert digest((HERE/name).read_bytes()) == expected, name
    protocol = json.loads((HERE/'survey-protocol.json').read_text())
    supplement = json.loads((HERE/'supplement-protocol.json').read_text())
    assert supplement['reference_protocol'] == manifest['sha256']['survey-protocol.json']
    assert (protocol['rounds'], protocol['warmups']) == (256, 2)
    precision = manifest['studies']['precision9']
    assert (supplement['rounds'], supplement['warmups']) == (2048, 2)
    assert supplement['driver'] == precision['driver'] and supplement['seed'] == precision['seed']
    survey_data = (HERE.parent/'measurements.json').read_bytes()
    assert digest(survey_data) == json.loads((HERE/'audit-710.json').read_text())['dataset_sha256']
    survey = {i['key']:i for i in json.loads(survey_data)['rows']}
    cases = [json.loads(line) for line in (HERE/'sweep-checks.txt').read_text().splitlines()]
    assert len(cases) == len({r['case'] for r in cases}) == 71
    for r in cases:
        assert r['stdout'] == r['expected']
        assert r['exe'] == manifest['checks']['sweep']['build']['artifact_sha256']
    assert set(manifest['studies']) == {'trial3a','trial9a','precision9','survey3','survey9'}
    for name, case in manifest['checks'].items():
        d = ROOT / f"day-{case['day']:02}"
        assert digest((d/'short.mec').read_bytes()) == case['retained_source']
        assert digest((d/'run.mcfg').read_bytes()) == case['config_sha256']
        source = (d/f'{name}.mec').read_bytes()
        assert digest(source) == case['build']['source_sha256']
        assert sum(bool(line.strip()) for line in source.splitlines()) == case['build']['loc']
    for name, run in manifest['studies'].items():
        check_run(name, run, manifest, protocol, survey)


if __name__ == '__main__':
    main()
