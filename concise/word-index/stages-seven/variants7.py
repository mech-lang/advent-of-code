"""Build short-key prototypes in a private copy of the standard runtime."""
from pathlib import Path
from variants import host,sha
import json,sys,shutil

KEY = "07-short"
ARMS = ["base","compact","slots","both"]


def compact(s):
    return s.replace("""                    for key in source.packed_keys() {""","""                    // At most one key per input cell. A duplicate writes
                    // the next spare word without advancing the cursor.
                    let mut used = packed.len();
                    packed.resize(used + source.len(), 0);
                    for key in source.packed_keys() {""").replace("""                        if *slot != key {
                            *slot = key;
                            packed.push(key.swap_bytes());
                        }
                    }""","""                        packed[used] = key.swap_bytes();
                        used += usize::from(*slot != key);
                        *slot = key;
                    }
                    packed.truncate(used);""")


def slots(s):
    # Store the inverse of the length-tagged key. A packed UTF-8 key
    # cannot have more than seven bytes, so zero always denotes empty.
    s = s.replace("    const EMPTY: u32 = u32::MAX;\n", "")
    s = s.replace("let (word, col) = self.slots[i];", "let word = self.slots[i].0;")
    s = s.replace("col == Self::EMPTY || word == key", "word == 0 || word == !key")
    s = s.replace("""        let (_, column) = self.slots[self.slot(key)?];
        (column != Self::EMPTY).then_some(column)""","""        let (word, column) = self.slots[self.slot(key)?];
        (word != 0).then_some(column)""")
    s = s.replace("slots.resize(size, (0, Self::EMPTY));", "slots.resize(size, (0, 0));")
    s = s.replace("index.slots[i].1 != Self::EMPTY","index.slots[i].0 != 0")
    return s.replace("index.slots[i] = (key, col as u32);", "index.slots[i] = (!key, col as u32);")


def build(apps, runtime, root):
    root.mkdir(mode=0o700)
    host.host = root/"template"
    shutil.copytree(runtime,host.host,ignore=shutil.ignore_patterns("target"))
    host.days["07"] = "stack"
    codes = {"string_map":compact,"text_row":slots}
    for a in ARMS:
        out = root/a
        out.mkdir()
        manifest = json.loads((apps/"builds.json").read_bytes())
        control = manifest["cases"][KEY]
        assert sha(runtime.parent/"thin-stack.o") == control["prebuilt_host_sha256"]
        for n,change in codes.items():
            path = Path("src")/(n+".rs")
            raw = (runtime/path).read_text()
            new = change(raw) if a in ("both",change.__name__) else raw
            assert (new!=raw)==(a in ("both",change.__name__))
            (host.host/path).write_text(new)
        obj = host.compile("stack",out)
        place = out/KEY
        place.mkdir()
        host.link("07",place,obj,apps)
        assert sha(place/"app/program.o") == control['object_sha256'] == control["obj"]
        if a == "base":
            assert sha(place/"host.o") == control["prebuilt_host_sha256"]
        project = place/"solver.project"
        project.mkdir()
        shutil.copyfile(place/"app/program.o",project/"program.o")
        config = json.loads((apps/KEY/"solver.project/thin-bindings.json").read_bytes())
        config["codegen"]["prebuilt_host_sha256"] = sha(place/"host.o")
        (project/"thin-bindings.json").write_text(json.dumps(config,indent=2)+"\n")
        meta = dict(control,exe=sha(place/"solver"),**config["codegen"])
        (out/"builds.json").write_text(json.dumps(dict(cases={KEY:meta}),indent=2)+"\n")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*(Path(p).resolve() for p in sys.argv[1:]))
