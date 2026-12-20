"""Repeat the compaction study adding exact reservation for materialized text rows."""
import json,shutil,subprocess as sp
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
PRIOR=ROOT.parent/"text-keys"
sys.path.insert(0,str(PRIOR))
import link
from paired import read,require

from link import host,sha,NAMES
short=link.spare


def measured(text):
    old="""            let mut keys = Vec::new();
            visit_parts(ctx, parts, expected, sum_extents, |item| {"""
    new="""            let mut keys = Vec::new();
            // For stored rows we know the full number of spans before sorting.
            // Hint once, leaving borrowed views and failed reservations on
            // the ordinary checked growth path.
            if let Some(count) = parts.iter().try_fold(0usize, |n, &[owner, start, ..]| {
                if start != text_row::MATERIALIZED { return None; }
                n.checked_add(text_row::get(ctx, owner)?.len())
            }) {
                let _ = keys.try_reserve_exact(count);
            }
            visit_parts(ctx, parts, expected, sum_extents, |item| {"""
    require(text.count(old)==1,"missing wide sort")
    return short(text).replace(old,new)


link.ARMS=("base","spare","reserve")
link.ROOT=ROOT
import program_check
import bench
import day
program_check.ROOT=ROOT
day.ROOT=ROOT


def build(dest,compiler,tree,config,runtime,apps):
    dest.mkdir(mode=0o700)
    host.host = dest/"template"
    shutil.copytree(runtime,host.host,ignore=shutil.ignore_patterns("target"))
    names = {sha(p):p.stem[5:] for p in runtime.parent.glob("thin-*.o")}
    control = dest/"public"
    control.mkdir()
    app_ids = {}
    for i,name in enumerate(NAMES,1):
        folder = control / f"{i:02}-short"
        folder.mkdir()
        exe = folder/"solver"
        src = ROOT/(name+".mec")
        sp.run([compiler,'build','--backend','cranelift','--host','thin','--keep-project','--offline',
                '--workspace-root',tree,'--config',config,'--out',exe,src],check=True,stdout=sp.DEVNULL)
        obj = folder/"solver.project/program.o"
        code = read(obj.parent/"thin-bindings.json")["codegen"]
        require(code["backend"]=="cranelift" and sha(obj)==code["object_sha256"],"build identity")
        imports = sp.check_output(["nm","-u",obj],text=True)
        require(("mech_thin_flow_string_distinct_matrix" in imports)==(name!="labels"),"distinct import")
        require(("mech_thin_matrix_broadcast_indicator" in imports)==(name!="tag-set"),"indicator import")
        host.days[f"{i:02}"] = names[code["prebuilt_host_sha256"]]
        app_ids[name] = dict(compiler=sha(compiler),config=sha(config),source=sha(src),obj=sha(obj))
    host.days["07"] = "stack"
    base = read(apps/"builds.json")["cases"]["07-short"]
    for arm,edit in zip(link.ARMS,(lambda t:t,short,measured),strict=True):
        out = dest/arm
        out.mkdir()
        module = Path("src/string_map.rs")
        (host.host/module).write_text(edit((runtime/module).read_text()))
        objects = {kind:host.compile(kind,out) for kind in sorted(set(host.days.values()))}
        result = {}
        for i,name in [*enumerate(NAMES,1),(7,"07-short")]:
            d = f"{i:02}"
            dest_app = out/name
            dest_app.mkdir()
            source = apps if i==7 else control
            host.link(d,dest_app,objects[host.days[d]],source)
            meta = dict(exe=sha(dest_app/"solver"),prebuilt_host_sha256=sha(dest_app/"host.o"))
            if i==7:
                record = dict(base,**meta)
                if arm in ("base","spare"):
                    require(record==read(ROOT.parent/"text-keys/controls.json")[arm]["build"],"Day 7 identity")
                require(sha(dest_app/"app/program.o")==base["obj"],"application object")
                project = dest_app/"solver.project"
                project.mkdir()
                shutil.copyfile(dest_app/"app/program.o",project/"program.o")
                pins = read(apps/name/"solver.project/thin-bindings.json")
                pins["codegen"]["prebuilt_host_sha256"]=meta["prebuilt_host_sha256"]
                (project/"thin-bindings.json").write_text(json.dumps(pins,indent=2)+"\n")
                (out/"builds.json").write_text(json.dumps({"cases":{name:record}},indent=2)+"\n")
            else:
                result[name]=dict(**app_ids[name],**meta)
                require(sha(dest_app/"app/program.o")==result[name]["obj"],"public object")
                (out/name).rename(out/(name+".build"))
                shutil.copyfile(out/(name+".build")/"solver",out/name)
                (out/name).chmod(0o555)
        (dest/(arm+".json")).write_text(json.dumps(result,indent=2)+"\n")


def identities(folder):
    for a in ("base","spare"):
        name=a+".json"
        require(read(folder/name)==read(PRIOR/name),"changed reference programs")
    controls=read(folder/"controls.json")
    prior=read(PRIOR/"controls.json")
    require(all(controls[k]==prior[k] for k in ("base","spare")),"reference images")
    day.pin()


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"build":build,"test":program_check.test,"check":program_check.check,
     "prep":day.prep,"verify":identities,"run":bench.run,"report":bench.report,
     "private":day.report}[sys.argv[1]](*(Path(p).resolve() for p in sys.argv[2:]))
