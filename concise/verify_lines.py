"""Non-puzzle stdin, spill, and final line tests for the two compilers."""
from pathlib import Path
from hashlib import sha256

import os
import subprocess
import sys
from window_study import previous, read, pt, BUILD

def check(before, after, directory):
    folder = Path(directory).resolve()
    folder.mkdir()
    source = folder/'example.mec'
    expected = read(previous.ARCHIVE, 'builds.json')['compiler']
    current = read(Path(__file__).resolve().parent/'windows', 'builds.json')
    pt.require(pt.seal(current) == BUILD, 'changed release')
    head = '+> text/*\n+> @input := cli/stdin\n+> @output := cli/stdout\n\n'
    programs = [
        ('@input/text',lambda x:x),
        ('lines(@input/text)[1]', lambda x:x.split(b'\n')[0]),
        ('lines(@input/text)[1] + "Ω"',lambda x:x.split(b'\n')[0]+bytes('Ω','utf8')),
        ('"☀" + @input/text',lambda x:'☀'.encode()+x),
    ]
    config = previous.ROOT/'day-08/run.mcfg'
    for raw,pin in [(before,expected),(after,current['compiler'])]:
        cli = Path(raw).resolve()
        pt.require(pt.file_digest(cli) == pin, 'wrong compiler')
        digest = sha256()
        for i,(expr,answer) in enumerate(programs):
            source.write_text(head+'@output/line <- '+expr+'\n')
            binary = folder/(pin[:8]+'-'+str(i))
            subprocess.run([cli,'build','--host','thin','--backend','cranelift','--offline',
                            '--workspace-root',os.environ['M'],'--config',config,'--out',binary,source],
                           check=True,cwd=folder,stdout=subprocess.DEVNULL)
            tests = [b'a'*n for n in (1,254,255,256,257,8188,8189,8190,8191,8192,8193,
                                      16380,16381,16382,16383,16384,16385,65537,262144)]
            tests += [b'Z'*n + b'\ntail' for n in (3,8187,8188,8189,8190,16384)]
            tests += ['e\u0301🐱\nabc'.encode(),b'Z'*65537+b'\n\xff']
            for data in tests:
                result = subprocess.run([binary],input=data,capture_output=True,timeout=8)
                if data.endswith(b'\xff'):
                    pt.require(result.returncode==1 and not result.stdout and result.stderr, 'invalid UTF-8')
                    want = b''
                else:
                    want = answer(data)+b'\n'
                    pt.require(result.returncode==0 and not result.stderr and result.stdout==want, 'wrong line')
                digest.update(pt.canonical([expr,pt.digest(data),pt.digest(want)]))
            print(pin[:12],expr,len(tests),'ok',pt.file_digest(binary))
        print('fixtures',digest.hexdigest())

if __name__ == '__main__':
    check(*sys.argv[1:])
