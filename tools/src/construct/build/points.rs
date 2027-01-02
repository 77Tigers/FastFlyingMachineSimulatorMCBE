//! Large flyers: where all pistons go is decided first, with every piston as a point in continuous space, and only then come the blocks.
//!
//! 1. A formula says how heavy every segment gets if its pistons are in these places. All points move at once to where the heaviest ones
//!    get lighter (`ease`). Then some pistons get other moves or another place, again and again (`hop`).
//!    Pistons that a flyer has already are points that stay where they are.
//! 2. Every piston is put as close as possible to its point, with the glue and power that it needs (`settle`).
//! 3. For a short time the flyer stays loose: what connects the blocks of a segment is only an estimate that is in nobody's way (`ghosts`).
//!    Then all of it is connected (`route`).
//!
//! What was tried and measured: `flyers/WIP/experiments/builder_speed_20261219/point_layout/NOTES.md`.
use super::{Arc, Area, Shove, Job, State, At, lane, Builder, HashMap, Near, Symmetry, MIDDLE, number, Atom, Placed, Few, places, place::Fresh, Feed, On, Source, Kind, behind};
use std::borrow::Cow;
use std::ops::Range;

/// Layouts from random places, and changes to the best of them.
const LAYOUTS: usize = 3;
const HOPS: usize = 50;
/// Steps of the points from random places, and after a change.
const STEPS: usize = 300;
const AGAIN: usize = 80;
/// What the box around its pistons adds to a segment, per block that it is long, wide and high.
const PER_BLOCK: f64 = 1.4;
/// How much more a segment counts per block that it is heavier.
const PRICE: f64 = 1.5;
/// So many blocks a segment is ahead of the one that pushes it, and behind the one that pulls it, in the mean over all pistons of a light flyer. Layouts that
/// begin like that end lighter: `flyers/WIP/experiments/next_step_20261225/NOTES.md`.
const LEAN: f64 = 2.3;
/// How strongly pistons that are close push each other away. Weak: in real flyers they stand side by side.
const PUSH: f64 = 0.3;
/// A piston gets a place at most this far from its point.
const OFF: i32 = 2;
/// So many times per segment one gets connected before a loose flyer is given up.
const TRIES: usize = 40;

type Place = [f64; 3];

/// One piston: the segments that need a block near it and those that could give it power, with how far along x.
#[derive(Clone)]
struct Point {
    job: Job,
    spot: usize,
    ends: Vec<(usize, f64)>,
    feeds: Vec<(usize, f64)>,
}

/// A layout: which piston makes which moves (the choice in `state`), and where they are. What `state` has already stays there.
#[derive(Clone)]
struct Lay {
    state: State,
    points: Vec<Point>,
    /// Points that are images of each other, if the flyer has a symmetry.
    orbits: Vec<Range<usize>>,
    /// So many points at the beginning are the pistons of `state`.
    held: usize,
    at: Vec<Place>,
    /// Pistons that each segment carries.
    ride: Vec<f64>,
    /// Which segments a stroke moves along with the one that it pushes or pulls: see `Builder::chains`.
    chains: Vec<Shove>,
    /// What the formula makes of it: the PL with fractions, plus a little for points that are close together.
    score: f64,
    loads: Vec<f64>,
}

pub(super) fn apart(a: At, b: At) -> i32 {
    let (p, q) = (lane(a.0), lane(b.0));
    (p.0 - q.0).abs() + (p.1 - q.1).abs() + (a.1 - b.1).abs()
}

/// The block `dx` before a point.
fn ahead(at: &Place, dx: f64) -> Place {
    [at[0], at[1], at[2] + dx]
}

/// Adds to every segment what its heaviest stroke moves besides it. Returns which ones that are: the segment and the other one.
fn along(loads: &mut [f64], chains: &[Shove]) -> Vec<(usize, usize)> {
    if chains.is_empty() {
        return vec![];
    }
    let own = loads.to_vec();
    let mut out = vec![];
    for (s, load) in loads.iter_mut().enumerate() {
        let of = |t: usize| chains.iter().filter(move |c| (c.of, c.tick) == (s, t)).map(|c| c.with);
        let more = |t: usize| of(t).map(|with| own[with]).sum::<f64>();
        let Some(t) = chains.iter().filter(|c| c.of == s).map(|c| c.tick).max_by(|&a, &b| more(a).total_cmp(&more(b))) else { continue };
        *load += more(t);
        out.extend(of(t).map(|with| (s, with)));
    }
    out
}

/// About e^-v, for v from 0 on.
fn quick(v: f64) -> f64 {
    (1.0 - v / 16.0).max(0.0).powi(16)
}

