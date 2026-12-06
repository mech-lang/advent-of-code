use std::io::{self, Read, Write};

const WILDCARD: u8 = b'?';
const PREFIX: usize = 96;

#[cfg(target_arch = "aarch64")]
fn merge_vectors(colors: &[u8], slots: &mut [u8]) -> Option<usize> {
    use std::arch::aarch64::{
        vbslq_u8, vceqq_u8, vdupq_n_u8, vld1q_u8, vmaxvq_u8, vmvnq_u8, vorrq_u8, vst1q_u8,
    };
    let end = colors.len() & !15;
    // The aligned prefix has a complete 16-byte block for every load and store.
    unsafe {
        let wildcard = vdupq_n_u8(WILDCARD);
        for start in (0..end).step_by(16) {
            let colors = vld1q_u8(colors.as_ptr().add(start));
            let destination = slots.as_mut_ptr().add(start);
            let assigned = vld1q_u8(destination);
            let keep = vceqq_u8(colors, wildcard);
            let vacant = vceqq_u8(assigned, wildcard);
            let equal = vceqq_u8(colors, assigned);
            let agrees = vorrq_u8(equal, vorrq_u8(keep, vacant));
            if vmaxvq_u8(vmvnq_u8(agrees)) != 0 {
                return None;
            }
            vst1q_u8(destination, vbslq_u8(keep, assigned, colors));
        }
    }
    Some(end)
}

#[cfg(not(target_arch = "aarch64"))]
fn merge_vectors(_: &[u8], _: &mut [u8]) -> Option<usize> {
    Some(0)
}

fn verify_segments(text: &[u8], slots: &mut [u8]) -> bool {
    let period = slots.len();
    slots.copy_from_slice(&text[..period]);
    for colors in text[period..].chunks(period) {
        let Some(start) = merge_vectors(colors, slots) else {
            return false;
        };
        for (&color, slot) in colors[start..].iter().zip(&mut slots[start..]) {
            if color != WILDCARD {
                if *slot != WILDCARD && *slot != color {
                    return false;
                }
                *slot = color;
            }
        }
    }
    true
}

fn shortest_period(text: &[u8], slots: &mut Vec<u8>) -> usize {
    let length = text.len();
    if length <= 1 {
        return length;
    }
    if slots.len() < length {
        slots.resize(length, 0);
    }
    'periods: for period in 1..length {
        if length >= 64 {
            let screen = PREFIX.min(length - period);
            if text[..screen]
                .iter()
                .zip(&text[period..])
                .any(|(&left, &right)| left != WILDCARD && right != WILDCARD && left != right)
            {
                continue;
            }
        }
        let slots = &mut slots[..period];
        if period >= 16 {
            if verify_segments(text, slots) {
                return period;
            }
            continue;
        }
        slots.fill(0);
        for segment in text.chunks(period) {
            for (&color, slot) in segment.iter().zip(slots.iter_mut()) {
                if color == WILDCARD {
                    continue;
                }
                // Valid UTF-8 has no byte 0xff. Add one to reserve zero for an empty slot.
                let code = color + 1;
                if *slot != 0 && *slot != code {
                    continue 'periods;
                }
                *slot = code;
            }
        }
        return period;
    }
    length
}

fn main() -> io::Result<()> {
    let mut document = String::new();
    io::stdin().lock().read_to_string(&mut document)?;
    let mut slots = Vec::new();
    #[cfg(day4_part2)]
    let answer = {
        let mut barcode = String::with_capacity(document.len());
        for line in document.lines() {
            barcode.push_str(line);
        }
        shortest_period(barcode.as_bytes(), &mut slots)
    };
    #[cfg(not(day4_part2))]
    let answer: usize = document
        .lines()
        .map(|line| shortest_period(line.as_bytes(), &mut slots))
        .sum();
    writeln!(io::stdout().lock(), "{answer}")
}
