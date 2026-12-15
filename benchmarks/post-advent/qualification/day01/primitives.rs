#[test]
fn parse_matches_line_semantics() {
    for s in [
        "",
        "0",
        "\n1\n8\r\n2\n",
        "0\n\n1\n3.9\n\nq\n3\n7\r",
        "+3\n-2\n 0\nx\n00\n9\nnan\n0\n١\n4\n",
        "0\r\n8\r\n9\r",
        "9999999999999999999\n18446744073709551615\n18446744073709551616",
        "000000000000000000000000000000000007\n0000000000000000000000000000\n",
    ] {
        assert_eq!(
            decimal_words(s),
            s.lines().filter_map(decimal_word).collect::<Vec<_>>()
        );
    }
    let mut seed = 7721;
    for _ in 0..1000 {
        let mut s = String::new();
        for _ in 0..300 {
            let n = next(&mut seed);
            s.push(
                [
                    '1', '2', '0', '3', '4', '7', '9', 'ß', '0', '\n', '\r', '9', '\n', '8', '\n',
                    '8', '9', '7', '8',
                ][n as usize % 19],
            );
        }
        assert_eq!(
            decimal_words(&s),
            s.lines().filter_map(decimal_word).collect::<Vec<_>>()
        );
    }
}
fn next(seed: &mut u64) -> u64 {
    *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
    *seed ^ (*seed >> 31)
}
#[test]
fn sets_match_canonical_order() {
    let mut state = 283231u64;
    for size in [0, 1, 2, 63, 64, 65, 127, 128, 129, 501, 4097, 32000] {
        for gap in [1u64, 2, 3, 63, 64, 65, 1024, 1 << 20, u64::MAX] {
            for base in [
                0,
                (u64::MAX - gap).min(1),
                (u64::MAX - gap).min(3),
                u64::MAX - gap,
            ] {
                let mut keys = (0..size)
                    .map(|_| base + next(&mut state) % gap)
                    .collect::<Vec<_>>();
                if size > 0 && base > u64::MAX / 2 {
                    keys[0] = u64::MAX;
                }
                let mut out = vec![];
                fill_unique_words(&keys, &mut out).unwrap();
                keys.sort_unstable();
                keys.dedup();
                assert_eq!(out, keys);
            }
        }
    }
}
#[test]
fn full_permutations_and_ties() {
    let mut seed = 873334u64;
    for n in [0usize, 1, 7, 63, 64, 65, 111, 512, 1047, 4097] {
        for width in [1u64, 3, 63, 64, 65, 212, 4096, u64::MAX] {
            let columns = (0..4)
                .map(|j| {
                    (0..n)
                        .map(|_| {
                            let value = next(&mut seed) % (if j == 0 { width } else { 13 });
                            if j % 2 == 0 { u64::MAX - value } else { value }
                        })
                        .collect::<Vec<_>>()
                })
                .collect::<Vec<_>>();
            for mask in 0..16 {
                let mut order = Vec::new();
                for (j, col) in columns.iter().enumerate() {
                    order.push((col.as_slice(), mask & (1 << j) != 0));
                    let mut expected: Vec<_> = (1..=n as u64).collect();
                    expected.sort_by(|a, b| {
                        for (col, descending) in &order {
                            let cmp = col[*a as usize - 1].cmp(&col[*b as usize - 1]);
                            if cmp != Ordering::Equal {
                                return if *descending { cmp.reverse() } else { cmp };
                            }
                        }
                        Ordering::Equal
                    });
                    assert_eq!(select_rank_indices(&order, n, None), expected);
                }
            }
        }
    }
}

#[test]
fn every_stride_with_width_change_truncation_and_bad_bytes() {
    for width in 1..=21 {
        let full = "9".repeat(width);
        let line = format!("{full}\n");
        let prefix = line.repeat(40);
        for pos in 0..=width {
            for x in ["", "\n", "0", "2", "x", "-", "中", "\r\n", "18446744073709551616"] {
                let test = format!("{prefix}{}{}{}17\n{line}", &line[..pos], x, &line[pos+1..]);
                assert_eq!(decimal_words(&test), test.lines().filter_map(decimal_word).collect::<Vec<_>>());
                let short = format!("{prefix}{}{x}", &line[..pos]);
                assert_eq!(decimal_words(&short), short.lines().filter_map(decimal_word).collect::<Vec<_>>());
            }
        }
    }
}
