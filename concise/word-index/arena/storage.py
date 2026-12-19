"""Build isolated runtime variants with unmodified application objects."""
from pathlib import Path
import json
import shutil
import sys
from variants import host,sha
from trace_build import build as instrument

def once(s,before,after):
    if s.count(before)!=1:raise ValueError(before)
    return s.replace(before,after)

def edit(main,flow,arm):
    if arm=='base':
        return main,flow
    if arm=='reserve':
        return main,once(flow,'upper.clamp(1, 256) as usize',
            'upper.clamp(1, super::INLINE_STDIN_BYTES as u64) as usize')
    assert arm=='tail'
    main=once(main,'    Table { columns: Words, rows: usize },','''    Table { columns: Words, rows: usize },
    #[cfg(mech_thin_inline_input)]
    BuildingAscii { start: usize, end: usize },''')
    main=once(main,'''                // Concatenation only publishes complete, initialized UTF-8 spans.
                let bytes = self.borrowed_input(*end).get(*start..)?;''','''                // Earlier reservations may have gaps. Borrow only the
                // initialized UTF-8 interval published by the builder.
                let bytes = self.buffered_bytes(*start, *end)?;''')
    main=once(main,'    fn borrowed_input(&self, length: usize) -> &[u8] {','''    fn buffered_bytes(&self, start: usize, end: usize) -> Option<&[u8]> {
        if start > end || end > INLINE_STDIN_BYTES {
            return None;
        }
        // SAFETY: callers supply complete published spans, never scratch.
        Some(unsafe { slice::from_raw_parts(self.input_prefix.cast::<u8>().add(start), end - start) })
    }

    #[cfg(mech_thin_inline_input)]
    fn borrowed_input(&self, length: usize) -> &[u8] {''')
    main=once(main,'            return process::output(&self.borrowed_input(end + 1)[start..]);','''            let line = self.buffered_bytes(start, end + 1).ok_or("invalid inline output")?;
            return process::output(line);''')
    flow=once(flow,'''    replace_text(ctx, target, |_, _| Ok(()))''','''    #[cfg(mech_thin_inline_input)]
    if let Some(slot @ Value::BufferedText { .. }) =
        Context::index(target).and_then(|index| ctx.values.get_mut(index))
    {
        *slot = Value::Text(String::new());
        return 0;
    }
    replace_text(ctx, target, |_, _| Ok(()))''')
    lower=flow.index('unsafe extern "C" fn mech_thin_flow_grow_ascii_join(')
    flow=flow[:lower]+once(flow[lower:],'''    let Some(bytes) = (unsafe { ascii_join_buffer(ctx, target, written) }) else {''','''    // At most one ASCII byte per generator visit. Reuse the remaining
    // input storage only if it fits the entire bound. Never expose an
    // in-progress reservation as a string, even to nested operations.
    #[cfg(mech_thin_inline_input)]
    if written == 0 && upper != 0
        && let Some(start) = ctx.text_cursor
        && let Some(end) = start.checked_add(upper as usize).filter(|&n| n <= super::INLINE_STDIN_BYTES)
        && let Some(slot) = Context::index(target).and_then(|index| ctx.values.get_mut(index))
        && matches!(slot, Value::Text(text) if text.capacity() == 0)
    {
        *slot = Value::BuildingAscii { start, end };
        ctx.text_cursor = Some(end);
        // SAFETY: this interval in the caller's buffer is disjoint from
        // prior spans. Later reservations begin at or after its end.
        let dest = unsafe { ctx.input_prefix.cast::<u8>().add(start) };
        unsafe { output.write([dest as u64, upper]) };
        return 0;
    }
    let Some(bytes) = (unsafe { ascii_join_buffer(ctx, target, written) }) else {''')
    flow=once(flow,'''    if unsafe { ascii_join_buffer(ctx, target, written) }.is_none() {''','''    #[cfg(mech_thin_inline_input)]
    if let Some(slot) = Context::index(target).and_then(|index| ctx.values.get_mut(index))
        && let Value::BuildingAscii { start, end } = *slot
    {
        if written > (end - start) as u64 {
            return failed(ctx, "invalid thin ASCII join length");
        }
        // The sole writer initialized exactly this prefix with ASCII.
        let finish = start + written as usize;
        *slot = Value::BufferedText { start, end: finish };
        if ctx.text_cursor == Some(end) {
            ctx.text_cursor = Some(finish);
        }
        return 0;
    }
    if unsafe { ascii_join_buffer(ctx, target, written) }.is_none() {''')
    return main,flow

def build(source,template,dest,extended=False):
    modify=edit
    if extended:
        from prefix import change as modify
    dest.mkdir(parents=True)
    host.host=dest/'template'/'thin-runtime'
    shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
    kind='line_small'
    key='08-short'
    host.days['08']=kind
    record=json.loads((source/'builds.json').read_bytes())['cases'][key]
    assert sha(template.parent/'thin-line_small.o')==record['prebuilt_host_sha256']
    ids={}
    for arm in (('base','tail','extend','both') if extended else ('base','reserve','tail')):
        root=dest/arm
        wd=root/key
        wd.mkdir(parents=True)
        main,flow=modify((template/'src/line_small.rs').read_text(),(template/'src/flow.rs').read_text(),arm)
        (host.host/'src/line_small.rs').write_text(main)
        (host.host/'src/flow.rs').write_text(flow)
        obj=host.compile(kind,root)
        (host.host.parent/'thin-line_small.o').write_bytes(obj)
        host.link('08',wd,obj,source)
        proj=wd/'solver.project'
        shutil.copytree(source/key/'solver.project',proj)
        assert sha(proj/'program.o')==record['obj']==sha(wd/'app/program.o')
        meta=dict(record,exe=sha(wd/'solver'),prebuilt_host_sha256=sha(wd/'host.o'))
        if arm=='base':
            assert meta==record
        (root/'builds.json').write_text(json.dumps(dict(cases={key:meta})))
        instrument(root,host.host,dest/'traces'/arm,[key])
        pre=dest/'traces'/arm/'base'/key
        ids[arm]={f:sha(pre/f) for f in ('solver','trace','host.o','monitor.o','app/program.o')}
    (dest/'ids.json').write_text(json.dumps(ids,indent=2)+'\n')

if __name__=='__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:4]),extended=sys.argv[4:]==['extend'])
