"""Exercise an unrelated single-line text pipeline. No private inputs are used."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check(exe):
    before = sha(exe)
    project = exe.with_name(exe.name + '.project')
    identity = json.loads((project / 'thin-bindings.json').read_bytes())
    build = identity['codegen']
    assert identity['entry'] == 'mech_standalone_line_entry'
    assert build['backend'] == 'cranelift' and build['profile'] == 'standard'
    assert build['object_sha256'] == sha(project / 'program.o')
    print(exe.name, before, build['object_sha256'], build['prebuilt_host_sha256'])
    count = 0
    for n in [0, 1, 7, 64, 127, 128, 129, 4096, 8191, 8192, 8193,
              16383, 16384, 16385, 32768, 65535, 65536, 65537, 500003]:
        data = (b'x-xbb'* (1 + n//5))[:n]
        expected = b'(' + data.replace(b'x', b'XY') + b')\n'
        p = sp.run([exe], input=data, capture_output=True, timeout=10)
        assert (p.returncode, p.stdout, p.stderr) == (0, expected, b''), (n, p.stderr[:80])
        count += 1
    for value in ['x\r\n\r\nxx', 'x🦊y', 'a' * 16383 + '猫x', 'x\n' + 'e\u0301'*8192]:
        p = sp.run([exe], input=value.encode(), capture_output=True, timeout=10)
        assert (p.returncode, p.stdout, p.stderr) == (0, ('(' + value.replace('x','XY') + ')\n').encode(), b'')
        count += 1
    for n in [0, 16383, 16384, 65536]:
        p = sp.run([exe], input=b'x'*n + b'\xff', capture_output=True, timeout=10)
        assert p.returncode > 0 and b'UTF-8' in p.stderr and not p.stdout, n
        count += 1
    read, write = os.pipe()
    os.close(read)
    try:
        p = sp.run([exe], input=b'abc', stdout=write, stderr=sp.PIPE, timeout=5)
        assert p.returncode > 0 and p.stderr, (p.returncode, p.stderr)
        count += 1
    finally:
        os.close(write)
    assert sha(exe) == before
    print(count, 'correct checks')
    return build

if __name__ == '__main__':
    images = [check(Path(path).resolve()) for path in sys.argv[1:]]
    assert len(images) >= 2 and len({im['object_sha256'] for im in images}) == 1
    assert len({im['prebuilt_host_sha256'] for im in images}) >= 2
