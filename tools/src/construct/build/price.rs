//! What a flyer weighs, and what it costs to make a segment heavier.
use super::{Arc, FAR, Builder, State, Riders, Lanes, every, Placed, SIDE, RIDE_BESIDE, RIDE_GLUE, RIDE_OTHER, RIDES, Near, loads};

/// What a segment costs, by its weight. The more a next block costs compared with the last one, the more it counts how heavy the
/// heaviest segments are, and the less how heavy all of them are together.
pub(super) struct Price(Vec<f64>);
impl Price {
    pub(super) fn new(growth: f64) -> Arc<Self> {
        Arc::new(Price((0..1200).map(|weight| growth.powi(weight)).collect()))
    }
    pub(super) fn of(&self, load: usize) -> f64 {
        // Beyond what a number can hold the last price counts for every block.
        self.0.get(load).copied().unwrap_or_else(|| self.0[self.0.len() - 1] * (load + 2 - self.0.len()) as f64)
    }
    pub(super) fn all(&self, loads: &[usize]) -> f64 {
        loads.iter().map(|&l| self.of(l)).sum()
    }
    /// What `c` more blocks on segment s cost.
    pub(super) fn extra(&self, loads: &[usize], s: usize, c: u16) -> f64 {
        if c == FAR { f64::INFINITY } else { self.of(loads[s] + c as usize) - self.of(loads[s]) }
    }
    /// How many more blocks on a segment cost at most this, up to `most`.
    pub(super) fn fit(&self, load: usize, room: f64, most: u16) -> u16 {
        let (mut fits, mut high) = (0, most + 1);
        while high - fits > 1 {
            let middle = fits + (high - fits) / 2;
            if self.of(load + middle as usize) - self.of(load) <= room { fits = middle } else { high = middle }
        }
        fits
    }
}

/// Loads, the heaviest first.
pub(super) fn ranked(loads: &[usize]) -> Vec<usize> {
    let mut list = loads.to_vec();
    list.sort_by(|a, b| b.cmp(a));
    list
}

/// A PL with fractions: it counts the lighter segments a little.
pub fn weight(loads: &[usize]) -> f64 {
    loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum::<f64>().log(1.6)
}

/// How light a flyer is, lower is lighter: the PL, and after the point how heavy its segments are together.
pub fn score(loads: &[usize]) -> f64 {
    let most = loads.iter().copied().max().unwrap_or(0);
    most as f64 + loads.iter().map(|&l| 1.6f64.powi(l as i32 - most as i32)).sum::<f64>() / 1e3
}

