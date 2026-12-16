"""Test the exact unsigned stable sort from the current thin template with rustc."""
import os,sys,subprocess,tempfile,hashlib
from pathlib import Path
template = Path(sys.argv[1]).read_text()
def piece(start,end):
    pos=template.index('fn '+start+'(')
    return template[pos:template.index('fn '+end+'(',pos)]
body=piece('compact_domain','fill_unique_words')+piece('stripe_order','select_rank_indices')
body+="use std::cmp::Ordering;\n"+template[template.index('fn select_rank_indices('):template.index('#[unsafe(no_mangle)]',template.index('fn select_rank_indices('))]
test = r'''
fn main() {
    let mut tested=0;
    for n in [2usize, 80, 127, 128,129,130,131,135,257,503,1024,4099] {
        for base in [0u64, 1, 31, 32, 512, u64::MAX-31] {
            for bits in [1u64,2,4,5] {
                let mut state=0xf5487b235926ae01_u64;
                let columns:Vec<Vec<u64>>=(0..3).map(|_|(0..n).map(|_|{
                    state ^= state << 13;state ^= state >> 7;state ^= state << 17;
                    base+(state & ((1<<bits)-1))
                }).collect()).collect();
                for k in 1..=3 {
                    for directions in 0..(1<<k) {
                        let order:Vec<_>=(0..k).map(|j|(columns[j].as_slice(),directions&(1<<j)!=0)).collect();
                        let got=select_rank_indices(&order,n);
                        let mut reference:Vec<u64>=(1..=n as u64).collect();
                        reference.sort_by(|&i,&j| {
                            for &(column,descending) in &order {
                                let cmp=column[i as usize-1].cmp(&column[j as usize-1]);
                                if !cmp.is_eq(){return if descending{cmp.reverse()}else{cmp};}
                            }
                            std::cmp::Ordering::Equal
                        });
                        assert_eq!(got,reference);
                        tested+=1;
                    }
                }
            }
        }
    }
    for i in [0,1,63,64,127,128,129,130] {
        let mut values=vec![0;131];values[i]=u64::MAX;
        assert!(stripe_order(&values,true).is_none());
        let mut expected:Vec<u64>=(1..=131).collect();
        expected.remove(i);
        expected.insert(0,i as u64+1);
        assert_eq!(select_rank_indices(&[(&values,true)],131),expected);
    }
    println!("{tested} complete stable permutations matched and 8 wide cases passed outside the striped path");
}
'''
with tempfile.TemporaryDirectory() as folder:
    src=Path(folder)/'checks.rs';exe=src.with_suffix('')
    src.write_text(body+test)
    print('Compiled test SHA-256',hashlib.sha256(src.read_bytes()).hexdigest(),flush=True)
    subprocess.run(['rustc','--edition=2024','-O',src,'-o',exe],check=True)
    subprocess.run([exe],check=True)
