"""Same-image position controls. All 34 positions remain, two positions run the same binary."""
from pathlib import Path
import sys,os,shutil,json,secrets,subprocess
from field_study import policy,write
from balanced_study import pt
import phases,daily_panel
def stage(arm):
    root=Path('same-'+arm).resolve()
    pt.require(root.is_relative_to('/private/tmp') and not root.exists(),'directory')
    plan=daily_panel.read(Path('phases/plan.json'))
    orig,= [p for name,p in daily_panel.visits(daily_panel.HERE) if p['dataset']=='original' and p['block']==0]
    pt.require(orig['cases']==plan['cases'] and plan['seed']==orig['seed'],'source plan')
    root.mkdir(mode=0o700)
    policy(root)
    wd=root/'private'
    wd.mkdir()
    src=Path('phases/private')
    for k in ('input','answers'):
        shutil.copytree(src/k,wd/k)
    for k,sha in plan['tools'].items():
        shutil.copyfile(src/k,wd/k)
        pt.require(pt.file_digest(wd/k)==sha,'tools changed')
    for key,case in list(plan['cases'].items()):
        original=key
        if key in ('p01','01-short'):
            original='p01' if arm=='c' else '01-short'
            case=dict(orig['cases'][original],key=orig['cases'][original]['key']+'@'+key,source_slot=original)
            plan['cases'][key]=case
            shutil.copyfile(src/'answers'/original,wd/'answers'/key)
        shutil.copytree(src/original,wd/key,symlinks=True)
        pt.require(pt.file_digest(wd/key/'solver')==case['exe'] and pt.file_digest(wd/'answers'/key)==case['stdout'],'image')
    plan.update(study='identical-'+arm,run_id=secrets.token_hex(16))
    write(wd/'plan.json',plan)
    write(root/'plan.json',plan)
    print(arm,pt.seal(plan))
if __name__=='__main__':
    for arm in ('mech','c'):stage(arm)
