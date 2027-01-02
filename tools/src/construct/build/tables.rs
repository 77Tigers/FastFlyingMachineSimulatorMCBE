//! What can be worked out once for a plan, for all its builders: which blocks clash at which offsets, and when a block takes a piston along.
use crate::construct::timing::Timing;
use super::{Bits, Around, Symmetry, MISSES, Atom, On, Plan, Memory, Near, Role, middle, Job};
use super::joints::{AllJoints, Joints};
use super::shared::Carriers;
use crate::construct::{physics::{Piston, World}, plan::Share};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::hash::{BuildHasherDefault, Hasher};
use std::sync::{Arc, Mutex, OnceLock, RwLock};

/// Per two kinds of atoms, and which segments they share, all in one number: the offsets that clash, in the same lane and beside it.
#[derive(Default)]
pub(in crate::construct) struct Clashing {
    /// Numbers per set of offsets.
    pub(super) words: usize,
    /// Where in the list both sets are.
    known: HashMap<u64, usize, BuildHasherDefault<Quick>>,
    sets: Vec<u64>,
}

impl Clashing {
    pub fn count(&self) -> usize {
        self.known.len()
    }
}

/// A quick hash for a number.
#[derive(Default)]
pub(in crate::construct) struct Quick(u64);
impl Hasher for Quick {
    fn write(&mut self, _: &[u8]) {
        unreachable!("only for numbers")
    }
    fn write_u64(&mut self, number: u64) {
        self.0 = (number ^ number >> 32).wrapping_mul(0x9e37_79b9_7f4a_7c15);
    }
    fn finish(&self) -> u64 {
        self.0 ^ self.0 >> 29
    }
}

/// What to look up for two atoms: where, and the number that stands for them.
pub(super) struct Look<'w> {
    world: &'w World,
    a: Atom,
    b: Atom,
    pub(super) key: u64,
    pub(super) apart: bool,
}

/// Numbers for kinds of blocks: which kind, when its segment moves, and what else matters. See `number`.
pub(in crate::construct) type Blocks = HashMap<(usize, Bits, Bits, i32), usize>;

/// The number of this one, always even.
fn number(blocks: &Mutex<Blocks>, kind: (usize, Bits, Bits, i32)) -> u64 {
    let mut blocks = blocks.lock().unwrap();
    let next = blocks.len();
    2 * *blocks.entry(kind).or_insert(next) as u64
}

/// What an atom does to others, whatever the numbers of its segments.
struct Sort {
    kind: u64,
    /// Those of a piston: the one that brings it, and the one that it moves.
    segments: [u32; 2],
    column: u32,
    /// The segments that may carry a piston at some tick.
    carriers: Bits,
}

/// What all builders share.
pub(in crate::construct) struct Tables {
    /// How many segments and spots there are.
    n: usize,
    spots: usize,
    /// Atoms in the order of `code`. The offsets that clash only have to be found once per two kinds and the segments that they share.
    kinds: Vec<Sort>,
    found: Arc<RwLock<Clashing>>,
    blocks: Arc<Mutex<Blocks>>,
    pub(super) joined: Mutex<AllJoints>,
    /// Numbers per set of offsets, and the bit that stands for 0 there.
    pub(super) words: usize,
    pub(super) middle: i32,
    /// The ticks at which glue takes a piston along, some numbers for each place: per spot and firing, see `ticks`.
    pub(super) rides: Vec<Vec<Arc<Vec<u64>>>>,
    /// Numbers per set of ticks.
    pub(super) clock: usize,
    /// Glue that is further than this along x never does.
    pub(super) near: i32,
    /// Per two segments: the offsets at which their glue would stick together if it was the same, in the same lane and beside it.
    touch: Vec<u64>,
    /// Per group and share: the segment that brings its pistons, if those only work when that is of another material.
    pub(super) apart: Vec<Vec<Option<usize>>>,
    /// Per group and share: how likely a builder tries it, compared with the others, see `likely`.
    pub(super) likely: Vec<Vec<f64>>,
    /// Are there any pairs of pistons in different chunks?
    pub(super) pairs: bool,
    /// Per group and share: what its pistons need around them.
    pub(super) around: Vec<Vec<OnceLock<Around>>>,
    /// Per shared redstone block of the plan, from the last one back: the glue that can take it along.
    holds: Vec<OnceLock<Carriers>>,
    /// See `Symmetry::round`.
    pub(super) symmetries: OnceLock<Vec<Arc<Symmetry>>>,
    /// See `Symmetry::steps`.
    pub(super) steps: OnceLock<Vec<Arc<Symmetry>>>,
    /// See `Plan::misses`.
    pub(super) misses: Mutex<[usize; MISSES.len()]>,
}

