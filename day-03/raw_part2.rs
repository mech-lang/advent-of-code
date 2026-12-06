//! Count all orientations of a square in an ASCII tree grid read from stdin.
use std::io::{self, Read, Write};

fn pack_eight(cells: [u8; 8]) -> u8 {
    const LOW: u64 = 0x7f7f_7f7f_7f7f_7f7f;
    const HIGH: u64 = 0x8080_8080_8080_8080;
    const GATHER: u64 = 0x0102_0408_1020_4080;
    let difference = u64::from_le_bytes(cells) ^ u64::from_le_bytes([b'#'; 8]);
    let equal = (!(((difference & LOW) + LOW) | difference) & HIGH) >> 7;
    (equal.wrapping_mul(GATHER) >> 56) as u8
}

fn pack_word(bytes: &[u8]) -> u64 {
    let (groups, tail) = bytes.as_chunks::<8>();
    if let Ok(groups) = <&[[u8; 8]; 8]>::try_from(groups) {
        return u64::from_le_bytes(groups.map(pack_eight));
    }
    let mut word = 0;
    for (i, &cells) in groups.iter().enumerate() {
        word |= u64::from(pack_eight(cells)) << (8 * i);
    }
    for (i, &cell) in tail.iter().enumerate() {
        word |= u64::from(cell == b'#') << (8 * groups.len() + i);
    }
    word
}

struct Grid {
    bits: Vec<u64>,
    height: usize,
    width: usize,
    shift_stride: usize,
}

impl Grid {
    fn pack(text: &str) -> Self {
        let (height, width) = text.lines().fold((0, 0), |(height, width), row| {
            (height + 1, width.max(row.len()))
        });
        let extent = height.min(width);
        let active_words = width
            .div_ceil(64)
            .checked_mul(height)
            .expect("grid too large");
        let shift_stride = active_words.checked_add(height).expect("grid too large");
        let alignments = if width <= 64 && height <= 16 {
            1
        } else {
            extent.min(64)
        };
        let size = if extent < 2 {
            0
        } else {
            shift_stride
                .checked_mul(alignments)
                .expect("grid too large")
        };
        let mut bits = vec![0; size];
        if extent >= 2 {
            for (row_index, row) in text.lines().enumerate() {
                for (word, bytes) in row.as_bytes().chunks(64).enumerate() {
                    bits[word * height + row_index] = pack_word(bytes);
                }
            }
            // Adjacent alignments differ by one bit. The zero plane supplies
            // the carry for the last plane without a separate edge loop.
            for shift in 1..alignments {
                let (previous, current) = bits.split_at_mut(shift * shift_stride);
                let previous = &previous[previous.len() - shift_stride..];
                let (low, high) = (&previous[..active_words], &previous[height..]);
                for (out, (&lo, &hi)) in current.iter_mut().zip(low.iter().zip(high)) {
                    *out = (lo >> 1) | (hi << 63);
                }
            }
        }
        Self {
            bits,
            height,
            width,
            shift_stride,
        }
    }

    fn shift(&self, columns: usize) -> usize {
        (columns % 64) * self.shift_stride + (columns / 64) * self.height
    }

    fn count_reusing_planes(&self) -> u64 {
        let mut total = 0u64;
        for span in 1..self.height.min(self.width) {
            let rows = self.height - span;
            let planes = (self.width - span).div_ceil(64);
            let right = self.shift(span);
            for plane in 0..planes {
                let offset = plane * self.height;
                for down in 0..span {
                    let across = span - down;
                    let a = self.shift(down) + offset;
                    let b = right + down + offset;
                    let c = across + offset;
                    let d = self.shift(across) + span + offset;
                    let a = &self.bits[a..][..rows];
                    let b = &self.bits[b..][..rows];
                    let c = &self.bits[c..][..rows];
                    let d = &self.bits[d..][..rows];
                    let count = a
                        .iter()
                        .zip(b)
                        .zip(c)
                        .zip(d)
                        .map(|(((a, b), c), d)| u64::from((a & b & c & d).count_ones()))
                        .sum::<u64>();
                    total = total.checked_add(count).expect("square count overflow");
                }
            }
        }
        total
    }

    fn count_short_grid(&self) -> u64 {
        let rows = &self.bits[..self.height];
        let mut total = 0;
        for span in 1..self.width.min(self.height) {
            let pairs = self.height - span;
            for down in 0..span {
                let across = span - down;
                let a = &rows[..pairs];
                let b = &rows[down..][..pairs];
                let c = &rows[across..][..pairs];
                let d = &rows[span..];
                for (((a, b), c), d) in a.iter().zip(b).zip(c).zip(d) {
                    total +=
                        u64::from(((a >> down) & (b >> span) & c & (d >> across)).count_ones());
                }
            }
        }
        total
    }

    fn count(&self) -> u64 {
        if self.width.min(self.height) < 2 {
            return 0;
        }
        if self.width <= 64 && self.height <= 16 {
            return self.count_short_grid();
        }
        if self.shift_stride - self.height > 4096 {
            return self.count_reusing_planes();
        }
        let mut total = 0u64;
        for span in 1..self.height.min(self.width) {
            let rows = self.height - span;
            let planes = (self.width - span).div_ceil(64);
            let right = self.shift(span);
            for down in 0..span {
                let across = span - down;
                let a = self.shift(down);
                let b = right + down;
                let c = across;
                let d = self.shift(across) + span;

                let mut count = 0;
                for plane in 0..planes {
                    let offset = plane * self.height;
                    let a = &self.bits[offset + a..][..rows];
                    let b = &self.bits[offset + b..][..rows];
                    let c = &self.bits[offset + c..][..rows];
                    let d = &self.bits[offset + d..][..rows];
                    for (((a, b), c), d) in a.iter().zip(b).zip(c).zip(d) {
                        count += u64::from((a & b & c & d).count_ones());
                    }
                }
                total = total.checked_add(count).expect("square count overflow");
            }
        }
        total
    }
}

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().lock().read_to_string(&mut text)?;
    let answer = Grid::pack(&text).count();
    writeln!(io::stdout().lock(), "{answer}")
}
