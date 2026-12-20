"""Recreate a private comparison tree from the sealed tools and executable copies."""
from pathlib import Path
import shutil
import sys

from release_panel import PREVIOUS, previous, replay, pt


def restore(source, target):
    previous.configure()
    visits = replay.schedule(PREVIOUS)
    plan = visits[0][1]
    peers = {k: (v['exe'], v['stdin_aliases']) for k, v in plan['cases'].items() if v['lang'] != 'Mech'}
    pt.require(len(peers) == 22, 'missing competitors')
    for _, visit in visits:
        pt.require(visit['tools'] == plan['tools'] and
                   {k: (v['exe'], v['stdin_aliases']) for k,v in visit['cases'].items()
                    if v['lang'] != 'Mech'} == peers, 'inconsistent private tree')
    pt.require(target.is_relative_to('/private/tmp') and not target.exists(), 'need new private path')
    target.mkdir(mode=0o700)
    for tool, digest in plan['tools'].items():
        pt.require(Path(tool).name == tool, 'invalid tool path')
        shutil.copyfile(source / tool, target / tool)
        pt.require(pt.file_digest(target / tool) == digest, 'collector changed')
    for key, (digest, aliases) in peers.items():
        folder = target / key
        pt.require(Path(key).name == key, 'invalid program path')
        folder.mkdir()
        image = folder / 'solver'
        shutil.copy(source / key / 'solver', image)
        pt.require(pt.file_digest(image) == digest, 'changed competitor')
        for name in aliases:
            path = folder / name
            pt.require(not Path(name).is_absolute() and '..' not in Path(name).parts and
                       path.resolve().is_relative_to(folder), 'unexpected filename')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to('/dev/stdin')
        links = sorted(str(x.relative_to(folder)) for x in folder.rglob('*') if x.is_symlink())
        pt.require(links == aliases and all((folder / x).readlink() == Path('/dev/stdin') for x in links),
                   'changed input route')
    print(len(peers), 'peers and', sum(len(a) for _, a in peers.values()), 'verified /dev/stdin links')


if __name__ == '__main__':
    restore(*(Path(arg).resolve() for arg in sys.argv[1:]))
