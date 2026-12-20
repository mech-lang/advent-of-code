"""Repeat the compaction study with sort storage reused as output offsets."""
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
    src=short(text)
    require(src.count("let mut packed = Vec::new();")==2,"unexpected buffer count")
    return src.replace("let mut packed = Vec::new();","let mut packed = Vec::<usize>::new();",1).replace(
        "tail[kept].write(key.swap_bytes());", """let Ok(word) = usize::try_from(key.swap_bytes()) else {
                            wide = true;
                            break;
                        };
                        tail[kept].write(word);""").replace("drop(packed);","row.reuse_offsets(packed);").replace(
        "row.push_sorted_keys(&packed)?","row.push_sorted_keys(packed)?")


def offsets(text):
    start=text.index("    // Each key was produced")
    end=text.index("    // Tuple columns",start)
    body=text[start:end].replace("keys: &[u64]", "mut keys: Vec<usize>")
    body=body.replace("        self.ends.try_reserve(keys.len()).map_err(|_| STORAGE)?;", """        // An empty row can take ownership of the sort buffer. Avoid
        // retaining excess capacity after highly repetitive input.
        let reuse = self.ends.is_empty() && keys.capacity() <= keys.len().saturating_mul(2);
        if !reuse {
            self.ends.try_reserve(keys.len()).map_err(|_| STORAGE)?;
        }""")
    body=body.replace("        for &key in keys {", """        let mut count = 0;
        for i in 0..keys.len() {
            let key = keys[i] as u64;""")
    body=body.replace("            self.ends.push(used);", """            // At most one output per consumed key, so the unread tail is intact.
            keys[count] = used;
            count += 1;""")
    body=body.replace("        Ok(())", """        keys.truncate(count);
        if reuse {
            self.ends = keys;
        } else {
            self.ends.extend_from_slice(&keys);
        }
        Ok(())""")
    code=text[:start]+"""    // A wide key switches to sorting borrowed spans. Reuse the
    // discarded scratch allocation for the offsets those spans need.
    pub(super) fn reuse_offsets(&mut self, mut scratch: Vec<usize>) {
        if self.ends.is_empty() && scratch.capacity() > self.ends.capacity()
            && scratch.capacity() <= scratch.len().saturating_mul(2)
        {
            scratch.clear();
            self.ends = scratch;
        }
    }

"""+body+text[end:]
    return code.replace("row.push_sorted_keys(&keys)", "row.push_sorted_keys(keys.map(|x| x as usize).to_vec())")


link.ARMS=("base","spare","storage")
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
        row = Path("src/text_row.rs")
        code = (runtime/row).read_text()
        (host.host/row).write_text(offsets(code) if arm=="storage" else code)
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
