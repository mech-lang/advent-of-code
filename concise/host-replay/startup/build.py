"""Rebuild private diagnostic hosts from an existing release, keeping every application object."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'dispatch'))
import host

CLASSES = ('small', 'line_small', 'stack')
ARMS = ('base', 's', 'z', '3', 'instrumented')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def timer(source):
    signature = '    extern "C" fn main() -> libc::c_int {'
    assert source.count(signature) == 1
    return source.replace(signature, signature+"""
        // Diagnostic copy only. Report after all work and the normal write.
        unsafe extern "C" {
            fn clock_gettime_nsec_np(clock: libc::clockid_t) -> u64;
        }
        let start = unsafe { clock_gettime_nsec_np(libc::CLOCK_UPTIME_RAW) };
        let result = invoke();
        let end = unsafe { clock_gettime_nsec_np(libc::CLOCK_UPTIME_RAW) };
        let delta = (end-start).to_le_bytes();
        if unsafe { libc::write(2, delta.as_ptr().cast(), delta.len()) } != 8 { return 1; }
        result
    }

    fn invoke() -> libc::c_int {""")


def build(template, images, root):
    assert root.is_relative_to('/private/tmp')
    root.mkdir(mode=0o700)
    host.host = root/'host'
    shutil.copytree(template, host.host, ignore=shutil.ignore_patterns('target'))
    host.root = root
    host.days = {}
    manifest = json.loads((images/'builds.json').read_bytes())
    classes = {digest(template.parent/f'thin-{c}.o'):c for c in CLASSES}
    for key, case in manifest['cases'].items():
        role = classes.get(case['prebuilt_host_sha256'])
        if role:
            assert key.endswith('-short')
            assert digest(images/key/'solver') == case['exe']
            assert digest(images/key/'solver.project/program.o') == case['obj']
            host.days[key[:2]] = role
    assert set(host.days.values()) == set(CLASSES)
    original = (template/'Cargo.toml').read_text()
    process = (template/'src/process.rs').read_text()
    for arm in ARMS:
        settings = original
        if arm in ('s','z','3'):
            level = '3' if arm == '3' else f'"{arm}"'
            settings, n = re.subn(r'(?m)^\[profile.release.package.line_small\]\nopt-level = "s"', '', original)
            assert n == 1
            for c in CLASSES:
                settings += f'\n[profile.release.package.{c}]\nopt-level = {level}\n'
        (host.host/'Cargo.toml').write_text(settings)
        (host.host/'src/process.rs').write_text(timer(process) if arm == 'instrumented' else process)
        out = root/'links'/arm
        out.mkdir(parents=True)
        objects = {c:host.compile(c, out) for c in CLASSES}
        for day, role in sorted(host.days.items()):
            key = day+'-short'
            folder = out/key
            folder.mkdir()
            host.link(day, folder, objects[role], images)
            if arm == 's' and role == 'line_small':
                assert digest(folder/'solver') == manifest['cases'][key]['exe']
            print('image', key, role, arm, digest(folder/'solver'), (folder/'solver').stat().st_size, flush=True)


if __name__ == '__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:]))
