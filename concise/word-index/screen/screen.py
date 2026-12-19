"""Create uniform host variants from the prebuilt runtime. No change to emitted programs."""
from pathlib import Path
import sys
def read(n):return Path('baseline/src/'+n+'.rs').read_text()
def emit(arm,module,text):
    out=Path('dispatch',arm);out.mkdir(exist_ok=True)
    assert text!=read(module)
    (out/(module+'.rs')).write_text(text)
proc=read('process')
system=proc.replace('mech_thin_inline_input, mech_thin_direct_line','mech_thin_inline_input').replace('all(mech_thin_inline_input, not(mech_thin_direct_line)), mech_thin_pair, mech_thin_byte_entry,','mech_thin_pair, mech_thin_byte_entry,')
emit('system','process',system)
def late_errno(src):
    s=src.replace('unsafe { *libc::__error() }','unsafe { *deferred::thread_error() }')
    n=s.index('        deferred_function!(memcpy,')
    return s[:n]+'''        deferred_function!(thread_error, c"__error", () -> *mut libc::c_int);
'''+s[n:]
emit('lazy','process',late_errno(proc))
flow=read('flow').replace('zero_pair_buffer','zeroed_words').replace('fn zeroed_words(size:', 'pub(super) fn zeroed_words(size:')
a=flow.index('        let Ok(layout) = Layout::array::<u64>(length) else {',flow.index('fn mech_thin_flow_fill_words'))
b=flow.index('        return 0;',a)
flow=flow[:a]+'''        let Some(buffer) = zeroed_words(length) else {
            return failed(ctx, "thin uniform row is too large");
        };
        *words = buffer;
'''+flow[b:]
s=read('small')
a=s.index('    let mut words = Vec::new();',s.index('fn mech_thin_zeroed('))
b=s.index('    ctx.insert(',a)
s=s[:a]+'''    let Some(words) = flow::zeroed_words(count) else {
        return ctx.fail("word buffer is too large");
    };
'''+s[b:]
emit('zeros','small',s)
emit('zeros','flow',flow)
