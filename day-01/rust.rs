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

fn solve(input: &str) -> Result<i64, &'static str> {
    let mut histogram = HashMap::new();
    for key in input.lines() {
        *histogram.entry(key).or_insert(0u64) += 1;
    }

    let mut ranked: Vec<_> = histogram.into_iter().collect();
    ranked.sort_unstable_by(|(id_a, count_a), (id_b, count_b)| {
        count_b.cmp(count_a).then_with(|| id_a.cmp(id_b))
    });
    let top = ranked
        .get(..3)
        .ok_or("expected at least three distinct IDs")?;
    top.iter().try_fold(1_i64, |product, (id, _)| {
        let id = id.parse::<i64>().map_err(|_| "invalid integer ID")?;
        product.checked_mul(id).ok_or("ID product exceeds i64")
    })
}
