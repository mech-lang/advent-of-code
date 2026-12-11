// Rust comparison for day-10/generic.mec. Each node is a row of machine words.
// The A* search closes all states with the same minimum f together.
// Build with --cfg scan for a single set scanned for the minimum, as in Mech.
use std::{
    collections::{BTreeMap, HashSet},
    io,
};
type Node = Vec<usize>;
const WALL: usize = usize::MAX;

#[derive(Default)]
struct Open {
    #[cfg(scan)]
    set: HashSet<(usize, Node)>,
    #[cfg(not(scan))]
    map: BTreeMap<usize, HashSet<Node>>,
}
impl Open {
    fn push(&mut self, f: usize, row: Node) {
        #[cfg(scan)]
        self.set.insert((f, row));
        #[cfg(not(scan))]
        self.map.entry(f).or_default().insert(row);
    }
    fn next(&mut self) -> Option<(usize, HashSet<Node>)> {
        #[cfg(scan)]
        {
            let f = self.set.iter().map(|(f, _)| *f).min()?;
            let rows = self
                .set
                .extract_if(|(x, _)| *x == f)
                .map(|(_, p)| p)
                .collect();
            Some((f, rows))
        }
        #[cfg(not(scan))]
        self.map.pop_first()
    }
}
fn astar(start: Node, goal: Node, width: usize, board: &[usize]) -> usize {
    let estimate = |s: &Node| s.iter().map(|&p| board[p]).max().unwrap_or(0);
    let mut open = Open::default();
    let mut closed = HashSet::new();
    open.push(estimate(&start), start);
    while let Some((priority, batch)) = open.next() {
        if batch.contains(&goal) {
            return priority;
        }
        let ready: Vec<_> = batch
            .into_iter()
            .filter(|p| closed.insert(p.clone()))
            .collect();
        for pos in ready {
            let steps = priority - estimate(&pos) + 1;
            for offset in [1, width, 1usize.wrapping_neg(), width.wrapping_neg()] {
                let next: Node = pos
                    .iter()
                    .map(|&p| {
                        let q = p.wrapping_add(offset);
                        if board[q] == WALL {
                            p
                        } else {
                            q
                        }
                    })
                    .collect();
                if !closed.contains(&next) {
                    open.push(steps + estimate(&next), next);
                }
            }
        }
    }
    panic!("No solution")
}
fn solve(lines: &[&str]) -> (usize, usize) {
    let w = lines.iter().map(|row| row.len()).max().unwrap_or(0) + 2;
    let mut chars = vec![b'#'; w * (lines.len() + 2)];
    let mut shelters = Vec::new();
    let mut count = 0;
    for (y, line) in lines.iter().enumerate() {
        for (x, c) in line.bytes().enumerate() {
            let p = (y + 1) * w + x + 1;
            chars[p] = c;
            match c {
                b'S' => shelters.push(p),
                b'@' => count += 1,
                b'.' | b'#' => (),
                _ => panic!("bad cell"),
            }
        }
    }
    assert_eq!(shelters.len(), count);
    let mut depth = vec![WALL; chars.len()];
    let mut start = Vec::new();
    for &s in &shelters {
        assert_eq!(depth[s], WALL);
        depth[s] = 0;
        let mut q = vec![s];
        let mut i = 0;
        let mut robot = None;
        while i < q.len() {
            let p = q[i];
            i += 1;
            if chars[p] == b'@' {
                assert!(robot.replace(p).is_none());
            }
            for n in [p - 1, p + 1, p - w, p + w] {
                if chars[n] != b'#' && depth[n] == WALL {
                    q.push(n);
                    depth[n] = depth[p] + 1;
                }
            }
        }
        start.push(robot.unwrap());
    }
    let individual = start.iter().map(|&p| depth[p]).sum();
    (individual, astar(start, shelters, w, &depth))
}
fn main() {
    let input = io::read_to_string(io::stdin()).unwrap();
    let lines: Vec<_> = input.lines().collect();
    let (mut a, mut b) = (1, 1);
    for region in lines.split(|s| s.is_empty()).filter(|r| !r.is_empty()) {
        let (x, y) = solve(region);
        a *= x;
        b *= y;
    }
    println!("{a}\n{b}");
}
