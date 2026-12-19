"""Diagnostic. Vary host locality without changing generated code, storage capacity or behavior."""
from variants import *
def change(s,arm,kind):
    if arm=='base':return s
    root=host.host/'src'
    main=root/(kind+'.rs')
    template=main.read_text()
    if 'cursor' in arm:
        p=root/'storage.rs'
        text=p.read_text()
        assert text.count('    pub struct Frame {')==1
        p.write_text(text.replace('    pub struct Frame {','    #[repr(C)]\n    pub struct Frame {'))
    if 'rank' in arm:
        a=template.index('    let compare = |&left:')
        b=template.index('    let mut indices = pool.reserve(rows);',a)
        # Keep the multi-column loop out of the generic sorting network.
        detail=template[a:b].split('\n',1)[1].rsplit('    };',1)[0]
        template=template[:a]+'''    #[inline(never)]
    fn compare_columns(order: &[(&[u64], bool)], left: u64, right: u64) -> Ordering {
'''+detail+'''    }
    let compare = |&left: &u64, &right: &u64| compare_columns(order, left, right);
'''+template[b:]
    if 'split' in arm:
        s=s.replace('    fn read_prefixed(', '    #[cold]\n    #[inline(never)]\n    fn read_prefixed(')
        template=template.replace('#[inline]\nfn stdin_text','#[inline(always)]\nfn stdin_text')
    if 'prefix' in arm:
        # One small process-local command frame. Mark the input page as shared storage in the structure,
        # leaving the exact byte count, storage and lifetime unchanged.
        p=root/'storage.rs'
        text=p.read_text()
        text=text.replace('    pub struct Frame {\n        used: Cell<usize>,\n        space: Space,','''    #[repr(C)]
    pub struct Frame {
        space: Space,
        used: Cell<usize>,
        input: UnsafeCell<[MaybeUninit<u8>; crate::INLINE_STDIN_BYTES]>,''')
        text=text.replace('                used: Cell::new(0),','''                input: UnsafeCell::new([MaybeUninit::uninit(); crate::INLINE_STDIN_BYTES]),
                used: Cell::new(0),''')
        text=text.replace('        fn base(&self) -> *mut u8 {','''        pub fn prefix(&self) -> *mut [MaybeUninit<u8>; crate::INLINE_STDIN_BYTES] {
            self.input.get()
        }

        fn base(&self) -> *mut u8 {''')
        p.write_text(text)
        template=template.replace('    #[cfg(mech_thin_inline_input)]\n    let mut input_prefix = [MaybeUninit::uninit(); INLINE_STDIN_BYTES];','')
        template=template.replace('        input_prefix: &raw mut input_prefix,','        input_prefix: frame.prefix(),',1)
    main.write_text(template)
    return s
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),change)
