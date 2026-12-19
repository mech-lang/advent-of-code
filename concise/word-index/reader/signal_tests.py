"""Independent small map with a reversed order, nonzero codes and a strict comparison."""
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identify(program):
    project = program.with_name(program.name + '.project')
    record = json.loads((project / 'thin-bindings.json').read_bytes())['codegen']
    obj = project / 'program.o'
    assert record['backend'] == 'cranelift' and record['profile'] == 'standard'
    assert digest(obj.read_bytes()) == record['object_sha256']
    symbols = subprocess.check_output(['nm', '-u', obj], text=True).split()
    readers = [s for s in symbols if 'mech_thin_stdin_' in s]
    assert len(readers) == 1 and '_mech_thin_joined_byte_bits' in symbols
    return dict(reader=readers[0], exe=digest(program.read_bytes()),
                obj=record['object_sha256'], host=record['prebuilt_host_sha256'])


def examples():
    for b in (b'', b'X', b'Y', b'Z', b'\n', b'\n\r\n', b'XX\nYYZZ', b'ZYX\r\nZX',
              b'ZZZZ', b'XY', b'ZY', b'ZYYX', b'XX\r', b'\r\r\n', b'Z X', b'\0',
              'XYü'.encode(), 'X\u0301Y'.encode(), b'\xff', b'\xc0\x80', b'Q\xff',
              b'\xf0\x9f\x81', b'XY\rZ\n', b'X\n\n\nY'):
        yield b
    for n in [15,16,17,31,32,33,63,64,65,127,128,129,255,256,511,512,
              8191,8192,8193,16383,16384,16385,32768,65536]:
        letters = (b'XXXZY' * (n//5+1))[:n]
        yield letters
        yield letters + b'\r\nZZ\r\nY'
        yield letters[:-1] + b'K'
        yield letters + b'\xff'
    r = random.Random(913047)
    for _ in range(80):
        yield b''.join(r.choice([b'X',b'Y',b'Z',b'\n',b'\r\n']) for _ in range(r.randrange(500)))


def reference(data, literal):
    try:
        data.decode('utf8')
    except UnicodeDecodeError:
        return 1, b'', b'stdin is not valid UTF-8\n'
    clean = data.replace(b'\r\n', b'').replace(b'\n', b'')
    levels = {88:42, 89:19, 90:7}
    try:
        words = [42]+[levels[c] for c in clean]
    except KeyError:
        return 1, b'', b'map lookup did not find a key\n'
    rises = sum(b>a for a,b in zip(words,words[1:]))
    priority = 1 if b'Z' in clean else 2 if b'Y' in clean else 3
    out = f'{words[-1]+rises}\n{priority+len(clean)}\n'.encode()
    return 0, out + (data+b'\n' if literal else b''), b''


def check(root):
    inputs = list(examples())
    assert len(inputs) == 200
    for name in ['peaks','literal']:
        results = {}
        for mode in ['textout','borrow']:
            exe = root / (name + '-' + mode)
            result = identify(exe)
            results[mode] = result
            expected = 'bytes' if (name, mode) == ('peaks','borrow') else 'text'
            assert result['reader'] == '_mech_thin_stdin_'+expected, (exe,result)
            h = hashlib.sha256()
            ok = 0
            for data in inputs:
                p = subprocess.run([exe], input=data, capture_output=True, timeout=10)
                oracle = reference(data, name=='literal')
                if (p.returncode,p.stdout,p.stderr) != oracle:
                    raise ValueError((exe, len(data), data[:20], p.returncode, p.stdout[:40], p.stderr[:100]))
                ok += p.returncode == 0
                h.update(bytes.fromhex(digest(data)+digest(p.stdout)+digest(p.stderr)))
                h.update(bytes([p.returncode]))
            assert digest(exe.read_bytes()) == result['exe']
            print(json.dumps(dict(command=exe.name, checks=len(inputs), accepted=ok,
                                  rejected=len(inputs)-ok, checks_sha256=h.hexdigest(), **result)))
        assert (name=='literal') == (results['textout']['obj']==results['borrow']['obj'])


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
