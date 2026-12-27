//! Experiments with one builder and one flyer, for research: where it is hot and for how long, and groups of segments that move together.
use super::{known, lane, number, Builder, Found, Job, Layout, Placed, Plan, Price, State, Tables, At, Weighed, SELDOM, SQUEEZERS, GROWTH};
use std::collections::BTreeMap;

/// A number of the builder that the environment can change, for a test.
pub(super) fn setting(name: &'static str, usual: f64) -> f64 {
    thread_local! { static KNOWN: std::cell::RefCell<Vec<(&'static str, f64)>> = const { std::cell::RefCell::new(vec![]) } }
    KNOWN.with(|known| {
        let mut known = known.borrow_mut();
        if let Some(k) = known.iter().find(|k| k.0 == name) { return k.1; }
        let value = std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(usual);
        known.push((name, value));
        value
    })
}

/// A part of the time: so many placements, the heat at its begin and end, and how much of that every segment gets (it is also looked at that much more often).
/// `rule`: `heat` says how much heavier the flyer may be than the lightest one so far, and the heat follows that by itself.
pub struct Phase { pub steps: usize, pub heat: (f64, f64), pub rule: bool, pub field: Vec<f64> }

#[derive(Default)]
pub struct Setup {
    pub phases: Vec<Phase>,
    /// Groups of segments that may move together, and how many of 1000 turns try that. Then so many placements per piston that was cut.
    pub groups: Vec<Vec<usize>>,
    pub shift: usize,
    pub turns: bool,
    pub repair: usize,
    /// How fast the price grows per block, at first and at last. None: as in a build.
    pub growth: Option<(f64, f64)>,
    /// Does the price follow which segments are the heaviest lately, as in a build?
    pub press: bool,
    /// Does it look mostly near the heavy segments, as a build does?
    pub aim: bool,
    /// So much more or less heat per block that the flyer goes in a direction that chance has picked for its segments; no more in the last quarter.
    pub pull: f64,
    /// Does only count what is above the PL that is one lower than that of the lightest flyer so far?
    pub over: bool,
    /// May segments that get no heat not get heavier than this, if they are not already?
    pub hold: Option<usize>,
    /// A line of the trace after so many placements.
    pub every: usize,
    /// Goes on with the lightest flyer when a phase begins.
    pub back: bool,
    /// A fault made by hand at the begin: this group goes so many blocks away along an axis.
    pub plant: Option<(Vec<usize>, usize, i32)>,
}

fn list<T: ToString>(all: impl IntoIterator<Item = T>) -> String {
    format!("[{}]", all.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))
}

/// What a kind of turn did: tried, taken, of these equal and lighter, placements.
#[derive(Default, Clone, Copy)]
struct Did([usize; 5]);

impl Builder<'_> {
    fn joint(&self, p: &Placed) -> [usize; 2] {
        [self.plan.world.pistons[p.spot].victim, self.plan.spots[p.spot].source]
    }

    /// The middle of the glue of every segment, and which pistons there are: as JSON.
    fn shape(&self, state: &State) -> String {
        let middle = (0..self.n).map(|s| {
            let n = state.glue[s].len().max(1) as f64;
            let sum = state.glue[s].iter().fold([0.0; 3], |m, &(i, x)| { let l = lane(i); [m[0] + f64::from(l.0), m[1] + f64::from(l.1), m[2] + f64::from(x)] });
            list(sum.map(|v| (v / n * 100.0).round() / 100.0))
        });
        let mut pistons: Vec<_> = state.pistons.iter().map(|p| { let (l, e) = (lane(p.at.0), self.joint(p)); [p.job.0 as i32, p.job.1 as i32, p.job.2 as i32, e[0] as i32, e[1] as i32, l.0, l.1, p.at.1] }).collect();
        pistons.sort_unstable();
        format!("{{\"middle\":{},\"pistons\":{}}}", list(middle), list(pistons.into_iter().map(list)))
    }

    /// One block along any axis; with turns every other time a turn or a mirror too, or alone.
    fn any_way(&mut self, turns: bool) -> (usize, i32, usize) {
        let turn = if turns && self.mixer.below(2) == 0 { 1 + self.mixer.below(7) } else { 0 };
        (self.mixer.below(3), if turn > 0 { self.mixer.below(3) as i32 - 1 } else { 2 * self.mixer.below(2) as i32 - 1 }, turn)
    }

    /// Moves what hangs on the rest by a single joint by one block: the pair of partners near this place, if nothing else holds the two sides together.
    pub(super) fn shift_side(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        let near = self.close(state, at);
        let pair = self.joint(near);
        let held: Vec<Vec<usize>> = state.pistons.iter().map(|p| {
            let mut all = self.joint(p).to_vec();
            all.extend(p.needs.iter().map(|n| n.0));
            all.extend(p.blocks.iter().chain([&p.source]).filter_map(|&i| state.sources[i]).flat_map(|o| [o.segment, self.passer(&o)]));
            all
        }).filter(|all| !(all.contains(&pair[0]) && all.contains(&pair[1]))).collect();
        let mut side = vec![pair[0]];
        while let Some(more) = held.iter().find(|h| h.iter().any(|s| side.contains(s)) && h.iter().any(|s| !side.contains(s))) {
            side.extend(more.iter().copied());
            side.sort_unstable();
            side.dedup();
        }
        if side.contains(&pair[1]) { return None; }
        if 2 * side.len() > self.n { side = (0..self.n).filter(|s| !side.contains(s)).collect(); }
        let way = self.any_way(super::lab::setting("TURNS", 0.0) > 0.0);
        self.shift(state, &side, way, most, 4).filter(|new| self.energy(&new.1) <= most)
    }

    /// Moves this group some blocks along an axis. The pistons between it and the others come out and go back in, and are then moved for a while.
    fn shift(&mut self, state: &State, group: &[usize], (axis, by, turn): (usize, i32, usize), most: f64, repair: usize) -> Option<Weighed> {
        let inside = |s: usize| group.contains(&s);
        // Everything that a piston holds together, with what only powers it.
        let cut: Vec<Job> = state.pistons.iter().filter(|p| {
            let mut all = self.joint(p).to_vec();
            all.extend(p.needs.iter().map(|n| n.0));
            all.extend(p.blocks.iter().chain([&p.source]).filter_map(|&i| state.sources[i]).flat_map(|o| [o.segment, self.passer(&o)]));
            all.iter().any(|&s| inside(s)) && !all.iter().all(|&s| inside(s))
        }).map(|p| p.job).collect();
        if cut.is_empty() || cut.len() == state.pistons.len() { return None; }
        let mut next = state.clone();
        self.remove(&mut next, |p| cut.contains(&p.job)).then_some(())?;
        // A turn, or a mirror, goes around a joint at the edge.
        let hinge = lane(state.pistons.iter().find(|p| cut.contains(&p.job))?.at.0);
        let to = |at: At| -> At { let l = lane(at.0); let l = super::symmetry::turned(turn, (l.0 - hinge.0, l.1 - hinge.1)); let l = (l.0 + hinge.0, l.1 + hinge.1); match axis { 0 => (number((l.0 + by, l.1)), at.1), 1 => (number((l.0, l.1 + by)), at.1), _ => (number(l), at.1 + by) } };
        for &s in group {
            let glue: Vec<At> = next.glue[s].iter().map(|&at| to(at)).collect();
            next.glue.set(s, &glue);
        }
        for o in next.sources.iter_mut().flatten().filter(|o| inside(o.segment)) { (o.at, o.kind, o.through) = (to(o.at), super::symmetry::faced(turn, o.kind), o.through.map(to)); }
        let plan = self.plan;
        let of = |p: &Placed| inside(plan.world.pistons[p.spot].victim);
        for p in next.pistons.iter_mut().filter(|p| of(p)) {
            p.at = to(p.at);
            p.needs.iter_mut().for_each(|n| n.1 = to(n.1));
        }
        // Do the two parts get in each other's way?
        let (mut still, mut moved) = (next.clone(), next.clone());
        for s in 0..self.n { (if inside(s) { &mut still } else { &mut moved }).glue.set(s, &[]); }
        still.sources.iter_mut().for_each(|o| if o.is_some_and(|o| inside(o.segment)) { *o = None; });
        moved.sources.iter_mut().for_each(|o| if o.is_some_and(|o| !inside(o.segment)) { *o = None; });
        still.pistons.retain(|p| !of(p));
        moved.pistons.retain(of);
        let others = self.atoms(&still);
        if !self.atoms(&moved).into_iter().all(|(atom, at)| self.allowed(&next, &others, atom, at)) || !self.untie(&mut next) { return None; }
        let mut now = self.insert_all(next, cut.clone(), f64::INFINITY)?;
        let (end, mut energy) = (self.steps + repair * cut.len(), self.energy(&now.1));
        while self.steps < end && energy > most {
            let joint: Vec<At> = now.0.pistons.iter().filter(|p| cut.contains(&p.job)).map(|p| p.at).collect();
            let at = if joint.is_empty() { now.0.pistons[0].at } else { joint[self.mixer.below(joint.len())] };
            let from = self.steps;
            let new = if self.mixer.below(8) == 0 { self.reshare(&now.0, at, energy) } else { self.replace(&now.0, at, energy) };
            if self.steps == from { self.steps += 1; }
            if let Some(new) = new {
                let new_energy = self.energy(&new.1);
                if new_energy <= energy { (now, energy) = (new, new_energy); }
            }
        }
        Some(now)
    }
}

