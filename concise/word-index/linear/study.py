"""Exercise proved integer ranges and failing alternatives on independent inputs."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT.parent / x) for x in ('stages', 'records', 'reader')]
import measure
import programs
from paired import require, read, pt

ARMS = ('base', 'proof')
NAMES = 'debit empty events late-high limit meters peaks rates search spare'.split()
FIELDS = 'arm name exe case input status output error'.split()
INVALID = 1, b'', b'thin native entry failed\n'
OVERFLOW = 1, b'', b'arithmetic overflow\n'
MAX = 2**64-1


def build(root, arm, compiler, tree, config):
    require(arm in ARMS, 'unknown arm')
    folder = root/arm
    folder.mkdir(parents=True)
    records = {}
    for name in NAMES:
        src = ROOT/(name+'.mec')
        exe = folder/name
        sp.run([compiler,'build','--backend','cranelift','--host','thin',
                '--keep-project','--offline','--workspace-root',tree,'--config',
                config,'--out',exe,src],check=True,stdout=sp.DEVNULL)
        obj = exe.with_suffix('.project')/'program.o'
        code = read(obj.parent/'thin-bindings.json')['codegen']
        require(code['backend']=='cranelift' and code['object_sha256']==pt.file_digest(obj),
                'wrong compiler output')
        records[name] = audit(exe, obj, code['prebuilt_host_sha256']) | dict(
            compiler=pt.file_digest(compiler),source=pt.file_digest(src),config=pt.file_digest(config))
    (root/(arm+'.json')).write_text(json.dumps(records,indent=2)+'\n')


def audit(exe, obj, host):
    lines = sp.check_output(['otool','-tvV',obj],text=True).splitlines()
    terms = [s.split()[1] for s in lines if s and s[0].isdigit()]
    return dict(obj=pt.file_digest(obj),exe=pt.file_digest(exe),host=host,
                imports=sorted(sp.check_output(['nm','-u',obj],text=True).split()),
                disassembled=len(terms),umulh=terms.count('umulh'))


def day(root):
    for arm in ARMS:
        folder = root/arm/'02-short'
        record = read(root/arm/'builds.json')['cases']['02-short']
        print(arm, json.dumps(audit(folder/'solver',folder/'solver.project/program.o',
                                    record['prebuilt_host_sha256']),sort_keys=True))


def ok(*values):
    return 0, ''.join(str(v)+'\n' for v in values).encode(), b''


def oracle(name, data):
    if name == 'events':
        return ok(max(0,1_000_000-max(0,(int(data)-11)//3)))
    if name in ('peaks','search'):
        result = programs.reference('peaks',data)
        if name=='search' and result[0]==0 and not data.strip(b'\r\n'):
            return INVALID
        return result
    status, answer, error = programs.reference('window-gt',data)
    if status: return status, answer, error
    rises, last = map(int,answer.splitlines())
    length = 1 + len(data.replace(b'\r\n',b'').replace(b'\n',b''))
    weighted = 9*rises + last
    if name=='rates':
        # 3*i+11 > weighted, using mathematical integers for the oracle.
        return ok(max(0,length-max(0,(weighted-11)//3)),weighted)
    if name=='meters': return ok(weighted,16*(length-1))
    if name=='limit': return OVERFLOW if rises*MAX+last > MAX else ok(last,last)
    if name=='empty': return INVALID
    if name=='late-high': return OVERFLOW if length>1 else ok(1,last)
    if name=='debit': return OVERFLOW if rises>=7 else ok(6-rises,last)
    if name=='spare': return ok(length-rises-1,last)
    raise ValueError(name)


def inputs(name, seed):
    rng = random.Random(seed)
    if name=='events':
        for v in [0,11,13,14,15,3000010,3000011,3000012,MAX,*[rng.randrange(3100000) for _ in range(11)]]:
            yield (str(v)+'\n').encode()
        return
    yield from programs.signal_tests.examples()
    for n in range(12): yield b'XY'*n
    for _ in range(48):
        n = rng.randrange(1,4097)
        raw = rng.randbytes(n).translate(bytes(b'ZYX'[i%3] for i in range(256)))
        width = rng.randrange(1,135)
        yield b'\r\n'.join(raw[i:i+width] for i in range(0,n,width))


def cases(root, execute):
    seed = int((root/'seed.txt').read_text())
    for arm in ARMS:
        records = read(root/(arm+'.json'))
        for name in NAMES:
            image = records[name]['exe']
            exe = root/arm/name
            for i,data in enumerate(inputs(name,seed)):
                expect = oracle(name,data)
                if execute:
                    require(pt.file_digest(exe)==image,'changed binary')
                    p = sp.run([exe],input=data,capture_output=True,timeout=10)
                    require(pt.file_digest(exe)==image and (p.returncode,p.stdout,p.stderr)==expect,
                            f'failed {arm} {name} {i} expected {expect!r}, got {p.returncode}, {p.stdout!r}, {p.stderr!r}')
                yield arm,name,image,i,pt.digest(data),expect[0],pt.digest(expect[1]),pt.digest(expect[2])


def check(root):
    w = csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(FIELDS)
    w.writerows(cases(root,True))


def workloads():
    rng = random.Random(8119414)
    for n in measure.SIZES:
        for width in measure.WIDTHS:
            letters = rng.randbytes(n).translate(bytes(b'XYZ'[i%3] for i in range(256)))
            lines = [letters] if not width else [letters[i:i+width] for i in range(0,n,width)]
            data = b'\r\n'.join(lines) + b'\n'
            status,answer,err = oracle(measure.PROGRAM,data)
            require(not status and not err,'reference')
            yield (n,width),(data,answer)


measure.ARMS = ARMS
measure.N = 128
measure.SIZES = [1024,65536,1048576]
measure.WIDTHS = [0,79,8]
measure.PROGRAM = 'rates'
measure.workload = workloads


if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    cmd = sys.argv[1]
    root = Path(sys.argv[2]).resolve()
    if cmd=='build':
        build(root,sys.argv[3],*(Path(x).resolve() for x in sys.argv[4:]))
    else:
        {'day':day,'check':check,'measure':measure.run,'report':measure.report}[cmd](root)