impl Builder<'_> {
    /// A number between 0 and 1.
    fn part(&mut self) -> f64 {
        self.mixer.below(1 << 20) as f64 / f64::from(1 << 20)
    }
    /// A number between -1 and 1.
    fn random(&mut self) -> f64 {
        2.0 * self.part() - 1.0
    }

    /// The pistons of a state, those for these jobs and their images as points, with the spots that are known and others at random, and how many pistons each
    /// segment carries. `at` still has to be filled in. Only the simplest spots count, as in light flyers nearly every piston has one: at some speeds there
    /// are hundreds of others that several segments have to hold.
    fn points(&mut self, state: State, jobs: &[Job], known: &HashMap<Job, usize>) -> Option<Lay> {
        let (plan, c) = (self.plan, self.plan.world.c as usize);
        let mut ride = vec![0u32; self.n * c];
        let mut mates: HashMap<(usize, usize), Vec<usize>> = HashMap::new();
        let (mut points, mut orbits) = (vec![], vec![]);
        for job in state.pistons.iter().map(|p| p.job).chain(jobs.iter().copied()) {
            let mut options: Vec<usize> = self.spots(&state, job, mates.get(&(job.0, job.1)).map_or(&[], Vec::as_slice)).map(|s| s.1).collect();
            let blocks = |s: usize| plan.spots[s].blocks();
            let fewest = options.iter().map(|&s| blocks(s)).min()?;
            options.retain(|&s| blocks(s) == fewest);
            let there = state.pistons.get(points.len()).map(|p| p.spot);
            let mut spot = there.or_else(|| known.get(&job).copied().filter(|s| options.contains(s))).or_else(|| options.get(self.mixer.below(options.len())).copied())?;
            let first = points.len();
            for (group, share, number) in self.copies(&state, job)? {
                if points.len() > first {
                    spot = state.symmetry.as_ref()?.spot(spot)?;
                }
                let want = &plan.spots[spot];
                let near: Vec<Near> = self.carriers(spot, &want.covers[0]).collect();
                // One piston of a column counts for all.
                let mates = mates.entry((group, share)).or_default();
                mates.push(spot);
                if mates.len() == 1 || plan.groups[group].shares[share].race.is_some() {
                    for role in &self.tables.rides[spot] {
                        for s in 0..self.n {
                            self.ticks(role, s, &near, |t| ride[s * c + t] += 1);
                        }
                    }
                }
                let mut feeds: Vec<(usize, f64)> = want.feeds.iter().map(|f| (f.near.segment, f64::from(f.near.dx))).collect();
                feeds.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.abs().total_cmp(&b.1.abs())));
                feeds.dedup_by_key(|f| f.0);
                points.push(Point { job: (group, share, number), spot, ends: near.into_iter().map(|n| (n.segment, f64::from(n.dx))).collect(), feeds });
            }
            orbits.push(first..points.len());
        }
        let ride = (0..self.n).map(|s| f64::from(*ride[s * c..(s + 1) * c].iter().max().unwrap())).collect();
        let chains = Self::chains(&self.shoves(&state.choice));
        Some(Lay { held: state.pistons.len(), state, points, orbits, at: vec![], ride, chains, score: 0.0, loads: vec![] })
    }

    /// Where the image of a point is, if that is point `to`.
    fn image(&self, y: &Symmetry, from: &Point, to: &Point, at: &Place) -> Place {
        let hit = |p: &Point| f64::from(self.plan.spots[p.spot].contact);
        let (a, b) = y.turned((at[0], at[1]));
        [a, b, at[2] + hit(from) + y.shift(self.plan.world.pistons[from.spot].victim) - hit(to)]
    }

    /// Puts all points of an orbit where point `k` of it says.
    fn lead(&self, lay: &mut Lay, orbit: &Range<usize>, k: usize) {
        let Some(y) = lay.state.symmetry.clone() else { return };
        let of = |k: usize| orbit.start + k % orbit.len();
        for k in k + 1..k + orbit.len() {
            lay.at[of(k)] = self.image(&y, &lay.points[of(k - 1)], &lay.points[of(k)], &lay.at[of(k - 1)]);
        }
    }

    /// Makes the points images of each other again: all of an orbit count alike.
    fn follow(&self, lay: &mut Lay) {
        let Some(y) = lay.state.symmetry.clone() else { return };
        for orbit in &lay.orbits {
            let of = |k: usize| orbit.start + k % orbit.len();
            let mut mean = [0.0; 3];
            for k in 0..lay.state.order() {
                let at = (k..lay.state.order()).fold(lay.at[of(k)], |at, j| self.image(&y, &lay.points[of(j)], &lay.points[of(j + 1)], &at));
                (0..3).for_each(|i| mean[i] += at[i] / lay.state.order() as f64);
            }
            for k in 0..orbit.len() {
                lay.at[of(k)] = mean;
                mean = self.image(&y, &lay.points[of(k)], &lay.points[of(k + 1)], &mean);
            }
        }
    }

    /// Moves all points at once, step by step, to where the heaviest segments get lighter. `warm`: they are about right already.
    fn ease(&self, lay: &mut Lay, steps: usize, warm: bool) {
        let n = lay.points.len();
        let mut speed = vec![[0.0f64; 3]; n];
        let mut ends = vec![];
        let (mut pulls, mut loads, mut force) = (vec![], vec![0.0; self.n], vec![[0.0f64; 3]; n]);
        for step in 0..=steps {
            let last = step == steps;
            let done = step as f64 / steps as f64;
            let done = if warm { 0.6 + 0.4 * done } else { done };
            if step % 10 == 0 || last {
                ends = self.ends(&lay.points, &lay.at, &lay.ride);
                pulls = ends.iter().map(|own| vec![[(0.0f64, 0.0f64); 3]; own.len()]).collect();
            }
            // At first all points of a segment feel how large its box is, later only the outer ones.
            let soft = 2.0 * (1.0 - done) + 0.3;
            loads.copy_from_slice(&lay.ride);
            let at = &mut lay.at;
            for (s, own) in ends.iter().enumerate().filter(|e| !e.1.is_empty()) {
                let (mut low, mut high) = ([f64::MAX; 3], [f64::MIN; 3]);
                for &(i, dx) in own {
                    let p = ahead(&at[i], dx);
                    (0..3).for_each(|k| (low[k], high[k]) = (low[k].min(p[k]), high[k].max(p[k])));
                }
                if last {
                    loads[s] += PER_BLOCK * (0..3).map(|k| high[k] - low[k]).sum::<f64>();
                    continue;
                }
                let (mut a, mut b, mut from, mut to) = ([0.0; 3], [0.0; 3], [0.0; 3], [0.0; 3]);
                for (&(i, dx), pull) in own.iter().zip(&mut pulls[s]) {
                    let p = ahead(&at[i], dx);
                    for k in 0..3 {
                        let (q, r) = (quick((p[k] - low[k]) / soft), quick((high[k] - p[k]) / soft));
                        pull[k] = (q, r);
                        (a[k], b[k], from[k], to[k]) = (a[k] + q, b[k] + r, from[k] + q * p[k], to[k] + r * p[k]);
                    }
                }
                for pull in &mut pulls[s] {
                    (0..3).for_each(|k| pull[k].0 = pull[k].1 / b[k] - pull[k].0 / a[k]);
                }
                loads[s] += PER_BLOCK * (0..3).map(|k| to[k] / b[k] - from[k] / a[k]).sum::<f64>();
            }
            let with = along(&mut loads, &lay.chains);
            let top = loads.iter().copied().fold(0.0, f64::max);
            let total: f64 = loads.iter().map(|l| PRICE.powf(l - top)).sum();
            force.fill([0.0; 3]);
            for (s, own) in ends.iter().enumerate().filter(|_| !last) {
                let price = |s: usize| PRICE.powf(loads[s] - top);
                let part = (price(s) + with.iter().filter(|w| w.1 == s).map(|w| price(w.0)).sum::<f64>()) / total * PER_BLOCK;
                own.iter().zip(&pulls[s]).for_each(|(e, pull)| (0..3).for_each(|k| force[e.0][k] -= part * pull[k].0));
            }
            // Weak at first, so that points can get past each other.
            let push = PUSH * if last { 1.0 } else { done };
            let mut close = 0.0;
            for i in 0..n {
                let here = at[i];
                let mut sum = force[i];
                for j in 0..i {
                    let there = &at[j];
                    let d = [here[0] - there[0], here[1] - there[1], here[2] - there[2]];
                    let far = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
                    if far > 9.0 {
                        continue;
                    }
                    let near = quick(far / 2.0);
                    close += near;
                    let f = push * near;
                    for k in 0..3 {
                        let f = f * if far < 1e-6 { 0.01 * (i - j) as f64 } else { d[k] };
                        sum[k] += f;
                        force[j][k] -= f;
                    }
                }
                force[i] = sum;
            }
            if last {
                lay.score = top + total.ln() / PRICE.ln() + push * close / n as f64;
                lay.loads = loads;
                return;
            }
            // Steps of the same size for flyers of any size, shorter and shorter.
            let size = (force.iter().flatten().map(|f| f * f).sum::<f64>() / n as f64).sqrt().max(1e-9);
            let far = 0.5 * (1.0 - 0.9 * done);
            for i in lay.held..n {
                for k in 0..3 {
                    speed[i][k] = 0.8 * speed[i][k] + 0.2 * force[i][k] / size;
                    at[i][k] += far * speed[i][k];
                }
            }
            self.follow(lay);
        }
    }

    /// Per segment: its pistons and those that it gives power, with how far along x the block for that is. Power comes from the segment that gets least
    /// heavy by it.
    fn ends(&self, points: &[Point], at: &[Place], ride: &[f64]) -> Vec<Vec<(usize, f64)>> {
        let mut ends = vec![vec![]; self.n];
        let mut boxes = vec![([f64::MAX; 3], [f64::MIN; 3]); self.n];
        let grow = |(low, high): &mut (Place, Place), p: Place| (0..3).for_each(|k| (low[k], high[k]) = (low[k].min(p[k]), high[k].max(p[k])));
        for (i, p) in points.iter().enumerate() {
            for &(s, dx) in &p.ends {
                ends[s].push((i, dx));
                grow(&mut boxes[s], ahead(&at[i], dx));
            }
        }
        let size = |(low, high): &(Place, Place)| (0..3).map(|k| (high[k] - low[k]).max(0.0)).sum::<f64>();
        let mut loads: Vec<f64> = (0..self.n).map(|s| ride[s] + PER_BLOCK * size(&boxes[s])).collect();
        for (i, p) in points.iter().enumerate() {
            let cost = |&(s, dx): &(usize, f64)| {
                let (to, (low, high)) = (ahead(&at[i], dx), &boxes[s]);
                let more = if ends[s].is_empty() { 1.0 } else { 0.5 + PER_BLOCK * (0..3).map(|k| (low[k] - to[k]).max(to[k] - high[k]).max(0.0)).sum::<f64>() };
                (PRICE.powf(loads[s] + more) - PRICE.powf(loads[s]), more, s, dx)
            };
            let Some((_, more, s, dx)) = p.feeds.iter().map(cost).min_by(|a, b| a.0.total_cmp(&b.0)) else { continue };
            loads[s] += more;
            grow(&mut boxes[s], ahead(&at[i], dx));
            ends[s].push((i, dx));
        }
        ends
    }

    /// Where along x every segment is when the clock starts, if all pistons together have their way: each wants what it pushes ahead of the segment that brings
    /// it, or behind that if it pulls, by `LEAN` blocks in the mean over a cycle.
    fn along(&self, points: &[Point]) -> Vec<f64> {
        let ends: Vec<(usize, usize)> = points.iter().map(|p| {
            let (victim, source) = (self.plan.world.pistons[p.spot].victim, self.plan.spots[p.spot].source);
            if self.plan.world.pistons[p.spot].face < 0 { (victim, source) } else { (source, victim) }
        }).collect();
        let mut at = vec![0.0f64; self.n];
        // Least squares, by going half the way to what all partners want, again and again.
        for _ in 0..STEPS {
            let (mut sum, mut count) = (vec![0.0; self.n], vec![0.0; self.n]);
            for &(back, front) in &ends {
                (sum[back], count[back]) = (sum[back] + at[front] - LEAN - at[back], count[back] + 1.0);
                (sum[front], count[front]) = (sum[front] + at[back] + LEAN - at[front], count[front] + 1.0);
            }
            (0..self.n).for_each(|s| at[s] += sum[s] / f64::max(count[s], 1.0) / 2.0);
        }
        // How far each is ahead of an even flight in the mean.
        let c = self.plan.world.c;
        for (at, word) in at.iter_mut().zip(&self.plan.world.segments) {
            let (mut x, mut mean, speed) = (0.0, 0.0, word.moves.count() as f64 / f64::from(c));
            for t in 0..c {
                mean += (x - speed * f64::from(t)) / f64::from(c);
                x += f64::from(u8::from(word.goes(t)) + u8::from(word.goes(t - 1))) / 2.0;
            }
            *at -= mean;
        }
        at
    }

    /// A layout with these pistons in random places around those that are there, but along x in the order that they want.
    fn lay(&mut self, state: State, jobs: &[Job]) -> Option<Lay> {
        let mut lay = self.points(state, jobs, &HashMap::new())?;
        let wide = 0.6 * (lay.points.len() as f64).sqrt();
        let along = self.along(&lay.points);
        let x = |p: &Point| along[self.plan.world.pistons[p.spot].victim] - f64::from(self.plan.spots[p.spot].contact);
        lay.at = lay.state.pistons.iter().map(|p| { let (y, z) = lane(p.at.0); [y, z, p.at.1].map(f64::from) }).collect();
        // Where the middle of the pistons is that are there, and how far along x those are from where they would begin.
        let mut middle = [0.0; 3];
        for (at, p) in lay.at.iter().zip(&lay.points) {
            let off = [at[0], at[1], at[2] - x(p)];
            (0..3).for_each(|k| middle[k] += off[k] / lay.held as f64);
        }
        for p in &lay.points[lay.held..] {
            let off = [wide * self.random(), wide * self.random(), 2.0 * self.random() + x(p)];
            lay.at.push([0, 1, 2].map(|k| middle[k] + off[k]));
        }
        self.follow(&mut lay);
        self.ease(&mut lay, STEPS, false);
        Some(lay)
    }

    /// The layout with something changed near one segment, mostly a heavy one.
    fn hop(&mut self, lay: &Lay) -> Option<Lay> {
        let plan = self.plan;
        let top = lay.loads.iter().copied().fold(0.0, f64::max);
        let parts: Vec<f64> = lay.loads.iter().map(|l| 1.3f64.powf(l - top)).collect();
        let s = self.mixer.weighted(&parts);
        let touches = |p: &Point| p.ends.iter().any(|e| e.0 == s);
        // The first point of every orbit stands for all of it.
        let first = |orbit: &Range<usize>| (lay.points[orbit.start].job, lay.points[orbit.start].spot);
        let mut next = match self.mixer.below(10) {
            // Another way to share out some moves. The new pistons start where those of the same segment were.
            0..5 => {
                let groups: Vec<usize> = (0..plan.groups.len()).filter(|&g| plan.groups[g].victim == s || lay.points.iter().any(|p| p.job.0 == g && touches(p))).collect();
                // Of what is moved from outside there may be some that has nothing to do with anyone.
                if groups.is_empty() { return None; }
                let g = groups[self.mixer.below(groups.len())];
                let mut state = lay.state.clone();
                let mut gone: Vec<usize> = state.choice[g].iter().copied().filter(|&share| state.pistons.iter().all(|p| (p.job.0, p.job.1) != (g, share))).collect();
                if gone.is_empty() {
                    return None;
                }
                self.mixer.shuffle(&mut gone);
                gone.truncate(1 + self.mixer.below(gone.len()));
                let gone: Vec<(usize, usize)> = gone.into_iter().filter_map(|share| state.shares(g, share)).flatten().collect();
                state.choice.retain(|g, share| !gone.contains(&(g, share)));
                let new = self.share(&mut state, g)?;
                self.rejoin(&mut state).ok()?;
                let stay: Vec<&Range<usize>> = lay.orbits.iter().filter(|o| !gone.contains(&(first(o).0.0, first(o).0.1))).collect();
                let jobs: Vec<Job> = stay[lay.held..].iter().map(|o| first(o).0).chain(new).collect();
                let mut next = self.points(state, &jobs, &lay.orbits.iter().map(first).collect())?;
                next.at = stay.iter().flat_map(|o| &lay.at[(*o).clone()]).copied().collect();
                let old: Vec<Place> = lay.points.iter().zip(&lay.at).filter(|p| p.0.job.0 == g).map(|p| *p.1).collect();
                next.at.resize(next.points.len(), [0.0; 3]);
                for orbit in next.orbits.clone().iter().skip(stay.len()) {
                    next.at[orbit.start] = old[self.mixer.below(old.len())].map(|v| v + self.random());
                    self.lead(&mut next, orbit, 0);
                }
                next
            }
            // Other distances between its pistons and the blocks around them.
            5 => {
                let jobs: Vec<Job> = lay.orbits[lay.held..].iter().map(|o| first(o).0).collect();
                let known = lay.orbits.iter().filter(|o| !lay.points[(*o).clone()].iter().any(touches)).map(first).collect();
                let mut next = self.points(lay.state.clone(), &jobs, &known)?;
                next.at.clone_from(&lay.at);
                next
            }
            // Its pistons go somewhere else, together or each on its own.
            _ => {
                let mut next = lay.clone();
                let wide = 1.0 + self.mixer.below(6) as f64;
                let (by, together) = ([0; 3].map(|_| self.random()), self.mixer.below(2) == 0);
                for orbit in &lay.orbits[lay.held..] {
                    let Some(k) = orbit.clone().position(|i| touches(&lay.points[i])) else { continue };
                    let by = if together { by } else { [0; 3].map(|_| self.random()) };
                    (0..3).for_each(|i| next.at[orbit.start + k][i] += wide * by[i]);
                    self.lead(&mut next, orbit, k);
                }
                next
            }
        };
        self.ease(&mut next, AGAIN, true);
        Some(next)
    }

    /// A loose flyer from a good layout, and the pistons that had no room. `known`: a state and what it still needs, if that is where it begins.
    pub(super) fn planned(&mut self, known: Option<(&State, &[Job])>) -> Option<(State, Vec<Job>)> {
        let all = if self.symmetric && known.is_none() { &self.tables.symmetries.get_or_init(|| Symmetry::round(self.plan))[..] } else { &[] };
        let mut best = (0..LAYOUTS).filter_map(|_| {
            if let Some((state, jobs)) = known {
                return self.lay(state.clone(), jobs);
            }
            let symmetry = all.get(self.mixer.below(all.len())).cloned();
            let mut state = self.empty(symmetry);
            let mut jobs = vec![];
            for g in 0..self.plan.groups.len() {
                jobs.extend(self.share(&mut state, g)?);
            }
            self.rejoin(&mut state).ok()?;
            self.lay(state, &jobs)
        }).min_by(|a, b| a.score.total_cmp(&b.score))?;
        let mut now = best.clone();
        for k in 0..HOPS {
            let Some(next) = self.hop(&now) else { continue };
            let heat = 0.3 * (1.0 - k as f64 / HOPS as f64);
            if next.score < now.score + heat * self.part() {
                now = next;
            }
            if now.score < best.score {
                best = now.clone();
            }
        }
        Some(self.settle(&best))
    }

    /// Puts every piston as close as possible to its point, with the blocks that it needs.
    fn settle(&mut self, lay: &Lay) -> (State, Vec<Job>) {
        // The middle of a symmetry is in a lane or between two.
        let mut half = [0; 2].map(|_| if lay.state.symmetry.is_some() { self.mixer.below(2) as f64 / 2.0 } else { 0.0 });
        if lay.state.symmetry.as_ref().is_some_and(|y| y.swaps()) {
            half[1] = half[0];
        }
        let shift = [(0, half[0]), (1, half[1]), (2, 0.0)].map(|(k, half)| {
            let (low, high) = lay.at.iter().fold((f64::MAX, f64::MIN), |r, p| (r.0.min(p[k]), r.1.max(p[k])));
            if lay.held > 0 { 0.0 } else { (f64::from(MIDDLE) - f64::midpoint(low, high) - half).round() + half }
        });
        let goals: Vec<Place> = lay.at.iter().map(|p| [p[0] + shift[0], p[1] + shift[1], p[2] + shift[2]]).collect();
        let loads: Vec<usize> = lay.loads.iter().map(|&l| l as usize).collect();
        let top = loads.iter().map(|&l| self.price.about(l, 1.0)).fold(0.0, f64::max);
        // About where each segment will have blocks.
        let mut about: Vec<Vec<At>> = vec![vec![]; self.n];
        for (p, goal) in lay.points.iter().zip(&goals) {
            let at = goal.map(|v| v.round() as i32);
            p.ends.iter().for_each(|e| about[e.0].push((number((at[0], at[1])), at[2] + e.1 as i32)));
        }
        let (mut state, mut atoms, mut left) = (lay.state.clone(), self.atoms(&lay.state), vec![]);
        if let Some(y) = &lay.state.symmetry {
            let (a, b) = y.turned((shift[0], shift[1]));
            state.middle = ((shift[0] - a).round() as i32, (shift[1] - b).round() as i32);
        }
        let mut order: Vec<usize> = lay.orbits[lay.held..].iter().map(|o| o.start).collect();
        self.mixer.shuffle(&mut order);
        for i in order {
            let (job, goal) = (lay.points[i].job, goals[i]);
            let options: Vec<usize> = self.spots(&state, job, &Self::mates(&state, job)).map(|s| s.1).collect();
            // The places around it, the closest first, with what it costs to be off.
            let mut near: Vec<(f64, At)> = vec![];
            for (a, b, c) in (-OFF..=OFF).flat_map(|a| (-OFF..=OFF).flat_map(move |b| (-OFF..=OFF).map(move |c| (a, b, c)))) {
                let at = [goal[0].round() as i32 + a, goal[1].round() as i32 + b, goal[2].round() as i32 + c];
                if a.abs() + b.abs() + c.abs() <= OFF {
                    near.push((top * (0..3).map(|k| (f64::from(at[k]) - goal[k]).abs()).sum::<f64>(), (number((at[0], at[1])), at[2])));
                }
            }
            near.sort_by(|a, b| a.0.total_cmp(&b.0));
            let mut best: Option<(f64, State, Vec<(Atom, At)>)> = None;
            for (off, at) in near {
                for &spot in &options {
                    if best.as_ref().is_some_and(|b| b.0 <= off) {
                        break;
                    }
                    if let Some((cost, state, atoms)) = self.drop_in(&state, &atoms, (job, spot, at), &loads, &about, best.as_ref().map_or(f64::INFINITY, |b| b.0 - off)) {
                        if best.as_ref().is_none_or(|b| cost + off < b.0) {
                            best = Some((cost + off, state, atoms));
                        }
                    }
                }
            }
            match best {
                Some((_, new, blocks)) => (state, atoms) = (new, blocks),
                None => left.push(job),
            }
        }
        (state, left)
    }

    /// Puts a piston in this very place with the cheapest blocks that it needs, connected to nothing. Returns what they cost, the state and its
    /// atoms. `loads`: how heavy the segments are, for what more blocks cost; `about`: where it will have blocks.
    pub(super) fn drop_in(&mut self, state: &State, atoms: &[(Atom, At)], (job, spot, at): (Job, usize, At), loads: &[usize], about: &[Vec<At>], most: f64) -> Option<(f64, State, Vec<(Atom, At)>)> {
        let (plan, price) = (self.plan, Arc::clone(&self.price));
        let more = |s: usize, blocks: f64| price.about(loads[s], blocks);
        let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
        if !self.allowed(state, atoms, Atom::Piston(spot), at) || !self.repeats(state, job, spot, at) || !self.parted(state, Some((job, spot, at))) {
            return None;
        }
        // About how many blocks it takes to have glue there.
        let far = |state: &State, s: usize, p: At| {
            let least = |list: &[At]| list.iter().map(|&g| apart(g, p)).min();
            match least(&state.glue[s]) {
                Some(0) => 0.0,
                there => f64::from(there.unwrap_or(9)).min(least(&about[s]).map_or(3.0, |d| 1.0 + f64::from(d) / 2.0)),
            }
        };
        let front = (at.0, at.1 + want.contact + want.plate);
        let mut cost = more(victim, far(state, victim, front));
        if cost >= most || !(state.glue[victim].contains(&front) || self.allowed(state, atoms, Atom::Glue(victim), front)) {
            return None;
        }
        let (mut next, mut atoms) = (state.clone(), atoms.to_vec());
        atoms.push((Atom::Piston(spot), at));
        next.orbits += 1;
        let mut new = Placed { job, orbit: next.orbits, spot, at, needs: Few::default(), source: None, blocks: Few::default(), leans: Few::default() };
        self.glue(&mut next, &mut atoms, victim, front)?;
        new.needs.push((victim, front));
        for k in 0..want.plate {
            let place = (at.0, at.1 + want.contact + k);
            let there = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.at == place));
            new.blocks.push(if let Some(i) = there { i } else {
                let mut there = self.atoms(&next);
                let block = self.plate(&mut next, &mut there, victim, place)?;
                cost += more(victim, 1.0);
                atoms.extend(Self::source_atoms(&block));
                Self::add(&mut next, block)
            });
        }
        // The glue that carries it. A redstone block behind it can do that as well, which is one block less if nothing powers it yet.
        let powered = self.fires(&next, spot, at).is_some();
        let mut best: Option<(f64, Vec<(usize, At, bool)>)> = None;
        for set in want.covers.iter() {
            let (mut sum, mut cells) = (0.0, vec![]);
            for n in set {
                let s = n.segment;
                let p = places(at, n).next()?;
                if n.behind() && self.block(&next, s, p).is_some() {
                    cells.push((s, p, false));
                    continue;
                }
                if !powered && want.both(n) && !next.glue[s].contains(&p) && [Atom::Solid(s), Atom::Power(s, On::Still)].into_iter().all(|a| self.allowed(&next, &atoms, a, p)) {
                    sum += more(s, far(&next, s, p).max(1.0) - 0.9);
                    cells.push((s, p, false));
                    continue;
                }
                let free: Vec<At> = places(at, n).filter(|p| next.glue[s].contains(p) || self.allowed(&next, &atoms, Atom::Glue(s), *p)).collect();
                let cheap = free.into_iter().map(|p| (far(&next, s, p) + self.mixer.below(64) as f64 / 256.0, p)).min_by(|a, b| a.0.total_cmp(&b.0));
                let Some((blocks, p)) = cheap else {
                    sum = f64::INFINITY;
                    break;
                };
                sum += more(s, blocks + 0.1);
                cells.push((s, p, true));
            }
            if sum < best.as_ref().map_or(f64::INFINITY, |b| b.0) {
                best = Some((sum, cells));
            }
        }
        let (sum, cells) = best?;
        cost += sum;
        if cost >= most {
            return None;
        }
        for (s, p, glue) in cells {
            if glue {
                self.glue(&mut next, &mut atoms, s, p)?;
                new.needs.push((s, p));
                continue;
            }
            new.blocks.push(if let Some(i) = self.block(&next, s, p) { i } else {
                let mut there = self.atoms(&next);
                let block = self.source(&mut next, &mut there, Source { segment: s, kind: Kind::Redstone, at: p, through: None, relay: None, shared: None })?;
                atoms.extend(Self::source_atoms(&block));
                Self::add(&mut next, block)
            });
        }
        // Power: from what is there, else from the cheapest new block.
        let there = self.fires(&next, spot, at);
        new.source = if want.feeds.is_empty() { None } else if there.is_some() { there } else {
            // Where a segment is far away its power cannot be cheap, and in large flyers nearly all are: the feeds come in the order of what they cost at least, and
            // an option is taken when no other one can be cheaper.
            let close: Vec<f64> = (0..self.n).map(|s| far(&next, s, at)).collect();
            let least = |f: &Feed| {
                let gap = |s: usize, reach: i32| more(s, (close[s] - f64::from(reach)).max(0.0));
                let near = f.near.dx.abs() + 1;
                gap(f.near.segment, near) + f.relay.map(|r| plan.world.relays[r]).map_or(0.0, |link| gap(link.from, near + link.ahead.abs() + 1))
            };
            let mut feeds: Vec<(f64, &Feed)> = want.feeds.iter().map(|f| (least(f), f)).collect();
            feeds.sort_by(|a, b| a.0.total_cmp(&b.0));
            let (mut options, mut found): (Vec<(f64, Fresh)>, _) = (vec![], None);
            for (bound, f) in feeds.into_iter().map(|(bound, f)| (bound, Some(f))).chain([(f64::INFINITY, None)]) {
                options.sort_by(|a, b| b.0.total_cmp(&a.0));
                while options.last().is_some_and(|option| option.0 <= bound) && found.is_none() {
                    let (blocks, new) = options.pop().expect("it is there");
                    found = self.power(&mut next, &mut atoms, new).map(|source| (blocks, source));
                }
                if found.is_some() || cost + bound >= most { break; }
                let Some(f) = f else { break };
                let s = f.near.segment;
                let mut option = |kind, p, through: Option<At>| {
                    let blocks = if through.is_some() { far(&next, s, p) + 1.0 } else { far(&next, s, p).max(1.0) };
                    options.push((more(s, blocks + self.mixer.below(64) as f64 / 256.0), (Source { segment: s, kind, at: p, through, relay: None, shared: None }, None)));
                };
                if let Some(r) = f.relay {
                    let new = self.facing(&next, at, f, r);
                    options.extend(new.into_iter().map(|new| {
                        let o = &new.0;
                        let blocks = more(s, far(&next, s, o.through.unwrap())) + more(o.segment, far(&next, o.segment, o.at).max(1.0));
                        (blocks + self.mixer.below(64) as f64 / 256.0, new)
                    }));
                    continue;
                }
                if f.direct {
                    behind(at, f.near.dx, plan.world.pistons[spot].face).for_each(|(d, p)| option(Kind::Observer(d), p, None));
                    continue;
                }
                for p in places(at, &f.near) {
                    match (f.on, f.through.is_some()) {
                        (On::Still, false) => option(Kind::Redstone, p, None),
                        (On::Still, true) => option(Kind::Rod(0), p, Some(p)),
                        (On::Pulse, _) => option(Kind::Observer(0), p, Some(p)),
                    }
                }
            }
            let (new, source) = found?;
            cost += new;
            Some(source)
        };
        new.source.and_then(|source| self.wire(&next, &next.sources[source]?)).into_iter().for_each(|wire| new.blocks.push(wire));
        next.pistons.push(new);
        if state.symmetry.is_some() {
            self.repeat(state, &mut next)?;
            atoms = self.atoms(&next);
        }
        Some((cost, next, atoms))
    }

    /// Glue for segment s in this place, if there is none yet.
    pub(super) fn glue(&self, state: &mut State, atoms: &mut Vec<(Atom, At)>, s: usize, at: At) -> Option<()> {
        if !state.glue[s].contains(&at) {
            self.put(state, atoms, s, at).then_some(())?;
            atoms.push((Atom::Glue(s), at));
        }
        Some(())
    }

    /// All glue of segment s, and after that its ghosts.
    pub(super) fn there<'s>(&self, state: &'s State, s: usize) -> Cow<'s, [At]> {
        let (glue, ghosts) = (&state.glue[s], self.ghosts(state, s));
        if ghosts.is_empty() { Cow::Borrowed(glue) } else { Cow::Owned([glue, &ghosts].concat()) }
    }

    /// Blocks that would connect segment s by the shortest way, whatever is in between. None if the flyer is not loose.
    pub(super) fn ghosts(&self, state: &State, s: usize) -> Vec<At> {
        let mut out = vec![];
        if !self.loose {
            return out;
        }
        // Power blocks only hang on the glue, so they come last.
        let hung = state.own().filter(|o| o.segment == s && (o.through.is_none() || o.relay.is_some())).map(|o| (true, o.at));
        let mut blocks = state.glue[s].iter().map(|&at| (false, at)).chain(hung);
        let Some((_, first)) = blocks.next() else { return out };
        // The blocks that are left, with the closest one that is connected and how far that is.
        let mut left: Vec<((bool, i32), At, At)> = blocks.map(|(hung, at)| ((hung, apart(first, at)), first, at)).collect();
        while let Some(k) = (0..left.len()).min_by_key(|&k| left[k].0) {
            let ((hung, _), mut now, to) = left.swap_remove(k);
            let mut add = |new: At| for (far, from, at) in &mut left {
                if apart(new, *at) < far.1 {
                    (far.1, *from) = (apart(new, *at), new);
                }
            };
            while apart(now, to) > 1 {
                // The longest direction first.
                let (p, q) = (lane(now.0), lane(to.0));
                let d = [q.0 - p.0, q.1 - p.1, to.1 - now.1];
                let k = (0..3).max_by_key(|&k| d[k].abs()).unwrap();
                let by = |j: usize| if j == k { d[k].signum() } else { 0 };
                now = (number((p.0 + by(0), p.1 + by(1))), now.1 + by(2));
                out.push(now);
                add(now);
            }
            if !hung {
                add(to);
            }
        }
        out
    }

    /// Connects all segments of a loose flyer, the heavy ones first. One that gets stuck goes before those around it, which are connected again after
    /// it; the others keep what they have, or a large flyer would never get done. When that does not help, one of its pistons goes out and is put in at the end.
    pub(super) fn route(&mut self, loose: &State) -> Option<State> {
        let loads = self.loads(loose);
        let (mut base, mut left, mut stuck) = (loose.clone(), vec![], vec![0; self.n]);
        let mut todo: Vec<usize> = (0..self.n).filter(|&s| base.leads(s)).collect();
        self.mixer.shuffle(&mut todo);
        // The next one is at the end.
        todo.sort_by_key(|&s| loads[s]);
        let mut next = base.clone();
        for _ in 0..TRIES * self.n {
            let Some(&s) = todo.last() else {
                self.loose = false;
                for s in (0..self.n).filter(|&s| base.leads(s)) { self.prune(&mut next, s); }
                return self.finish(next, left, 3, usize::MAX);
            };
            let before = next.clone();
            self.loose = false;
            let joined = self.join(&before, &mut next, &[s]).is_some();
            self.loose = true;
            if joined {
                todo.pop();
                continue;
            }
            next = before;
            stuck[s] += 1;
            if stuck[s] % 4 == 0 {
                let powers = |p: &Placed| p.source.iter().chain(p.blocks.iter()).any(|&i| base.sources[i].as_ref().is_some_and(|o| o.segment == s || self.passer(o) == s));
                let own: Vec<&Placed> = base.pistons.iter().filter(|p| self.plan.may_change(p.spot)).filter(|p| p.needs.iter().any(|n| n.0 == s) || powers(p)).collect();
                let (orbit, job) = own.get(self.mixer.below(own.len())).map(|p| (p.orbit, p.job))?;
                left.extend(self.remove(&mut next, |p| p.orbit == orbit).1);
                self.remove(&mut base, |p| p.orbit == orbit);
                left.push(job);
            }
            // The further around it, the more often it got stuck.
            let area = Area::around(&base.glue[s], stuck[s]);
            let done = |t: usize| next.leads(t) && !todo.contains(&t);
            let mut again: Vec<usize> = (0..self.n).filter(|&t| done(t) && next.segments(t).any(|t| next.glue[t].iter().any(|&at| area.as_ref().is_none_or(|area| area.has(at))))).collect();
            for t in again.iter().chain([&s]).flat_map(|&t| next.segments(t).collect::<Vec<_>>()).collect::<Vec<_>>() {
                next.glue.set(t, &base.glue[t]);
            }
            self.untie(&mut next).then_some(())?;
            self.mixer.shuffle(&mut again);
            again.sort_by_key(|&t| (stuck[t], loads[t]));
            todo.pop();
            todo.extend(again);
            todo.push(s);
        }
        None
    }
}
