use std::collections::HashMap;
use std::io::{self, Read, Write};

fn parse_id(line: &str) -> Option<u64> {
    if line.bytes().all(|b| b.is_ascii_digit()) {
        line.parse().ok()
    } else {
        None
    }
}

fn solve(input: &str) -> Result<u64, &'static str> {
    let mut histogram = HashMap::new();
    for id in input.lines().filter_map(parse_id) {
        *histogram.entry(id).or_insert(0u64) += 1;
    }
    let mut ranked: Vec<_> = histogram
        .into_iter()
        .map(|(id, count)| (id, count, id.to_string()))
        .collect();
    ranked.sort_unstable_by(|(_, a, label_a), (_, b, label_b)| {
        b.cmp(a).then_with(|| label_a.cmp(label_b))
    });
    let top = ranked
        .get(..3)
        .ok_or("expected at least three distinct IDs")?;
    top.iter().try_fold(1u64, |product, (id, _, _)| {
        product.checked_mul(*id).ok_or("ID product exceeds u64")
    })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let mut output = io::stdout().lock();
    writeln!(output, "{}", solve(&input)?)?;
    output.flush()?;
    Ok(())
}
