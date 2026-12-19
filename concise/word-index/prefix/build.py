"""Change the prefix for every host which embeds an input array."""
from pathlib import Path
import json
import shutil
import sys
from variants import host, sha, compile_group

KINDS = ["stream", "small", "frame", "line_small"]
ARMS = ["base", "buffer"]


def edit(src, arm, kind):
    if arm == "buffer":
        main = host.host / "src" / (kind + ".rs")
        text = main.read_text()
        old = "const INLINE_STDIN_BYTES: usize = 16 * 1024;"
        assert text.count(old) == 1
        main.write_text(text.replace(old, "const INLINE_STDIN_BYTES: usize = INLINE_TEXT_BYTES;"))
    return src


def build(apps, stock, controls, target):
    compile_group(apps, stock, target, ARMS, KINDS, edit)
    names = json.loads((controls / "scanned.json").read_text())
    assert len(names) == 14
    # Reuse the stream link recipe on independent signal applications. The
    # source for each is selected by its own object and published identity.
    day = next(d for d in host.days if host.days[d] == "stream")
    key = day + "-short"
    assert all(m["host"] == sha(target/"base"/key/"host.o") for m in names.values())
    dest = target / "examples"
    dest.mkdir()
    results = {}
    for arm in ARMS:
        (dest/arm).mkdir()
        base = target / arm
        stream = base / key / "host.o"
        signals = {}
        for name, meta in names.items():
            src = controls / "scanned" / name
            assert sha(src) == meta["exe"] and sha(src.with_suffix(".project")/"program.o") == meta["obj"]
            wd = base / name
            project = wd / "source" / key
            project.mkdir(parents=True)
            (project / "solver.project").symlink_to(src.with_suffix(".project"),target_is_directory=True)
            (project / "solver").symlink_to(src)
            host.link(day, wd, stream.read_bytes(), wd / "source")
            image = dest / arm / name
            shutil.copy(wd/"solver", image)
            signals[name] = dict(meta, host=sha(stream), exe=sha(image))
        (dest / (arm + ".json")).write_text(json.dumps(signals, indent=2)+"\n")
        results[arm] = {day+"-short": dict(host=sha(d/"host.o"), exe=sha(d/"solver"),
                          obj=sha(d/"app/program.o"), size=(d/"solver").stat().st_size)
                        for day in sorted(host.days) for d in [base/(day+"-short")]}
    (target / "images.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