/// Goes on from a flyer as the setup says; what happened as one line of JSON, and the flyers: the lightest and the last.
pub fn experiment(plan: &Plan, setup: &Setup, seed: u64, from: &Layout) -> Option<(String, Layout, Layout)> {
    let from = known::fit(plan, from)?;
    let mut b = Builder::new(plan, plan.tables.get_or_init(|| Tables::new(plan)), &SQUEEZERS.map(|s| s.1), seed);
    b.symmetric = false;
    let growth = setup.growth.unwrap_or(GROWTH);
    b.price = Price::new(growth.0);
    let mut now: Found = b.first(usize::MAX, Some(&from))?;
    let (begin, begins, origin) = (b.sums(&now.weights), b.shape(&now.state), b.steps);
    if let Some((group, axis, by)) = &setup.plant {
        let new = b.shift(&now.state, group, (*axis, *by, 0), 0.0, setup.repair)?;
        now = b.found(new.0);
    }
    let origin = if setup.plant.is_some() { b.steps } else { origin };
    let all: usize = setup.phases.iter().map(|p| p.steps).sum();
    let (mut kinds, mut trace, mut round, mut next) = (BTreeMap::<&str, Did>::new(), vec![], 0, 0);
    let mut before = origin;
    let toward: Vec<[f64; 3]> = {
        let mut own = super::Mixer(seed ^ 0x5bd1_e995);
        let mut to: Vec<[f64; 3]> = (0..b.n).map(|_| [0; 3].map(|_: i32| own.below(2001) as f64 / 1000.0 - 1.0)).collect();
        for k in 0..3 { let m = to.iter().map(|t| t[k]).sum::<f64>() / b.n as f64; to.iter_mut().for_each(|t| t[k] -= m); }
        let long = to.iter().flatten().map(|v| v * v).sum::<f64>().sqrt();
        to.into_iter().map(|t| t.map(|v| v / long)).collect()
    };
    // How far the flyer has gone in that direction.
    let gone_to = |state: &State| -> f64 { (0..toward.len()).map(|s| {
        let n = state.glue[s].len().max(1) as f64;
        state.glue[s].iter().map(|&(i, x)| { let l = lane(i); f64::from(l.0) * toward[s][0] + f64::from(l.1) * toward[s][1] + f64::from(x) * toward[s][2] }).sum::<f64>() / n
    }).sum() };
    let went = gone_to(&now.state);
    let (mut own, mut least) = (0.05f64, f64::INFINITY);
    for phase in &setup.phases {
        if setup.back { let best = now.best.clone(); let rank = now.rank.clone(); now = b.found(best); now.rank = rank; }
        let start = before;
        before += phase.steps;
        while b.steps < before {
            let (gone, of) = (b.steps - origin, (b.steps.saturating_sub(start)) as f64 / phase.steps as f64);
            // As in a build: the price changes in 8 rounds.
            if gone * 8 / all != round {
                round = gone * 8 / all;
                b.price = Price::new(growth.0 + (growth.1 - growth.0) * round as f64 / 7.0);
            }
            if setup.over { b.price = Price::over(now.rank[0] - 1); }
            now.energy = b.energy(&now.weights);
            if setup.every > 0 && gone >= next {
                let loads = b.sums(&now.weights);
                trace.push(format!("{{\"step\":{gone},\"heat\":{own:.4},\"loads\":{},\"best\":{},\"shape\":{}}}", list(&loads), list(&now.rank), b.shape(&now.state)));
                next += setup.every;
            }
            b.rich = b.mixer.below(SELDOM) == 0;
            let likely: Vec<f64> = now.state.pistons.iter().map(|p| { let e = b.joint(p); phase.field[e[0]].max(phase.field[e[1]]) }).collect();
            let at = if setup.aim { let at = b.somewhere(&now.state, &now.weights); now.state.pistons.iter().find(|p| p.at == at).unwrap_or(&now.state.pistons[0]).clone() } else { now.state.pistons[b.mixer.weighted(&likely)].clone() };
            let mut heat = phase.heat.0 + (phase.heat.1 - phase.heat.0) * of;
            if phase.rule {
                let here = super::weight(&b.sums(&now.weights));
                least = least.min(here);
                own = (own * if here > least + heat { 0.995 } else { 1.005 }).clamp(1e-3, 1.0);
                heat = own;
            }
            let heat = heat * likely[now.state.pistons.iter().position(|p| p.job == at.job).unwrap()];
            let (most, old, from) = (b.most(now.energy, heat), now.energy, b.steps);
            let (kind, new) = if b.mixer.below(1000) < setup.shift && !setup.groups.is_empty() {
                let group = &setup.groups[b.mixer.below(setup.groups.len())];
                let way = b.any_way(setup.turns);
                ("shift", b.shift(&now.state, group, way, most, setup.repair))
            } else {
                let new = b.change(&now.state, at.at, if setup.pull > 0.0 { most * 1.3 } else { most });
                (SQUEEZERS[b.used].0, new)
            };
            if b.steps == from { b.steps += 1; }
            let same = |new: &Weighed| new.0.pistons.len() == now.state.pistons.len() && new.0.pistons.iter().all(|p| now.state.pistons.iter().any(|q| (p.job, p.spot, p.at) == (q.job, q.spot, q.at)));
            let new = new.filter(|new| setup.hold.is_none_or(|hold| {
                let (was, is) = (b.sums(&now.weights), b.sums(&new.1));
                (0..b.n).all(|s| phase.field[s] > 0.0 || is[s] <= was[s].max(hold))
            }));
            let other = new.as_ref().is_some_and(|new| !same(new));
            let pull = if gone * 4 < all * 3 { setup.pull } else { 0.0 };
            let most = match &new { Some(new) if pull > 0.0 => most * (1.0 + (pull * (gone_to(&new.0) - gone_to(&now.state))).clamp(-0.3, 0.3)), _ => most };
            let taken = new.is_some_and(|new| b.accept(&mut now, new, most)) && other;
            let did = &mut kinds.entry(kind).or_default().0;
            did[0] += 1;
            did[1] += usize::from(taken);
            did[2] += usize::from(taken && (now.energy - old).abs() <= 1e-9 * old);
            did[3] += usize::from(taken && now.energy < old * (1.0 - 1e-9));
            did[4] += b.steps - from;
            if setup.press { b.notice(&now.weights); }
        }
    }
    let end = b.sums(&now.weights);
    let best = b.weights(&now.best);
    let did = kinds.iter().map(|(k, d)| format!("\"{k}\":{}", list(d.0))).collect::<Vec<_>>().join(",");
    Some((format!("{{\"went\":{:.2},\"begin\":{},\"end\":{},\"best\":{},\"steps\":{},\"did\":{{{did}}},\"shapes\":[{begins},{},{}],\"trace\":{}}}", gone_to(&now.state) - went, list(begin), list(end), list(b.sums(&best)), b.steps - origin, b.shape(&now.best), b.shape(&now.state), list(trace)),
        b.layout(&now.best), b.layout(&now.state)))
}