impl Builder<'_> {
    /// Blocks that each segment moves.
    pub(super) fn loads(&self, state: &State) -> Vec<usize> {
        self.heavy(&self.weights(state))
    }
    pub(super) fn heavy(&self, (own, ride): &(Vec<usize>, Vec<u16>)) -> Vec<usize> {
        (0..self.n).map(|s| own[s] + self.riders(ride, s)).collect()
    }

    /// Every shove: the segment that brings the piston, the one that is taken along, and the tick.
    pub(super) fn shoves<'b>(&'b self, state: &'b State) -> impl Iterator<Item = (usize, usize, usize)> + 'b {
        state.pistons.iter().flat_map(|p| {
            let (spot, q) = (&self.plan.spots[p.spot], &self.plan.world.pistons[p.spot]);
            q.roles[0].shoves.iter().map(|t| (spot.source, q.victim, t))
        })
    }

    /// The same with the segment that a stroke really moves first, as that may be shoved too. Those that shove each other in a round are left out.
    pub(super) fn chains(&self, state: &State) -> Vec<(usize, usize, usize)> {
        let all: Vec<_> = self.shoves(state).collect();
        all.iter().filter_map(|&(of, with, t)| {
            let mut first = of;
            for _ in 0..=all.len() {
                match all.iter().find(|s| (s.1, s.2) == (first, t)) {
                    None => return Some((first, with, t)),
                    Some(shove) => first = shove.0,
                }
            }
            None
        }).collect()
    }

    /// Does every shove come from a stroke? Segments that shove each other in a round do not move.
    pub(super) fn driven(&self, state: &State) -> bool {
        self.chains(state).len() == self.shoves(state).count()
    }

    /// The blocks of each segment, and the pistons that it carries at each tick.
    pub(super) fn weights(&self, state: &State) -> (Vec<usize>, Vec<u16>) {
        let chains = self.chains(state);
        let mut ride = if self.tables.clock == 1 { self.ride::<true>(state, &chains) } else { self.ride::<false>(state, &chains) };
        let mut own: Vec<usize> = state.glue.iter().zip(&self.plan.extra).map(|(glue, extra)| glue.len() + extra).collect();
        (0..self.n).for_each(|s| own[s] += self.ghosts(state, s).len());
        state.sources.iter().flatten().for_each(|s| own[s.segment] += 1);
        // A stroke that shoves another segment moves all of that too.
        let c = self.plan.world.c as usize;
        for (of, with, t) in chains { ride[of * c + t] += own[with] as u16; }
        (own, ride)
    }

    /// Per segment and tick: the pistons that it carries, with those of segments that it shoves. `SMALL`: one number is enough for all ticks.
    fn ride<const SMALL: bool>(&self, state: &State, chains: &[(usize, usize, usize)]) -> Vec<u16> {
        let (long, clock) = (2 * self.tables.near as usize + 1, if SMALL { 1 } else { self.tables.clock });
        let mut riders = Riders::new(self.n, self.plan.world.c as usize);
        let (glue, others) = (Lanes::new(every(&state.glue)), Lanes::new(state.sources.iter().flatten().map(|o| (o.segment, o.at))));
        // With the glue of all pistons of a column, as they take turns.
        let mut pistons: Vec<(usize, &Placed)> = state.pistons.iter().map(|p| (self.plan.world.pistons[p.spot].column, p)).collect();
        pistons.sort_unstable_by_key(|p| p.0);
        for column in pistons.chunk_by(|a, b| a.0 == b.0) {
            let roles = self.tables.rides[column[0].1.spot].len();
            riders.column(roles, column.len(), roles.saturating_sub(column.len()));
            for (k, &(_, p)) in column.iter().enumerate() {
                let beside = SIDE.iter().map(|&d| (RIDE_BESIDE, glue.at(p.at.0.wrapping_add(d))));
                for (kind, blocks) in beside.chain([(RIDE_GLUE, glue.at(p.at.0)), (RIDE_OTHER, others.at(p.at.0))]) {
                    for &(s, x) in blocks {
                        let dx = (x - p.at.1 + self.tables.near) as usize;
                        if dx < long {
                            let from = ((s as usize * RIDES + kind) * long + dx) * clock;
                            for (j, role) in self.tables.rides[p.spot].iter().enumerate() {
                                (0..clock).for_each(|w| riders.add(k, j, s as usize, w, role[from + w]));
                                for &(of, _, t) in chains.iter().filter(|chain| chain.1 == s as usize && role[from + chain.2 / 64] >> (chain.2 % 64) & 1 == 1) {
                                    riders.add(k, j, of, t / 64, 1 << (t % 64));
                                }
                            }
                        }
                    }
                }
            }
            riders.done();
        }
        riders.most()
    }

    /// The most pistons that segment s carries at any tick.
    pub(super) fn riders(&self, ride: &[u16], s: usize) -> usize {
        let c = self.plan.world.c as usize;
        *ride[s * c..(s + 1) * c].iter().max().unwrap() as usize
    }

    /// What carries a piston of this spot with one of its sets of glue.
    pub(super) fn carriers<'b>(&self, spot: usize, set: &'b [Near]) -> impl Iterator<Item = Near> + Clone + 'b {
        let want = &self.plan.spots[spot];
        let front = Near { segment: self.plan.world.pistons[spot].victim, side: false, dx: want.contact + want.plate };
        [front].into_iter().chain(set.iter().copied())
    }

    /// The ticks at which glue there takes a piston along that has this role, if it ever does.
    pub(super) fn taken<'b>(&self, role: &'b [u64], n: &Near) -> Option<&'b [u64]> {
        let (long, clock, dx) = (2 * self.tables.near as usize + 1, self.tables.clock, (n.dx + self.tables.near) as usize);
        let from = ((n.segment * RIDES + if n.side { RIDE_BESIDE } else { RIDE_GLUE }) * long + dx) * clock;
        (dx < long).then(|| &role[from..from + clock])
    }

    /// Does this for all ticks at which segment s carries a piston that has these blocks.
    pub(super) fn ticks(&self, role: &[u64], s: usize, near: &[Near], mut each: impl FnMut(usize)) {
        for w in 0..self.tables.clock {
            let ticks = near.iter().filter(|n| n.segment == s).fold(0, |ticks, n| ticks | self.taken(role, n).map_or(0, |ticks| ticks[w]));
            loads::each(ticks, |t| each(64 * w + t));
        }
    }

    pub(super) fn energy(&self, loads: &[usize]) -> f64 {
        self.price.all(loads)
    }
}
