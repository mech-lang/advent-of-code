"""Diagnostic cumulative cuts and isolated regions. Never include probes in the timed comparison."""
from argparse import ArgumentParser
import csv
from contextlib import chdir
from pathlib import Path
from random import Random
from statistics import median
import runpy
import shutil
import signal
import subprocess

from balanced_report import csv_bytes
from balanced_study import ROOT_DIR, check_plan, pt, read, write
from check import source
from check_layouts import cases
from focus_study import FROZEN, WILSON, validated

ROUNDS = 32
SEED = 2026121688


def probes(program, product):
    def stop(at, expr):
        return program[:program.index(at)] + '  @output/line <- (' + expr + ')<string>\n'
    yield 'rows', stop('  glyphs', 'width + regions_length')
    yield 'map', stop('  paths :=', 'robots_length + shelters_length + floor{robots[1]}')
    yield 'index', stop('  solve(', 'sum([distance(paths, p) | p <- robots])')
    search = '(found, together) := a-star(paths, group)\n    solvable! := found'
    pt.require(program.count(search) == 1, 'different search')
    yield 'workers', program.replace(search, 'together := sum([component(paths, p) | p <- group])')
    # Return the initial heuristic from the general product search before expanding nodes.
    text = product.read_text()
    early = text[:text.index('    score := (lower == 0')] + '    score := lower + 1.\n\n'
    (Path.cwd()/'product.mec').write_text(early + text[text.index('(5.2) Shortest'):])
    yield 'bounds', program.replace('graph/search/product/*', './product.mec/*')
    yield 'complete', program


def compile_probe(label, text, cli, workspace, case):
    folder = Path.cwd()/label
    folder.mkdir()
    program = Path.cwd()/'probe.mec'
    program.write_text(text)
    exe = folder/'solver'
    config = source(10).with_name('run.mcfg')
    subprocess.run([cli, *case['build']['flags'], '--workspace-root', workspace,
                    '--config', config, '--out', exe, program], check=True, stdout=subprocess.DEVNULL)
    exe.chmod(0o555)
    project = folder/'solver.project'
    code = read(project, 'thin-bindings.json')['codegen']
    pt.require(code['backend'] == 'cranelift' and code['profile'] == 'standard', 'wrong backend')
    meta = dict(code, source=pt.file_digest(program), obj=pt.file_digest(project/'program.o'),
                exe=pt.file_digest(exe))
    pt.require(meta['object_sha256'] == meta['obj'], 'wrong probe object')
    return dict(case, build=meta, source=meta['source'], exe=meta['exe'])


