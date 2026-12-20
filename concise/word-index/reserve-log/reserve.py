"""Reserve the file that receives child stdout before starting any preflight."""
from contextlib import ExitStack, contextmanager
import errno
import fcntl
import gzip
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys

# Darwin <sys/fcntl.h>. The companion C file checks these against the installed SDK.
PREALLOCATE = 42
ALLOCATE_ALL = 4
PHYSICAL_EOF = 3
STORE = struct.Struct('@Iiqqq')
MAX_U64 = (1 << 64) - 1


def reserve_empty(handle, length):
    if sys.platform != 'darwin' or STORE.size != 32:
        raise OSError(errno.ENOTSUP, 'requires Darwin fstore_t and F_PREALLOCATE')
    fd = handle.fileno()
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_size or info.st_blocks or handle.tell():
        raise ValueError('need an empty, unallocated regular file')
    if not 0 < length < 1 << 63:
        raise ValueError('reservation outside off_t')
    req = STORE.pack(ALLOCATE_ALL,PHYSICAL_EOF,0,length,0)
    amount = STORE.unpack(fcntl.fcntl(fd,PREALLOCATE,req))[-1]
    after = os.fstat(fd)
    if amount < length or after.st_blocks*512 < length:
        raise OSError(errno.ENOSPC, 'filesystem did not reserve the entire stream')
    if after.st_size or handle.tell():
        raise ValueError('reservation changed the logical record stream')
    return after.st_blocks*512


def capacity(pt, plans):
    """Use every event shape, all three hashes and the longest u64 duration."""
    size = 0
    preflight = 0
    count = 0
    charge = len(pt.canonical([None, '0'*64, MAX_U64, '0'*64, '0'*64]))+1-len(b'null')
    for _,plan in plans:
        events = 0
        for event in pt.schedule(plan):
            size += len(pt.canonical(event)) + charge
            events += 1
        needed = len(plan['cases'])*len(pt.WINDOWS)*(plan['rounds']+plan['warmups'])
        if events != needed or not events:
            raise ValueError('incomplete scheduled events')
        if not plan['block']:
            for key in plan['cases']:
                for w in pt.WINDOWS:
                    good = dict(key=key,window=w,case='0'*64,plan='0'*64,output='0'*64,ok=True)
                    # Reserve successful records and diagnostic room per failed preflight.
                    preflight += max(len(pt.canonical(good))+1,4096)
        count += events
    if not preflight or not size:
        raise ValueError('cannot start an empty panel')
    return dict(preflight=preflight,samples=size), count


@contextmanager
def streams(out, sizes):
    with ExitStack() as stack:
        handles = {}
        for phase in ('preflight','samples'):
            f = stack.enter_context((out/(phase+'.ndjson')).open('xb',buffering=0))
            reserve_empty(f,sizes[phase])
            handles[phase] = f
        yield handles
        for f in handles.values():
            os.fsync(f.fileno())


def write_visits(work, visits, pt, handles):
    """Use the same children, fds, stderr, sandbox and supervisor command as replay.collect."""
    for phase,tool in [('preflight','preflight.py'),('samples','collect.py')]:
        for label,plan in visits:
            if phase=='preflight' and plan['block']:
                continue
            print(phase,label,flush=True)
            subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',tool,pt.seal(plan)],
                           check=True,cwd=work/'private'/label,stdout=handles[phase])


def archive(out):
    # Keep the primary log even if post-run compression or verification fails.
    raw = out/'samples.ndjson'
    target = out/'samples.ndjson.gz'
    with raw.open('rb') as src, gzip.open(target,'xb',compresslevel=4) as dst:
        shutil.copyfileobj(src,dst)
    with raw.open('rb') as a, gzip.open(target,'rb') as b:
        while True:
            chunk=a.read(1<<20)
            if chunk!=b.read(1<<20):
                raise ValueError('different archive bytes')
            if not chunk:
                break


def collect(work, replay):
    """Future experiments only. Call after the experiment verifies its committed pins."""
    work = Path(work).resolve()
    if not work.is_relative_to('/private/tmp'):
        raise ValueError('use private scratch')
    out = work/'results'
    if any((out/name).exists() for name in ('preflight.ndjson','samples.ndjson',
                                               'samples.ndjson.gz','partial.ndjson.gz','by-order.csv')):
        raise FileExistsError('do not reuse a previous attempt')
    visits = replay.schedule(out)
    sizes,count = capacity(replay.pt,visits)
    print('records',count,'reserved byte request',sizes,flush=True)
    with streams(out,sizes) as handles:
        write_visits(work,visits,replay.pt,handles)
    archive(out)
    replay.report(out,True)
