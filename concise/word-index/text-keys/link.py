"""Rebuild three ABI-compatible hosts without changing an application object."""
from pathlib import Path
import json,shutil,sys,subprocess as sp
from variants import host,sha
from variants7 import compact
from paired import read,require

ROOT = Path(__file__).resolve().parent
ARMS = ("base","compact","spare")
NAMES = ("tag-set","labels","census")


def spare(text):
    old = """                    for key in source.packed_keys() {"""
    new = """                    // Every input contributes at most one word. Write the next
                    // candidate unconditionally, committing it only on a cache miss.
                    let start = packed.len();
                    let tail = packed.spare_capacity_mut();
                    let mut kept = 0;
                    for key in source.packed_keys() {"""
    body = """                        if *slot != key {
                            *slot = key;
                            packed.push(key.swap_bytes());
                        }
                    }"""
    replace = """                        tail[kept].write(key.swap_bytes());
                        kept += usize::from(*slot != key);
                        *slot = key;
                    }
                    // SAFETY: try_reserve above guarantees source.len() spare
                    // words. Each increment follows an initialized write at
                    // that position. Even on a wide key, only the prefix of
                    // committed words becomes visible.
                    unsafe { packed.set_len(start + kept) };"""
    require(text.count(old)==text.count(body)==1,"changed template")
    return text.replace(old,new).replace(body,replace)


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
    for arm,edit in zip(ARMS,(lambda t:t,compact,spare),strict=True):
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
                if arm!="spare":
                    require(record==read(ROOT.parent/"stages-seven/controls.json")[arm]["build"],"Day 7 identity")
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


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*(Path(a).resolve() for a in sys.argv[1:]))
