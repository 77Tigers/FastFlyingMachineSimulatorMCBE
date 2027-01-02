//! What a flyer weighs, and what it costs to make a segment heavier.
use super::{At, Area, Shove, Arc, FAR, Builder, State, Riders, Lanes, Lists, Placed, SIDE, RIDE_BESIDE, RIDE_GLUE, RIDE_OTHER, RIDES, Near, loads};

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
    /// The same for a number that is only an estimate, with a fraction. Every block costs more than the one before: a power block that hangs far away from its
    /// segment is dear even if that is a light one.
    pub(super) fn about(&self, load: usize, blocks: f64) -> f64 {
        let end = load + blocks as usize;
        self.of(end) - self.of(load) + blocks.fract() * (self.of(end + 1) - self.of(end))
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

/// The blocks of each segment, and the pistons that it carries at each tick.
pub(super) type Weights = (Vec<usize>, Vec<u16>);
/// A state with its weights.
pub(super) type Weighed = (State, Weights);

/// So many blocks more a segment seems to have if it is always one of the heaviest.
const PRESS: f64 = 13.0;
/// The number of turns that count as lately.
const LATELY: f64 = 85.0;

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

/// How many blocks are too many for this push limit, all segments together.
pub fn too_many(loads: &[usize], limit: usize) -> usize {
    loads.iter().map(|&l| l.saturating_sub(limit)).sum()
}

/// How light a flyer is, lower is lighter: the PL, and after the point how heavy its segments are together.
pub fn score(loads: &[usize]) -> f64 {
    let most = loads.iter().copied().max().unwrap_or(0);
    most as f64 + loads.iter().map(|&l| 1.6f64.powi(l as i32 - most as i32)).sum::<f64>() / 1e3
}

impl Builder<'_> {
    /// Blocks that each segment moves.
    pub(super) fn loads(&self, state: &State) -> Vec<usize> {
        self.sums(&self.weights(state))
    }
    pub(super) fn sums(&self, (own, ride): &Weights) -> Vec<usize> {
        (0..self.n).map(|s| own[s] + self.riders(ride, s)).collect()
    }

    /// Blocks that a segment only seems to have, for its price: the more, the more often it was one of the heaviest lately. So the segment that
    /// is hard to make lighter costs more and more, until others give way.
    pub(super) fn press(&self, s: usize) -> usize {
        (PRESS * self.heaviest[s]).round() as usize
    }
    /// How heavy each segment seems.
    pub(super) fn felt(&self, (own, ride): &Weights) -> Vec<usize> {
        (0..self.n).map(|s| own[s] + self.riders(ride, s) + self.press(s)).collect()
    }
    /// Looks which segments are the heaviest now.
    pub(super) fn notice(&mut self, weights: &Weights) {
        let loads = self.sums(weights);
        let most = loads.iter().max().copied();
        for (often, &load) in self.heaviest.iter_mut().zip(&loads) {
            *often += (f64::from(u8::from(Some(load) == most)) - *often) / LATELY;
        }
    }

    /// Every shove with these shares of the moves: a segment brings a piston and that takes its victim along.
    pub(super) fn shoves(&self, choice: &Lists<usize>) -> Vec<Shove> {
        choice.iter().zip(&self.plan.groups).flat_map(|(shares, group)| shares.iter().map(move |&share| (group.victim, &group.shares[share])))
            .flat_map(|(victim, share)| {
                share.shoves.iter().filter_map(move |tick| Some(Shove { of: share.by?, with: victim, tick }))
            }).collect()
    }

    /// The same with the segment that a stroke really moves first, as that may be shoved too. Those that shove each other in a round are left out:
    /// nothing moves them.
    pub(super) fn chains(all: &[Shove]) -> Vec<Shove> {
        all.iter().filter_map(|&shove| {
            let mut first = shove.of;
            for _ in 0..=all.len() {
                match all.iter().find(|s| (s.with, s.tick) == (first, shove.tick)) {
                    None => return Some(Shove { of: first, ..shove }),
                    Some(before) => first = before.of,
                }
            }
            None
        }).collect()
    }

    /// See `Weights`. It takes long, so whoever goes on from a state keeps them.
    pub(super) fn weights(&self, state: &State) -> Weights {
        let chains = Self::chains(&self.shoves(&state.choice));
        let ride = self.rides(state, &chains, |_| true);
        self.with_own(state, &chains, ride)
    }

    /// The same for a state that comes from another one: only the columns that are not the same in both, or that have other blocks around them, are
    /// counted again.
    pub(super) fn weights_from(&self, (old, weights): &Weighed, state: &State) -> Weights {
        let chains = Self::chains(&self.shoves(&state.choice));
        if old.choice != state.choice && chains != Self::chains(&self.shoves(&old.choice)) {
            return self.weights(state);
        }
        let column = |p: &Placed| self.plan.world.pistons[p.spot].column;
        let mut changed: Vec<usize> = vec![];
        let (mut a, mut b) = (&old.pistons[..], &state.pistons[..]);
        // They are nearly always in the same order, and some are missing.
        while let ([p, before @ ..], [q, after @ ..]) = (a, b) {
            let same = (p.spot, p.at) == (q.spot, q.at);
            let gone = !same && a.len() > b.len();
            if !same { changed.push(column(p)); }
            if !same && !gone { changed.push(column(q)); }
            (a, b) = (before, if gone { b } else { after });
        }
        changed.extend(a.iter().chain(b).map(column));
        let mut blocks: Vec<At> = vec![];
        for (x, y) in old.glue.iter().zip(state.glue.iter()).filter(|(x, y)| x != y) {
            blocks.extend(x.iter().filter(|at| !y.contains(at)).chain(y.iter().filter(|at| !x.contains(at))));
        }
        for i in 0..old.sources.len().max(state.sources.len()) {
            let (x, y) = (old.sources.get(i).copied().flatten(), state.sources.get(i).copied().flatten());
            if x != y { blocks.extend([x, y].into_iter().flatten().map(|o| o.at)); }
        }
        let near = |p: &Placed| blocks.iter().any(|&(i, x)| (x - p.at.1).abs() <= self.tables.near && (i == p.at.0 || SIDE.iter().any(|&d| p.at.0.wrapping_add(d) == i)));
        let shared: Vec<Placed> = old.shared().chain(state.shared()).collect();
        // What a piston pushes along weighs on what carries that one.
        let every: Vec<&Placed> = old.pistons.iter().chain(&state.pistons).chain(&shared).collect();
        changed.extend(every.iter().copied().filter(|p| near(p)).map(column));
        loop {
            let before = changed.len();
            for p in &every {
                let pushed = |by: &&&Placed| by.at.0 == p.at.0 && by.at != p.at && changed.contains(&column(by)) && !self.shoved(p.spot, by.spot, by.at.1 - p.at.1).is_empty();
                if !changed.contains(&column(p)) && every.iter().any(|by| pushed(&by)) { changed.push(column(p)); }
            }
            if changed.len() == before { break; }
        }
        let [gone, come] = [old, state].map(|state| self.rides(state, &chains, |p| changed.contains(&column(p))));
        let mut ride: Vec<u16> = weights.1.iter().zip(gone.iter().zip(&come)).map(|(all, (gone, come))| all + come - gone).collect();
        let c = self.plan.world.c as usize;
        for shove in &chains { ride[shove.of * c + shove.tick] -= weights.0[shove.with] as u16; }
        self.with_own(state, &chains, ride)
    }

    /// Adds the blocks of the segments themselves to the pistons that they carry.
    fn with_own(&self, state: &State, chains: &[Shove], mut ride: Vec<u16>) -> Weights {
        let mut own: Vec<usize> = state.glue.iter().zip(&self.plan.extra).map(|(glue, extra)| glue.len() + extra).collect();
        (0..self.n).for_each(|s| own[s] += self.ghosts(state, s).len());
        state.own().for_each(|s| own[s.segment] += 1);
        // A stroke that shoves another segment moves all of that too.
        let c = self.plan.world.c as usize;
        for shove in chains { ride[shove.of * c + shove.tick] += own[shove.with] as u16; }
        (own, ride)
    }

    fn rides(&self, state: &State, chains: &[Shove], which: impl Fn(&Placed) -> bool) -> Vec<u16> {
        let mut ride = if self.tables.clock == 1 { self.ride::<true>(state, chains, which) } else { self.ride::<false>(state, chains, which) };
        // The same for what goes along with several segments in turn.
        let c = self.plan.world.c as usize;
        for one in state.shared() {
            for (t, s) in self.all_carriers(state, &one)[0].iter().enumerate().flat_map(|(t, by)| by.iter().map(move |s| (t, s))) {
                let with = chains.iter().filter(|shove| (shove.with, shove.tick) == (s, t)).map(|shove| shove.of);
                with.chain([s]).for_each(|s| ride[s * c + t] += 1);
            }
        }
        ride
    }

    /// Per segment and tick: the pistons of the columns that count that it carries, with those of segments that it shoves. `SMALL`: one number is
    /// enough for all ticks.
    fn ride<const SMALL: bool>(&self, state: &State, chains: &[Shove], which: impl Fn(&Placed) -> bool) -> Vec<u16> {
        let (long, clock) = (2 * self.tables.near as usize + 1, if SMALL { 1 } else { self.tables.clock });
        let mut riders = Riders::new(self.n, self.plan.world.c as usize);
        // With the glue of all pistons of a column, as they take turns.
        let mut pistons: Vec<(usize, &Placed)> = state.pistons.iter().filter(|p| which(p)).map(|p| (self.plan.world.pistons[p.spot].column, p)).collect();
        pistons.sort_unstable_by_key(|p| p.0);
        let places: Vec<At> = pistons.iter().map(|p| p.1.at).collect();
        let Some(area) = Area::around(&places, 1 + self.tables.near) else { return riders.most() };
        let glue: Vec<(usize, At)> = state.glue.every().filter(|&(_, at)| area.has(at)).collect();
        let (glue, others) = (Lanes::new(glue.into_iter()), Lanes::new(state.own().map(|o| (o.segment, o.at))));
        let shared: Vec<Placed> = state.shared().collect();
        for column in pistons.chunk_by(|a, b| a.0 == b.0) {
            let roles = self.tables.rides[column[0].1.spot].len();
            riders.column(roles, column.len(), roles.saturating_sub(column.len()));
            for (k, &(_, p)) in column.iter().enumerate() {
                for by in state.pistons.iter().chain(&shared).filter(|by| by.at.0 == p.at.0 && by.at != p.at) {
                    let pushed = self.shoved(p.spot, by.spot, by.at.1 - p.at.1);
                    if pushed.is_empty() { continue; }
                    let carriers = self.all_carriers(state, by);
                    let firing = |role: usize| {
                        let mut left = role;
                        self.plan.world.pistons[p.spot].firings().position(|roles| { let here = left < roles.len(); left = left.wrapping_sub(roles.len()); here }).expect("every role is of a firing")
                    };
                    for &(role, behind, ref ticks) in pushed.iter() {
                        for (t, s) in ticks.iter().flat_map(|t| carriers[behind][t].iter().map(move |s| (t, s))) {
                            let with = chains.iter().filter(|shove| (shove.with, shove.tick) == (s, t)).map(|shove| shove.of);
                            with.chain([s]).for_each(|s| riders.add(k, firing(role), s, t / 64, 1 << (t % 64)));
                        }
                    }
                }
                let beside = SIDE.iter().map(|&d| (RIDE_BESIDE, glue.at(p.at.0.wrapping_add(d))));
                for (kind, blocks) in beside.chain([(RIDE_GLUE, glue.at(p.at.0)), (RIDE_OTHER, others.at(p.at.0))]) {
                    for &(s, x) in blocks {
                        let dx = (x - p.at.1 + self.tables.near) as usize;
                        if dx < long {
                            let from = ((s as usize * RIDES + kind) * long + dx) * clock;
                            for (j, role) in self.tables.rides[p.spot].iter().enumerate() {
                                (0..clock).for_each(|w| riders.add(k, j, s as usize, w, role[from + w]));
                                for shove in chains.iter().filter(|shove| shove.with == s as usize && role[from + shove.tick / 64] >> (shove.tick % 64) & 1 == 1) {
                                    riders.add(k, j, shove.of, shove.tick / 64, 1 << (shove.tick % 64));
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

    pub(super) fn weigh(&self, state: State) -> Weighed {
        let weights = self.weights(&state);
        (state, weights)
    }
    pub(super) fn weigh_from(&self, old: &Weighed, state: State) -> Weighed {
        let weights = self.weights_from(old, &state);
        debug_assert!(weights == self.weights(&state), "only what changed was counted again");
        (state, weights)
    }

    pub(super) fn energy(&self, weights: &Weights) -> f64 {
        self.price.all(&self.felt(weights))
    }
}

#[cfg(test)]
mod tests {
    use super::{Price, too_many};

    #[test]
    fn only_blocks_above_the_limit_are_too_many() {
        assert_eq!(too_many(&[17, 15, 14, 9], 14), 4);
        assert_eq!(too_many(&[14; 40], 14), 0);
    }

    #[test]
    fn a_block_far_away_is_dear_even_for_a_light_segment() {
        let price = Price::new(1.5);
        assert!((price.about(10, 3.0) - (price.of(13) - price.of(10))).abs() < 1e-9);
        assert!(price.about(10, 0.5) < price.about(10, 1.0));
        // A light segment with a block 85 away would be the heaviest by far.
        assert!(price.about(5, 85.0) > 1e6 * price.about(40, 1.0));
    }
}
