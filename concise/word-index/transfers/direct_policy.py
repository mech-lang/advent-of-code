from pathlib import Path
root=Path('src/cli/commands')
def amend(rel,*pairs):
    p=root/rel
    s=p.read_text()
    for a,b,count in pairs:
        assert s.count(a)==count,(rel,a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s)
amend('prebuild_thin.rs',('''    // Optimize the stack-backed, direct-output host for code footprint.
    // The Cranelift program and hosts with queued output keep their own settings.
''','',1), ('\\n[profile.release.package.line_small]\\nopt-level = \\"s\\"\\n','\\n',1))
amend('templates/thin_process.rs.in',
('    fn read_prefixed(prefix: &[u8], requested: usize) -> Result<Vec<u8>, String> {', '''    // Inline text readers own the common path. Keep the growable reader
    // out of their direct-output path, including its allocation failures.
    #[cfg_attr(all(mech_thin_inline_input, mech_thin_direct_line), cold)]
    #[cfg_attr(all(mech_thin_inline_input, mech_thin_direct_line), inline(never))]
    fn read_prefixed(prefix: &[u8], requested: usize) -> Result<Vec<u8>, String> {''',1),
('all(mech_thin_inline_input, not(any(mech_thin_direct_line, mech_thin_direct_allocator)))','all(mech_thin_inline_input, not(mech_thin_direct_allocator))',2),
('mech_thin_prebuilt, mech_thin_inline_input, not(mech_thin_direct_line)','mech_thin_prebuilt, mech_thin_inline_input',2),
('''        mech_thin_prebuilt,
        mech_thin_inline_input,
        not(mech_thin_direct_line)''','''        mech_thin_prebuilt,
        mech_thin_inline_input''',1),
('''    // Keep the prebuilt small host's common transfers local. This removes
    // three eager libSystem bindings. Larger operations keep the platform
    // implementation, resolved by the existing per-symbol cache on demand.''','''    // Both inline hosts use local transfers for small buffers. Larger
    // operations resolve the platform implementation on demand. The
    // stack-backed hosts have no process-wide symbol cache.''',1))
amend('templates/thin_main.rs.in',('#[inline]\nfn stdin_text(','''#[cfg_attr(all(mech_thin_inline_input, mech_thin_direct_line), inline(always))]
#[cfg_attr(not(all(mech_thin_inline_input, mech_thin_direct_line)), inline)]
fn stdin_text(''',1))