/// Number of an atom in the tables: the kinds of block per segment, then the pistons, so many, the power of those that are redstone blocks, and then the relays.
pub(in crate::construct) fn code(n: usize, pistons: usize, atom: Atom) -> usize {
    match atom {
        Atom::Glue(s) => s,
        Atom::Solid(s) => n + s,
        Atom::Power(s, On::Still) => 2 * n + s,
        Atom::Power(s, On::Pulse) => 3 * n + s,
        Atom::Point(s, _) => 4 * n + s,
        Atom::Slick(s) => 5 * n + s,
        Atom::Wire(s) => 6 * n + s,
        Atom::Piston(q) => BLOCKS * n + q,
        Atom::Shared(q) => BLOCKS * n + pistons + q,
        Atom::Through(r) => BLOCKS * n + 2 * pistons + r,
    }
}
/// Kinds of block in there.
pub(super) const BLOCKS: usize = 7;

/// How a block takes a piston along: glue in its lane, glue beside it, or any other block right behind it.
pub(super) const RIDE_GLUE: usize = 0;
pub(super) const RIDE_BESIDE: usize = 1;
pub(super) const RIDE_OTHER: usize = 2;
pub(super) const RIDES: usize = 3;

/// A share that takes a block more is so many times less likely.
const DEARER: f64 = 8.0;

/// How likely a share is a good one, by the blocks that it takes besides one of glue per piston. A segment that powers its own pushers has to have them in one column, as each of them would fire
/// at the first chance: so every column takes a power block of its own, and every move that a column makes besides its first one saves one. If only a third segment can power it, that has to come
/// to every piston.
fn likely(plan: &Plan, share: &Share) -> f64 {
    let spots = || share.spots.iter().map(|&s| (&plan.spots[s], plan.world.pistons[s].victim));
    let near = spots().any(|(spot, victim)| spot.feeds.iter().any(|f| f.relay.is_none() && [spot.source, victim].contains(&f.near.segment)));
    let glue = spots().flat_map(|(spot, _)| spot.covers.iter().map(Vec::len)).min().unwrap_or(0).max(1);
    DEARER.powi(share.moves.count() as i32 - (share.pistons * (glue - usize::from(near))) as i32)
}

impl Plan {
    /// A plan with its tables, for a program that builds many flyers: both take what they can from the memory.
    pub fn ready(timing: &Timing, memory: &mut Memory) -> Result<Self, String> {
        memory.tidy();
        let plan = Self::with(timing, memory)?;
        plan.tables.get_or_init(|| Tables::with(&plan, memory));
        Ok(plan)
    }
}

impl Tables {
    pub(super) fn new(plan: &Plan) -> Self {
        Self::with(plan, &mut Memory::default())
    }

