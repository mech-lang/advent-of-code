//! Count axis-aligned squares in an ASCII tree map read from stdin.
use std::io::{self, Read, Write};

fn pack_ascii_word(chunk: &[u8], repeated_needle: u64) -> u64 {
    const LOW_SEVEN: u64 = 0x7f7f_7f7f_7f7f_7f7f;
    const HIGH_BITS: u64 = 0x8080_8080_8080_8080;
    const GATHER: u64 = 0x0102_0408_1020_4080;
    let (groups, tail) = chunk.as_chunks::<8>();
    let mut word = 0;
    for (group, cells) in groups.iter().enumerate() {
        let difference = u64::from_le_bytes(*cells) ^ repeated_needle;
        // Raise the high bit in each byte with a nonzero difference, then
        // gather the inverted high bits into a byte.
        let equal = (!(((difference & LOW_SEVEN) + LOW_SEVEN) | difference) & HIGH_BITS) >> 7;
        let packed = equal.wrapping_mul(GATHER) >> 56;
        word |= packed << (8 * group);
    }
    for (i, &cell) in tail.iter().enumerate() {
        word |= u64::from(cell == repeated_needle as u8) << (8 * groups.len() + i);
    }
    word
}

struct Rows {
    bits: Vec<u64>,
    height: usize,
    width: usize,
}

impl Rows {
    fn pack(text: &str) -> Self {
        let (mut height, mut widest, mut width) = (0usize, 0, 0);
        for row in text.lines() {
            width = width.max(widest.min(row.len()));
            widest = widest.max(row.len());
            height += 1;
        }
        // The extra zero word supplies the shift carry at the right edge.
        let stride = width.div_ceil(64) + 1;
        let mut bits = vec![0; height.checked_mul(stride).expect("grid too large")];
        for (row_index, row) in text.lines().enumerate() {
            let row = &row.as_bytes()[..row.len().min(width)];
            for (plane, chunk) in row.chunks(64).enumerate() {
                bits[plane * height + row_index] =
                    pack_ascii_word(chunk, u64::from_le_bytes([b'#'; 8]));
            }
        }
        Self {
            bits,
            height,
            width,
        }
    }

    fn count_reusing_shifts(&self) -> u64 {
        let words = self.height * self.width.div_ceil(64);
        let side_limit = self.height.min(self.width);
        let mut aligned = vec![0; words];
        let mut total = 0u64;
        for shift in 0..64 {
            let (first_side, right_planes) = if shift == 0 {
                (64, &self.bits[..words])
            } else {
                for ((output, lo), hi) in aligned
                    .iter_mut()
                    .zip(&self.bits)
                    .zip(&self.bits[self.height..])
                {
                    *output = (lo >> shift) | (hi << (64 - shift));
                }
                (shift, aligned.as_slice())
            };
            for side in (first_side..side_limit).step_by(64) {
                let pairs = self.height - side;
                let mut subtotal = 0;
                let start = self.height * (side / 64);
                let planes = (self.width - side).div_ceil(64);
                for (left, right) in self
                    .bits
                    .chunks_exact(self.height)
                    .zip(right_planes[start..].chunks_exact(self.height))
                    .take(planes)
                {
                    let upper = left[..pairs].iter().zip(&right[..pairs]);
                    let lower = left[side..].iter().zip(&right[side..]);
                    for ((a, c), (b, d)) in upper.zip(lower) {
                        subtotal += u64::from((a & b & c & d).count_ones());
                    }
                }
                total = total.checked_add(subtotal).expect("square count overflow");
            }
        }
        total
    }

    fn count_squares(&self) -> u64 {
        if self.height.min(self.width) > 256 {
            return self.count_reusing_shifts();
        }
        let mut total = 0u64;
        for side in 1..self.width.min(self.height) {
            let mut subtotal = 0;
            let pairs = self.height - side;
            let (words, shift) = (side / 64, side % 64);
            let left_planes = (self.width - side).div_ceil(64);
            for plane in 0..left_planes {
                let left_offset = plane * self.height;
                let left = self.bits[left_offset..][..pairs]
                    .iter()
                    .zip(&self.bits[left_offset + side..][..pairs]);
                if self.width <= 64 {
                    for (a, b) in left {
                        let common = a & b;
                        subtotal += u64::from((common & (common >> shift)).count_ones());
                    }
                    continue;
                }

                let right_offset = left_offset + words * self.height;
                let right = self.bits[right_offset..][..pairs]
                    .iter()
                    .zip(&self.bits[right_offset + side..][..pairs]);
                if shift == 0 {
                    for ((a, b), (c, d)) in left.zip(right) {
                        subtotal += u64::from((a & b & c & d).count_ones());
                    }
                } else {
                    let carry_offset = right_offset + self.height;
                    let carries = self.bits[carry_offset..][..pairs]
                        .iter()
                        .zip(&self.bits[carry_offset + side..][..pairs]);
                    if words == 0 {
                        for ((a, b), (e, f)) in left.zip(carries) {
                            let common = a & b;
                            let right = (common >> shift) | ((e & f) << (64 - shift));
                            subtotal += u64::from((common & right).count_ones());
                        }
                    } else {
                        for (((a, b), (c, d)), (e, f)) in left.zip(right).zip(carries) {
                            let right = ((c & d) >> shift) | ((e & f) << (64 - shift));
                            subtotal += u64::from((a & b & right).count_ones());
                        }
                    }
                }
            }
            total = total.checked_add(subtotal).expect("square count overflow");
        }
        total
    }
}

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().lock().read_to_string(&mut text)?;
    let count = Rows::pack(&text).count_squares();
    writeln!(io::stdout().lock(), "{count}")
}
