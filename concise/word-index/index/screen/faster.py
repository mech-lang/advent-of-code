from pathlib import Path
s=Path('lanes.rs').read_text()
a=s.index('    let mut total = b.block_params(head)[1];')
b=s.index('    let next = b.ins().iadd_imm(offset, CHUNK);',a)
s=s[:a]+'''    let mut total = b.block_params(head)[1];
    let groups: Vec<_> = (0..GROUP).map(|j| {
        let v = b.ins().load(types::I16X8, MemFlags::new(),ptr,(j*16) as i32);
        b.ins().icmp(IntCC::Equal,v,empty)
    }).collect();
    for pair in groups.chunks_exact(2) {
        let local = b.ins().iadd(pair[0],pair[1]);
        total = b.ins().iadd(total,local);
    }
'''+s[b:]
s=s.replace('    let sum = b.ins().extractlane(total, 0);','    let sum = b.ins().extractlane(total, 0);\n    let sum = b.ins().iadd_imm(sum, WIDTH);')
for arm,k in [('pair',4),('eight',8),('sixteen',16)]:
    Path(arm+'.rs').write_text(s.replace('const GROUP: i64 = 4;',f'const GROUP: i64 = {k};'))
s=Path('bench.rs').read_text()
for old,new in zip(('wide','vector','lanes'),('pair','eight','sixteen')):s=s.replace(old,new)
Path('bench2.rs').write_text(s)
