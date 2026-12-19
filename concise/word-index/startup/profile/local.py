"""Development prototype. Compare scoped word storage, with system spill."""
import re
from variants import *
import variants
def edit(source,target):
    target.mkdir(exist_ok=True)
    for name in ['small','flow','matrix','text','decimal_lines','text_row','string_map']:
        f=name+'.rs'
        s=(source/f).read_text()
        if name=='small':
            s=s.replace('extern crate alloc;', '#![feature(allocator_api)]\nextern crate alloc;\nmod scratch;\nuse scratch::{Local,Words};')
            s=s.replace('struct Context {','struct Context {\n    pool: Local,')
            s=s.replace('let mut ctx = Context {','let mut space=scratch::Space([MaybeUninit::uninit();65536]);\n    let arena=scratch::Arena::new(&mut space);\n    let mut ctx = Context {\n        pool: arena.allocator(),')
            s=s.replace('    Words(Vec<u64>),','    Words(Words),').replace('Table { columns: Vec<Handle>','Table { columns: Words')
            s=s.replace('Value::Words(words) | Value::Matrix { words, .. } => Some(words),','Value::Words(words) => Some(words),\n            Value::Matrix { words, .. } => Some(words),')
            s=s.replace('Some(Value::Words(words) | Value::Matrix { words, .. }) => words.as_mut_ptr(),','Some(Value::Words(words)) => words.as_mut_ptr(),\n        Some(Value::Matrix { words, .. }) => words.as_mut_ptr(),')
            s=s.replace('decimal_words(text);','decimal_words(text,ctx.pool);').replace('let mut words = Vec::new();','let mut words = Vec::new_in(ctx.pool);').replace('let mut bits = Vec::new();','let mut bits = Vec::new_in(*words.allocator());')
            s=s.replace('&mut Vec<u64>','&mut Words').replace('let mut indices = Vec::new();','let mut indices = Vec::new_in(ctx.pool);',1).replace('let mut positions = Vec::new();','let mut positions = Vec::new_in(ctx.pool);')
            s=s.replace('Vec::with_capacity(indices.len())','Vec::with_capacity_in(indices.len(),ctx.pool)').replace('columns.to_vec()','columns.to_vec_in(ctx.pool)').replace('Vec::with_capacity(keys.len())','Vec::with_capacity_in(keys.len(),ctx.pool)')
            s=s.replace('select_rank_indices(&order, rows)','select_rank_indices(&order, rows,ctx.pool)').replace('stripe_order(column: &[u64], reverse: bool)','stripe_order(column: &[u64], reverse: bool,pool:Local)').replace('stripe_order(column, reverse)','stripe_order(column, reverse,pool)').replace('rows: usize) -> Option<Vec<u64>>','rows: usize,pool:Local) -> Option<Vec<u64>>')
            a=s.index('fn stripe_order(')
            b=s.index('unsafe extern "C" fn mech_thin_at(')
            s=s[:a]+s[a:b].replace('Vec::new()', 'Vec::new_in(pool)').replace('Option<Vec<u64>>','Option<Words>').replace('    rows: usize,\n) -> Vec<u64>','    rows: usize,pool:Local,\n) -> Words').replace('stable_column_order(order, rows)','stable_column_order(order, rows,pool)').replace('let mut indices: Vec<_> = (1..=rows as u64).collect();','let mut indices=Vec::with_capacity_in(rows,pool); indices.extend(1..=rows as u64);')+s[b:]
        if name=='decimal_lines':
            s=s.replace('Vec<u64>', 'super::Words').replace('fn decimal_words(text: &str)','fn decimal_words(text: &str,pool:super::Local)').replace('let mut words = Vec::new();','let mut words = Vec::new_in(pool);')
        if name in ('text','matrix'):
            s=re.sub(r'ctx\.insert\(Value::Words\((\w+)\)\)',r'ctx.insert(Value::Words(crate::scratch::existing(\1)))',s)
        if name=='flow':
            s=s.replace('let mut child = Context {','let mut child = Context {\n            pool: Default::default(),')
            s=s.replace('Some(mem::take(data))','Some(crate::scratch::export(mem::take(data)))')
            s=s.replace('&mut Vec<u64>', '&mut crate::Words')
            xs=s.splitlines(True)
            for i in [2021,2082,2765,2794,2801,2802,2854,2855,5088]:
                xs[i-1]=re.sub(r' = (.*);',r' = crate::scratch::existing(\1);',xs[i-1])
            for i in range(3057,3129):xs[i-1]=xs[i-1].replace('&mut crate::Words','&mut Vec<u64>')
            for i in [2559,3094,3106]:xs[i-1]=xs[i-1].replace('&mut crate::Words','&mut Vec<u64>').replace('&mut Vec<u64>','&mut Vec<u64,impl alloc::alloc::Allocator+Clone>')
            xs[3111]=xs[3111].replace('mem::take(index)','mem::replace(index,Vec::new_in(index.allocator().clone()))')
            s=''.join(xs)
            s=s.replace('let mut grown = Vec::new();\n            entry.repack','let mut grown = Vec::new_in(*map.allocator());\n            entry.repack')
            s=s.replace('let mut index = Vec::new();\n    initialize_membership_hash','let mut index = Vec::new_in(*membership.allocator());\n    initialize_membership_hash')
            s=s.replace('mem::swap(data, &mut task.history);','*data=crate::scratch::existing(mem::take(&mut task.history));')
            for var in ('data','target','words','seen'):
                s=s.replace('mem::take('+var+')','crate::scratch::take('+var+')')
        if name in ('string_map','text_row'):s=s.replace('core::mem::take(words)','crate::scratch::take(words)')
        (target/f).write_text(s)
    shutil.copyfile('scratch.rs',target/'scratch.rs')
if __name__=='__main__':
    root,template,images,fixtures=[Path(p).resolve() for p in sys.argv[1:5]]
    arms=sys.argv[5:]
    root.mkdir(mode=0o700,exist_ok=True)
    host.host=root/'template'
    if not host.host.exists():
        shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
    manifest=json.loads((images/'builds.json').read_bytes())
    for k,c in manifest['cases'].items():
        if c['prebuilt_host_sha256']==host_replay.NEW:
            host.days[k[:2]]='small'
            assert digest(images/k/'solver.project/program.o')==c['obj']
    assert len(host.days)==5
    source=(template/'src/process.rs').read_text()
    edit(template/'src',host.host/'src')
    for arm in arms:
        out=root/arm
        out.mkdir(exist_ok=True)
        if (out/'01-short/solver').exists():continue
        s=customize(source,'system')
        if arm=='local':
            s=source.replace('mech_thin_inline_input, mech_thin_direct_line','mech_thin_inline_input').replace('libc::realloc(address.cast(), size)','deferred::realloc(address.cast(), size)')
        (host.host/'src/process.rs').write_text(s)
        obj = (template.parent/'thin-small.o').read_bytes() if arm=='base' else host.compile('small',out)
        for day in sorted(host.days):
            wd=out/(day+'-short')
            wd.mkdir()
            host.link(day,wd,obj,images)
        make_trace(out/'01-short',root/('trace-'+arm),Path('entry.c').resolve())
        subprocess.run(['size',out/'01-short/solver'],check=True)
        subprocess.run(['nm','-u',out/'01-short/solver'],check=True)
    with (root/'timing.csv').open('x') as out:
        subprocess.run([sys.executable,'-B',H/'linker/trial.py',root,fixtures,*arms],stdout=out,check=True)
