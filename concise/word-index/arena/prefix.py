"""Append a suffix in the input arena when the destination already starts with the left operand."""
from storage import edit, once

def change(main,flow,arm):
    if arm in ('base','tail'):return edit(main,flow,arm)
    assert arm in ('extend','both')
    if arm=='both':main,flow=edit(main,flow,'tail')
    flow=once(flow,'''    if let Some(start) = ctx.text_cursor
        && let Some(end) = start.checked_add(count).filter(|&n| n <= super::INLINE_STDIN_BYTES)
    {''','''    if let Some(cursor) = ctx.text_cursor {
        // A published left prefix remains immutable. Its bytes can be
        // shared if the new suffix starts exactly at the allocation cursor.
        let shared = cursor.checked_sub(left.len()).filter(|&begin| {
            ctx.input_prefix.cast::<u8>().wrapping_add(begin).cast_const() == left.as_ptr()
        });
        let start = shared.unwrap_or(cursor);
        if let Some(end) = start.checked_add(count).filter(|&n| n <= super::INLINE_STDIN_BYTES) {''')
    flow=once(flow,'''        // SAFETY: The capture buffer is outside Context and remains live through
        // publication. Only the unused suffix is written, disjoint from stdin,
        // every earlier result and the immutable inputs to this operation.
        let mut dest = unsafe { ctx.input_prefix.cast::<u8>().add(start) };
        for part in [left, separator, right] {
            unsafe {
                core::ptr::copy_nonoverlapping(part.as_ptr(), dest, part.len());
                dest = dest.add(part.len());
            }
        }
        ctx.text_cursor = Some(end);
        return ctx.insert(Value::BufferedText { start, end });''','''            // SAFETY: the input arena outlives publication. Stores at or
            // beyond cursor touch neither source bytes nor older spans.
            let mut dest = unsafe { ctx.input_prefix.cast::<u8>().add(cursor) };
            let prefix = if shared.is_some() { "" } else { left };
            for part in [prefix, separator, right] {
                unsafe {
                    core::ptr::copy_nonoverlapping(part.as_ptr(), dest, part.len());
                    dest = dest.add(part.len());
                }
            }
            ctx.text_cursor = Some(end);
            return ctx.insert(Value::BufferedText { start, end });
        }''')
    return main,flow
