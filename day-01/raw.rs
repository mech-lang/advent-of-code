use std::io::{self, Read, Write};

fn sort_indices(primary: &[u64], keys: &[&str], descending: bool) -> Vec<usize> {
    let mut order: Vec<_> = (0..primary.len()).collect();
    order.sort_by(|&left, &right| {
        let first = primary[left].cmp(&primary[right]);
        let first = if descending { first.reverse() } else { first };
        first.then_with(|| keys[left].cmp(keys[right]))
    });
    order
}

fn solve(input: &str) -> Result<i64, &'static str> {
    let keys: Vec<_> = input.lines().collect();
    let by_key = sort_indices(&vec![0; keys.len()], &keys, false);
    let sorted: Vec<_> = by_key.into_iter().map(|i| keys[i]).collect();
    let mut bins = Vec::new();
    for (i, &key) in sorted.iter().enumerate() {
        if i == 0 || key != sorted[i - 1] {
            bins.push(key);
        }
    }
    let counts: Vec<_> = bins
        .iter()
        .map(|bin| keys.iter().filter(|&key| key == bin).count() as u64)
        .collect();
    let order = sort_indices(&counts, &bins, true);
    let top = order
        .get(..3)
        .ok_or("expected at least three distinct IDs")?;
    top.iter().try_fold(1_i64, |product, &index| {
        let id = bins[index]
            .parse::<i64>()
            .map_err(|_| "invalid integer ID")?;
        product.checked_mul(id).ok_or("ID product exceeds i64")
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
