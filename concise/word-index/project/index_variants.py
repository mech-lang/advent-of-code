"""Candidate emitters for the ordered projection of a bounded integer index."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1] / "index"
def pack4(text, parts, width=8):
    start = text.index('    let mut packed = zero;', text.index('fn distinct('))
    end = text.index('    // Invert',start)
    if width == 16:
        text = text[:start]+'''    let mut packed = zero;
    for part in 0..2 {
        let lo = b.ins().load(types::I16X8, MemFlags::new(), ptr, part * 32);
        let hi = b.ins().load(types::I16X8, MemFlags::new(), ptr, part * 32 + 16);
        let lo = b.ins().icmp(IntCC::Equal, lo, empty);
        let hi = b.ins().icmp(IntCC::Equal, hi, empty);
        let absent = b.ins().snarrow(lo, hi);
        let mask = b.ins().vhigh_bits(types::I64, absent);
        let shifted = b.ins().ishl_imm(mask, i64::from(part) * 16);
        packed = b.ins().bor(packed, shifted);
    }
'''+text[end:]
    if parts == 1:
        return text
    mark='    let lane = b.ins().ctz(bits);'
    return text.replace(mark, f'''    let lane_count = {parts};
    let many = b.create_block();
    let tail = b.create_block();
    let left = b.ins().isub(index.cardinality, cursor);
    let fits = b.ins().icmp_imm(IntCC::UnsignedGreaterThanOrEqual, left, lane_count);
    b.ins().brif(fits, many, &[], tail, &[]);
    b.switch_to_block(many);
    let block = b.ins().iadd(index.base, offset);
    let target = addr(b, out, cursor, 3);
    let mut rest = bits;
    let mut written = cursor;
    for j in 0..lane_count {{
        let lane = b.ins().ctz(rest);
        let key = b.ins().iadd(block, lane);
        b.ins().store(MemFlags::new(), key, target, (8*j) as i32);
        let active = b.ins().icmp_imm(IntCC::NotEqual, rest, 0);
        let amount = b.ins().uextend(types::I64, active);
        written = b.ins().iadd(written, amount);
        let fewer = b.ins().iadd_imm(rest, -1);
        rest = b.ins().band(rest, fewer);
    }}
    b.ins().jump(group, &[rest.into(), written.into()]);
    b.switch_to_block(tail);
'''+mark)

def slots(text, part=1, hot=64, mode=0):
    start=text.index('    let head = b.create_block();', text.index('fn distinct('))
    return text[:start]+f'''    let first = b.create_block();
    let original = b.create_block();
    b.append_block_param(original, types::I64);
    b.append_block_param(original, types::I64);
    let zero = b.ins().iconst(types::I64, 0);
    let full = b.ins().icmp_imm(IntCC::UnsignedGreaterThanOrEqual, index.cardinality, {hot});
    b.ins().brif(full, first, &[], original, &[zero.into(), zero.into()]);
    b.switch_to_block(first);
    let masks = b.ins().iconst(types::I64, super::OFFSETS.as_ptr() as i64);
    let upper = b.ins().iadd_imm(index.cardinality, -{8*part-1});
    let bulk = b.create_block();
    b.append_block_param(bulk, types::I64);
    b.append_block_param(bulk, types::I64);
    b.ins().jump(bulk, &[zero.into(),zero.into()]);
    b.switch_to_block(bulk);
    let mut offset = b.block_params(bulk)[0];
    let mut written = b.block_params(bulk)[1];
    let ptr = addr(b,index.table,offset,1);
    let scalar = b.ins().iconst(types::I16, 0);
    let empty = b.ins().splat(types::I16X8, scalar);
    for j in 0..{part} {{
        let counts = b.ins().load(types::I16X8, MemFlags::new(), ptr, j*16);
        let absent = b.ins().icmp(IntCC::Equal, counts, empty);
        let mask = b.ins().vhigh_bits(types::I64, absent);
        let entry = addr(b,masks,mask,3);
        let lanes = b.ins().load(types::I64,MemFlags::new(),entry,0);
        let pop = b.ins().ushr_imm(lanes,60);
        let base = b.ins().iadd(index.base,offset);
        let target = addr(b,out,written,3);
        for k in 0..8 {{
            let shift = b.ins().ushr_imm(lanes,8*k);
            let lane = b.ins().band_imm(shift,7);
            let key = b.ins().iadd(base, lane);
            b.ins().store(MemFlags::new(),key,target,(8*k) as i32);
        }}
        offset = b.ins().iadd_imm(offset, 8);
        written = b.ins().iadd(written,pop);
    }}
    let more = b.ins().icmp(IntCC::UnsignedLessThan, written,upper);
    let args = &[offset.into(),written.into()];
    b.ins().brif(more,bulk,args,original,args);
    b.switch_to_block(original);
    let from = b.block_params(original)[0];
    let existing = b.block_params(original)[1];
''' +text[start:].replace('b.ins().jump(head, &[zero.into(), zero.into()]);','''let has_more = b.ins().icmp(IntCC::UnsignedLessThan, existing, index.cardinality);
    b.ins().brif(has_more, head, &[from.into(), existing.into()], end, &[]);''',1).replace('for part in 0..4 {','for part in 0..1 {',1).replace('i64::from(u32::MAX)','255',1).replace('iadd_imm(offset, 32)','iadd_imm(offset, 8)',1)

CONSTANTS = '''
    static OFFSETS: [u64;256] = {
        let mut words = [0u64;256];
        let mut mask = 0;
        while mask < 256 {
            let mut n = 0;
            let mut j = 0;
            while j < 8 {
                if mask & (1 << j) == 0 {
                    words[mask] |= (j as u64) << (n * 8);
                    n += 1;
                }
                j += 1;
            }
            words[mask] |= (n as u64) << 60;
            mask += 1;
        }
        words
    };
'''

def make(template, names, out):
    source = Path("baseline.rs").read_text()
    paths, choices = [], []
    for tag in names:
        if tag=="before":
            arm = source
        elif tag.startswith("wide"):
            arm = pack4(source,int(tag[4:]),16)
        elif tag.startswith(("hybrid","pairs")):
            from hybrid import hybrid
            arm=hybrid(source,int(tag.removeprefix("hybrid").removeprefix("pairs")), "word" if tag.startswith("hybrid") else "pair")
        elif tag.startswith("bits"):
            arm = pack4(source,int(tag[4:]))
        elif tag.startswith("eight"):
            arm = slots(source,int(tag[5:]))
        else:
            raise ValueError(tag)
        file=Path(tag+'.rs')
        file.write_text(arm)
        paths.append(f'    #[path="../{file}"]\n    mod {tag};\n')
        choices.append(f'            "{tag}" => emit!({tag}, {tag}::build(&mut b, keys, nk)),')
    src=template.read_text()
    src=src[:src.index('    #[path')] + CONSTANTS + ''.join(paths) + src[src.index('    pub fn compile'):]
    src=src[:src.index('        match arm {')]+'        match arm {\n'+'\n'.join(choices)+'\n'+src[src.index('            _ => panic!()'):]
    src=src.replace('["before", "revised"]',str(names).replace("'",'"')).replace('else { 1 - j }','else { runs.len() - 1 - j }')
    src=src.replace('for full in [false, true]', 'for full in [true]').replace('0..6 {','0..8 {')
    src=src.replace('5 => (state >> 62),','''5 => state >> 62,
                                6 => (state >> 32) % 1024,
                                7 => if i%2==0 { (state >> 32) % 16 } else { (state >> 32) % 2048 },''')
    src=src.replace('let loops = 200000 / n;', 'let loops = 120000 / n;')
    src=src.replace('for r in -4i32..32', 'for r in -4i32..48')
    src=src.replace('assert_eq!(counts, refcounts)','assert!(dst[sz..].iter().all(|&v| v==u64::MAX));\n                            assert_eq!(counts, refcounts)')
    src=src.replace('runs[if r % 2 == 0 { j } else { runs.len() - 1 - j }]','runs[((r+4) as usize / 2 + if r % 2 == 0 { j } else { runs.len() - 1 - j }) % runs.len()]')
    out.write_text(src)

if __name__ == '__main__':
    make(Path(sys.argv[1]),sys.argv[3:],Path(sys.argv[2]))