    /// With what is known from other plans that were made with this memory.
    pub(super) fn with(plan: &Plan, memory: &mut Memory) -> Self {
        let n = plan.world.segments.len();
        let mut same = HashMap::new();
        let roles = plan.world.pistons.iter().flat_map(|q| &q.roles);
        let near = roles.map(|r| r.x.abs()).max().unwrap_or(0) + plan.world.steps() + 1;
        let long = 2 * near as usize + 1;
        let clock = (plan.world.c as usize).div_ceil(64);
        let mut ride = |r: &Role| -> Arc<Vec<u64>> { Arc::clone(same.entry((r.track.moves.clone(), r.x)).or_insert_with(|| Arc::new((0..n * RIDES * long).flat_map(|i| {
            let (segment, kind, dx) = (i / RIDES / long, i / long % RIDES, (i % long) as i32 - near);
            let ticks = plan.world.carried(if kind == RIDE_OTHER { Atom::Solid(segment) } else { Atom::Glue(segment) }, r, kind == RIDE_BESIDE, dx);
            (0..clock).map(move |k| ticks.word(k))
        }).collect()))) };
        // Of the ways that it can go when it fires at some tick it takes only one: those count as one.
        // Thousands of pistons have the same ways, in any order, and others that have different ways still end up with the same table: each is there once.
        let (mut ways, mut tables) = (HashMap::new(), HashSet::new());
        let rides = plan.world.pistons.iter().map(|q| q.firings().map(|roles| {
            let mut all: Vec<Arc<Vec<u64>>> = roles.iter().map(&mut ride).collect();
            all.sort_by_key(Arc::as_ptr);
            all.dedup_by_key(|a| Arc::as_ptr(a));
            if let [one] = &all[..] { return Arc::clone(one); }
            Arc::clone(ways.entry(all.iter().map(Arc::as_ptr).collect::<Vec<_>>()).or_insert_with(|| {
                let mut sum = Vec::clone(&all[0]);
                all[1..].iter().for_each(|one| sum.iter_mut().zip(one.iter()).for_each(|(a, b)| *a |= b));
                let sum = Arc::new(sum);
                tables.get(&sum).cloned().unwrap_or_else(|| { tables.insert(Arc::clone(&sum)); sum })
            }))
        }).collect()).collect();
        // Atoms in the order of `code`.
        // Even numbers are blocks, odd ones pistons.
        let mut kinds: Vec<Sort> = (0..BLOCKS * n).map(|i| {
            Sort { kind: number(&memory.blocks, (i / n, plan.world.segments[i % n].moves.clone(), Bits::default(), 0)), segments: [(i % n) as u32; 2], column: u32::MAX, carriers: Bits::default() }
        }).collect();
        let going: Vec<Bits> = (0..plan.world.c).map(|t| (0..n).filter(|&s| plan.world.segments[s].goes(t)).collect()).collect();
        // What goes along with anything is the same for all segments.
        let shared = |q: &Piston, what: usize| Sort { kind: number(&memory.blocks, (BLOCKS + what, q.roles[0].track.moves.clone(), Bits::default(), 0)), segments: [u32::MAX; 2], column: u32::MAX, carriers: Bits::default() };
        kinds.extend(plan.world.pistons.iter().zip(&plan.spots).map(|(q, spot)| {
            if q.is_shared() { return shared(q, 2); }
            let mut carriers = Bits::default();
            for (carry, going) in q.roles.iter().flat_map(|r| r.carry.iter().zip(&going)) {
                carry.iter().for_each(|s| carriers.add(s));
                if carry.any {
                    carriers = carriers.or(going);
                }
            }
            Sort { kind: 2 * spot.kind as u64 + 1, segments: [spot.source as u32, q.victim as u32], column: q.column as u32, carriers }
        }));
        // Only those of them have power, but the numbers go by all.
        kinds.extend(plan.world.pistons.iter().map(|q| if q.is_shared() { shared(q, 3) } else { Sort { kind: 0, segments: [u32::MAX; 2], column: u32::MAX, carriers: Bits::default() } }));
        kinds.extend(plan.world.relays.iter().map(|l| {
            let of = |s: usize| plan.world.segments[s].moves.clone();
            Sort { kind: number(&memory.blocks, (BLOCKS + usize::from(l.on == On::Pulse), of(l.from), of(l.to), l.ahead)), segments: [l.from as u32, l.to as u32], column: u32::MAX, carriers: Bits::default() }
        }));
        let apart = plan.groups.iter().map(|g| g.shares.iter().map(|share| {
            let source = plan.spots[*share.spots.first()?].source;
            share.spots.iter().all(|&s| !plan.spots[s].same && plan.spots[s].source == source).then_some(source)
        }).collect()).collect();
        let likely = plan.groups.iter().map(|g| g.shares.iter().map(|share| likely(plan, share)).collect()).collect();
        let around = plan.groups.iter().map(|g| g.shares.iter().map(|_| OnceLock::new()).collect()).collect();
        // What is known from a plan with shorter or longer sets does not help.
        let words = plan.world.words();
        if memory.clashes.read().unwrap().words != words {
            memory.clashes = Arc::new(RwLock::new(Clashing { words, ..Clashing::default() }));
        }
        let mut tables = Tables { n, spots: plan.spots.len(), kinds, found: memory.clashes.clone(), blocks: memory.blocks.clone(), joined: Mutex::default(), words, middle: middle(words), rides, clock, near, touch: vec![], apart, likely, pairs: plan.groups.iter().flat_map(|g| &g.shares).any(|share| share.race.is_some()), around, holds: plan.shared().map(|_| OnceLock::new()).collect(), symmetries: OnceLock::new(), steps: OnceLock::new(), misses: Mutex::default() };
        tables.touch = tables.touches(plan, None);
        tables
    }

    /// See `Tables::touch`.
    pub(super) fn touches(&self, plan: &Plan, joints: Option<&Joints>) -> Vec<u64> {
        let (n, words, mut touch) = (self.n, self.words, vec![]);
        let (mut same, mut other) = (vec![0; 2 * words], vec![0; 2 * words]);
        for (s, t) in (0..n).flat_map(|s| (0..n).map(move |t| (s, t))) {
            for (set, alike) in [(&mut same, true), (&mut other, false)] {
                let look = self.key(plan, joints, Atom::Glue(s), Atom::Glue(t), alike);
                self.clash(&look, set);
                if look.apart {
                    set[words..].fill(0);
                }
            }
            touch.extend(same.iter().zip(&other).map(|(same, other)| if s == t { 0 } else { same & !other }));
        }
        touch
    }

