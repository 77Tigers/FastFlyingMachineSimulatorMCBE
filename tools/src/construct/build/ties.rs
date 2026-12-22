//! Slime or honey. Nobody chooses it while a flyer is built: where the glue of two segments would stick together, they need different ones, and
//! that is all that counts. So glue may go wherever two materials are still enough for all segments. The flyer gets its materials at the end.
use super::crew::Pack;
use super::joints::Joined;
use super::{Builder, At, Lanes, every, ROW, State, Atom, HashMap};

/// What is known about the materials of the segments, whatever they will be. Per segment a number: two that differ in the last bit only must have
/// different ones, and with the same number the same one.
#[derive(Clone)]
pub(super) struct Ties(pub Vec<u32>);

impl Pack for Ties {
    fn pack(&self, to: &mut Vec<u8>) {
        self.0.pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        Ties(Pack::unpack(from))
    }
}

impl Ties {
    /// `one`: there is only one material.
    fn new(n: usize, one: bool) -> Self {
        Ties((0..n as u32).map(|s| if one { 0 } else { 2 * s }).collect())
    }

    pub fn alike(&self, a: usize, b: usize) -> bool {
        self.0[a] == self.0[b]
    }

    /// Can segment s be of another material than all of `others`?
    pub fn fits(&self, s: usize, others: &[u32]) -> bool {
        let number = |t: &u32| self.0[*t as usize];
        others.iter().enumerate().all(|(i, t)| number(t) != self.0[s] && others[..i].iter().all(|o| number(t) ^ number(o) != 1))
    }

    /// From now on segment s and `others` are of different materials. False if that cannot be.
    pub fn tie(&mut self, s: usize, others: &[u32]) -> bool {
        self.fits(s, others) && {
            for &t in others {
                // All that depend on t get numbers that depend on s.
                let (from, to) = (self.0[t as usize], self.0[s] ^ 1);
                if from != to {
                    self.0.iter_mut().filter(|number| **number >> 1 == from >> 1).for_each(|number| *number ^= from ^ to);
                }
            }
            true
        }
    }
}

impl Builder<'_> {
    /// What the plan says about materials, and these shares of the moves: some pistons only work between segments of different ones.
    pub(super) fn ties(&self, choice: &[Vec<usize>]) -> Option<Ties> {
        let mut ties = Ties::new(self.n, self.plan.without.glue().is_some());
        for (s, &(first, _)) in self.plan.knots.iter().enumerate().filter(|k| !k.1.1) {
            let others: Vec<u32> = (0..self.n as u32).filter(|&t| self.plan.knots[t as usize] == (first, true)).collect();
            ties.tie(s, &others).then_some(())?;
        }
        for (g, shares) in choice.iter().enumerate() {
            for &share in shares {
                if let Some(source) = self.tables.apart[g][share] {
                    ties.tie(self.plan.groups[g].victim, &[source as u32]).then_some(())?;
                }
            }
        }
        Some(ties)
    }

    /// Per segment: the ones after it with glue that sticks to its own if it is the same.
    pub(super) fn touching(&self, joined: &Joined, glue: &[Vec<At>]) -> Vec<Vec<u32>> {
        let mut touch = vec![false; self.n * self.n];
        let joints = self.tables.joints(self.plan, joined);
        let (lanes, middle) = (Lanes::new(every(glue)), self.tables.middle);
        for (s, own) in glue.iter().enumerate() {
            for &(i, x) in own {
                for (j, apart) in [(i, 0), (i + 1, 1), (i + ROW, 1)] {
                    for &(t, y) in lanes.at(j) {
                        let (t, bit) = (t as usize, (y - x + middle) as usize);
                        let pair = s.min(t) * self.n + s.max(t);
                        if t != s && !touch[pair] && (y - x).abs() <= middle && self.tables.touch(joints, s, t)[apart * self.tables.words + bit / 64] >> (bit % 64) & 1 == 1 {
                            touch[pair] = true;
                        }
                    }
                }
            }
        }
        (0..self.n).map(|s| (s as u32 + 1..self.n as u32).filter(|&t| touch[s * self.n + t as usize]).collect()).collect()
    }

    /// Works out the ties of a state anew, after glue went. False if two materials are not enough.
    pub(super) fn untie(&self, state: &mut State) -> bool {
        let Some(mut ties) = self.ties(&state.choice) else { return false };
        let fits = self.touching(&state.joined, &state.glue).into_iter().enumerate().all(|(s, others)| ties.tie(s, &others));
        if fits {
            state.ties = ties;
        }
        fits
    }

    /// New glue for segment s: `touched` are the segments that it would stick to, from `room`.
    pub(super) fn paste(state: &mut State, s: usize, at: At, touched: &[u32]) {
        let fits = state.ties.tie(s, touched);
        debug_assert!(fits);
        state.glue[s].push(at);
    }

    /// The same with a look whether there is room for it. False if not.
    pub(super) fn put(&self, state: &mut State, atoms: &[(Atom, At)], s: usize, at: At) -> bool {
        self.room(state, atoms, Atom::Glue(s), at).map(|touched| Self::paste(state, s, at, &touched)).is_some()
    }

    /// A material for every segment: slime, where there is a choice, for as much glue as possible.
    pub(super) fn materials(&self, state: &State) -> Vec<bool> {
        // Per number: how much glue, and the first segment.
        let mut sides: HashMap<u32, (usize, usize)> = HashMap::new();
        for s in (0..self.n).rev() {
            let side = sides.entry(state.ties.0[s]).or_default();
            *side = (side.0 + state.glue[s].len(), s);
        }
        (0..self.n).map(|s| self.plan.without.glue().unwrap_or_else(|| {
            let of = |number: u32| sides.get(&number).copied().unwrap_or((0, usize::MAX));
            let (own, other) = (of(state.ties.0[s]), of(state.ties.0[s] ^ 1));
            // With as much on both sides: the side of the first segment.
            (own.0, other.1) > (other.0, own.1)
        })).collect()
    }
}
