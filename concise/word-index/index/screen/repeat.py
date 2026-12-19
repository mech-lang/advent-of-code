from pathlib import Path
s=Path('pair.rs').read_text()
s=s.replace('let new =','let new =').replace('let mut total =','let mut total =')
s=s.replace('table: Value, delta: Value) {','table: Value, delta: Value, amount:i64) {').replace('old, 1);','old, amount);').replace('increment(b, table, delta);','increment(b, table, delta, 1);')
def change(s,cond):
    i=s.index('        for delta in deltas {')
    return s[:i]+'''        if lanes>1 {
            let run=b.create_block();
            let scalar=b.create_block();
'''+cond+'''
            let eq=b.ins().icmp(IntCC::Equal,and,group);
            b.ins().brif(eq,run,&[],scalar,&[]);
            b.switch_to_block(run);
            increment(b,table,group,lanes);
            b.ins().jump(head,&[next.into()]);
            b.switch_to_block(scalar);
        }
'''+s[i:]
c='''            let and=deltas.iter().copied().reduce(|a,v|b.ins().band(a,v)).unwrap();'''
Path('runs.rs').write_text(change(s,c))
Path('rare.rs').write_text(change(s,'''            let check=b.create_block();
            let check_more=b.ins().icmp(IntCC::Equal,deltas[0],deltas[1]);
            b.ins().brif(check_more,check,&[],scalar,&[]);
            b.switch_to_block(check);
'''+c))
Path('prefix.rs').write_text(s.replace('    b.ins().jump(bulk, &[zero.into()]);','''    // Fold an initial run into one counter, stopping at the first different key.
    let head=b.create_block();
    let advance=b.create_block();
    let counted=b.create_block();
    let one=b.ins().iconst(types::I64,1);
    b.append_block_param(head,types::I64);
    b.ins().jump(head,&[one.into()]);
    b.switch_to_block(head);
    let i=b.block_params(head)[0];
    let more=b.ins().icmp(IntCC::UnsignedLessThan,i,n);
    b.ins().brif(more,advance,&[],counted,&[]);
    b.switch_to_block(advance);
    let p=addr(b,data,i,3);
    let v=b.ins().load(types::I64,MemFlags::new(),p,0);
    let same=b.ins().icmp(IntCC::Equal,v,first);
    let next=b.ins().iadd_imm(i,1);
    b.ins().brif(same,head,&[next.into()],counted,&[]);
    b.switch_to_block(counted);
    let slot=b.ins().isub(first,base);
    let p=addr(b,table,slot,1);
    b.ins().istore16(MemFlags::new(),i,p,0);
    b.ins().jump(bulk,&[i.into()]);'''))
t=Path('bench.rs').read_text()
for old,new in zip(('wide','vector','lanes'),('rare','runs','prefix')):t=t.replace(old,new)
t=t.replace('in 0..4 {','in 0..6 {').replace('3=>(state>>32)%512','3=>(state>>32)%512,4=>i/32%2048,5=>(state>>62)')
Path('bench3.rs').write_text(t)
