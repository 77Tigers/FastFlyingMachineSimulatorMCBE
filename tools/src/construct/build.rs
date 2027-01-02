//! Places the pistons of a plan with their glue and power, and keeps moving them to lighter places.
//!
//! A `State` always obeys the physics tables. The one way to change it: take some pistons out with everything that
//! only they need, and put them back one by one where they cost least. An empty state with all pistons to be put in
//! is the start.

use super::bits::Bits;
use super::layout::{step, Cell, Kind, Lane, Layout};
use super::loads::{self, Riders};
use super::physics::{middle, Atom, Joint, Link, On, Piston, Role};
use super::plan::{Feed, Group, Memory, Near, Never, Plan, Share, Spot};
use super::side_by_side;
use std::cell;
use std::collections::{HashMap, HashSet};
use std::sync::Arc;

mod around;
mod board;
mod chunks;
mod costs;
pub mod crew;
pub mod explore;
mod free;
mod glue;
mod joints;
pub mod known;
mod lists;
mod parts;
mod place;
mod points;
mod price;
mod search;
mod shared;
mod side;
mod squeeze;
mod stand;
mod symmetry;
mod tables;
mod ties;
pub mod trial;
use around::{Around, Market};
use board::{around, behind, holders, lane, moved, number, places, spread, stamp, Area, At, Costs, Lanes, Window, ANY, BLOCK, FAR, GLUE, KINDS, MIDDLE, OBSERVER, PULSE, PLATE, ROD, ROW, SIDE, SLICK};
use crew::Crew;
use free::{Clashes, AT_HAND};
use joints::{Joined, Shove};
use lists::Lists;
use price::{ranked, Price, Weighed, Weights};
pub use price::{score, too_many, weight};
pub use search::{build, build_in, smallest, usual_steps, Outcome, Search, Watch, BUILDERS};
use search::{build_with, Found, GROWTH};
use squeeze::{SQUEEZERS, SELDOM};
use symmetry::Symmetry;
pub(super) use tables::{code, Blocks, Clashing, Quick, Tables};
use tables::{BLOCKS, RIDES, RIDE_BESIDE, RIDE_GLUE, RIDE_OTHER};
use ties::Ties;

/// A piston to place: its group, the share of the moves that it makes with the others of its column, and its number there.
type Job = (usize, usize, usize);

fn beyond(at: At, direction: u8) -> At {
    let (to, x) = step(lane(at.0), at.1, direction);
    (number(to), x)
}

/// Numbers that only look random: the same every time, so a graph always gives the same flyer.
pub struct Mixer(pub u64);
impl Mixer {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let z = (self.0 ^ self.0 >> 30).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        let z = (z ^ z >> 27).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ z >> 31
    }
    pub fn below(&mut self, n: usize) -> usize {
        (((self.next() >> 32) * n as u64) >> 32) as usize
    }
    /// The number of one of these, each as likely as it says.
    fn weighted(&mut self, likely: &[f64]) -> usize {
        let mut left = likely.iter().sum::<f64>() * self.below(1 << 20) as f64 / f64::from(1 << 20);
        likely.iter().position(|one| { left -= one; left < 0.0 }).unwrap_or(0)
    }
    pub(super) fn shuffle<T>(&mut self, list: &mut [T]) {
        for i in (1..list.len()).rev() {
            list.swap(i, self.below(i + 1));
        }
    }
}

#[derive(Clone)]
struct Placed {
    job: Job,
    /// The same for all its images.
    orbit: usize,
    spot: usize,
    at: At,
    /// Glue that it needs, with its segment. What its power goes through is not in here: that stays as long as the source, see `Builder::needed`.
    needs: Few<(usize, At)>,
    /// The sources that it needs: its power, what that goes through, the redstone blocks that it pushes, and what pushes it from behind, if those are no glue.
    source: Option<usize>,
    blocks: Few<usize>,
    /// The spots and places of other pistons that it needs, see `stand.rs`.
    leans: Few<(usize, At)>,
}

#[derive(Clone, Copy, PartialEq)]
struct Source {
    segment: usize,
    kind: Kind,
    at: At,
    /// What an observer or a lightning rod powers through, and which of `World::relays` that is if it is not glue of the same segment.
    through: Option<At>,
    relay: Option<usize>,
    /// It goes along with several segments in turn: which of `Plan::shared` it is. `segment` is one of them.
    shared: Option<usize>,
}

