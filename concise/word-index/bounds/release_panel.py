"""Run one precommitted release against the same 22 competing builds and datasets."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "renewal"
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location("renewal", PREVIOUS / "release_panel.py")
previous = module_from_spec(spec)
spec.loader.exec_module(previous)
pt, prior, replay = previous.pt, previous.prior, previous.replay

REVISION = '29094f7deecd7af8b98452b38b82bd245be01aba'
BUILD = '69c016e03f54dd99ad4df8978ecb0aba77308c00a9d951e61ddfb52a0bebf362'
INPUTS = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'


def inventory(folder):
    pt.require(pt.file_digest(replay.ROOT_DIR / 'inputs.json') == INPUTS, 'changed input manifest')
    pt.require(pt.file_digest(folder / 'builds.json') == BUILD, 'changed release inventory')
    meta = prior.read(folder / 'builds.json')
    replay.check_replay(folder, meta)
    before = previous.inventory(PREVIOUS)['cases']
    pt.require(before.keys() == meta['cases'].keys() and len(before) == 12, 'inventory mismatch')
    mutable = {'obj', 'object_sha256', 'exe'}
    for key, old in before.items():
        item = meta['cases'][key]
        pt.require(dict(old, **{k:item[k] for k in mutable}) == item
                   and item['obj'] == item['object_sha256'], 'changed source, dependencies, options or object')
    for field, changed in [('exe', {1, 2, 8}), ('obj', {1, 2, 8})]:
        actual = {int(k.split('-')[0]) for k, v in before.items() if v[field] != meta['cases'][k][field]}
        pt.require(actual == changed, 'unexpected changed build set')
    return meta


def configure():
    pt.require(pt.file_digest(PREVIOUS / 'schedule.json') == '90f4f137aa74778e8eab3f1cd022b3d600b8d792368b80302fe4dc5fc3d4c891',
               'changed previous schedule')
    previous.configure()
    frozen = replay.schedule(PREVIOUS)
    fixture = prior.read(replay.ROOT_DIR / 'inputs.json')['daily']
    ids = {p['run_id'] for _, p in prior.visits(prior.HERE)}
    ids.update(prior.read(replay.HERE / d / 'id.json')['run'] for d in ('pairs','daily','host','startup','field','renewal','renewal/initial'))

    def visits(folder):
        meta = inventory(folder)
        run = prior.read(folder / 'id.json')
        uid = run['run']
        pt.require(run['panel'] == 'daily' and re.fullmatch('[0-9a-f]{32}',uid) and uid not in ids, 'run ID')
        frozen_seals = prior.read(PREVIOUS / 'schedule.json')
        for label, plan in frozen:
            cases = dict(plan['cases'])
            for key, build in meta['cases'].items():
                cases[key] = dict(cases[key], exe=build['exe'], build=build)
            for key, case in cases.items():
                correct = fixture[plan['dataset']][key]
                pt.require(case['input'] == correct['input'] and case['stdout'] == correct['stdout'],
                           'changed input or expected result')
            pt.require(pt.seal(plan) == frozen_seals[label], 'changed prior visit')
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
