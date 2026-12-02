use std::collections::HashMap;
use std::io::{self, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let mut output = io::stdout().lock();
    writeln!(output, "{}", solve(&input)?)?;
    output.flush()?;
    Ok(())
}

fn solve(input: &str) -> Result<u64, &'static str> {
    let mut histogram = HashMap::new();
    for key in input.lines() {
        *histogram.entry(key).or_insert(0u64) += 1;
    }

    let mut counts: Vec<_> = histogram.into_values().collect();
    counts.sort_unstable_by(|left, right| right.cmp(left));
    let [first, second, third, ..] = counts.as_slice() else {
        return Err("expected at least three distinct integers");
    };
    first
        .checked_mul(*second)
        .and_then(|pair| pair.checked_mul(*third))
        .ok_or("product exceeds u64")
}