#[derive(Clone)]
struct State {
    /// Per group: how its moves are shared out.
    choice: Lists<usize>,
    ties: Ties,
    /// Which segments one stroke moves, see `rejoin`.
    joined: Joined,
    glue: Lists<At>,
    sources: Vec<Option<Source>>,
    pistons: Vec<Placed>,
    orbits: usize,
    symmetry: Option<Arc<Symmetry>>,
    /// Where the images of lane 0, 0 are: says around which lane everything turns.
    middle: Lane,
    /// How much further along x every image is, if the symmetry is a step.
    along: i32,
}

/// A list that is nearly always short, and then has no memory of its own, so that a state is quick to copy.
#[derive(Clone, Default)]
struct Few<T> {
    some: [T; 3],
    count: usize,
    /// All of them, when there are more.
    all: Vec<T>,
}
impl<T: Copy> Few<T> {
    fn push(&mut self, new: T) {
        if let Some(one) = self.some.get_mut(self.count) { *one = new } else {
            if self.all.is_empty() {
                self.all.extend(self.some);
            }
            self.all.push(new);
        }
        self.count += 1;
    }
}
impl<T> std::ops::Deref for Few<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        if self.all.is_empty() { &self.some[..self.count] } else { &self.all }
    }
}
impl<T> std::ops::DerefMut for Few<T> {
    fn deref_mut(&mut self) -> &mut [T] {
        if self.all.is_empty() { &mut self.some[..self.count] } else { &mut self.all }
    }
}

/// Why something that a builder tried came to nothing.
#[derive(Clone, Copy)]
enum Miss {
    Place,
    Heavy,
    Glue,
    Power,
    Join,
    Start,
    Tight,
    Graft,
}
/// The same in words.
const MISSES: [&str; 8] = [
    "no place for a piston", "too heavy with the piston", "no room for the glue that carries it", "no room for its power", "its blocks cannot be connected",
    "gave up a start", "could not connect a loose flyer", "two changes do not go together",
];

struct Builder<'a> {
    plan: &'a Plan,
    tables: &'a Tables,
    price: Arc<Price>,
    /// How often each segment was one of the heaviest lately, from 0 to 1.
    heaviest: Vec<f64>,
    n: usize,
    mixer: Mixer,
    /// Kept, because making them takes time.
    free: Vec<u64>,
    bad: Vec<u64>,
    costs: Vec<Costs>,
    boards: [Vec<u64>; 4],
    /// Clashes that were asked for lately, each in the place that its key gives: the key and both sets.
    at_hand: Vec<cell::Cell<u64>>,
    /// For lists of new atoms, and which segments one stroke moves (`Joints::number`): what clashes with them, as if all glue was of different materials.
    clashes: HashMap<(Vec<usize>, Option<usize>), Clashes>,
    /// Per atom that there can be (`code`) its number in those lists, from 1 on, or 0 if it was never in a flyer, and how many have one. Large graphs have far
    /// more kinds of pistons than any flyer ever gets.
    seats: Vec<u32>,
    seated: u32,
    /// See `Builder::sides`: per link and block, and which segments one stroke moves (`Joints::number`).
    faced: cell::RefCell<HashMap<(Option<usize>, usize, i32, Atom), Arc<[u8]>>>,
    /// See `Builder::shoved`: per two spots and how far they are apart.
    shoved: cell::RefCell<HashMap<(usize, usize, i32), Arc<Vec<(usize, usize, Bits)>>>>,
    /// See `Builder::carried`: per spot, block, whether that is beside it, and how much further it is.
    carried: cell::RefCell<HashMap<(usize, Atom, bool, i32), Arc<[(usize, usize)]>>>,
    steps: usize,
    /// How many of the turns each squeezer gets, and the one that had the last turn.
    mix: Vec<usize>,
    used: usize,
    /// Does it look for flyers that are their own image?
    symmetric: bool,
    /// Does it now choose pistons that shove, where there are others too? It does in one of so many turns (`SELDOM`), as there are many ways to do that and
    /// they are seldom better. What is there already it keeps anyway.
    shoving: bool,
    /// Does it look for flyers of which every part is the same as the one before, a step further? Only for a piece of an endless flyer: a whole one has a back
    /// that is different, and is heavier when its ladders have to be all alike.
    steps_further: bool,
    /// Does it start from a layout of points?
    points: bool,
    /// Is the flyer loose: only the blocks that pistons need are there, and what connects them is an estimate?
    loose: bool,
    /// Is there no sense in looking further away for a place for the last piston? Then there was one that is too heavy, or there were enough places and none
    /// of them worked out.
    settled: bool,
    /// Why the last piston could not be put in the last place that was tried, and how often it was what.
    why: Miss,
    misses: [usize; MISSES.len()],
    watch: Option<Watch<'a>>,
}

