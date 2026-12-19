"""Compare the cost of reserving a frame, changing the read prefix and code layout."""
from variants import host,compile_group
from pathlib import Path
import os,sys

def edit(text,arm,kind):
    path=host.host/'src'/(kind+'.rs')
    code=path.read_text()
    if 'prefix' in arm:
        assert 'const INLINE_STDIN_BYTES: usize = 16 * 1024;' in code
        code=code.replace('const INLINE_STDIN_BYTES: usize = 16 * 1024;','const INLINE_STDIN_BYTES: usize = 4 * 1024;')
    if 'bare' in arm:
        assert code.count('let frame = storage::Frame::new();')==1
        code=code.replace('let frame = storage::Frame::new();','let frame = ();')
        code=code.replace('pool: unsafe { frame.allocator() },','pool: Local::default(),')
        # Compile in isolation, with unused types kept for the incompatible variants.
        code=code.replace('mod storage;', '#[allow(dead_code)]\nmod storage;').replace('let frame = ();', 'let _frame = ();')
    path.write_text(code)
    return text

if __name__=='__main__':
    build,template,work=[Path(p).resolve() for p in sys.argv[1:4]]
    compile_group(build,template,work,sys.argv[5:],sys.argv[4].split(','),edit)