/// What it costs to move a group: per group, axis, way and number of blocks the loads when the cut joints were repaired, and after `relax` more placements
/// without heat in the whole flyer, with the shape at the end. One line of JSON each.
pub fn stiffness(plan: &Plan, setup: &Setup, far: &[i32], relax: usize, seed: u64, from: &Layout) -> Option<Vec<String>> {
    let from = known::fit(plan, from)?;
    let mut b = Builder::new(plan, plan.tables.get_or_init(|| Tables::new(plan)), &SQUEEZERS.map(|s| s.1), seed);
    b.symmetric = false;
    b.price = Price::new(GROWTH.1);
    let first = b.first(usize::MAX, Some(&from))?;
    let begin = format!("\"begin\":{},\"shape\":{}", list(b.sums(&first.weights)), b.shape(&first.state));
    let mut out = vec![];
    for group in &setup.groups {
        for (axis, by) in (0..3).flat_map(|axis| far.iter().map(move |&by| (axis, by))) {
            let head = format!("\"group\":{},\"axis\":{axis},\"by\":{by},{begin}", list(group));
            let Some(new) = b.shift(&first.state, group, (axis, by, 0), 0.0, setup.repair) else { out.push(format!("{{{head},\"after\":null}}")); continue };
            let after = b.sums(&new.1);
            let mut now = b.found(new.0);
            let end = b.steps + relax;
            while b.steps < end {
                b.rich = b.mixer.below(SELDOM) == 0;
                let at = now.state.pistons[b.mixer.below(now.state.pistons.len())].at;
                let (most, from) = (now.energy, b.steps);
                let next = b.change(&now.state, at, most);
                if b.steps == from { b.steps += 1; }
                if let Some(next) = next { b.accept(&mut now, next, most); }
            }
            out.push(format!("{{{head},\"after\":{},\"relaxed\":{},\"last\":{}}}", list(after), list(b.sums(&now.weights)), b.shape(&now.state)));
        }
    }
    Some(out)
}

