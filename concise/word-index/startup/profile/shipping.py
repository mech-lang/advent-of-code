"""Reconstruct both groups from fixed host and application objects."""
from variants import *
def ship(root, template, images):
    root.mkdir(mode=0o700)
    manifest=json.loads((images/'builds.json').read_bytes())
    for k,c in manifest['cases'].items():
        if c['prebuilt_host_sha256']==host_replay.NEW:
            host.days[k[:2]]='small'
            assert digest(images/k/'solver.project/program.o')==c['obj']
    assert len(host.days)==5
    for name,base in [('base',Path('toolchain')),('scoped',template.parent)]:
        folder=root/name
        folder.mkdir()
        for day in sorted(host.days):
            wd=folder/(day+'-short')
            wd.mkdir()
            host.link(day,wd,(base/'thin-small.o').read_bytes(),images)
            if name=='base':
                assert digest(wd/'solver')==manifest['cases'][wd.name]['exe']
            if day in ('01','11'):
                subprocess.run(['size',wd/'solver'],check=True)
                subprocess.run(['nm','-u',wd/'solver'],check=True)
        make_trace(folder/'01-short',root/('trace-'+name),Path('entry.c').resolve())
if __name__=='__main__':ship(*(Path(p).resolve() for p in sys.argv[1:]))
