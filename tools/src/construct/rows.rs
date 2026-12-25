//! Can every segment of a graph make all its moves in a row (mmmmww), which is the lightest from 3 bps on? Then all of them have the same word, and only
//! when they start is open. Every arrow allows only some differences between two starts. This says which arrows do not go together with the
//! others, and between which segments a new one would. It looks at pairs, not at how a segment shares out its moves: so it is a hint.
use super::bits::Bits;
use super::estimate::Graph;
use super::physics::Track;
use super::schedule::plain_ways;

pub struct Rows {
    c: usize,
    /// For pushes and for pulls, per number of moves (from 1 on): so much later than its victim can the one that brings the pistons start.
    later: [Vec<Bits>; 2],
    /// `starts[a][b]`: so much later than a can b start.
    starts: Vec<Vec<Bits>>,
    /// The arrows that do not go together with the others.
    pub odd: Vec<usize>,
}

/// All sums of a number from each set, around the clock.
fn sums(a: &Bits, b: &Bits, c: usize) -> Bits {
    a.iter().flat_map(|x| b.iter().map(move |y| (x + y) % c)).collect()
}

impl Rows {
    /// None if there is no such timing for any graph: a cycle without a rest, or parts of moves.
    pub fn new(graph: &Graph) -> Option<Self> {
        let whole = |n: f64| n.fract() == 0.0 && n >= 1.0;
        if !whole(graph.moves) || !whole(graph.cycle) || graph.cycle < 2.0 * graph.moves + 2.0 {
            return None;
        }
        let (moves, c) = (graph.moves as usize, graph.cycle as usize);
        let row = |start: usize| Track::new(c as i32, (0..moves).map(|k| (start + 2 * k) % c).collect());
        let later = [false, true].map(|pull| {
            let made: Vec<usize> = (0..c).map(|d| (0..moves).filter(|k| !plain_ways(&row(0), &row(d), 2 * *k as i32, pull).is_empty()).count()).collect();
            (1..=moves).map(|least| (0..c).filter(|&d| made[d] >= least).collect()).collect()
        });
        let starts = (0..graph.count).map(|a| (0..graph.count).map(|b| if a == b { Bits::one(0) } else { Bits::all(c) }).collect()).collect();
        let mut rows = Rows { c, later, starts, odd: vec![] };
        // Those that make most of the moves decide, pushes before pulls. A dot leaves open who it is.
        let mut order: Vec<usize> = (0..graph.arrows.len()).filter(|&i| graph.arrows[i].src < graph.count).collect();
        order.sort_by(|&a, &b| (graph.arrows[a].pull, -graph.arrows[a].moves).partial_cmp(&(graph.arrows[b].pull, -graph.arrows[b].moves)).unwrap());
        for i in order {
            let e = graph.arrows[i];
            let most = (e.moves.ceil() as usize).clamp(1, moves);
            if !rows.add(e.dst, e.src, &rows.later[usize::from(e.pull)][most - 1].clone()) {
                rows.odd.push(i);
            }
        }
        rows.odd.sort_unstable();
        Some(rows)
    }

    /// From now on b starts so much later than a, if the rest allows it.
    fn add(&mut self, a: usize, b: usize, by: &Bits) -> bool {
        let (c, count) = (self.c, self.starts.len());
        let back: Bits = by.iter().map(|d| (c - d) % c).collect();
        let mut next = self.starts.clone();
        loop {
            let mut changed = false;
            for (a, b, by) in [(a, b, by), (b, a, &back)] {
                for i in 0..count {
                    if next[i][a] == Bits::all(c) { continue; }
                    let to = sums(&next[i][a], by, c);
                    let from = next[b].clone();
                    for (now, from) in next[i].iter_mut().zip(&from).filter(|n| *n.1 != Bits::all(c)) {
                        let both = sums(&to, from, c).and(now);
                        if both.is_empty() {
                            return false;
                        }
                        changed |= both != *now;
                        *now = both;
                    }
                }
            }
            if !changed {
                self.starts = next;
                return true;
            }
        }
    }

    /// Can `src` push or pull `dst`?
    pub fn fits(&self, src: usize, dst: usize, pull: bool) -> bool {
        self.starts[dst][src].meets(&self.later[usize::from(pull)][0])
    }

    /// For the page: {odd: [arrow, how much later the one that brings its pistons starts than its victim, or null if that is open], push, pull: per
    /// segment those that it can push or pull}.
    pub fn json(&self, graph: &Graph) -> String {
        let list = |of: Vec<String>| format!("[{}]", of.join(","));
        let odd = list(self.odd.iter().map(|&i| {
            let by = &self.starts[graph.arrows[i].dst][graph.arrows[i].src];
            format!("[{i},{}]", if by.count() == 1 { by.first().unwrap().to_string() } else { "null".into() })
        }).collect());
        let all = 0..graph.count;
        let fits = |pull: bool| list(all.clone().map(|src| list(all.clone().filter(|&dst| dst != src && self.fits(src, dst, pull)).map(|dst| dst.to_string()).collect())).collect());
        format!(r#"{{"odd":{odd},"push":{},"pull":{}}}"#, fits(false), fits(true))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rows(count: usize, arrows: &str) -> Rows {
        let text: String = arrows.split(',').map(|a| {
            let (ends, moves) = a.split_once(' ').unwrap();
            let (src, dst) = ends.split_once(['>', '<']).unwrap();
            format!("arrow {dst} {} {src} {moves}\n", if ends.contains('<') { "pull" } else { "push" })
        }).collect();
        Rows::new(&Graph::read(&format!("graph {count} 4 12\n{text}")).unwrap().0).unwrap()
    }

    /// Two chains around a ring of 6: only the two pulls between segments that move at the same time are odd.
    #[test]
    fn finds_the_arrows_that_make_a_timing_odd() {
        let good = "0>1 3,1>2 4,2>3 3,3>4 3,4>5 4,5>0 3,5>6 3,2>7 3,6>8 3,7>9 3,8>10 3,9>11 3,10>12 4,11>13 4,8<6 1,8<0 1,10<1 1,10<8 1,9<3 1,11<4 1,9<7 1,11<9 1";
        assert_eq!(rows(14, good).odd, []);
        let both = rows(14, &format!("{good},12<7 1,13<6 1"));
        assert_eq!(both.odd, [22, 23]);
        // Who starts at the same time can do nothing for each other, and the last move is pulled 8 ticks later.
        assert!(!both.fits(12, 7, true) && !both.fits(12, 7, false));
        assert!(both.fits(8, 0, true) && !both.fits(8, 0, false));
    }

    /// Two that push each other all the time would have to start 8 ticks apart around a clock of 12.
    #[test]
    fn a_loop_of_two_is_odd_and_one_of_three_is_not() {
        assert_eq!(rows(2, "0>1 4,1>0 4").odd.len(), 1);
        assert_eq!(rows(3, "0>1 4,1>2 4,2>0 4").odd, []);
    }
}
