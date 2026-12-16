"""Check staged schedules and preflights before running collectors in their sandbox."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from balanced_study import STUDIES, check_plan, pt, read, visit_plans
from field_report import preflight


def schedules(folder):
    base = check_plan(folder)
    inputs = read(folder, 'inputs.json')
    for study in STUDIES:
        root = folder/study
        visits = list(visit_plans(base, inputs, study))
        tasks = read(root, 'schedule.json')
        expected = [(name, pt.seal(p)) for name, _, p in visits]
        pt.require(list(tasks.items()) == expected, 'wrong schedule ' + study)
        for _, label, p in visits:
            if study == 'daily' and p['block'] == 0:
                preflight(root, p, label + '.preflight.ndjson')
    return base


def collect(folder):
    schedules(folder)
    for study in STUDIES:
        run = folder/study
        for k, pin in read(run, 'schedule.json').items():
            pt.require(pt.seal(read(run/k, 'plan.json')) == pin, 'changed visit plan')
        print('Starting', study, flush=True)
        with (run/'samples.ndjson').open('xb') as stream:
            subprocess.run(['sandbox-exec', '-f', 'case.sb', sys.executable, '-B', 'run.py'],
                           cwd=run, check=True, stdout=stream)
        print('Finished', study, flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    collect(args.folder.resolve())
