"""Run one precommitted release against the same 22 competing builds and datasets."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "field"
sys.path.insert(0, str(PREVIOUS))
import panel as previous
from panel import pt, prior, replay

REVISION = '1608ba0ed354fef168ee3eca4c4b16c9017bffa3'
BUILD = 'c9d0c3befc61e3d638c7d5ad5c67e3c92fd77d724046aa56ba9cb60c4633e291'
INPUTS = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'


def inventory(folder):
    pt.require(pt.file_digest(replay.ROOT_DIR / 'inputs.json') == INPUTS, 'changed input manifest')
    pt.require(pt.file_digest(folder / 'builds.json') == BUILD, 'changed release inventory')
    meta = prior.read(folder / 'builds.json')
    replay.check_replay(folder, meta)
    before = previous.inventory(PREVIOUS)['cases']
    pt.require(before.keys() == meta['cases'].keys() and len(before) == 12, 'inventory mismatch')
    mutable = {'obj', 'object_sha256', 'prebuilt_host_sha256', 'exe'}
    for key, old in before.items():
        item = meta['cases'][key]
        pt.require(dict(old, **{k:item[k] for k in mutable}) == item
                   and item['obj'] == item['object_sha256'], 'changed source, dependencies, options or object')
    for field, changed in [('exe', {1, 2, 3, 4, 5, 8, 11}), ('obj', {2, 8})]:
        actual = {int(k.split('-')[0]) for k, v in before.items() if v[field] != meta['cases'][k][field]}
        pt.require(actual == changed, 'unexpected changed build set')
    return meta


def configure():
    previous.configure()
    frozen = replay.schedule(PREVIOUS)
    fixture = prior.read(replay.ROOT_DIR / 'inputs.json')['daily']
    ids = {p['run_id'] for _, p in prior.visits(prior.HERE)}
    ids.update(prior.read(replay.HERE / d / 'id.json')['run'] for d in ('pairs','daily','host','startup','field'))

    def visits(folder):
        meta = inventory(folder)
        run = prior.read(folder / 'id.json')
        uid = run['run']
        pt.require(run['panel'] == 'daily' and re.fullmatch('[0-9a-f]{32}',uid) and uid not in ids, 'run ID')
        for label, plan in frozen:
            cases = dict(plan['cases'])
            for key, build in meta['cases'].items():
                cases[key] = dict(cases[key], exe=build['exe'], build=build)
            for key, case in cases.items():
                correct = fixture[plan['dataset']][key]
                pt.require(case['input'] == correct['input'] and case['stdout'] == correct['stdout'],
                           'changed input or expected result')
            yield label, dict(plan, cases=cases, revision=REVISION, compiler=meta['compiler'],
                              checks=meta['checks'], run_id=uid)

    replay.plans = visits


def stage(folder, build, trial, private):
    meta = inventory(build)
    for name, record in meta['cases'].items():
        project = build / name / 'solver.project'
        pt.require(pt.file_digest(project / 'program.o') == record['obj'], 'application object')
        pins = prior.read(project / 'thin-bindings.json')['codegen']
        pt.require(all(record[k] == v for k,v in pins.items()), 'changed code generator')
    replay.stage('daily',folder,build,None,trial,private)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('stage','run','check'))
    parser.add_argument('folder', type=Path)
    for field in ('build','trial','private'):
        parser.add_argument('--'+field, type=Path)
    args = parser.parse_args()
    configure()
    folder = args.folder.resolve()
    if args.action=='stage':
        stage(folder,args.build,args.trial,args.private)
    elif args.action=='run':
        pt.require(folder.is_relative_to('/private/tmp'), 'need private scratch')
        replay.collect(folder)
    else:
        replay.report(folder)
