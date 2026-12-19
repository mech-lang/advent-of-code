// Compiles the actual storage and lookup functions from two runtime revisions.
// Synthetic workloads vary key gaps, layout, value bits and hit rate.
use std::hint::black_box;
use std::time::Instant;
type Entry = [u64; 3];
type Store = fn(&[Entry], &mut Vec<u64>) -> Result<(), &'static str>;
type Lookup = fn(&[u64], u64, u64) -> Option<usize>;

fn probe(name:&str, entries:&[Entry], queries:&[[u64;2]], old:bool, round:i32) {
    let (store,find):(Store,Lookup) = if old {
        (before::store_coordinate_words,before::coordinate_word_offset)
    } else {
        (after::store_coordinate_words,after::coordinate_word_offset)
    };
    let mut buf=Vec::new();
    store(entries,&mut buf).unwrap();
    let layout=if buf[0]>0 { "direct" } else if buf[3]>0 { "ranked" } else { "sorted" };
    let count=entries.len();
    assert!(buf.len()<=5+3*count);
    let mut checksum=0u64;
    let repeats=32;
    let start=Instant::now();
    for _ in 0..repeats {
        buf.clear();
        store(black_box(entries), &mut buf).unwrap();
        black_box(&buf);
    }
    let build=start.elapsed().as_nanos();
    let loops=8;
    let start=Instant::now();
    for _ in 0..loops {
        for &[x,y] in black_box(queries) {
            let v = find(black_box(&buf), x, y).map_or(1, |i| buf[i].wrapping_mul(3));
            checksum=checksum.wrapping_add(v);
        }
    }
    let search=start.elapsed().as_nanos();
    println!("{name},{round},{},{layout},{count},{},{},{},{},{repeats},{search},{loops},{checksum}", if old{"before"}else{"after"},buf.len(),buf.capacity(),queries.len(),build);
}
fn check(entries:&[Entry], queries:&[[u64;2]]) {
    let mut buf=Vec::new();
    after::store_coordinate_words(entries,&mut buf).unwrap();
    let mut old=Vec::new();
    before::store_coordinate_words(entries,&mut old).unwrap();
    assert!(buf.len()<=old.len());
    for &[x,y] in queries {
        let reference=entries.binary_search_by_key(&(x,y),|e|(e[0],e[1])).ok().map(|i|entries[i][2]);
        let get=after::coordinate_word_offset(&buf,x,y);
        assert_eq!(get.map(|i|buf[i]),reference);
    }
    for &[x,y,v] in entries {
        let offset=after::coordinate_word_offset(&buf,x,y).unwrap();
        assert_eq!(buf[offset],v);
        buf[offset]=!v;
    }
    for &[x,y,v] in entries {
        assert_eq!(buf[after::coordinate_word_offset(&buf,x,y).unwrap()],!v);
    }
}
fn cases() {
    let top=u64::MAX;
    let ends=[[0,0],[top,top],[0,top],[top,0],[1,1],[1,top-1],[2,0]];
    check(&[],&ends);
    check(&[[0,0,top],[top,top,0]],&ends);
    check(&[[0,0,top],[1,top-1,0]],&ends);
    check(&[[0,0,top],[0,top-1,0]],&ends);
    assert!(after::store_coordinate_words(&[[5,3,top],[5,3,0]],&mut vec![]).is_err());
    for n in 1..=180 {
        for gap in [1,2,3,5,31,63,64,65,98,4096] {
            let e:Vec<_>=(0..n).map(|i|[top-1,top-gap*(n-i-1),if i%2==0 {0}else{top}]).collect();
            let mut q=ends.to_vec();
            for &[x,y,_] in &e {q.extend([[x,y],[x,y-1],[x,y.wrapping_add(1)],[x+1,y]]);}
            check(&e,&q);
        }
    }
    let mut r=777_u64;
    for n in 1..=300 {
        let mut rows=vec![]; let mut probes=vec![];
        for i in 0..13 {
            for j in 0..n {
                let x=top-i;let y=top-j;
                r=r.wrapping_mul(6364136223846793005).wrapping_add(1);
                if (r>>32)%(n%72+1)==0 { rows.push([x,y,r]); }
                probes.push([x,y]);
            }
        }
        rows.sort_unstable();
        check(&rows,&probes);
    }
    eprintln!("2104 differential cases plus duplicate rejection passed");
}
fn main(){
    cases();
    println!("case,round,version,layout,keys,used_words,capacity_words,queries,build_ns,build_repeats,query_ns,query_repeats,checksum");
    let mut tasks=Vec::new();
    for gap in [1u64,2,4,8,16,32,63,64,65,128,4096] {
        for axes in [1,2] {
            let mut e=vec![]; let mut q=vec![];
            for i in 0..4096 {
                let x=if axes==1 {0} else {i/64};
                let y=if axes==1 {i*gap} else {i%64*gap};
                e.push([x,y,i*117]);
            }
            for i in 0..4096 {
                let [x,y,_]=e[(i*1217)%e.len()];
                q.extend([[x,y],[x,y+1],[x,y.wrapping_sub(1)],[x,y+gap]]);
            }
            tasks.push((format!("axis{axes}-gap{gap}"),e,q));
        }
    }
    for file in std::env::args().skip(1){
        let raw=std::fs::read_to_string(&file).unwrap();
        let width=1+raw.lines().map(str::len).max().unwrap() as u64;
        let mut e=vec![];let mut q=vec![];
        for (i,row) in raw.lines().enumerate(){
            for (j,g) in row.bytes().enumerate(){
                if g!=b'#'{
                    let k=(i as u64+1)*width+(j as u64+1);
                    e.push([0,k,match g{b'.'=>0,b'@'=>1,b'S'=>2,_=>panic!()}]);
                    q.extend([[0,k-1],[0,k+1],[0,k-width],[0,k+width]]);
                }
            }
        }
        let label=std::path::Path::new(&file).parent().unwrap().parent().unwrap().file_name().unwrap().to_string_lossy();
        tasks.push((label.to_string(),e,q));
    }
    for (name,e,q) in &tasks {
        check(e,q);
        for round in -2..20 {
            probe(name,e,q,round%2==0,round);
            probe(name,e,q,round%2!=0,round);
        }
    }
}