/// Which changes were needed? Goes on from a flyer until its PL is one lower. Then it goes back as far as it can: some neighbouring pistons that lie otherwise than
/// in the old flyer go back to their old place, and usual changes without heat, as long as the PL stays lower and not more pistons lie otherwise than before.
/// What is still different after `tries` was needed, as far as this way finds out. The same with a PL that may be the old one, as a control: there all should go back.
pub fn needed(plan: &Plan, setup: &Setup, tries: usize, seed: u64, from: &Layout) -> Option<String> {
    let from = known::fit(plan, from)?;
    let mut b = Builder::new(plan, plan.tables.get_or_init(|| Tables::new(plan)), &SQUEEZERS.map(|s| s.1), seed);
    b.symmetric = false;
    b.price = Price::new(GROWTH.1);
    let first = b.first(usize::MAX, Some(&from))?;
    let begin = b.sums(&first.weights);
    let most = *begin.iter().max()?;
    let most_of = |b: &Builder, weights: &super::Weights| b.sums(weights).into_iter().max().unwrap();
    let (mut now, origin, mut high) = (first.clone(), b.steps, 0.0f64);
    let phase = &setup.phases[0];
    while most_of(&b, &now.weights) >= most {
        let of = (b.steps - origin) as f64 / phase.steps as f64;
        if of >= 1.0 { return None; }
        b.rich = b.mixer.below(SELDOM) == 0;
        let at = now.state.pistons[b.mixer.below(now.state.pistons.len())].at;
        let (limit, from) = (b.most(now.energy, phase.heat.0 + (phase.heat.1 - phase.heat.0) * of), b.steps);
        let next = b.change(&now.state, at, limit);
        if b.steps == from { b.steps += 1; }
        if let Some(next) = next { b.accept(&mut now, next, limit); }
        high = high.max(super::weight(&b.sums(&now.weights)));
    }
    let steps = b.steps - origin;
    let old = &first.state;
    let other = |state: &State| -> Vec<Job> { state.pistons.iter().filter(|p| !old.pistons.iter().any(|q| (p.job, p.spot, p.at) == (q.job, q.spot, q.at))).map(|p| p.job).collect() };
    let mut back = |target: usize| -> Option<(Vec<Job>, State, usize)> {
        let mut state = now.state.clone();
        let mut left = other(&state);
        for done in 0..tries {
            if left.is_empty() { return Some((left, state, done)); }
            let next = if b.mixer.below(4) == 0 {
                b.rich = false;
                let at = state.pistons[b.mixer.below(state.pistons.len())].at;
                b.change(&state, at, f64::INFINITY)
            } else {
                let job = left[b.mixer.below(left.len())];
                let at = state.pistons.iter().find(|p| p.job == job)?.at;
                let near: Vec<Job> = b.near(&state, at).into_iter().map(|p| p.job).filter(|j| left.contains(j)).take(1 + b.mixer.below(left.len().min(8))).collect();
                // If the moves are shared out otherwise, all pistons of that segment go back.
                let whole: Vec<usize> = near.iter().map(|j| j.0).filter(|&g| state.choice[g] != old.choice[g]).collect();
                b.graft_some(&state, &state, old, Some(&|job: Job| near.contains(&job) || whole.contains(&job.0))).map(|next| b.weigh(next))
            };
            let Some((next, weights)) = next else { continue };
            let less = other(&next);
            if less.len() <= left.len() && most_of(&b, &weights) <= target { (state, left) = (next, less); }
        }
        Some((left, state, tries))
    };
    let (again, control) = (back(most - 1)?, back(most)?);
    let name = |jobs: &[Job]| list(jobs.iter().map(|j| plan.groups[j.0].victim));
    Some(format!("{{\"begin\":{},\"end\":{},\"steps\":{steps},\"high\":{high:.3},\"pistons\":{},\"other\":{},\"needed\":{},\"loads\":{},\"control\":{},\"tries\":[{},{}],\"shapes\":[{},{},{}]}}",
        list(&begin), list(b.loads(&now.state)), old.pistons.len(), name(&other(&now.state)), name(&again.0), list(b.loads(&again.1)), name(&control.0), again.2, control.2, b.shape(old), b.shape(&again.1), b.shape(&now.state)))
}