    /// The number of a block that one stroke moves with those of another segment at these ticks.
    pub(super) fn block(&self, atom: Atom, moves: &Bits, ticks: &Bits) -> u64 {
        number(&self.blocks, (code(1, 0, match atom { Atom::Glue(_) => Atom::Glue(0), Atom::Slick(_) => Atom::Slick(0), _ => Atom::Solid(0) }), moves.clone(), ticks.clone(), 0))
    }

    /// Bad offsets `x of b - x of a`, in the same lane and beside it, looked up or worked out. Both stick to each other. The first: from `key`.
    pub(super) fn clash(&self, &Look { world, a, b, key, .. }: &Look, out: &mut [u64]) {
        let found = self.found.read().unwrap();
        if let Some(&from) = found.known.get(&key) {
            out.copy_from_slice(&found.sets[from..from + out.len()]);
            return;
        }
        drop(found);
        let (here, beside) = out.split_at_mut(self.words);
        world.clash(a, b, false, here);
        world.clash(a, b, true, beside);
        let mut found = self.found.write().unwrap();
        let from = found.sets.len();
        found.sets.extend_from_slice(out);
        found.known.insert(key, from);
    }

    /// The glue that can take the shared redstone block q along and is never in its way.
    pub(super) fn holds(&self, plan: &Plan, q: usize) -> &Carriers {
        self.holds[self.spots - 1 - q].get_or_init(|| {
            let (world, piston) = (&plan.world, &plan.world.pistons[q]);
            (0..self.n).flat_map(|segment| [false, true].map(move |side| (segment, side))).flat_map(|(segment, side)| {
                let mut found: BTreeMap<i32, Bits> = BTreeMap::new();
                for (d, t) in world.carriers(segment, &piston.roles[0], side) { found.entry(d as i32 - world.reach()).or_default().add(t); }
                found.into_iter().filter(move |&(dx, _)| world.trouble(Atom::Glue(segment), piston, side, dx).next().is_none())
                    .map(move |(dx, ticks)| (Near { segment, side, dx }, ticks))
            }).collect()
        })
    }

    pub(super) fn around(&self, plan: &Plan, job: Job) -> &Around {
        let share = &plan.groups[job.0].shares[job.1];
        self.around[job.0][job.1].get_or_init(|| Around::new(plan, &share.spots, &self.rides))
    }

    /// The offsets at which glue of these segments sticks together only if it is the same, in the same lane and beside it.
    pub(super) fn touch<'t>(&'t self, joints: Option<&'t Joints>, s: usize, t: usize) -> &'t [u64] {
        let from = (s * self.n + t) * 2 * self.words;
        &joints.map_or(&self.touch, |joints| &joints.touch)[from..from + 2 * self.words]
    }

    /// The number that stands for two kinds of atoms and the segments that they share, never 0. Glue of other material is like any solid block,
    /// but nothing beside it matters: then it is `apart`. `same`: both stick to each other.
    pub(super) fn key<'w>(&self, plan: &'w Plan, joints: Option<&'w Joints>, a: Atom, b: Atom, same: bool) -> Look<'w> {
        let (a, b, apart) = match (a, b) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => (Atom::Solid(s), Atom::Solid(f), true),
            _ => (a, b, false),
        };
        let [one, two] = [a, b].map(|atom| &self.kinds[code(self.n, self.spots, atom)]);
        let (s, f) = (one.segments, two.segments);
        // Two pistons of one kind may be carried by others, besides their source and victim.
        let shared = [s[0] == f[0], s[0] == f[1], s[1] == f[0], s[1] == f[1], one.column == two.column, one.carriers.has(f[0] as usize), two.carriers.has(s[0] as usize)];
        let (world, [first, second]) = joints.and_then(|joints| joints.both(a, b)).unwrap_or((&plan.world, [one.kind, two.kind]));
        let key = shared.into_iter().fold((first + 1) << 28 | second, |key, bit| key << 1 | u64::from(bit));
        Look { world, a, b, key, apart }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::build::build;
    use crate::construct::import;

    #[test]
    fn plans_from_a_memory_are_as_good_as_new_ones() {
        let timings = ["pl6/ring8_2p5", "pl16/six_segments_3p33"].map(|name| {
            let file = format!("{}/../flyers/bank/{name}.flyer", env!("CARGO_MANIFEST_DIR"));
            Timing::of(&import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap()).unwrap()
        });
        let spots = timings.each_ref().map(|timing| Plan::new(timing).unwrap().spots.len());
        std::thread::scope(|all| for mut memory in Memory::shared(2) {
            let (timings, spots) = (&timings, &spots);
            all.spawn(move || for which in [0, 1, 0, 1] {
                let plan = Plan::ready(&timings[which], &mut memory).unwrap();
                assert_eq!(plan.spots.len(), spots[which]);
                assert_eq!(build(&plan, 300, 1, None, 1).unwrap().problems(), Vec::<String>::new());
            });
        });
    }
}
