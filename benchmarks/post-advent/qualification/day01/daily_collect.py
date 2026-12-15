"""Run a frozen native replay under a read-only macOS sandbox. Emit one JSON record per process."""
import ctypes as c
import fcntl
import json
import os
import signal
import stat
import subprocess
import sys
import termios
import time
from array import array
from pathlib import Path

if __package__:
    from .protocol import (COMMAND, ENV, GENERAL, RETAINED, TUNED, digest, file_digest,
                           record, require, schedule, seal, validate)
else:
    from protocol import (COMMAND, ENV, GENERAL, RETAINED, TUNED, digest, file_digest,
                          record, require, schedule, seal, validate)

CAP = 65536


class Trace(c.Structure):
    _fields_ = [('started', c.c_uint64), ('count', c.c_uint64), ('length', c.c_uint64),
                ('done', c.c_uint64 * CAP), ('ends', c.c_uint32 * CAP), ('data', c.c_char * (CAP + 1))]


def shared_cache():
    uuid = c.create_string_buffer(16)
    require(c.CDLL(None)._dyld_get_shared_cache_uuid(uuid), 'no dyld shared cache')
    return uuid.raw.hex()


def image(pid):
    path = c.create_string_buffer(4096)
    require(c.CDLL(None).proc_pidpath(pid, path, len(path)) > 0, 'unobserved process image')
    return Path(os.fsdecode(path.value))


def timeout(*_):
    raise TimeoutError('incomplete process or pipe')


def check_image(case, executable):
    require(case['backend'] == 'native' and case['profile'] in (GENERAL, RETAINED, TUNED, 'thin-general-indexed-v2')
            and case['command'] == COMMAND and case['env'] == ENV, 'backend or command mismatch')
    require((case['profile'] == RETAINED) == (case['lang'] != 'Mech'), 'wrong compiler class')
    if case['profile'] in (GENERAL, 'thin-general-indexed-v2'):
        report = case['build']
        require(report['backend'] == 'cranelift' and report['profile'] == case['profile']
                and report['exe'] == case['exe'] and report['source'] == case['source']
                and report['object_sha256'] == report['obj'], 'fallback or different object')
    st = executable.lstat()
    require(stat.S_ISREG(st.st_mode) and not st.st_mode & 0o222, 'image must be immutable during replay')
    data = executable.read_bytes()
    require(data[:8] == bytes.fromhex('cffaedfe0c000001') and digest(data) == case['exe'],
            'unexpected executable')
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def available(fd):
    count = array('i', [0])
    fcntl.ioctl(fd, termios.FIONREAD, count, True)
    return count[0]


def start_meter():
    dll = c.CDLL(str(Path('meter.dylib').resolve()))
    dll.meter_result.restype = c.POINTER(Trace)
    dll.meter_send.argtypes = (c.c_int, c.c_int, c.c_char_p, c.c_size_t)
    dll.meter_send.restype = c.c_uint64
    require(dll.meter_start() == 0, 'cannot start reader')
    return dll


def measure(dll, window, folder, case):
    data = Path('input', str(case['day'])).read_bytes()
    oracle = Path('answers', folder.name).read_bytes()
    require(len(data) > 1 and digest(data) == case['input'] and digest(oracle) == case['stdout'],
            'input or oracle changed')
    path = folder / 'solver'
    before = check_image(case, path)
    read, write = os.pipe()
    p = None
    signal.setitimer(signal.ITIMER_REAL, 12)
    try:
        begin = time.perf_counter_ns()
        p = subprocess.Popen(COMMAND, cwd=folder, env=ENV, stdin=read, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, bufsize=0, start_new_session=True)
        require(image(p.pid) == path, 'launched another image')
        if window == 'resident':
            require(os.write(write, data[:1]) == 1, 'readiness byte failed')
            while available(read):
                require(p.poll() is None, 'exited before consuming the readiness byte')
                time.sleep(0.00025)
            require(image(p.pid) == path and not available(p.stdout), 'early output or process change')
            data = data[1:]
        os.close(read)
        read = None
        t0 = dll.meter_send(p.stdout.fileno(), write, data, len(data))
        write = None
        status = p.wait()
        end = time.perf_counter_ns()
        trace = dll.meter_result().contents
        require(t0 and trace.started == t0 and 0 < trace.length <= CAP
                and trace.count and trace.ends[trace.count - 1] == trace.length, 'incomplete reader trace')
        output = c.string_at(c.addressof(trace) + Trace.data.offset, trace.length)
        out_hash = validate(output, p.stderr.read(), status, oracle)
        ns = end - begin if window == 'launch' else trace.done[trace.count - 1] - t0
        require(ns > 0 and check_image(case, path) == before, 'image changed or invalid time')
        return ns, out_hash
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if p:
            if p.poll() is None:
                p.kill()
                p.wait()
            p.stdout.close()
            p.stderr.close()
        for fd in (read, write):
            if fd is not None:
                os.close(fd)



def schedule(plan):
    import random
    rnd = random.Random(plan['seed'])
    keys = sorted(plan['cases'])
    for n in range(-plan['warmups'], plan['rounds'], 2):
        orders = {w: rnd.sample(keys, k=len(keys)) for w in ['launch', 'resident']}
        for side in range(2):
            for window in rnd.sample(list(orders), k=2):
                order = orders[window]
                for index, code in enumerate(order if not side else reversed(order)):
                    yield [n+side, 1, window, index, code]


def collect(pin):
    plan = json.loads(Path('daily.json').read_text())
    require(seal(plan) == pin and plan['dyld_uuid'] == shared_cache(), 'unapproved plan or system cache')
    require(plan['python'] == file_digest(sys.executable), 'another supervisor')
    for path, expected in plan['tools'].items():
        require(file_digest(path) == expected, 'collector changed')
    root = Path.cwd().resolve()
    for name, case in plan['cases'].items():
        folder = root / name
        require(folder.resolve() == folder and folder.parent == root, 'case path changed')
        check_image(case, folder / 'solver')
        links = sorted(str(x.relative_to(folder)) for x in folder.rglob('*') if x.is_symlink())
        require(links == case['stdin_aliases'] and
                all(os.readlink(folder / x) == '/dev/stdin' for x in links), 'unexpected input route')
        require(all(x.is_symlink() or x.is_dir() or x == folder / 'solver'
                    for x in folder.rglob('*')), 'unlisted file')
    signal.signal(signal.SIGALRM, timeout)
    dll = start_meter()
    for event in schedule(plan):
        case = plan['cases'][event[-1]]
        try:
            ns, output = measure(dll, event[2], root / event[-1], case)
        except Exception as exc:
            raise RuntimeError(f'Failed event {event}') from exc
        print(json.dumps(record(pin, event, seal(case), ns, output), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    collect(sys.argv[1])