impl<'a> Builder<'a> {
    fn new(plan: &'a Plan, tables: &'a Tables, mix: &[usize], seed: u64) -> Self {
        Builder { plan, tables, price: Price::new(GROWTH.0), heaviest: vec![0.0; plan.world.segments.len()], n: plan.world.segments.len(), free: vec![], bad: vec![], boards: Default::default(), at_hand: vec![cell::Cell::new(0); (1 + 2 * tables.words) << AT_HAND], clashes: HashMap::new(), seats: vec![0; BLOCKS * plan.world.segments.len() + 2 * plan.spots.len() + plan.world.relays.len()], seated: 0, faced: cell::RefCell::default(), shoved: cell::RefCell::default(), carried: cell::RefCell::default(), costs: plan.world.segments.iter().map(|_| Costs::new()).collect(), mixer: Mixer(seed << 32), steps: 0, mix: mix.to_vec(), used: 0, symmetric: seed % 8 < 4, steps_further: false, shoving: false, points: false, loose: false, settled: false, why: Miss::Place, misses: [0; MISSES.len()], watch: None }
    }

    fn atoms(&self, state: &State) -> Vec<(Atom, At)> {
        // A source is at most three atoms.
        let mut out = Vec::with_capacity(state.glue.count() + 3 * state.sources.len() + state.pistons.len() + 8);
        out.extend(state.glue.every().map(|(s, at)| (Atom::Glue(s), at)));
        for source in state.sources.iter().flatten() {
            out.extend(Self::source_atoms(source));
        }
        out.extend(state.pistons.iter().map(|p| (Atom::Piston(p.spot), p.at)));
        out
    }

    fn source_atoms(source: &Source) -> impl Iterator<Item = (Atom, At)> + Clone {
        let s = source.segment;
        if let Some(q) = source.shared {
            return [Some((Atom::Piston(q), source.at)), Some((Atom::Shared(q), source.at)), None].into_iter().flatten();
        }
        let through = |on| source.through.map(|glue| (source.relay.map_or(Atom::Power(s, on), Atom::Through), glue));
        let (block, own, other) = match source.kind {
            Kind::Observer(d) => (Atom::Solid(s), None, through(On::Pulse).or(Some((Atom::Point(s, On::Pulse), beyond(source.at, d))))),
            Kind::Redstone | Kind::Rod(_) => (Atom::Solid(s), Some(Atom::Power(s, On::Still)), through(On::Still)),
            Kind::Terracotta => (Atom::Slick(s), Some(Atom::Wire(s)), None),
            Kind::Stone => (Atom::Solid(s), Some(Atom::Wire(s)), None),
            Kind::Glass | Kind::Glue => (Atom::Solid(s), None, None),
        };
        [Some((block, source.at)), own.map(|a| (a, source.at)), other].into_iter().flatten()
    }

    /// A flyer without blocks yet.
    fn empty(&self, symmetry: Option<Arc<Symmetry>>) -> State {
        let choice = Lists::new(self.plan.groups.len());
        State { ties: self.ties(&choice).expect("the plan has materials"), joined: Joined::default(), choice, glue: Lists::new(self.n), sources: vec![], pistons: vec![], orbits: 0, symmetry, middle: (0, 0), along: 0 }
    }

    /// A flyer from nothing, if it takes at most so many steps.
    fn start(&mut self, tries: usize, steps: usize) -> Option<State> {
        let plan = self.plan;
        // Also one that comes to nothing at once takes time.
        self.steps += 1;
        let symmetry = if self.steps_further {
            let all = self.tables.steps.get_or_init(|| Symmetry::steps(plan));
            // The first ones have the most images, so the fewest different segments.
            let likely: Vec<f64> = (0..all.len()).map(|k| 0.5f64.powi(k as i32)).collect();
            all.get(self.mixer.weighted(&likely)).cloned()
        } else if self.symmetric { (0..100).find_map(|_| Symmetry::random(plan, &mut self.mixer)).map(Arc::new) } else { None };
        let mut state = self.empty(symmetry);
        state.around((MIDDLE, MIDDLE), &mut self.mixer);
        let mut todo = vec![];
        for g in 0..plan.groups.len() {
            todo.extend(self.share(&mut state, g)?);
        }
        self.rejoin(&mut state).ok()?;
        self.mixer.shuffle(&mut todo);
        self.finish(state, todo, tries, steps)
    }

