//! How the builders work together: rounds, teams, and which flyers go on.
use super::{parts, Plan, Layout, SQUEEZERS, SELDOM, score, known, crew, Crew, Builder, Tables, Mixer, Price, State, Weighed, Weights, Miss, ranked, Placed, Atom, At, Few, Job, HashMap};
use std::ops::Range;
use std::sync::Mutex;

/// How many builders work together if nobody says otherwise, each with its own random numbers.
pub const BUILDERS: usize = 8;
const ROUNDS: usize = 8;
/// Flyers with so many segments start from a layout of points, and are loose in the first round.
const MANY: usize = 10;
/// Such a build gets at least this part of the usual steps: the layout would take most of the time of a smaller one.
const LEAST: f64 = 1.0 / 2.0;
/// A known flyer that lacks at least this part of its pistons gets a layout of points for them as well. Smaller holes are filled as well or better one by one.
const HOLE: f64 = 1.0 / 3.0;
/// The heat at first for a flyer that is there already, whatever its size: warmer ones forget what was good about it.
const COOL: f64 = 0.03;
/// So many layouts are tried: some are too full to connect.
const PLANS: usize = 4;
/// How fast the price of a segment grows per block, in the first and in the last round.
pub(super) const GROWTH: (f64, f64) = (1.4, 1.6);
/// Placements that a builder of a team does before the others get to see them.
const TURN: usize = 5;

/// The lightest layout found in about `steps` placements. After every round the worst flyers are replaced by the
/// best ones. With a `known` layout it starts from what that has of this plan: the segments that move the same.
/// One builder alone gives all steps to one flyer: for programs that make many flyers at the same time.
pub fn build(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, builders: usize) -> Option<Layout> {
    build_with(plan, steps, seed, known, &SQUEEZERS.map(|s| s.1), builders, None)
}

/// Steps that take a bit less than a second.
pub fn usual_steps(plan: &Plan) -> usize {
    4_000_000 / (40 + pistons(plan))
}

/// The steps that a new build does at least, as a part of the usual ones: a large flyer begins with a layout of points, which is a waste if little comes after it.
pub fn smallest(plan: &Plan) -> f64 {
    if plan.world.segments.len() >= MANY { LEAST } else { 0.0 }
}

/// How many pistons a flyer has if each of them makes one move.
pub(super) fn pistons(plan: &Plan) -> usize {
    plan.groups.iter().map(|g| g.moves.count()).sum()
}

/// When a search stops and how it goes on, as the page does it too (maker.js): pairs of builds, one anew and one from the lightest flyer,
/// every pair with twice the steps of the one before, until all of it took `patience` times what it took to get to the lowest PL.
pub struct Search {
    pub patience: f64,
    /// It never stops before so much work, as a part of the usual steps.
    pub least: f64,
    /// Steps of the first builds, as a part of the usual ones, if a new one can be that small (see `smallest`).
    pub first: f64,
    /// Done when a flyer has at most this PL, or after so many seconds.
    pub target: usize,
    pub cap: f64,
}

/// What came out of a search, and the steps and the seconds in all and until the lowest PL was there.
pub struct Outcome {
    pub layout: Layout,
    pub steps: (usize, usize),
    pub seconds: (f64, f64),
}

impl Default for Search {
    fn default() -> Self {
        Search { patience: 3.0, least: 0.25, first: 1.0 / 64.0, target: 0, cap: f64::INFINITY }
    }
}

