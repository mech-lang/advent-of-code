"""Unscored screening run. The production application and timer stay fixed."""
import sys, os, json, gzip, shutil
from pathlib import Path
from paired import read, pt, require
from field_study import write
from focus_study import script
import paired
Q=Path(paired.__file__).resolve().parents[1]
sys.path.insert(0,str(Q/'loader'))
import trial
trial.DAYS=(1,8)
trial.CODE=script(1).replace(b'set(groups) == {1}',b'set(groups) == {1,8}')
index=int(sys.argv.pop(1))
require(1<=index<=3,'unknown screen')
trial.ARMS=trial.KINDS=[('base','split','outline','both','sized'),
    ('base','cold','flat','lean'),('base','cold','scan','boundary')][index-1]
trial.N=512
trial.SEED=2026122000+index

def prepare(src,tools,private,out):
    cases=read(Q/'bounds/builds.json')['cases']
    for arm in trial.ARMS:
        images={}
        for day in trial.DAYS:
            key=f'{day:02}-short'
            p=src/arm/key
            b=cases[key]
            require(pt.file_digest(p/'app/program.o')==b['obj']==b['object_sha256'],'program changed')
            images[key]=dict(b,exe=pt.file_digest(p/'solver'),prebuilt_host_sha256=pt.file_digest(p/'host.o'))
            if arm=='base':require(images[key]==b,'mismatched baseline')
        write(src/arm/'builds.json',images)
    trial.read=lambda path: read(Q/"bounds/builds.json" if path==Q/"vector/builds.json" else path)
    trial.prepare(src,tools,private,out)
    shutil.copyfile(out/'run/plan.json',out/'plan.json')

def collect(out):
    trial.collect(out)
    with (out/'samples.ndjson').open('rb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=(out/'samples.ndjson.gz').open('xb'),mtime=0) as g:
        shutil.copyfileobj(f,g)
    trial.report(out)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    {'prepare':prepare,'collect':collect,'report':trial.report}[sys.argv[1]](*(Path(a).resolve() for a in sys.argv[2:]))
