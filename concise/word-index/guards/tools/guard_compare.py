"""Stage new and old compiler output. Keep the program object hash in each record."""
from variants import *
def stage(old, new, base, group):
    m1,m2=(json.loads((p/'builds.json').read_bytes())['cases'] for p in (old,new))
    assert m1.keys()==m2.keys()
    target=base/'guard-pairs'
    target.mkdir(mode=0o700)
    for name,m,folder in [('base',m1,old),('checks',m2,new)]:
        d=target/name
        d.mkdir()
        for k,b in m.items():
            if m1[k]['exe']==m2[k]['exe']: continue
            assert set(x for x in b if m1[k][x]!=m2[k][x])=={'exe','obj','object_sha256'}
            for p,field in [('solver','exe'),('solver.project/program.o','obj')]:
                assert sha(folder/k/p)==b[field]
            dst=d/k
            dst.mkdir()
            shutil.copyfile(folder/k/'solver',dst/'solver')
            (dst/'solver').chmod(0o555)
            (dst/'app').mkdir()
            shutil.copyfile(folder/k/'solver.project/program.o',dst/'app/program.o')
    for name,arm,path in [('pool','inline-pool-direct',new),('local','inline-pool-direct',old)]:
        key='05-short'
        dst=target/name/key
        dst.mkdir(parents=True)
        host.days['05']='stack'
        host.link('05',dst,(group/arm/key/'host.o').read_bytes(),path)
        if name=='local':assert sha(dst/'solver')==sha(group/arm/key/'solver')
if __name__=='__main__':
    stage(*map(lambda p:Path(p).resolve(),sys.argv[1:]))