impl Search {
    /// `watch` gets every flyer that is lighter than the ones before.
    pub fn run(&self, plan: &Plan, seed: u64, known: Option<&Layout>, watch: Watch) -> Option<Outcome> {
        let (began, usual) = (std::time::Instant::now(), usual_steps(plan) as f64);
        // No build is smaller than a new one can be: else those would do more than what is counted, and the ones between them next to nothing.
        let smallest = smallest(plan);
        let mut part = self.first.max(smallest);
        let (mut done, mut best): (usize, Option<(f64, Outcome)>) = (0, None);
        for k in 0.. {
            let mut steps = (part * usual) as usize;
            if let Some((_, best)) = &best {
                let left = (self.patience * best.steps.1 as f64).max(self.least * usual) as usize;
                if done >= left || best.layout.loads().into_iter().max()? <= self.target {
                    break;
                }
                steps = steps.min(left - done);
            } else if done > 20 * usual as usize {
                return None;
            }
            if began.elapsed().as_secs_f64() > self.cap {
                break;
            }
            let from = if k % 2 == 1 { best.as_ref().map(|b| &b.1.layout) } else { None }.or(known.filter(|_| best.is_none() || plan.fixed.contains(&true)));
            if from.is_none() { steps = steps.max((smallest * usual) as usize); }
            let least = Mutex::new(best.as_ref().map_or((f64::INFINITY, 0.0), |b| (b.0, b.1.seconds.1)));
            let see = |loads: &[usize], layout: &dyn Fn() -> Layout| {
                let mut least = least.lock().unwrap();
                if score(loads) < least.0 - 1e-9 {
                    let time = if (score(loads) as usize) < least.0 as usize { began.elapsed().as_secs_f64() } else { least.1 };
                    *least = (score(loads), time);
                    watch(loads, layout);
                }
            };
            let layout = build_with(plan, steps.max(1), seed * 1000 + k, from, &SQUEEZERS.map(|s| s.1), BUILDERS, Some(&see));
            done += steps.max(1);
            if let Some(layout) = layout {
                let score = score(&layout.loads());
                if best.as_ref().is_none_or(|b| score < b.0 - 1e-9) {
                    let found = best.as_ref().filter(|b| score as usize == b.0 as usize).map_or(done, |b| b.1.steps.1);
                    best = Some((score, Outcome { layout, steps: (done, found), seconds: (0.0, least.lock().unwrap().1) }));
                }
            }
            part *= if k % 2 == 1 { 2.0 } else { 1.0 };
        }
        let mut best = best?.1;
        (best.steps.0, best.seconds.0) = (done, began.elapsed().as_secs_f64());
        Some(best)
    }
}

/// Gets the loads of a flyer that is lighter than the ones before in the same build, and what makes its layout.
pub type Watch<'a> = &'a (dyn Fn(&[usize], &dyn Fn() -> Layout) + Sync);

/// The same, with other turns for the squeezers and another number of builders.
pub(super) fn build_with(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, mix: &[usize], count: usize, watch: Option<Watch>) -> Option<Layout> {
    let known = known.and_then(|layout| known::fit(plan, layout));
    if known.is_none() && plan.fixed.contains(&true) {
        return None;
    }
    crew::threads(count, async |crew| work(plan, steps, seed, known.as_ref(), mix, &crew, watch).await).swap_remove(0)
}

/// What one builder of a crew does. All of them find the same layout in the end.
pub async fn build_in(crew: &Crew<'_>, plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, watch: Watch<'_>) -> Option<Layout> {
    let known = known.and_then(|layout| known::fit(plan, layout));
    work(plan, steps, seed, known.as_ref(), &SQUEEZERS.map(|s| s.1), crew, Some(watch)).await
}

