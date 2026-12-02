use std::collections::BTreeSet;
use std::io::{self, Read, Write};

fn parse_id(line: &str) -> Option<u64> {
    if line.bytes().all(|b| b.is_ascii_digit()) {
        line.parse().ok()
    } else {
        None
    }
}

fn solve(input: &str) -> Result<u64, &'static str> {
    let ids: Vec<_> = input.lines().filter_map(parse_id).collect();
    let bins = ids.iter().copied().collect::<BTreeSet<_>>();
    let mut ranked: Vec<_> = bins
        .into_iter()
        .map(|id| {
            let count = ids.iter().filter(|&&entry| entry == id).count();
            (id, count, id.to_string())
        })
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
