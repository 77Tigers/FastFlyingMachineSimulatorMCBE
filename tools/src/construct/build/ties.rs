//! Slime or honey. Nobody chooses it while a flyer is built: where the glue of two segments would stick together, they need different ones, and
//! that is all that counts. So glue may go wherever two materials are still enough for all segments. The flyer gets its materials at the end.
use super::crew::{parts, Pack};
use super::*;

/// What is known about the materials of the segments, whatever they will be.
#[derive(Clone)]
pub(super) struct Ties {
    /// Per segment, as bits: those that must have the same material, itself included.
    pub same: Vec<u64>,
    /// And those that must have the other one.
    differ: Vec<u64>,
}

parts! { Ties { same differ } }

impl Ties {
    /// `one`: there is only one material.
    fn new(n: usize, one: bool) -> Self {
        Ties { same: (0..n).map(|s| if one { u64::MAX >> (64 - n) } else { 1 << s }).collect(), differ: vec![0; n] }
    }

    pub fn alike(&self, a: usize, b: usize) -> bool {
        self.same[a] >> b & 1 == 1
    }

    /// Can segment s be of another material than all of `others`?
    pub fn fits(&self, s: usize, others: u64) -> bool {
        self.same[s] & others == 0 && bits(others).all(|t| self.differ[t] & others == 0)
    }

    /// From now on segment s and `others` are of different materials. False if that cannot be.
    pub fn tie(&mut self, s: usize, others: u64) -> bool {
        self.fits(s, others) && {
            for t in bits(others & !self.differ[s]) {
                let (one, two) = (self.same[s] | self.differ[t], self.differ[s] | self.same[t]);
                bits(one).for_each(|a| (self.same[a], self.differ[a]) = (one, two));
                bits(two).for_each(|a| (self.same[a], self.differ[a]) = (two, one));
            }
            true
        }
    }
}

fn bits(mut set: u64) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || (set != 0).then(|| {
        let first = set.trailing_zeros() as usize;
        set &= set - 1;
        first
    }))
}

impl Builder<'_> {
    /// What the plan says about materials, and these shares of the moves: some pistons only work between segments of different ones.
    pub(super) fn ties(&self, choice: &[Vec<Share>]) -> Option<Ties> {
        let mut ties = Ties::new(self.n, self.plan.without.glue().is_some());
        for (s, &(first, _)) in self.plan.knots.iter().enumerate().filter(|k| !k.1.1) {
            let others = self.plan.knots.iter().enumerate().filter(|k| *k.1 == (first, true)).fold(0, |set, k| set | 1 << k.0);
            ties.tie(s, others).then_some(())?;
        }
        for (g, shares) in choice.iter().enumerate() {
            for share in shares {
                if let Some(&source) = self.tables.apart[g].get(share) {
                    ties.tie(self.plan.groups[g].victim, 1 << source).then_some(())?;
                }
            }
        }
        Some(ties)
    }

    /// Per segment, as bits: the others with glue that sticks to its own if it is the same.
    pub(super) fn touching(&self, glue: &[Vec<At>]) -> Vec<u64> {
        let mut out = vec![0u64; self.n];
        // Lane by lane: that of lane i is from `starts[i]` up to the next one.
        let mut starts = vec![0u16; LANES + 1];
        glue.iter().flatten().for_each(|at| starts[at.0] += 1);
        let mut sum = 0;
        for start in &mut starts {
            sum += *start;
            *start = sum;
        }
        let mut list = vec![(0u8, 0i32); sum as usize];
        for (s, own) in glue.iter().enumerate() {
            for &(i, x) in own {
                starts[i] -= 1;
                list[starts[i] as usize] = (s as u8, x);
            }
        }
        for (s, own) in glue.iter().enumerate() {
            for &(i, x) in own {
                for (j, apart) in [(i, 0), (i + 1, 1), (i + SIZE, 1)] {
                    if j >= LANES {
                        continue;
                    }
                    for &(t, y) in &list[starts[j] as usize..starts[j + 1] as usize] {
                        let t = t as usize;
                        if t != s && out[s] >> t & 1 == 0 && (y - x).abs() <= REACH && self.tables.touch[s * self.n + t][apart] >> (y - x + REACH) & 1 == 1 {
                            out[s] |= 1 << t;
                            out[t] |= 1 << s;
                        }
                    }
                }
            }
        }
        out
    }

    /// Works out the ties of a state anew, after glue went. They cannot get worse by that.
    pub(super) fn untie(&self, state: &mut State) {
        let Some(mut ties) = self.ties(&state.choice) else { return };
        if self.touching(&state.glue).into_iter().enumerate().all(|(s, others)| ties.tie(s, others >> s << s)) {
            state.ties = ties;
        }
    }

    /// New glue for segment s: `touched` are the segments that it would stick to, from `room`.
    pub(super) fn paste(state: &mut State, s: usize, at: At, touched: u64) {
        let fits = state.ties.tie(s, touched);
        debug_assert!(fits);
        state.glue[s].push(at);
    }

    /// The same with a look whether there is room for it. False if not.
    pub(super) fn put(&self, state: &mut State, atoms: &[(Atom, At)], s: usize, at: At) -> bool {
        self.room(state, atoms, Atom::Glue(s), at).map(|touched| Self::paste(state, s, at, touched)).is_some()
    }

    /// A material for every segment: slime, where there is a choice, for as much glue as possible.
    pub(super) fn materials(&self, state: &State) -> Vec<bool> {
        let blocks = |set: u64| bits(set).map(|s| state.glue[s].len()).sum::<usize>();
        (0..self.n).map(|s| self.plan.without.glue().unwrap_or_else(|| {
            let (own, other) = (state.ties.same[s], state.ties.differ[s]);
            // With as much on both sides: the side of the first segment.
            (blocks(own), other.trailing_zeros()) > (blocks(other), own.trailing_zeros())
        })).collect()
    }
}