pub(super) async fn work(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, mix: &[usize], crew: &Crew<'_>, watch: Option<Watch<'_>>) -> Option<Layout> {
    let (me, count, segments) = (crew.me, crew.count, plan.world.segments.len());
    let least = (usual_steps(plan) as f64 * smallest(plan)) as usize * count / BUILDERS;
    let parts = if known.is_none() { parts::side_by_side(plan, steps.max(least), seed, mix, crew).await } else { None };
    let (known, steps) = if parts.is_some() { (parts.as_ref(), steps.max(least) - parts::alone(steps.max(least))) } else { (known, steps) };
    // In a large flyer several builders can work at different places: a team has one flyer, and its first builder tells about it.
    let size = (segments / 4).max(1).next_power_of_two().min(4).min(count);
    let team = me / size * size..(me / size + 1) * size;
    let number = seed * count as u64 + me as u64;
    let mut b = Builder::new(plan, plan.tables.get_or_init(|| Tables::new(plan)), mix, number);
    b.watch = watch.filter(|_| me == team.start);
    // Ladders that also pull are often lighter when they are not all alike, so only every second new build is made of steps. A `Search` makes new ones with even seeds.
    b.steps_further = plan.piece && known.is_none() && (seed / 2).is_multiple_of(2);
    if known.is_some() {
        // Some go on with a symmetry that the flyer has, others without.
        b.symmetric = segments >= MANY && number.is_multiple_of(2);
    }
    // How much a known flyer lacks depends on what is read first where two pieces of glue would stick: the first builder says it.
    b.points = segments >= MANY && match known {
        None => true,
        Some(layout) => crew.share(0..count, b.read(layout).is_some_and(|(state, todo)| todo.len() as f64 >= HOLE * (state.pistons.len() + todo.len()) as f64)).await[0],
    };
    let steps = if b.points && known.is_none() { steps.max(least) } else { steps };
    let energy = |f: &Option<Found>| f.as_ref().map_or(f64::INFINITY, |f| f.energy);
    let sorted = |mut flyers: Vec<Option<Found>>| {
        flyers.sort_by(|a, b| energy(a).total_cmp(&energy(b)));
        flyers
    };
    // The flyers of all teams.
    let all = async |found: Option<Found>| -> Vec<Option<Found>> {
        crew.share(0..count, found.filter(|_| me == team.start)).await.into_iter().step_by(size).collect()
    };
    let better = async |b: &mut Builder, found: &mut Option<Found>, round: usize| {
        let heat = |round: usize| b.heat(known.is_some()) * (1.0 - round as f64 / ROUNDS as f64);
        let heat = (heat(round), heat(round + 1));
        if let Some(found) = found {
            found.energy = b.energy(&found.weights);
            improve(b, found, steps / ROUNDS / (count / size), heat, crew, team.clone(), Mixer((seed * count as u64 + team.start as u64) << 32 | (1 + round) as u64)).await;
        }
    };
    let (mut found, mut any) = (None, false);
    // The lightest one so far: another flyer may go on in its place.
    let mut best: Option<Found> = None;
    for round in 0..ROUNDS {
        b.price = Price::new(GROWTH.0 + (GROWTH.1 - GROWTH.0) * round as f64 / (ROUNDS - 1) as f64);
        for _ in 0..if round == 0 && b.points { PLANS } else { 0 } {
            b.loose = true;
            found = sorted(crew.share(0..count, b.first(steps / count / ROUNDS, known)).await).swap_remove(me / size);
            better(&mut b, &mut found, round).await;
            // Every builder tries to connect one of the loose flyers, and of each the lightest result counts, if there is any. A piston that is in the way can end
            // up far from all others, and a flyer hardly ever recovers from that, so fewer builders try more often.
            let loose: Vec<State> = all(found).await.into_iter().flatten().map(|f| f.best).collect();
            let mut tries = vec![];
            for _ in 0..if loose.is_empty() { 0 } else { BUILDERS.div_ceil(count) } {
                b.loose = true;
                tries.push(b.tighten(&loose[me % loose.len()]));
            }
            let tight = sorted(tries).into_iter().next().flatten();
            let tight = crew.share(0..count, tight).await;
            b.loose = false;
            found = sorted(tight.into_iter().skip(me / size).step_by(loose.len().max(1)).filter(|_| me / size < loose.len()).collect()).into_iter().next().flatten();
            if let Some(found) = &found { b.tell(found); }
            any = crew.share(0..count, found.is_some()).await.contains(&true);
            if any {
                break;
            }
            b.symmetric = false;
        }
        if round == 0 && !any {
            b.points = false;
            found = sorted(crew.share(0..count, b.first(steps / count / ROUNDS, known)).await).swap_remove(me / size);
            if let Some(found) = &found { b.tell(found); }
        }
        if round > 0 || !b.points {
            better(&mut b, &mut found, round).await;
        }
        let mut flyers = sorted(all(found).await);
        for one in flyers.iter().flatten() {
            if best.as_ref().is_none_or(|best: &Found| one.rank < best.rank) {
                best = Some(one.clone());
            }
        }
        // The better half goes on in both halves.
        let (mine, half) = (me / size, flyers.len() / 2);
        found = flyers.swap_remove(if mine >= half && mine < 2 * half { mine - half } else { mine });
    }
    b.tables.misses.lock().unwrap().iter_mut().zip(&b.misses).for_each(|(all, own)| *all += own);
    Some(b.layout(&best?.best))
}

