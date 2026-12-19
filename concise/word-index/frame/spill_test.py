"""Independent check of text storage before and after a thin host change."""
import hashlib, json, subprocess, sys
from pathlib import Path
work=Path(sys.argv[1]).resolve()
binaries=[work/name for name in sys.argv[2:]]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def meta(p):
    project=p.with_name(p.name+'.project')
    info=json.loads((project/'thin-bindings.json').read_bytes())
    assert sha(project/'program.o')==info['codegen']['object_sha256']
    return info
pinned={b:sha(b) for b in binaries}
assert len(pinned)==len(binaries)>0
print('source',sha(work/'letters.mec'))
for b in binaries:
    print(b.name,sha(b),meta(b)['memory_layout'],meta(b)['codegen'])
    assert meta(b)['memory_layout']=={'value_slots':31,'output_lines':2}
count=0
for n in (0,1,2,4095,4096,8191,8192,16383,16384,16385,32768,65535,65536,65537,500003):
    data=(b'abcdefghijk.'*(1+n//12))[:n]
    expected=data.translate(bytes.maketrans(b'abcdefghij',b'ABCDEFGHIJ'))+b'\n'+str(n).encode()+b'\n'
    for b in binaries:
        p=subprocess.run([b],input=data,capture_output=True,timeout=5)
        assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(p.returncode,b,n,p.stderr[:70])
    count+=1
for wire,expect in [('aßie\u0301','AßIE\u0301\n4\n'), ('a🚂bj','A🚂BJ\n4\n'),('ab\r\nc','AB\r\nC\n4\n')]:
    for b in binaries:
        p=subprocess.run([b],input=wire.encode(),capture_output=True,timeout=5)
        assert (p.returncode,p.stdout,p.stderr)==(0,expect.encode(),b''),(b,p.stdout,p.stderr)
    count+=1
for n in (0,16383,16384,65536):
    for b in binaries:
        p=subprocess.run([b],input=b'a'*n+b'\xff',capture_output=True,timeout=5)
        assert p.returncode!=0 and not p.stdout and b'UTF-8' in p.stderr,(b,p.returncode,p.stderr)
    count+=1
for b in binaries:assert sha(b)==pinned[b]
print(count,'checks passed for each of',len(binaries),'builds')
