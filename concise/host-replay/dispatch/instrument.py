import sys
from pathlib import Path
code=Path(sys.argv[1]).read_text()
def sub(old,new):
 global code
 assert code.count(old)==1,(old,code.count(old))
 code=code.replace(old,new)
sub('    struct Task {','    struct Task {\n        started: u64, ended: u64,')
sub('let task = unsafe { &mut *data.cast::<Task>().add(i) };','let task = unsafe { &mut *data.cast::<Task>().add(i) };\n        task.started = unsafe { tick() };')
sub('        task.ok = true;','        task.ok = true;\n        task.ended = unsafe { tick() };')
sub('        fn dispatch_apply_f(','''        #[link_name="mach_absolute_time"] fn tick() -> u64;
        fn dprintf(fd: i32, fmt:*const i8,...) -> i32;
        fn dispatch_apply_f(''')
sub('        if count < 2 || ctx.group.active.is_some()', '        let start = unsafe { tick() };\n        if count < 2 || ctx.group.active.is_some()')
sub('        // A null queue selects', '        let launch = unsafe { tick() };\n        // A null queue selects')
sub('        if group.tasks.iter().any(|t| !t.ok)', '        let done = unsafe { tick() };\n        if group.tasks.iter().any(|t| !t.ok)')
sub('        ctx.group = group;', '''        let end = unsafe { tick() };
        unsafe {
           dprintf(2,c"pass %llu %llu %llu %llu %llu %llu\\n".as_ptr(),count,size,start,launch,done,end);
           for task in &group.tasks {
                dprintf(2,c"worker %llu %llu %llu %llu %llu %llu\\n".as_ptr(),task.fields[0],task.fields[1],task.started,task.ended,task.result.len(),task.history.len());
           }
        }
        ctx.group = group;''')
Path('dispatch/profile/flow.rs').write_text(code)
