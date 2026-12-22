//! Segments that one stroke moves at the same time, because one shoves the other: then their blocks may touch.
use super::{Arc, Atom, At, Bits, Builder, HashMap, Layout, Plan, State, Tables};
use super::crew::Pack;
use crate::construct::physics::{Joint, World};
use std::sync::OnceLock;

/// Per two segments the ticks at which one stroke moves both, or nothing at all if there are none.
#[derive(Clone, Default)]
pub(super) struct Joined {
    ticks: Vec<Bits>,
    /// Looked up when it is first needed.
    known: OnceLock<Arc<Joints>>,
}

impl Pack for Joined {
    fn pack(&self, to: &mut Vec<u8>) {
        self.ticks.pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        Joined { ticks: Pack::unpack(from), known: OnceLock::new() }
    }
}

impl Joined {
    /// `shoves`: which segment shoves which one, and when. All that hang together at a tick are moved at once.
    fn new(n: usize, c: usize, shoves: &[(usize, usize, usize)]) -> Self {
        if shoves.is_empty() {
            return Joined::default();
        }
        let mut ticks = vec![Bits::default(); n * n];
        for t in 0..c {
            let mut first: Vec<usize> = (0..n).collect();
            for &(a, b, _) in shoves.iter().filter(|s| s.2 == t) {
                let (from, to) = (first[a], first[b]);
                first.iter_mut().filter(|f| **f == from).for_each(|f| *f = to);
            }
            for (a, b) in (0..n).flat_map(|a| (0..n).map(move |b| (a, b))).filter(|&(a, b)| a != b && first[a] == first[b]) {
                ticks[a * n + b].add(t);
            }
        }
        Joined { ticks, known: OnceLock::new() }
    }
}

/// What a plan has to know about that.
pub(super) struct Joints {
    /// Every one of a plan has another number.
    pub(super) number: usize,
    ticks: Vec<Bits>,
    /// Per kind of block and two segments: what stands for the first one in `Tables::key`.
    kinds: Vec<u64>,
    /// See `Tables::touch`.
    pub(super) touch: Vec<u64>,
    /// The world where these segments move at the same time. It has no pistons.
    world: World,
}

/// The kinds of block for which it matters.
fn row(atom: Atom) -> Option<(usize, usize)> {
    match atom {
        Atom::Glue(s) => Some((0, s)),
        Atom::Solid(s) => Some((1, s)),
        Atom::Slick(s) => Some((2, s)),
        _ => None,
    }
}

impl Joints {
    fn new(plan: &Plan, tables: &Tables, ticks: &[Bits], number: usize) -> Self {
        let n = plan.world.segments.len();
        let kinds = [Atom::Glue as fn(usize) -> Atom, Atom::Solid, Atom::Slick].iter().flat_map(|&atom| (0..n * n).map(move |i| (atom, i)))
            .map(|(atom, i)| tables.block(atom(i / n), &plan.world.segments[i / n].moves, &ticks[i])).collect();
        let together = (0..n * n).filter(|i| i / n < i % n)
            .flat_map(|i| ticks[i].iter().map(move |tick| Joint { of: i / n, with: i % n, tick, blocks: None })).collect();
        let world = World { c: plan.world.c, segments: plan.world.segments.clone(), slime: plan.world.slime.clone(), pistons: vec![], together, relays: vec![], strict: true };
        let mut joints = Joints { number, ticks: ticks.to_vec(), kinds, touch: vec![], world };
        joints.touch = tables.touches(plan, Some(&joints));
        joints
    }

    /// The world to look in and what stands for these two blocks, if one stroke ever moves both.
    pub(super) fn both(&self, a: Atom, b: Atom) -> Option<(&World, [u64; 2])> {
        let n = self.world.segments.len();
        let ((i, s), (j, f)) = (row(a)?, row(b)?);
        (!self.ticks[s * n + f].is_empty()).then(|| (&self.world, [self.kinds[(i * n + s) * n + f], self.kinds[(j * n + f) * n + s]]))
    }
}

impl Tables {
    pub(super) fn joints<'s>(&self, plan: &Plan, joined: &'s Joined) -> Option<&'s Joints> {
        if joined.ticks.is_empty() {
            return None;
        }
        Some(joined.known.get_or_init(|| {
            let mut all = self.joined.lock().unwrap();
            let number = all.len();
            all.entry(joined.ticks.clone()).or_insert_with(|| Arc::new(Joints::new(plan, self, &joined.ticks, number))).clone()
        }))
    }
}

/// Those of a plan that were asked for.
pub(super) type AllJoints = HashMap<Vec<Bits>, Arc<Joints>>;

impl Builder<'_> {
    pub(super) fn joints<'s>(&self, state: &'s State) -> Option<&'s Joints> {
        self.tables.joints(self.plan, &state.joined)
    }

    /// What these shares of the moves say about it.
    pub(super) fn joined(&self, choice: &[Vec<usize>]) -> Joined {
        let shoves: Vec<_> = choice.iter().zip(&self.plan.groups).flat_map(|(shares, group)| shares.iter().map(move |&share| (group.victim, &group.shares[share])))
            .flat_map(|(victim, share)| {
                let source = share.spots.first().map(|&spot| self.plan.spots[spot].source);
                share.shoves.iter().filter_map(move |t| Some((source?, victim, t)))
            }).collect();
        Joined::new(self.n, self.plan.world.c as usize, &shoves)
    }

    /// The same for a layout.
    pub(super) fn joined_in(&self, layout: &Layout) -> Joined {
        let all: Vec<_> = layout.world.together.iter().filter(|j| j.blocks.is_none()).map(|j| (j.of, j.with, j.tick)).collect();
        Joined::new(self.n, self.plan.world.c as usize, &all)
    }

    /// After its moves are shared out in another way: what may touch now. The segment that has something in the way of another one, if any.
    pub(super) fn rejoin(&self, state: &mut State) -> Result<(), usize> {
        let new = self.joined(&state.choice);
        let old = std::mem::replace(&mut state.joined, new);
        if old.ticks == state.joined.ticks {
            return Ok(());
        }
        let still = |pair: usize| state.joined.ticks.get(pair).cloned().unwrap_or_default();
        let lost: Vec<usize> = old.ticks.iter().enumerate().filter(|(pair, ticks)| !ticks.within(&still(*pair))).map(|(pair, _)| pair).collect();
        let first = lost.first().map(|pair| pair / self.n);
        if !self.untie(state) {
            return Err(first.unwrap_or(0));
        }
        let mut own: Vec<Vec<(Atom, At)>> = vec![vec![]; self.n];
        for (atom, at) in self.atoms(state) {
            if let Some((_, s)) = row(atom) { own[s].push((atom, at)); }
        }
        let clash = |&pair: &usize| {
            let (s, f) = (pair / self.n, pair % self.n);
            s < f && own[s].iter().any(|&(atom, at)| !self.allowed(state, &own[f], atom, at))
        };
        lost.iter().find(|pair| clash(pair)).map_or(Ok(()), |pair| Err(pair % self.n))
    }
}
