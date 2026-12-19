from pathlib import Path
t=Path('word_index.rs').read_text()
s=t.replace('delta: Value, count: Value) -> Value','delta: Value)')
a=s.index('    let new = b.ins().icmp_imm')
b=s.index('/// Zero cardinality',a)
s=s[:a]+'''}

// Reduce the occupancy of the finished page in vectors. A true comparison
// is -1 per lane, so subtracting those masks counts occupied slots, even
// for counters above i16::MAX. The entire sum fits in a halfword.
fn cardinality(b: &mut FunctionBuilder<'_>, table: Value) -> Value {
    const GROUP: i64 = 4;
    const CHUNK: i64 = 8 * GROUP;
    const _: () = assert!(WIDTH % CHUNK == 0 && WIDTH <= u16::MAX as i64);
    let head = b.create_block();
    let end = b.create_block();
    b.append_block_param(head, types::I64);
    b.append_block_param(head, types::I16X8);
    let zero = b.ins().iconst(types::I16, 0);
    let empty = b.ins().splat(types::I16X8, zero);
    let i = b.ins().iconst(types::I64, 0);
    b.ins().jump(head, &[i.into(), empty.into()]);
    b.switch_to_block(head);
    let offset = b.block_params(head)[0];
    let ptr = addr(b, table, offset, 1);
    let mut total = b.block_params(head)[1];
    for j in 0..GROUP {
        let v = b.ins().load(types::I16X8, MemFlags::new(), ptr, (j * 16) as i32);
        let present = b.ins().icmp(IntCC::NotEqual, v, empty);
        total = b.ins().isub(total, present);
    }
    let next = b.ins().iadd_imm(offset, CHUNK);
    let more = b.ins().icmp_imm(IntCC::UnsignedLessThan, next, WIDTH);
    b.ins().brif(more, head, &[next.into(), total.into()], end, &[]);
    b.switch_to_block(end);
    for _ in 0..3 {
        total = b.ins().iadd_pairwise(total, total);
    }
    let sum = b.ins().extractlane(total, 0);
    b.ins().uextend(types::I64, sum)
}

'''+s[b:]
s=s.replace('    for block in [bulk, tail, end] {\n        b.append_block_param(block, types::I64);','    let occupied = b.create_block();\n    b.append_block_param(end, types::I64);\n    for block in [bulk, tail, end] {').replace('jump(bulk, &miss)','jump(bulk, &[zero.into()])').replace('(tail, 1, end)','(tail, 1, occupied)').replace('        let mut count = b.block_params(head)[1];\n','').replace('        let finish = if done == end { base } else { i };\n        b.ins()\n            .brif(more, read, &[], done, &[finish.into(), count.into()]);','''        if done == occupied {
            b.ins().brif(more, read, &[], occupied, &[]);
        } else {
            b.ins().brif(more, read, &[], done, &[i.into()]);
        }''').replace('count = increment(b, table, delta, count);','increment(b, table, delta);').replace('b.ins().jump(head, &[next.into(), count.into()]);\n    }','''b.ins().jump(head, &[next.into()]);
    }
    b.switch_to_block(occupied);
    let size = cardinality(b, table);
    b.ins().jump(end, &[base.into(), size.into()]);''')
Path('vector.rs').write_text(s)
Path('lanes.rs').write_text(s.replace('(bulk, 4, tail)','(bulk, 8, tail)'))
Path('wide.rs').write_text(t.replace('(bulk, 4, tail)','(bulk, 8, tail)'))
