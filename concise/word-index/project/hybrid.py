"""Reuse a packet's masks both for sparse iteration and dense projection."""
def hybrid(src, density, method="word"):
    # The sparse path visits only the set bits. The alternative always
    # writes four entire groups, so check space for all four first.
    head = src.index('    let head = b.create_block();', src.index('fn distinct('))
    src = src[:head] + '''    let masks = b.ins().iconst(types::I64, super::OFFSETS.as_ptr() as i64);
''' + src[head:]
    src = src.replace('    let mut packed = zero;', '''    let mut octets = Vec::new();
    let mut packed = zero;''').replace('        let shifted = b.ins().ishl_imm(mask,', '''        octets.push(mask);
        let shifted = b.ins().ishl_imm(mask,''')
    start = src.index('    b.ins().jump(group, &[packed.into()')
    end = src.index('    b.switch_to_block(group);',start)
    body = f'''    let many = b.create_block();
    let left = b.ins().isub(index.cardinality, written);
    let fits = b.ins().icmp_imm(IntCC::UnsignedGreaterThanOrEqual, left, 32);
    let pop = b.ins().popcnt(packed);
    let enough = b.ins().icmp_imm(IntCC::UnsignedGreaterThanOrEqual, pop, {density});
    let dense = b.ins().band(fits, enough);
    b.ins().brif(dense, many, &[], group, &[packed.into(),written.into()]);
    b.switch_to_block(many);
    let first = b.ins().iadd(index.base,offset);
    let mut cursor = written;
    for (i, mask) in octets.into_iter().enumerate() {{
        let entry = addr(b,masks,mask,3);
        let lanes = b.ins().load(types::I64,MemFlags::new(),entry,0);
        let count = b.ins().ushr_imm(lanes,60);
        let base = b.ins().iadd_imm(first,i as i64*8);
        let target = addr(b,out,cursor,3);
'''
    if method == 'pair':
        body += '''        let all = b.ins().band_imm(lanes,0x0707070707070707);
        let bytes = b.ins().splat(types::I64X2,all);
        let bytes = b.ins().bitcast(types::I8X16,MemFlags::new().with_endianness(cranelift_codegen::ir::Endianness::Little),bytes);
        let shorts = b.ins().uwiden_low(bytes);
        let low = b.ins().uwiden_low(shorts);
        let high = b.ins().uwiden_high(shorts);
        let bases = b.ins().splat(types::I64X2,base);
        for (j, part) in [low,high].into_iter().enumerate() {
            let first = b.ins().uwiden_low(part);
            let last = b.ins().uwiden_high(part);
            let first = b.ins().iadd(first,bases);
            let last = b.ins().iadd(last,bases);
            b.ins().store(MemFlags::new(),first,target,j as i32*32);
            b.ins().store(MemFlags::new(),last,target,j as i32*32+16);
        }
'''
    else:
        body += '''        for k in 0..8 {
            let shift = b.ins().ushr_imm(lanes,8*k);
            let lane = b.ins().band_imm(shift,7);
            let key = b.ins().iadd(base, lane);
            b.ins().store(MemFlags::new(),key,target,(8*k) as i32);
        }
'''
    body += '''        cursor = b.ins().iadd(cursor,count);
    }
    b.ins().jump(next,&[cursor.into()]);

'''
    return src[:start]+body+src[end:]
