"""Rebuild the release host via prebuild_thin::build; relink identical Cranelift objects."""
from argparse import Namespace
import contextlib, json, os, shutil, sys, subprocess as sp
from pathlib import Path
import check
from paired import require,read
from variants import host,sha
from field_study import write

def produce(mech, out):
    out.mkdir()
    src = out/'entry.rs'
    src.write_text('#[path='+json.dumps(str(mech/'src/cli/commands/prebuild_thin.rs'))+'] mod host;\n'
                   'fn main()->std::io::Result<()> { host::build() }\n')
    sp.run(['rustc','--edition=2024',src,'-o',out/'build'],check=True)
    sp.run([out/'build'],cwd=mech,env=dict(os.environ,OUT_DIR=str(out)),check=True)

def link(days, source, out, before, after):
    kinds={sha(o):o.name for o in before.glob('thin-*.o')}
    images={'before':{},'after':{}}
    for key, info in days.items():
        d=key.split('-')[0]
        obj=kinds[info['prebuilt_host_sha256']]
        kind=obj[5:-2]
        require(kind in {'small','stream','line_small'},'expected inline host')
        host.days[d]=kind
        for role,folder in [('before',before),('after',after)]:
            wd=out/role/key
            wd.mkdir(parents=True)
            host.link(d,wd,(folder/obj).read_bytes(),source)
            require(sha(wd/'app/program.o')==info['obj']==info['object_sha256'],'application hash')
            meta=dict(info,exe=sha(wd/'solver'),prebuilt_host_sha256=sha(wd/'host.o'))
            if role=='before':require(info==meta,'release executable drift')
            images[role][key]=meta
    return images

def prepare(compiler, tree, old, new, target):
    from focused_pair import OLD,Q
    expected=read(OLD)
    require(sha(compiler)==expected['compiler'],'CLI changed')
    products=target/'applications'
    products.mkdir(parents=True)
    args=Namespace(mech=compiler,workspace=tree,work=products)
    days={}
    for d in (1,8):
        k=f'{d:02}-short'
        days[k]=check.build(d,'short',args)
        require(days[k]==expected['cases'][k],'different build')
    write(target/'images.json',link(days,products,target,old,new))
    # Non-Advent inline reader exercising text fields and Unicode. Use the CLI test itself.
    test=(tree/'tests/canonical_native_build.rs').read_text().split('fn public_thin_host_borrows_bounded_last_words() {')[1]
    field=products/'fields.mec'
    field.write_text(test.split('r#"')[1].split('"#,')[0])
    sources={'fields':field,'direct':Q/'cuts/direct.mec'}
    controls={}
    for name,src in sources.items():
        key=name+'-short'
        folder=products/key
        folder.mkdir()
        argv=[compiler,*days['01-short']['flags'],'--workspace-root',tree,'--config',
              check.source(1).with_name('run.mcfg'),'--out',folder/'solver',src]
        sp.run(argv,check=True,cwd=check.ROOT,stdout=sp.DEVNULL)
        cfg=read(folder/'solver.project/thin-bindings.json')['codegen']
        require(cfg['backend']=='cranelift','fallback')
        controls[key]=dict(cfg,source=sha(src),exe=sha(folder/'solver'),obj=cfg['object_sha256'])
    write(target/'controls.json',link(controls,products,target,old,new))

if __name__=='__main__':
    {'produce':produce,'prepare':prepare}[sys.argv[1]](*(Path(p).resolve() for p in sys.argv[2:]))