/// Changes a flyer until its team has done `steps` placements; the heat says how much heavier it may get on the way.
/// All of them start from the same state, and then everyone puts all changes together, always in the same order. `same`: numbers for that,
/// the same for the whole team.
async fn improve(b: &mut Builder<'_>, found: &mut Found, steps: usize, heat: (f64, f64), crew: &Crew<'_>, team: Range<usize>, mut same: Mixer) {
    let mut done = 0;
    while done < steps {
        let (from, heat) = (b.steps, heat.0 + (heat.1 - heat.0) * done as f64 / steps as f64);
        let mut new = b.turn(found, heat);
        // It is long, and nobody changes it.
        if let Some((new, _)) = &mut new { new.symmetry = None; }
        let news = crew.share(team.clone(), (new, b.steps - from)).await;
        std::mem::swap(&mut b.mixer, &mut same);
        let base = found.state.clone();
        let mut first = true;
        for (new, steps) in news {
            done += steps;
            let Some(new) = new.map(|(new, weights)| (State { symmetry: base.symmetry.clone(), ..new }, weights)) else { continue };
            let most = if team.len() > 1 { b.most(found.energy, heat) } else { f64::INFINITY };
            let next = if first { Some(new) } else { b.graft(&found.state, &base, &new.0).map(|next| b.weigh(next)) };
            b.misses[Miss::Graft as usize] += usize::from(next.is_none());
            first &= !next.is_some_and(|next| b.accept(found, next, most));
        }
        b.notice(&found.weights);
        found.energy = b.energy(&found.weights);
        std::mem::swap(&mut b.mixer, &mut same);
    }
}

/// Where a builder is, and the best that it had.
#[derive(Clone)]
pub(super) struct Found {
    pub(super) state: State,
    pub(super) weights: Weights,
    pub(super) energy: f64,
    pub(super) best: State,
    pub(super) rank: Vec<usize>,
}

