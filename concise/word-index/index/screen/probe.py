from pathlib import Path
s=Path('runs.rs').read_text()
a=s.index('        let nonzero = b.ins().icmp(')
b=s.index('    b.ins().jump(group',a)
s=s[:a]+s[a:b].replace('nonzero','unused').replace('IntCC::NotEqual','IntCC::Equal')+'''    let packed = b.ins().bxor_imm(packed, i64::from(u32::MAX));
'''+s[b:]
Path('mask.rs').write_text(s)
a=s.index('    let head = b.create_block()',s.index('pub(super) fn lookup('))
b=s.index('    b.switch_to_block(end);',a)
new='''    let bulk = b.create_block();
    let tail = b.create_block();
    let end = b.create_block();
    b.append_block_param(bulk, types::I64);
    b.append_block_param(tail, types::I64);
    let zero = b.ins().iconst(types::I64, 0);
    b.ins().jump(bulk, &[zero.into()]);
    for (head,block) in [(bulk,4),(tail,1)] {
        let one=b.create_block();
        b.switch_to_block(head);
        let i = b.block_params(head)[0];
        let next = b.ins().iadd_imm(i,block);
        let more=b.ins().icmp(IntCC::UnsignedLessThanOrEqual,next,len);
        if head==tail{ b.ins().brif(more,one,&[],end,&[]); } else { b.ins().brif(more,one,&[],tail,&[i.into()]); }
        b.switch_to_block(one);
        let source=addr(b,probes,i,3);
        let target=addr(b,out,i,3);
        for lane in 0..block {
            let pos=(lane*8)as i32;
            let key = b.ins().load(types::I64, MemFlags::new(), source, pos);
            let offset = b.ins().isub(key, index.base);
            let within = b.ins().icmp_imm(IntCC::UnsignedLessThan, offset, WIDTH);
            let slot = b.ins().band_imm(offset, WIDTH - 1);
            let ptr = addr(b, index.table, slot, 1);
            let found = b.ins().uload16(types::I64, MemFlags::new(), ptr, 0);
            let count = b.ins().select(within, found, zero);
            b.ins().store(MemFlags::new(), count, target, pos);
        }
        b.ins().jump(head, &[next.into()]);
    }
'''
Path('look.rs').write_text(s[:a]+new+s[b:])
t=Path('bench3.rs').read_text().replace('rare','mask').replace('prefix','look')
Path('bench4.rs').write_text(t)
