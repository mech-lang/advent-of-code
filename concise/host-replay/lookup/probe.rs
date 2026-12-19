use std::{mem, hint::black_box, time::Instant};
fn project(vector: bool, text: &[u8], table: &AsciiWords, out:&mut [mem::MaybeUninit<u8>]) -> Result<usize,&'static str> {
    let mut count=if vector {map_byte_prefix(text,table,out)} else {0};
    map_ascii(&text[count..],table,|v|{
        out[count].write(u8::try_from(v).map_err(|_| "overflow")?);
        count+=1;
        Ok(())
    })?;
    Ok(count)
}
fn check(text:&[u8],table:&AsciiWords) {
    let mut a=vec![mem::MaybeUninit::new(123);text.len()+1];
    let mut b=vec![mem::MaybeUninit::new(123);text.len()+1];
    let expected=project(false,text,table,&mut a[..text.len()]);
    let got=project(true,text,table,&mut b[..text.len()]);
    assert_eq!(expected,got);
    // All elements including the canary are initialized before both projections.
    let bytes=|v: Vec<mem::MaybeUninit<u8>>|v.into_iter().map(|x|unsafe{x.assume_init()}).collect::<Vec<_>>();
    assert_eq!(bytes(a),bytes(b));
}
fn main(){
    let mut table:AsciiWords=std::array::from_fn(|i|[1,((i*71)%255) as u64]);
    let mut count=0;
    let mut small=vec![b'K';513];
    for n in 0..=513 {
        check(&small[..n],&table); count+=1;
    }
    for i in 0..512 {
        for key in [0,13,10,63,64,65,127,128,191,255] {
            small[i]=key;small[i+1]=b'\n';
            check(&small,&table);count+=1;
            small[i]=b'K';small[i+1]=b'K';
        }
    }
    for i in 0..=128 {
        let old=table[i];
        for entry in [[0,0],[1,0],[1,255],[1,256],[1,u64::MAX]] {
            table[i]=entry;
            for p in [0,15,16,77,127,128,250,511] {
                small[p]=if i==128 {13} else {i as u8};
                small[p+1]=if i==128 {10} else {b'K'};
                check(&small,&table);count+=1;
                small[p]=b'K';small[p+1]=b'K';
            }
        }
        table[i]=old;
    }
    eprintln!("{count} projections checked against scalar");
    println!("size,data,round,mode,ns,repeats");
    for (label,pat) in [("text",&b"Zebra herds & horses!\n"[..]),("dna",b"ACTG"),("crlf",b"label\r\n")] {
        for n in [64usize,128,512,4096,32768,1048576] {
            let v:Vec<_>=pat.iter().cycle().copied().take(n).collect();
            let mut out=vec![mem::MaybeUninit::uninit();n];
            let repeats=524288_usize.div_ceil(n);
            for r in -2..16 {
                for fast in [r%2==0,r%2!=0]{
                    let start=Instant::now();
                    for _ in 0..repeats {
                        black_box(project(fast,black_box(&v),black_box(&table),black_box(&mut out)).unwrap());
                        black_box(&out);
                    }
                    println!("{n},{label},{r},{fast},{},{repeats}",start.elapsed().as_nanos());
                }
            }
        }
    }
}