impl Builder<'_> {
    /// The best of a few starts.
    pub(super) fn first(&mut self, end: usize, known: Option<&Layout>) -> Option<Found> {
        let mut found: Option<Found> = None;
        for k in 0.. {
            // Not every graph has a symmetry that works.
            self.symmetric &= k < 10 && !self.plan.fixed.contains(&true);
            if (found.is_some() && if self.steps_further { self.steps >= end } else { k >= 5 || self.points }) || (found.is_none() && k >= 50 && (known.is_some() || self.steps >= end)) {
                break;
            }
            self.shoving = self.mixer.below(SELDOM) == 0;
            let state = match known {
                None if self.points && !self.steps_further && k < 3 => self.planned(None).and_then(|(state, left)| self.finish(state, left, 3, usize::MAX)),
                // Most starts take little more than a step per piston, but some would take ten times as long, and then everyone waits for this builder. So
                // it begins anew before that, and gets more time only if that keeps failing.
                None => self.start(3, pistons(self.plan) * (4 + k) / 2),
                Some(layout) => {
                    let Some((state, todo)) = self.read(layout) else { continue };
                    if self.points {
                        self.planned(Some((&state, &todo))).and_then(|(state, left)| self.finish(state, left, 3, usize::MAX))
                    } else if self.symmetric && todo.is_empty() {
                        self.again(&state).or_else(|| self.finish(state, todo, 3, usize::MAX))
                    } else {
                        self.finish(state, todo, 3, usize::MAX)
                    }
                }
            };
            let Some(state) = state else {
                self.misses[Miss::Start as usize] += 1;
                continue;
            };
            let new = self.found(state);
            if found.as_ref().is_none_or(|f| new.energy < f.energy) {
                found = Some(new);
            }
        }
        found
    }

    /// Nothing better than this state so far.
    pub(super) fn found(&self, state: State) -> Found {
        let weights = self.weights(&state);
        Found { best: state.clone(), energy: self.energy(&weights), rank: ranked(&self.sums(&weights)), state, weights }
    }

    /// Connects the blocks of a loose flyer.
    fn tighten(&mut self, state: &State) -> Option<Found> {
        let Some(state) = self.route(state) else {
            self.misses[Miss::Tight as usize] += 1;
            return None;
        };
        Some(self.found(state))
    }

    fn tell(&self, found: &Found) {
        if let Some(watch) = self.watch.filter(|_| !self.loose) {
            watch(&found.rank, &|| self.layout(&found.best));
        }
    }

    /// A few changes near one place; the heat says how much heavier it may get on the way. Nothing if none worked.
    pub(super) fn turn(&mut self, found: &Found, heat: f64) -> Option<Weighed> {
        self.shoving = self.mixer.below(SELDOM) == 0;
        if !found.state.pistons.iter().any(|p| self.plan.may_change(p.spot)) {
            self.steps += TURN;
            return None;
        }
        let (end, at) = (self.steps + TURN, self.somewhere(&found.state, &found.weights));
        let (mut energy, mut now) = (found.energy, None::<Weighed>);
        while self.steps < end {
            let most = self.most(energy, heat);
            let Some(next) = self.change(now.as_ref().map_or(&found.state, |now| &now.0), at, most) else { continue };
            let new = self.energy(&next.1);
            if new <= most {
                (energy, now) = (new, Some(next));
            }
        }
        now
    }

    /// How much heavier a flyer may get on the way, at first. One that is there already should not fall apart, nor should a planned one.
    pub(super) fn heat(&self, known: bool) -> f64 {
        if self.points { 0.1 } else if known { COOL } else { 0.5 }
    }

    /// The energy that a flyer may get.
    pub(super) fn most(&mut self, energy: f64, heat: f64) -> f64 {
        energy * (1.0 + heat * self.mixer.below(1024) as f64 / 1024.0)
    }

    /// Goes on from here if it is not too heavy.
    pub(super) fn accept(&self, found: &mut Found, next: Weighed, most: f64) -> bool {
        let energy = self.energy(&next.1);
        if energy > most {
            return false;
        }
        ((found.state, found.weights), found.energy) = (next, energy);
        let rank = ranked(&self.sums(&found.weights));
        if rank < found.rank {
            (found.rank, found.best) = (rank, found.state.clone());
            self.tell(found);
        }
        true
    }

    /// Does to `state` what was done to `base` to get `new`. Both come from `base`.
    fn graft(&mut self, state: &State, base: &State, new: &State) -> Option<State> {
        let other = |a: &State, b: &State| -> Vec<Placed> {
            let there: HashMap<Job, (usize, At)> = b.pistons.iter().map(|q| (q.job, (q.spot, q.at))).collect();
            a.pistons.iter().filter(|p| there.get(&p.job) != Some(&(p.spot, p.at))).cloned().collect()
        };
        // With another step nothing is where it was.
        if [state, new].iter().any(|one| (one.middle, one.along) != (base.middle, base.along)) {
            return None;
        }
        let (gone, come) = (other(base, new), other(new, base));
        let mut next = state.clone();
        for (g, shares) in new.choice.iter().enumerate().filter(|&(g, shares)| *shares != base.choice[g]) {
            if state.choice[g] != base.choice[g] {
                return None;
            }
            next.choice.set(g, shares);
        }
        let (fits, lost) = self.remove(&mut next, |p| gone.iter().any(|g| g.job == p.job));
        (fits && lost.is_empty()).then_some(())?;
        self.rejoin(&mut next).ok()?;
        let mut atoms = self.atoms(&next);
        // Numbers that no other orbit has, as few as possible: this is done over and over.
        let mut orbits: Vec<usize> = come.iter().map(|p| p.orbit).collect();
        orbits.sort_unstable();
        orbits.dedup();
        let first = next.orbits + 1;
        next.orbits += orbits.len();
        for p in come {
            let column = |p: &Placed| self.plan.world.pistons[p.spot].column;
            // Another builder may have shared out the moves of this segment in another way.
            if !next.choice[p.job.0].contains(&p.job.1) || !self.allowed(&next, &atoms, Atom::Piston(p.spot), p.at)
                || next.pistons.iter().any(|q| (q.job.0, q.job.1) == (p.job.0, p.job.1) && column(q) != column(&p)) {
                return None;
            }
            atoms.push((Atom::Piston(p.spot), p.at));
            let there = |next: &mut State, atoms: &mut Vec<(Atom, At)>, i: usize| -> Option<usize> {
                let source = &new.sources[i].unwrap();
                if let Some(i) = next.sources.iter().position(|o| o.as_ref() == Some(source)) {
                    return Some(i);
                }
                let of = self.passer(source);
                // What else it goes through is there already.
                for (of, glue) in source.through.iter().filter(|_| self.wire(next, source).is_none()).flat_map(|&glue| next.blocks(of, glue)).collect::<Vec<_>>() {
                    self.glue(next, atoms, of, glue)?;
                }
                for (s, glue) in self.held(new, source)? { self.glue(next, atoms, s, glue)?; }
                Self::source_atoms(source).all(|(a, at)| self.allowed(next, atoms, a, at)).then_some(())?;
                atoms.extend(Self::source_atoms(source));
                Some(Self::add(next, *source))
            };
            let mut blocks = Few::default();
            for &i in p.blocks.iter() {
                blocks.push(there(&mut next, &mut atoms, i)?);
            }
            let source = if let Some(i) = p.source { Some(there(&mut next, &mut atoms, i)?) } else { None };
            for &(s, at) in p.needs.iter() {
                // At the end of a step there may be an image of the glue, but none of the piston.
                for (s, at) in next.blocks(s, at).collect::<Vec<_>>() {
                    self.glue(&mut next, &mut atoms, s, at)?;
                }
            }
            next.pistons.push(Placed { orbit: first + orbits.partition_point(|&o| o < p.orbit), source, blocks, ..p });
        }
        for s in (0..self.n).filter(|&s| new.glue[s] != base.glue[s]) {
            for &at in &new.glue[s] {
                if !next.glue[s].contains(&at) && self.put(&mut next, &atoms, s, at) {
                    atoms.push((Atom::Glue(s), at));
                }
            }
        }
        let bare = next.clone();
        // The others are connected already, and have nothing to spare.
        let mut touched: Vec<bool> = (0..self.n).map(|s| next.glue[s] != state.glue[s]).collect();
        for p in next.pistons.iter().filter(|p| p.orbit >= first) {
            for source in p.blocks.iter().chain(&p.source).filter_map(|&i| next.sources[i].as_ref()) {
                (touched[source.segment], touched[self.passer(source)]) = (true, true);
            }
        }
        let leads: Vec<usize> = (0..self.n).filter(|&s| next.leads(s) && next.segments(s).any(|s| touched[s])).collect();
        self.join(&bare, &mut next, &leads)?;
        for &s in &leads { self.prune(&mut next, s); }
        Some(next)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::timing::Timing;

    #[test]
    fn putting_changes_together_does_not_use_up_the_numbers_of_the_orbits() {
        let timing = "word 10100000\nword 00101000\nword 00001010\nword 10000010\narrow 1 push 0 2\narrow 2 push 1 2\narrow 3 push 2 2\narrow 0 push 3 2\n";
        let plan = Plan::new(&Timing::read(timing).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        let mut b = Builder::new(&plan, &tables, &SQUEEZERS.map(|s| s.1), 5);
        let mut found = b.first(100, None).unwrap();
        let mut grafts = 0;
        while grafts < 100 {
            let Some(new) = b.turn(&found, 0.5) else { continue };
            let base = found.state.clone();
            let Some(both) = b.graft(&base, &base, &new.0) else { continue };
            assert!(both.orbits <= base.orbits + both.pistons.len() && both.pistons.iter().all(|p| p.orbit <= both.orbits));
            (found.state, grafts) = (both, grafts + 1);
            found.weights = b.weights(&found.state);
            found.energy = b.energy(&found.weights);
        }
    }

    #[test]
    fn a_piece_of_an_endless_chain_is_as_light_as_it_can_be() {
        // 3 bps, everybody pushed by the one behind it: tools/chain_floor.py proved that PL7 is impossible.
        let begins = |i: usize| (30 - 4 * i) % 10;
        let word = |i: usize| (0..10).map(|t| if [0, 2, 4].contains(&((t + 10 - begins(i)) % 10)) { '1' } else { '0' }).collect::<String>();
        let text: String = (0..8).map(|i| format!("word {}\n", word(i % 5))).chain((1..8).map(|i| format!("arrow {i} push {} 3\n", i - 1))).chain(["given 0\n".into()]).collect();
        let plan = Plan::new(&Timing::read(&text).unwrap()).unwrap();
        let best = (0..20).filter_map(|seed| build(&plan, 2000, seed, None, 4)).min_by_key(Layout::limit).unwrap();
        // Only what moves the first one is not there.
        assert_eq!((best.limit(), best.problems()), (8, vec!["segment 0 is hit 0 times for 3 moves".into()]));
    }
}
