"""Separate a reverse numeric queue fill from specialization by the declared output kind."""
from variants import *

def change(s,arm,kind):
    if arm=='base': return s
    file=host.host/'src'/(kind+'.rs')
    code=file.read_text()
    a=code.index('fn publish_context(ctx: &Context)')
    b=code.index('#[cfg(not(mech_thin_macos_release))]',a)
    impl=code[a:b]
    fast='''fn publish_context(ctx: &Context) -> Result<(), String> {
    let n = ctx.pending_lines.len;
    let mut bytes = [0u8; 21 * INLINE_LINES];
    let mut end = bytes.len();
    for i in (0..n).rev() {
        let (mut word, neg) = match *ctx.pending_lines.get(i).ok_or("missing stdout line")? {
            OutputLine::Word(value) => (value, false),
            OutputLine::Signed(value) => (value.unsigned_abs(), value < 0),
            _ => return publish_mixed(ctx),
        };
        end -= 1;
        bytes[end] = b'\\n';
        loop {
            end -= 1;
            bytes[end] = b'0' + (word % 10) as u8;
            word /= 10;
            if word == 0 { break; }
        }
        if neg {
            end -= 1;
            bytes[end] = b'-';
        }
    }
    process::output(&bytes[end..])
}

'''
    if 'typed' in arm:
        # Model the linker's omission of the text printer only after examining the imported ABI.
        fast=fast.replace('return publish_mixed(ctx)','return Err("expected numerical publication".into())')
        for key in sorted(host.days):
            p=source/(key+'-short')/'solver.project/program.o'
            symbols=[x for x in sp.check_output(['nm','-u',p],text=True).split() if 'stdout' in x]
            assert symbols and set(symbols)<={'_mech_thin_stdout_word','_mech_thin_flow_stdout_i64'},(p,symbols)
    else:
        fast+=impl.replace('fn publish_context(', '#[inline(never)]\nfn publish_mixed(')
    code=code[:a]+fast+code[b:]
    if 'tight' in arm:
        a=code.index('    let compare = |&left:')
        b=code.index('    let mut indices = pool.reserve(rows);',a)
        detail=code[a:b].split('\n',1)[1].rsplit('    };',1)[0]
        code=code[:a]+'''    #[inline(never)]
    fn compare_columns(order: &[(&[u64], bool)], left: u64, right: u64) -> Ordering {
'''+detail+'''    }
    let compare = |&left: &u64, &right: &u64| compare_columns(order, left, right);
'''+code[b:]
    file.write_text(code)
    return s
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],['small'],change)
