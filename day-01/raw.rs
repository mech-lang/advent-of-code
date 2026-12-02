use std::collections::BTreeSet;
use std::io::{self, Read, Write};

fn parse_id(line: &str) -> Option<u64> {
    if line.bytes().all(|b| b.is_ascii_digit()) {
        line.parse().ok()
    } else {
        None
    }
}

fn rank(input: &str) -> Result<Vec<(u64, usize)>, &'static str> {
    let ids: Vec<_> = input.lines().filter_map(parse_id).collect();
    let bins = ids.iter().copied().collect::<BTreeSet<_>>();
    let mut ranked: Vec<_> = bins
        .into_iter()
        .map(|id| {
            let count = ids.iter().filter(|&&entry| entry == id).count();
            (id, count)
        })
        .collect();
    ranked.sort_unstable_by(|(id_a, a), (id_b, b)| {
        b.cmp(a).then_with(|| id_a.cmp(id_b))
    });
    if ranked.len() < 3 {
        return Err("expected at least three distinct IDs");
    }
    Ok(ranked)
}

fn product<'a>(mut ids: impl Iterator<Item = &'a (u64, usize)>) -> Result<u64, &'static str> {
    ids.try_fold(1u64, |product, (id, _)| {
        product.checked_mul(*id).ok_or("ID product exceeds u64")
    })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let ranked = rank(&input)?;
    let most = product(ranked.iter().take(3))?;
    #[cfg(both_parts)]
    let least = product(ranked.iter().rev().take(3))?;

    let mut output = io::stdout().lock();
    writeln!(output, "{most}")?;
    #[cfg(both_parts)]
    writeln!(output, "{least}")?;
    output.flush()?;
    Ok(())
}
