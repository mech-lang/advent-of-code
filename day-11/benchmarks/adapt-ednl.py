from pathlib import Path
import subprocess,sys
src=Path('ednl.c').read_text()
# Only adapt input capacity, line termination and actual instruction count.
src=src.replace('#define N 176','#define N 1024')
src=src.replace('    for (int n = 0; n < N; ++s, ++n) {',r'''    int n = 0;
    while (*s) {
        if (n >= N) return 3;''')
src=src.replace('        instr[n] = i;',r'''        instr[n++] = i;
        if (*s == '\r') ++s;
        if (*s == '\n') ++s;''')
src=src.replace('i < N;', 'i < n;').replace('bck(2026, 2026, N)','bck(2026, 2026, n)')
Path('ednl11.c').write_text(src)
subprocess.run(['clang','-std=c17','-O3','-mcpu=apple-m1','-flto=thin','-o','ednl11','ednl11.c'], check=True)
for path in sys.argv[1:]:
    data=Path(path).read_bytes()
    assert len(data)<6144 and len(data.splitlines())<=1024
    try:
        r=subprocess.run(['./ednl11'],input=data,capture_output=True,check=True,timeout=5)
        print(len(data),r.stdout,r.stderr)
    except subprocess.TimeoutExpired:print(len(data),'timeout after 5 s')
