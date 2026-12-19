"""Development comparison of loader work for the complete small-host cohort."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "host-replay/dispatch"))
import host

ARMS = ["base", "defer", "page", "together", "page-size", "together-size"]
EXTRA = """        deferred_function!(read, c"read", (fd: libc::c_int, ptr: *mut c_void, n: usize) -> libc::ssize_t);
        deferred_function!(sigaction, c"sigaction", (sig: libc::c_int, new: *const libc::sigaction, old: *mut libc::sigaction) -> libc::c_int);
"""


def late(source):
    # Keep write and errno directly available for resolver diagnostics.
    needle = "        deferred_function!(memcpy,"
    assert source.count(needle) == 1
    source = source.replace(needle, EXTRA + needle)
    for name in ("read", "sigaction"):
        source = source.replace("libc::" + name + "(", "deferred::" + name + "(", 1)
    return source


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def screen(template, images, scratch, fixtures):
    assert scratch.is_relative_to("/private/tmp")
    scratch.mkdir(mode=0o700)
    host.host = scratch / "template"
    shutil.copytree(template, host.host, ignore=shutil.ignore_patterns("target"))
    cargo = (template / "Cargo.toml").read_text()
    base = (template / "src/process.rs").read_text()
    with (HERE / "page.patch").open("rb") as diff:
        page = subprocess.check_output(["patch", "-s", "-o", "-", str(template / "src/process.rs")],
                                       stdin=diff).decode()
    selected = digest(template.parent / "thin-small.o")
    cases = json.loads((images / "builds.json").read_bytes())["cases"]
    for name, c in cases.items():
        if c["prebuilt_host_sha256"] == selected:
            assert digest(images / name / "solver.project/program.o") == c["obj"]
            host.days[name[:2]] = "small"
    assert len(host.days) == 5
    for arm in ARMS:
        out = scratch / arm
        out.mkdir()
        src = base if arm in ("base", "defer") else page
        if arm in ("defer", "together", "together-size"):
            src = late(src)
        (host.host / "src/process.rs").write_text(src)
        size = '\n[profile.release.package.small]\nopt-level = "s"\n'
        (host.host / "Cargo.toml").write_text(cargo + (size if arm.endswith("-size") else ""))
        binary = host.compile("small", out)
        if arm == "base":
            assert sha256(binary).hexdigest() == selected
        for day in sorted(host.days):
            folder = out / (day + "-short")
            folder.mkdir()
            host.link(day, folder, binary, images)
            if arm == "base":
                assert digest(folder / "solver") == cases[folder.name]["exe"]
    trial = HERE.parents[1] / "host-replay/linker/trial.py"
    with (scratch / "loader.csv").open("x") as stream:
        subprocess.run([sys.executable, "-B", trial, scratch, fixtures, *ARMS],
                       stdout=stream, check=True)


if __name__ == "__main__":
    screen(*(Path(s).resolve() for s in sys.argv[1:]))