    /// Places the pistons that are still to do, if that takes at most so many steps.
    fn finish(&mut self, state: State, mut todo: Vec<Job>, tries: usize, steps: usize) -> Option<State> {
        let (plan, end) = (self.plan, self.steps.saturating_add(steps));
        let mut now = self.weigh(state);
        let mut failed = 0;
        while !todo.is_empty() {
            if self.steps >= end {
                return None;
            }
            let state = &now.0;
            // First what hangs on segments that are there.
            let there = |s: usize| !state.glue[s].is_empty();
            let sources = |job: &Job| plan.groups[job.0].shares[job.1].spots.iter().map(|&s| plan.spots[s].source);
            let near = |job: &Job| usize::from(there(plan.groups[job.0].victim)) + usize::from(sources(job).any(there));
            let i = (0..todo.len()).max_by_key(|&i| near(&todo[i]))?;
            let job = todo.swap_remove(i);
            if let Some(next) = self.insert(&now, job, tries, f64::INFINITY) {
                now = next;
                continue;
            }
            // No room: take out some pistons that are in the way, and do those later.
            failed += 1;
            // The next layout is there sooner than a place for all of them.
            let most = if self.points { 0 } else { 4 * state.pistons.len() };
            if failed > 20 + most || state.pistons.is_empty() {
                return None;
            }
            let ends: Vec<usize> = sources(&job).chain([plan.groups[job.0].victim]).collect();
            let mut close: Vec<&Placed> = state.pistons.iter().filter(|p| plan.may_change(p.spot)).filter(|p| {
                [plan.spots[p.spot].source, plan.world.pistons[p.spot].victim].iter().any(|s| ends.contains(s))
            }).collect();
            self.mixer.shuffle(&mut close);
            let close = Self::some(close.into_iter(), 1 + self.mixer.below(3));
            let mut state = now.0;
            todo.extend(self.remove(&mut state, |p| close.iter().any(|c| c.0 == p.orbit)).1);
            now = self.weigh(state);
            todo.push(job);
            todo.extend(close.into_iter().map(|c| c.1));
        }
        Some(now.0)
    }

    fn layout(&self, state: &State) -> Layout {
        let mut world = self.plan.world.clone();
        world.slime = self.materials(state);
        let mut used: Vec<usize> = state.sources.iter().flatten().filter_map(|o| o.relay).collect();
        used.sort_unstable();
        used.dedup();
        world.relays = used.into_iter().map(|r| self.plan.world.relays[r]).collect();
        world.together = Self::chains(&self.shoves(&state.choice)).into_iter().map(|Shove { of, with, tick }| Joint { of, with, tick, blocks: None }).collect();
        let pistons = || state.pistons.iter().filter(|p| !self.plan.world.pistons[p.spot].roles.is_empty());
        world.pistons = pistons().map(|p| self.plan.world.pistons[p.spot].clone()).collect();
        // Each on its own: they do not take turns.
        let shared = || state.sources.iter().flatten().filter_map(|o| Some((o.shared?, o.at)));
        world.pistons.extend(shared().enumerate().map(|(i, (q, _))| Piston { column: self.plan.spots.len() + i, ..self.plan.world.pistons[q].clone() }));
        let mut cells: Vec<Cell> = state.glue.every().map(|(segment, (i, x))| Cell { segment, kind: Kind::Glue, lane: lane(i), x }).collect();
        cells.extend(state.own().map(|o| Cell { segment: o.segment, kind: o.kind, lane: lane(o.at.0), x: o.at.1 }));
        let mut layout = Layout { world, cells, pistons: pistons().map(|p| p.at).chain(shared().map(|one| one.1)).map(|(i, x)| (lane(i), x)).collect(), counted: None };
        layout.carriers();
        layout
    }
}

impl Plan {
    /// What the builders of this plan tried that came to nothing: why, and how often.
    pub fn misses(&self) -> Vec<(&'static str, usize)> {
        MISSES.into_iter().zip(self.tables.get().map_or([0; MISSES.len()], |tables| *tables.misses.lock().unwrap())).collect()
    }
}
