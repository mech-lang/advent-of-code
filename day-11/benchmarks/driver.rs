use std::{hint::black_box,io::{self, Read},time::Instant};
fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    if let Some(n) = std::env::args().nth(1) {
        let n: usize = n.parse().unwrap();
        let expected = solve(&input);
        black_box(solve(black_box(&input)));
        let start = Instant::now();
        for _ in 0..n { black_box(solve(black_box(&input))); }
        let nanos = start.elapsed().as_nanos();
        eprintln!("{}", nanos);
        print!("{}", expected);
    } else { print!("{}", solve(&input)); }
}
