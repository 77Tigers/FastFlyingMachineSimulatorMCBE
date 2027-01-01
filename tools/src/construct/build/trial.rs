//! Tests of the squeezers, with other numbers of turns for each: a quick one that goes on from flyers that are there already, for a short
//! time, and the real thing.
use super::{SQUEEZERS, Plan, Tables, Layout, known, weight, Builder, HashSet, BUILDERS, build_with, usual_steps, Price, GROWTH};
use std::time::Instant;

/// The names of the squeezers and how many of the turns each gets.
pub fn squeezers() -> Vec<(&'static str, usize)> {
    SQUEEZERS.iter().map(|s| (s.0, s.1)).collect()
}

/// What a squeezer did in a trial.
#[derive(Clone, Default)]
pub struct Used {
    pub turns: usize,
    /// Changes that were kept, and those that made the flyer lighter.
    pub kept: usize,
    pub lighter: usize,
    pub seconds: f64,
}

impl Used {
    pub fn add(&mut self, other: &Used) {
        self.turns += other.turns;
        self.kept += other.kept;
        self.lighter += other.lighter;
        self.seconds += other.seconds;
    }
}

/// What all trials with one graph share: the plan, and flyers to go on from.
pub struct Bench {
    plan: Plan,
    tables: Tables,
    flyers: Vec<Layout>,
}

impl Bench {
    /// None if the flyers do not fit the plan.
    pub fn new(plan: Plan, flyers: &[Layout]) -> Option<Self> {
        let flyers = flyers.iter().map(|flyer| known::fit(&plan, flyer)).collect::<Option<_>>()?;
        Some(Bench { tables: Tables::new(&plan), plan, flyers })
    }

    /// The weight that flyer `i` has now.
    pub fn weight(&self, i: usize) -> f64 {
        weight(&self.flyers[i].loads())
    }

    /// What the segments of flyer `i` consist of: glue that a piston or a power block needs, other glue, power, and pistons.
    pub fn parts(&self, i: usize) -> Option<Vec<[usize; 4]>> {
        let mut b = Builder::new(&self.plan, &self.tables, &[1], 0);
        let state = b.first(0, Some(&self.flyers[i]))?.state;
        let (own, ride) = b.weights(&state);
        Some((0..b.n).map(|s| {
            // A redstone block may be in one of those places too.
            let needed = b.needed(&state, s).into_iter().collect::<HashSet<_>>();
            let needed = state.glue[s].iter().filter(|cell| needed.contains(cell)).count();
            [needed, state.glue[s].len() - needed, own[s] - state.glue[s].len(), b.riders(&ride, s)]
        }).collect())
    }

    /// The weight of a build from scratch: the usual one, or a small one by one builder.
    pub fn build(&self, mix: &[usize], seed: u64, small: bool) -> Option<f64> {
        let (part, builders) = if small { (64, 1) } else { (1, BUILDERS) };
        build_with(&self.plan, usual_steps(&self.plan) / part, seed, None, mix, builders, None).map(|layout| weight(&layout.loads()))
    }

    /// The weight that flyer `i` gets in `seconds` with one builder, and what each squeezer did. None if it cannot be read.
    pub fn trial(&self, i: usize, mix: &[usize], seconds: f64, seed: u64) -> Option<(f64, Vec<Used>)> {
        let mut b = Builder::new(&self.plan, &self.tables, mix, seed);
        b.price = Price::new(f64::midpoint(GROWTH.0, GROWTH.1));
        let mut found = b.first(0, Some(&self.flyers[i]))?;
        let mut used = vec![Used::default(); mix.len()];
        let (heat, began) = (b.heat(true), Instant::now());
        loop {
            let done = began.elapsed().as_secs_f64() / seconds;
            if done >= 1.0 {
                return Some((weight(&found.rank), used));
            }
            let at = b.somewhere(&found.state, &found.weights);
            let most = b.most(found.energy, heat * (1.0 - done));
            let turn = Instant::now();
            let next = b.change(&found.state, at, most);
            let (before, used) = (found.energy, &mut used[b.used]);
            used.kept += usize::from(next.is_some_and(|next| b.accept(&mut found, next, most)));
            used.turns += 1;
            used.lighter += usize::from(found.energy < before);
            used.seconds += turn.elapsed().as_secs_f64();
        }
    }
}
