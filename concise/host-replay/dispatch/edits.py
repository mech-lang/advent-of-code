from pathlib import Path
import sys
f=(Path(sys.argv[1])/'src/flow.rs').read_text()
def front(s):
    old='''            let begin = count * i as u64 / width as u64;
            let end = count * (i as u64 + 1) / width as u64;
            task.fields.clear();'''
    new='''            // Give remainder items to the earliest jobs. The first calls can
            // start while the queue is still bringing up additional workers.
            // Prefix sums stay within count even for ranges near u64::MAX.
            let base = count / width as u64;
            let extra = count % width as u64;
            let begin = (i as u64) * base + (i as u64).min(extra);
            let length = base + u64::from((i as u64) < extra);
            task.fields.clear();'''
    assert s.count(old)==1
    return s.replace(old,new).replace('task.fields.extend([first + begin, end - begin]);','task.fields.extend([first + begin, length]);')
def reuse(s):
    old='''        task.output = output;
        task.trace = trace;'''
    new=old+'''
        // The preceding callback has already published its output. Only
        // reuse the allocation for a fresh, empty, private result builder.
        if let Some(Value::Words(data)) = Context::index(output).and_then(|i| ctx.values.get_mut(i))
            && data.is_empty() && data.capacity() < task.result.capacity()
        {
            task.result.clear();
            mem::swap(data, &mut task.result);
        }'''
    assert s.count(old)==1
    return s.replace(old,new)
for arm,code in [('early',front(f)),('reuse',reuse(f)),('both',front(reuse(f)))]:
 d=Path('dispatch')/arm
 d.mkdir(exist_ok=True)
 (d/'flow.rs').write_text(code)
