"""Verify linked hosts against all pinned inputs without producing a release inventory."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ordered"))
import private_checks


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(scan, target, private):
    cases = json.loads((scan / "builds.json").read_bytes())["cases"]
    images = json.loads((target / "images.json").read_bytes())
    if set(images) != {"base", "buffer"} or set(images["base"]) != set(images["buffer"]):
        raise ValueError("unpaired builds")
    if {cases[k]["day"] for k in images["base"]} != {1, 2, 3, 4, 5, 8, 11}:
        raise ValueError("wrong host inventory")
    folder = target / "validate"
    folder.mkdir()
    for key, info in cases.items():
        src = scan / key
        if key in images["base"]:
            for arm, entries in images.items():
                meta = entries[key]
                candidate = target / arm / key
                if (meta["obj"] != info["obj"] or meta["obj"] != digest(candidate / "app/program.o")
                        or meta["host"] != digest(candidate / "host.o")
                        or meta["exe"] != digest(candidate / "solver")
                        or meta["size"] != (candidate / "solver").stat().st_size):
                    raise ValueError((arm, key, "identity"))
            if images["base"][key]["exe"] != info["exe"]:
                raise ValueError((key, "baseline link drift"))
            changed = images["buffer"][key]
            info.update(exe=changed["exe"], prebuilt_host_sha256=changed["host"])
            src = target / "buffer" / key
        (folder / key).symlink_to(src, target_is_directory=True)
    (folder / "builds.json").write_text(json.dumps({"cases": cases}, indent=2) + "\n")
    private_checks.check(folder, private, folder)


if __name__ == "__main__":
    check(*(Path(x).resolve() for x in sys.argv[1:]))