def run(workspace, prior, current, trial, work):
    base = check_plan(trial)
    new, builds = validated(FROZEN)
    pt.require(pt.file_digest(prior) == base['compiler'] and pt.file_digest(current) == new['compiler'],
               'wrong compiler')
    raw, answer = next((data, out) for key, data, out in cases() if key == WILSON)
    product = workspace/'src/stdlib/source/graph/search/product.mec'
    expected = builds['10-short']
    pt.require(pt.file_digest(product) == expected['dependencies']['mech:std/graph/search/product']['sha256']
               and pt.file_digest(source(10)) == expected['source'], 'changed source')
    work.mkdir(mode=0o700)
    with chdir(work):
        Path('input').mkdir()
        Path('answers').mkdir()
        for name in ('collect.py', 'meter.dylib'):
            pt.require(pt.file_digest(trial/name) == base['tools'][name], 'collector changed')
            shutil.copyfile(trial/name, name)
        meter = runpy.run_path('collect.py')
        signal.signal(signal.SIGALRM, meter['timeout'])
        dll = meter['start_meter']()
        stages = {}
        for stage, text in probes(source(10).read_text(), product):
            versions = {}
            for tag, cli in [('before', prior), ('after', current)]:
                label = stage + '-' + tag
                case = compile_probe(label, text, cli, workspace, base['cases']['10-short'])
                if stage == 'complete':
                    frozen = expected if tag == 'after' else base['cases']['10-short']['build']
                    pt.require(case['exe'] == frozen['exe'], 'different full solver')
                versions[tag] = (Path.cwd()/label, case)
            pt.require(len({case['build']['obj'] for _, case in versions.values()}) == 1, 'program changed')
            stages[stage] = versions

        # Probe outputs are differential checks only. For the full maze also
        # require the independent answer from the frozen manifest.
        batches = [(k, raw, v) for k, v in stages.items()]
        batches += [(f'region-{i}', part + b'\n', stages['complete'])
                    for i, part in enumerate(raw.rstrip().split(b'\n\n'), 1)]
        manifest, records, answers = {}, [], {}
        for label, data, versions in batches:
            route = {}
            for tag, (path, case) in versions.items():
                output = subprocess.check_output([path/'solver'], input=data)
                if label == 'complete':
                    pt.require(pt.digest(output) == answer, 'full solver failed')
                route[tag] = dict(case, input=pt.digest(data), stdout=pt.digest(output))
                answers[label, tag] = output
            pt.require(route['before']['stdout'] == route['after']['stdout'], 'different probe outputs')
            manifest[label] = route
        rng = Random(SEED)
        for i in range(-2, ROUNDS):
            rng.shuffle(batches)
            for label, data, versions in batches:
                Path('input/10').write_bytes(data)
                order = ['before', 'after']
                if i % 2:
                    order.reverse()
                for tag in order:
                    case = manifest[label][tag]
                    path, _ = versions[tag]
                    (Path('answers')/path.name).write_bytes(answers[label, tag])
                    ns, output = meter['measure'](dll, 'resident', path, case)
                    records.append(dict(round=i, stage=label, host=tag, case=pt.seal(case), ns=ns, stdout=output))
        write(Path('probes.json'), manifest)
        Path('profile.csv').write_bytes(csv_bytes(records))
    summary = csv_bytes(profile_rows(work))
    (work/'profile-summary.csv').write_bytes(summary)
    print(summary.decode(), end='')


def profile_rows(folder):
    manifest = read(folder, 'probes.json')
    original = check_plan(ROOT_DIR)['cases']['10-short']
    current = validated(FROZEN)[1]['10-short']
    labels = ['rows', 'map', 'index', 'workers', 'bounds', 'complete'] + [f'region-{i}' for i in range(1, 6)]
    pt.require(list(manifest) == labels, 'different probes')
    expected = next(h for name, _, h in cases() if name == WILSON)
    for key, versions in manifest.items():
        for field in ('input', 'stdout', 'source'):
            pt.require(versions['before'][field] == versions['after'][field], 'different probe ' + field)
        pt.require(versions['before']['build']['obj'] == versions['after']['build']['obj'], 'probe object mismatch')
        if key == 'complete' or key.startswith('region-'):
            pt.require(versions['before']['exe'] == original['exe'] and versions['after']['exe'] == current['exe'],
                       'profile solver mismatch')
        if key == 'complete':
            pt.require(versions['before']['stdout'] == expected, 'different solver answer')
    rng = Random(SEED)
    times = {label: {'before': [], 'after': []} for label in labels}
    with (folder/'profile.csv').open() as f:
        records = csv.DictReader(f)
        for i in range(-2, ROUNDS):
            rng.shuffle(labels)
            for label in labels:
                for tag in (('after', 'before') if i % 2 else ('before', 'after')):
                    case = manifest[label][tag]
                    row = next(records)
                    ns = int(row.pop('ns'))
                    pt.require(ns > 0 and row == dict(round=str(i), stage=label, host=tag,
                                                      case=pt.seal(case), stdout=case['stdout']), 'bad probe')
                    if i >= 0:
                        times[label][tag].append(ns)
        pt.require(next(records, None) is None, 'extra probe')
    return [dict(stage=k, before_ns=median(v['before']), after_ns=median(v['after'])) for k, v in times.items()]


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('workspace', 'prior', 'current', 'trial', 'work'):
        parser.add_argument(arg, type=lambda path: Path(path).resolve())
    run(**vars(parser.parse_args()))
