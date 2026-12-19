from pathlib import Path
s=Path('look.rs').read_text()
s=s.replace('let more = b.ins().icmp_imm(IntCC::UnsignedLessThan, offset, WIDTH);','let more = b.ins().icmp(IntCC::UnsignedLessThan, written,index.cardinality);')
Path("early.rs").write_text(s)
s=s.replace('    let bytes = b.ins().iconst(types::I64, i64::from(BYTES));\n    let fill = b.ins().iconst(types::I8, 0);\n    b.call_memset(target, table, fill, bytes);','''    let clear=b.create_block();
    b.append_block_param(clear, types::I64);
    let zero_word = b.ins().splat(types::I64X2,zero);
    b.ins().jump(clear,&[zero.into()]);
    b.switch_to_block(clear);
    let offset=b.block_params(clear)[0];
    let p=b.ins().iadd(table,offset);
    for j in 0..4 {b.ins().store(MemFlags::new(),zero_word,p,j*16);}
    let cursor=b.ins().iadd_imm(offset,64);
    let more=b.ins().icmp_imm(IntCC::UnsignedLessThan,cursor,i64::from(BYTES));
    let ready=b.create_block();
    b.ins().brif(more,clear,&[cursor.into()],ready,&[]);
    b.switch_to_block(ready);''')
Path("clear.rs").write_text(s)
t=Path('bench4.rs').read_text().replace('mask','early').replace('runs','clear')
Path('bench5.rs').write_text(t)
