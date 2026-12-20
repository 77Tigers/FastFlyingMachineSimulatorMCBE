//! Places the pistons of a plan with their glue and power, and keeps moving them to lighter places.
//!
//! A `State` always obeys the physics tables. The one way to change it: take some pistons out with everything that
//! only they need, and put them back one by one where they cost least. An empty state with all pistons to be put in
//! is the start.
use super::layout::{step, Cell, Kind, Lane, Layout};
use super::physics::{Atom, Offsets, On, Role, Segments, MOST, REACH};
use super::side_by_side;
use super::timing::{Feed, Group, Memory, Near, Plan, Share, Spot};
use std::cell;
use std::collections::{HashMap, HashSet};
use std::hash::{BuildHasherDefault, Hasher};
use std::ops::Range;
use std::sync::{Arc, Mutex, OnceLock};

pub mod crew;
pub mod explore;
mod known;
mod mates;
mod points;
mod symmetry;
mod ties;
pub mod trial;
use crew::Crew;
use symmetry::Symmetry;
use ties::Ties;

/// Lanes per side of the board. Nothing stands on the outer lanes.
const SIZE: usize = 64;
const LANES: usize = SIZE * SIZE;
/// Positions along x: the bits of a u64.
const LONG: usize = 64;
const FAR: u8 = 255;
/// Free room around the flyer where new blocks may go.
const ROOM: usize = 2;
/// So many lists of new atoms are kept with what clashes with them.
const MOST_LISTS: usize = 300;
/// The longest path of new glue.
const DEEP: u8 = 24;
/// What the longest path usually is: a piston is first looked a place for with this.
const SHORT: u8 = 6;
/// Ways to choose the blocks around a piston, before its place is given up.
const ATTEMPTS: usize = 8;
/// So many times another path is looked for, if two materials are not enough for the first one.
const AGAIN: usize = 3;
/// Glue this far along x (half of it each way) can touch a piston at some tick.
const NEAR: usize = 41;

/// So many clashes a builder keeps at hand, as a power of two: more would not fit in the cache of a processor.
const AT_HAND: u32 = 14;

/// No place at all.
static NONE: [u64; LANES] = [0; LANES];

/// Where in every lane, as bits along x. Only some rows of lanes are in it.
#[derive(Clone)]
struct Board {
    /// The lane that it starts with.
    from: usize,
    cells: Vec<u64>,
}
/// Lane number and x.
type At = (usize, i32);
/// A piston to place: its group, the moves that it makes with the others of its column, and its number there.
type Job = (usize, Share, usize);

const SIDE: [usize; 4] = [SIZE, SIZE.wrapping_neg(), 1, 1usize.wrapping_neg()];

fn bit(x: i32) -> u64 {
    1 << x
}
fn around(at: At) -> [At; 6] {
    let side = |d: usize| (at.0.wrapping_add(d), at.1);
    [(at.0, at.1 + 1), (at.0, at.1 - 1), side(SIDE[0]), side(SIDE[1]), side(SIDE[2]), side(SIDE[3])]
}
fn lane(i: usize) -> Lane {
    ((i / SIZE) as i32, (i % SIZE) as i32)
}
fn number(lane: Lane) -> usize {
    lane.0 as usize * SIZE + lane.1 as usize
}
fn beyond(at: At, direction: u8) -> At {
    let (to, x) = step(lane(at.0), at.1, direction);
    (number(to), x)
}

/// The cells where a block would be `n` for a piston at `at`.
fn places(at: At, n: &Near) -> Vec<At> {
    if n.side { SIDE.iter().map(|&d| (at.0.wrapping_add(d), at.1 + n.dx)).collect() } else { vec![(at.0, at.1 + n.dx)] }
}

/// Places for an observer that faces the cell `dx` before or behind a piston, with its direction. (In front of the
/// piston it would not work.)
fn behind(at: At, dx: i32, face: i32) -> impl Iterator<Item = (u8, At)> {
    (0..6u8).filter(move |&d| d != if face == 1 { 0 } else { 1 }).map(move |d| (d ^ 1, beyond((at.0, at.1 + dx), d)))
}

/// Numbers that only look random: the same every time, so a graph always gives the same flyer.
pub struct Mixer(pub u64);
impl Mixer {
    pub fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let z = (self.0 ^ self.0 >> 30).wrapping_mul(0xbf58476d1ce4e5b9);
        let z = (z ^ z >> 27).wrapping_mul(0x94d049bb133111eb);
        (((z ^ z >> 31) >> 32) * n as u64 >> 32) as usize
    }
    fn shuffle<T>(&mut self, list: &mut [T]) {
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
    /// Glue that it needs, with its segment.
    needs: Few<(usize, At), 4>,
    /// The sources that it needs: its power, and the redstone blocks that it pushes, if any.
    source: usize,
    plate: Few<usize, 3>,
}

#[derive(Clone)]
struct Source {
    segment: usize,
    kind: Kind,
    at: At,
    /// The glue that an observer or a lightning rod powers through.
    through: Option<At>,
}

#[derive(Clone)]
struct State {
    /// Per group: how its moves are shared out.
    choice: Vec<Vec<Share>>,
    ties: Ties,
    glue: Vec<Vec<At>>,
    sources: Vec<Option<Source>>,
    pistons: Vec<Placed>,
    orbits: usize,
    symmetry: Option<Arc<Symmetry>>,
    /// Where the images of lane 0, 0 are: says around which lane everything turns.
    middle: Lane,
}

/// A short list without memory of its own, so that a state is quick to copy.
#[derive(Clone, Copy)]
struct Few<T, const N: usize>([T; N], usize);
impl<T: Copy, const N: usize> Few<T, N> {
    fn push(&mut self, new: T) {
        self.0[self.1] = new;
        self.1 += 1;
    }
}
impl<T, const N: usize> std::ops::Deref for Few<T, N> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        &self.0[..self.1]
    }
}

/// Per two kinds of atoms, and which segments they share, all in one number: the offsets that clash, in the same lane and beside it.
pub(super) type Clashing = HashMap<u64, [Offsets; 2], BuildHasherDefault<Quick>>;

/// A quick hash for a number.
#[derive(Default)]
pub(super) struct Quick(u64);
impl Hasher for Quick {
    fn write(&mut self, _: &[u8]) {
        unreachable!("only for numbers")
    }
    fn write_u64(&mut self, number: u64) {
        self.0 = (number ^ number >> 32).wrapping_mul(0x9e3779b97f4a7c15);
    }
    fn finish(&self) -> u64 {
        self.0 ^ self.0 >> 29
    }
}

/// What an atom does to others, whatever the numbers of its segments.
struct Sort {
    kind: u64,
    /// Those of a piston: the one that brings it, and the one that it moves.
    segments: [u8; 2],
    column: u32,
    /// The segments that may carry a piston at some tick, as bits.
    carriers: Segments,
}

/// What all builders share.
pub(super) struct Tables {
    /// Atoms in the order of `code`. The offsets that clash only have to be found once per two kinds and the segments that they share.
    kinds: Vec<Sort>,
    found: Arc<Mutex<Clashing>>,
    /// The ticks at which glue takes a piston along: per spot and role, see `ride`.
    rides: Vec<Vec<Arc<Vec<u64>>>>,
    /// Per two segments: the offsets at which their glue would stick together if it was the same, in the same lane and beside it.
    touch: Vec<[Offsets; 2]>,
    /// Per group: the shares whose pistons only work if the segment that brings them is of another material, and that segment.
    apart: Vec<HashMap<Share, usize>>,
    /// See `Symmetry::round`.
    symmetries: OnceLock<Vec<Arc<Symmetry>>>,
    mates: OnceLock<mates::Mates>,
}

/// What a segment costs, by its weight. The more a next block costs compared with the last one, the more it counts how heavy the
/// heaviest segments are, and the less how heavy all of them are together.
struct Price(Vec<f64>);
impl Price {
    fn new(growth: f64) -> Arc<Self> {
        Arc::new(Price((0..250).map(|weight| growth.powi(weight)).collect()))
    }
    fn all(&self, loads: &[usize]) -> f64 {
        loads.iter().map(|&l| self.0[l]).sum()
    }
    /// What `c` more blocks on segment s cost.
    fn extra(&self, loads: &[usize], s: usize, c: u8) -> f64 {
        if c == FAR { f64::INFINITY } else { self.0[loads[s] + c as usize] - self.0[loads[s]] }
    }
}

struct Builder<'a> {
    plan: &'a Plan,
    tables: &'a Tables,
    price: Arc<Price>,
    n: usize,
    mixer: Mixer,
    /// Kept, because making them takes time.
    free: Vec<u64>,
    bad: Vec<u64>,
    costs: Vec<Costs>,
    /// Clashes that were asked for lately, each in the place that its key gives.
    at_hand: Vec<cell::Cell<(u64, [Offsets; 2])>>,
    /// For lists of new atoms: what clashes with them, as if all glue was of different materials.
    clashes: HashMap<Vec<usize>, Clashes>,
    steps: usize,
    /// How many of the turns each squeezer gets, and the one that had the last turn.
    mix: Vec<usize>,
    used: usize,
    /// Does it look for flyers that are their own image?
    symmetric: bool,
    /// Do segments that play the same part share out their moves the same way?
    alike: bool,
    /// Does it start from a layout of points?
    points: bool,
    /// Is the flyer loose: only the blocks that pistons need are there, and what connects them is an estimate?
    loose: bool,
    /// Was there a place for the last piston, but a too heavy one?
    full: bool,
    why: &'static str,
    watch: Option<Watch<'a>>,
}

/// For a list of new atoms: the offsets at which they clash with other atoms.
#[derive(Default)]
struct Clashes {
    /// Per kind of atom: which row of `sets` it has, counted from 1, and whether anything beside it clashes.
    rows: Vec<(u32, bool)>,
    sets: Vec<[Offsets; 2]>,
}

/// Number of an atom in the tables: the kinds of block per segment, then the pistons.
fn code(n: usize, atom: Atom) -> usize {
    match atom {
        Atom::Glue(s) => s,
        Atom::Solid(s) => n + s,
        Atom::Power(s, On::Still) => 2 * n + s,
        Atom::Power(s, On::Pulse) => 3 * n + s,
        Atom::Point(s, _) => 4 * n + s,
        Atom::Piston(q) => 5 * n + q,
    }
}

impl Board {
    /// An empty one, of the rows of this area and what is beside them.
    fn new(area: &Area) -> Self {
        let rows = area.rows();
        Board { from: rows.start * SIZE, cells: vec![0; rows.len() * SIZE] }
    }
}
impl std::ops::Index<usize> for Board {
    type Output = u64;
    fn index(&self, i: usize) -> &u64 {
        &self.cells[i - self.from]
    }
}
impl std::ops::IndexMut<usize> for Board {
    fn index_mut(&mut self, i: usize) -> &mut u64 {
        &mut self.cells[i - self.from]
    }
}

/// The glue of all segments, lane by lane.
struct Lanes {
    /// The lane that comes first, and where in the list each begins.
    from: usize,
    starts: Vec<u16>,
    list: Vec<(u8, i32)>,
}
impl Lanes {
    fn new(glue: &[Vec<At>]) -> Self {
        let all = || glue.iter().flatten().map(|at| at.0);
        let (from, to) = (all().min().unwrap_or(0), all().max().unwrap_or(0));
        let mut starts = vec![0u16; to - from + 2];
        all().for_each(|i| starts[i - from] += 1);
        let mut sum = 0;
        for start in &mut starts {
            sum += *start;
            *start = sum;
        }
        let mut list = vec![(0, 0); sum as usize];
        for (s, own) in glue.iter().enumerate() {
            for &(i, x) in own {
                starts[i - from] -= 1;
                list[starts[i - from] as usize] = (s as u8, x);
            }
        }
        Lanes { from, starts, list }
    }
    /// The glue in lane i: its segment and x.
    fn at(&self, i: usize) -> &[(u8, i32)] {
        let i = i.wrapping_sub(self.from);
        if i < self.starts.len() - 1 { &self.list[self.starts[i] as usize..self.starts[i + 1] as usize] } else { &[] }
    }
}

/// The box in which blocks are placed.
#[derive(Clone)]
struct Area {
    y: (usize, usize),
    z: (usize, usize),
    x: u64,
}

impl Area {
    fn new(atoms: &[(Atom, At)]) -> Self {
        let middle = [(Atom::Glue(0), (SIZE / 2 * SIZE + SIZE / 2, LONG as i32 / 2))];
        let (mut y, mut z, mut x) = ((SIZE, 0), (SIZE, 0), (LONG as i32, 0));
        for &(_, at) in if atoms.is_empty() { &middle } else { atoms } {
            let (a, b) = (at.0 / SIZE, at.0 % SIZE);
            y = (y.0.min(a), y.1.max(a));
            z = (z.0.min(b), z.1.max(b));
            x = (x.0.min(at.1), x.1.max(at.1));
        }
        let wide = |r: (usize, usize)| (r.0.saturating_sub(ROOM).max(1), (r.1 + ROOM).min(SIZE - 2));
        let (from, to) = ((x.0 - ROOM as i32).max(1), (x.1 + ROOM as i32).min(LONG as i32 - 2));
        Area { y: wide(y), z: wide(z), x: (bit(to + 1) - 1) & !(bit(from) - 1) }
    }
    /// Leaves out what is more than so many lanes, or this far along x, from all of this glue, if there is any.
    /// Is anything left?
    fn close(&mut self, glue: &[At], lanes: usize, along: usize) -> bool {
        if glue.is_empty() {
            return true;
        }
        let side = |by: usize, of: &dyn Fn(At) -> usize| {
            let (low, high) = glue.iter().fold((usize::MAX, 0), |r, &at| (r.0.min(of(at)), r.1.max(of(at))));
            (low.saturating_sub(by), high + by)
        };
        let (y, z, x) = (side(lanes, &|a| a.0 / SIZE), side(lanes, &|a| a.0 % SIZE), side(along, &|a| a.1 as usize));
        self.y = (self.y.0.max(y.0), self.y.1.min(y.1));
        self.z = (self.z.0.max(z.0), self.z.1.min(z.1));
        self.x &= (bit(x.1.min(LONG - 2) as i32 + 1) - 1) & !(bit(x.0 as i32) - 1);
        self.y.0 <= self.y.1 && self.z.0 <= self.z.1 && self.x != 0
    }
    /// The rows of lanes that it has, with room for what is beside them.
    fn rows(&self) -> Range<usize> {
        self.y.0.saturating_sub(2)..(self.y.1 + 3).min(SIZE)
    }
    fn lanes(&self, mut each: impl FnMut(usize)) {
        for a in self.y.0..=self.y.1 {
            for b in self.z.0..=self.z.1 {
                each(a * SIZE + b);
            }
        }
    }
}

/// How many new blocks it takes to have one at every place.
struct Reach {
    /// The lane that it starts with.
    from: usize,
    cells: Vec<[u8; LONG]>,
}
impl Reach {
    fn at(&self, at: At) -> u8 {
        self.cells[at.0 - self.from][at.1 as usize]
    }
    fn set(&mut self, i: usize, mut cells: u64, value: u8) {
        while cells != 0 {
            self.cells[i - self.from][cells.trailing_zeros() as usize] = value;
            cells &= cells - 1;
        }
    }
}

/// What a segment can have at a place.
const GLUE: usize = 0;
/// A redstone block that hangs on it.
const BLOCK: usize = 1;
/// An observer that hangs on it.
const OBSERVER: usize = 2;
/// Glue that an observer may power.
const PULSE: usize = 3;
/// Glue that a lightning rod may power.
const ROD: usize = 4;
/// How many there are of these.
const KINDS: usize = 5;

/// For one segment: the reach of each of these.
struct Costs {
    /// The rows of lanes that are in there.
    rows: Range<usize>,
    reach: [Reach; KINDS],
    want: [bool; KINDS],
    /// Where its glue can be.
    glue: Board,
    /// Lanes that are not all FAR.
    used: Vec<usize>,
}

impl Costs {
    fn new(rows: Range<usize>) -> Self {
        let (from, lanes) = (rows.start * SIZE, rows.len() * SIZE);
        Costs { rows, reach: [(); KINDS].map(|_| Reach { from, cells: vec![[FAR; LONG]; lanes] }), want: [false; KINDS], glue: Board { from, cells: vec![0; lanes] }, used: vec![] }
    }
    fn at(&self, what: usize, at: At) -> u8 {
        self.reach[what].at(at)
    }
    /// Makes all of it FAR again, with room for these rows.
    fn clear(&mut self, rows: &Range<usize>) {
        for i in self.used.drain(..) {
            self.reach.iter_mut().zip(self.want).filter(|r| r.1).for_each(|r| r.0.cells[i - r.0.from] = [FAR; LONG]);
            self.glue[i] = 0;
        }
        if rows.start < self.rows.start || rows.end > self.rows.end {
            *self = Costs::new(rows.start.min(self.rows.start)..rows.end.max(self.rows.end));
        }
    }
}

/// All places next to `from`.
fn spread(from: &Board, area: &Area, mut each: impl FnMut(usize, u64)) {
    area.lanes(|i| {
        let f = from[i];
        each(i, f << 1 | f >> 1 | SIDE.iter().fold(0, |s, &d| s | from[i.wrapping_add(d)]));
    });
}

/// For every block: which blocks are next to it, as bits.
fn neighbours(glue: &[At]) -> Vec<u128> {
    let mut out = vec![0; glue.len()];
    for i in 0..glue.len() {
        for j in 0..i {
            let (lanes, x) = (glue[i].0.abs_diff(glue[j].0), glue[i].1.abs_diff(glue[j].1));
            if (lanes == 0 && x == 1) || (x == 0 && (lanes == 1 || lanes == SIZE)) {
                out[i] |= 1 << j;
                out[j] |= 1 << i;
            }
        }
    }
    out
}

/// The piece that the first of these blocks is in.
fn piece(next_to: &[u128], blocks: u128) -> u128 {
    let (mut piece, mut todo) = (0, blocks & blocks.wrapping_neg());
    while todo != 0 {
        piece |= todo;
        todo = next_to[todo.trailing_zeros() as usize] & blocks & !piece | todo & (todo - 1);
    }
    piece
}

impl Tables {
    fn new(plan: &Plan) -> Self {
        Self::with(plan, &mut Memory::default())
    }

    /// With what is known from other plans that were made with this memory.
    fn with(plan: &Plan, memory: &mut Memory) -> Self {
        let n = plan.world.segments.len();
        let mut same = HashMap::new();
        let mut ride = |r: &Role| Arc::clone(same.entry((r.track.moves, r.x)).or_insert_with(|| Arc::new((0..n * 2 * NEAR).map(|i| {
            let (segment, side, dx) = (i / 2 / NEAR, i / NEAR % 2 == 1, (i % NEAR) as i32 - NEAR as i32 / 2);
            plan.world.carried(Atom::Glue(segment), r, side, dx)
        }).collect())));
        let rides = plan.world.pistons.iter().map(|q| q.roles.iter().map(&mut ride).collect()).collect();
        // Atoms in the order of `code`.
        let words: Vec<u64> = plan.world.segments.iter().map(|s| s.moves).collect();
        // Even numbers are blocks, odd ones pistons.
        let mut kinds: Vec<Sort> = (0..5 * n).map(|i| {
            let next = memory.blocks.len();
            Sort { kind: 2 * *memory.blocks.entry((i / n, words[i % n])).or_insert(next) as u64, segments: [(i % n) as u8; 2], column: u32::MAX, carriers: 0 }
        }).collect();
        kinds.extend(plan.world.pistons.iter().zip(&plan.spots).map(|(q, spot)| Sort {
            kind: 2 * spot.kind as u64 + 1, segments: [spot.source as u8, q.victim as u8], column: q.column as u32,
            carriers: q.roles.iter().flat_map(|r| &r.carry).fold(0, |all, c| all | c),
        }));
        let apart = plan.groups.iter().map(|g| g.sets.iter().filter_map(|(&share, spots)| {
            let source = plan.spots[*spots.first()?].source;
            spots.iter().all(|&s| !plan.spots[s].same && plan.spots[s].source == source).then_some((share, source))
        }).collect()).collect();
        let mut tables = Tables { kinds, found: memory.clashes.clone(), rides, touch: vec![], apart, symmetries: OnceLock::new(), mates: OnceLock::new() };
        let pairs = (0..n).flat_map(|s| (0..n).map(move |t| (s, t)));
        tables.touch = pairs.map(|(s, t)| {
            let [same, other] = [true, false].map(|same| tables.clash(plan, Atom::Glue(s), Atom::Glue(t), same));
            if s == t { [0; 2] } else { [same[0] & !other[0], same[1] & !other[1]] }
        }).collect();
        tables
    }

    /// Bad offsets `x of b - x of a`, in the same lane and beside it, looked up or worked out. `same`: both stick to each other.
    fn clash(&self, plan: &Plan, a: Atom, b: Atom, same: bool) -> [Offsets; 2] {
        let (a, b, key, apart) = self.key(plan.world.segments.len(), a, b, same);
        let found = self.found.lock().unwrap().get(&key).copied();
        let sets = found.unwrap_or_else(|| {
            let sets = [false, true].map(|side| plan.world.clash(a, b, side));
            self.found.lock().unwrap().insert(key, sets);
            sets
        });
        [sets[0], if apart { 0 } else { sets[1] }]
    }

    /// The number that stands for two kinds of atoms and the segments that they share, never 0. Glue of other material is like any solid block,
    /// but nothing beside it matters.
    fn key(&self, n: usize, a: Atom, b: Atom, same: bool) -> (Atom, Atom, u64, bool) {
        let (a, b, apart) = match (a, b) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => (Atom::Solid(s), Atom::Solid(f), true),
            _ => (a, b, false),
        };
        let [one, two] = [a, b].map(|atom| &self.kinds[code(n, atom)]);
        let (s, f) = (one.segments, two.segments);
        // Two pistons of one kind may be carried by others, besides their source and victim.
        let shared = [s[0] == f[0], s[0] == f[1], s[1] == f[0], s[1] == f[1], one.column == two.column, one.carriers >> f[0] & 1 == 1, two.carriers >> s[0] & 1 == 1];
        (a, b, shared.into_iter().fold((one.kind + 1) << 28 | two.kind, |key, bit| key << 1 | bit as u64), apart)
    }
}

impl Spot {
    /// How far along x the blocks that it needs can be.
    fn far(&self) -> usize {
        let blocks = self.covers.iter().flatten().chain(self.feeds.iter().map(|f| &f.near));
        blocks.map(|n| n.dx).chain([self.contact, self.contact + self.plate]).map(|dx| dx.unsigned_abs() as usize).max().unwrap_or(0) + 1
    }
    /// Does this block fire the piston if that is at `at`?
    fn fed(&self, at: At, (atom, (i, x)): (Atom, At)) -> bool {
        self.feeds.iter().any(|f| atom == f.atom() && x == at.1 + f.near.dx
            && if f.near.side { SIDE.iter().any(|&d| at.0.wrapping_add(d) == i) } else { i == at.0 })
    }
}

impl Feed {
    fn kind(&self) -> usize {
        match (self.direct, self.on, self.glue) {
            (true, ..) => OBSERVER,
            (_, On::Still, false) => BLOCK,
            (_, On::Still, true) => ROD,
            (_, On::Pulse, _) => PULSE,
        }
    }
}

impl<'a> Builder<'a> {
    fn new(plan: &'a Plan, tables: &'a Tables, mix: &[usize], seed: u64) -> Self {
        Builder { plan, tables, price: Price::new(GROWTH.0), n: plan.world.segments.len(), free: vec![], bad: vec![], at_hand: vec![cell::Cell::new((0, [0; 2])); 1 << AT_HAND], clashes: HashMap::new(), costs: plan.world.segments.iter().map(|_| Costs::new(SIZE / 2..SIZE / 2)).collect(), mixer: Mixer(seed << 32), steps: 0, mix: mix.to_vec(), used: 0, symmetric: seed % 8 < 4, alike: seed % 2 == 1, points: false, loose: false, full: false, why: "", watch: None }
    }

    /// The same as `Tables::clash`, with those that were asked for lately at hand.
    fn table(&self, a: Atom, b: Atom, same: bool) -> [Offsets; 2] {
        let (_, _, key, apart) = self.tables.key(self.n, a, b, same);
        let place = (key.wrapping_mul(0x9e3779b97f4a7c15) >> (64 - AT_HAND)) as usize;
        let (last, mut sets) = self.at_hand[place].get();
        if last != key {
            let (a, b, ..) = self.tables.key(self.n, a, b, same);
            sets = self.tables.clash(self.plan, a, b, true);
            self.at_hand[place].set((key, sets));
        }
        [sets[0], if apart { 0 } else { sets[1] }]
    }

    fn atoms(&self, state: &State) -> Vec<(Atom, At)> {
        let mut out = Vec::with_capacity(128);
        for (s, glue) in state.glue.iter().enumerate() {
            out.extend(glue.iter().map(|&at| (Atom::Glue(s), at)));
        }
        for source in state.sources.iter().flatten() {
            out.extend(Self::source_atoms(source));
        }
        out.extend(state.pistons.iter().map(|p| (Atom::Piston(p.spot), p.at)));
        out
    }

    fn source_atoms(source: &Source) -> impl Iterator<Item = (Atom, At)> + Clone {
        let s = source.segment;
        let through = |on| source.through.map(|glue| (Atom::Power(s, on), glue));
        let (own, other) = match source.kind {
            Kind::Observer(d) => (None, through(On::Pulse).or(Some((Atom::Point(s, On::Pulse), beyond(source.at, d))))),
            _ => (Some((Atom::Power(s, On::Still), source.at)), through(On::Still)),
        };
        [Some((Atom::Solid(s), source.at)), own, other].into_iter().flatten()
    }

    /// Where each of `news` may go within the area: a board each, in `out`. What it says outside of the area means nothing.
    fn free(&mut self, state: &State, atoms: &[(Atom, At)], news: &[Atom], area: &Area, out: &mut Vec<u64>) {
        // Per lane one number for each of `news`: what is wrong there.
        let count = news.len();
        let (high, wide) = (area.y.1 - area.y.0 + 3, area.z.1 - area.z.0 + 3);
        let spot = |i: usize| ((i / SIZE + 1 - area.y.0) * wide + i % SIZE + 1 - area.z.0) * count;
        // With room at both ends, so that what is beside a lane at the edge is in there too.
        let first = wide * count + count;
        let mut bad = std::mem::take(&mut self.bad);
        bad.clear();
        bad.resize((high + 2) * wide * count + 2 * count, 0u64);
        // The same lists of `news` come back again and again.
        let codes: Vec<usize> = news.iter().map(|&new| code(self.n, new)).collect();
        if self.clashes.len() > MOST_LISTS {
            self.clashes.clear();
        }
        let Clashes { mut rows, mut sets } = self.clashes.remove(&codes).unwrap_or_default();
        rows.resize(5 * self.n + self.plan.spots.len(), (0, false));
        // Glue that must have the same material sticks together too: those rows are made anew every time.
        let glue: Vec<(usize, usize)> = news.iter().enumerate().filter_map(|(k, &new)| if let Atom::Glue(s) = new { Some((k, s)) } else { None }).collect();
        let mut stuck: Vec<Option<Vec<[Offsets; 2]>>> = vec![None; self.n];
        for &(atom, (i, x)) in atoms {
            if (i / SIZE + 1).wrapping_sub(area.y.0) >= high || (i % SIZE + 1).wrapping_sub(area.z.0) >= wide {
                continue;
            }
            let row = &mut rows[code(self.n, atom)];
            if row.0 == 0 {
                let from = sets.len();
                sets.extend(news.iter().map(|&new| self.table(atom, new, matches!((atom, new), (Atom::Glue(s), Atom::Glue(t)) if s == t))));
                *row = ((sets.len() / count) as u32, sets[from..].iter().any(|s| s[1] != 0));
            }
            let mut row = *row;
            let mut sets = &sets[(row.0 as usize - 1) * count..row.0 as usize * count];
            if let Atom::Glue(t) = atom {
                if glue.iter().any(|&(_, s)| s != t && state.ties.alike(s, t)) {
                    row.1 = true;
                    sets = stuck[t].get_or_insert_with(|| {
                        let mut sets = sets.to_vec();
                        for &(k, s) in glue.iter().filter(|g| g.1 != t && state.ties.alike(g.1, t)) {
                            let touch = self.tables.touch[t * self.n + s];
                            sets[k] = [sets[k][0] | touch[0], sets[k][1] | touch[1]];
                        }
                        sets
                    });
                }
            }
            let (i, up, down) = (first + spot(i), (x - REACH).max(0), (REACH - x).max(0));
            bad[i..i + count].iter_mut().zip(sets).for_each(|(bad, set)| *bad |= set[0] << up >> down);
            if row.1 {
                for beside in [i - count, i + count, i - wide * count, i + wide * count] {
                    bad[beside..beside + count].iter_mut().zip(sets).for_each(|(bad, set)| *bad |= set[1] << up >> down);
                }
            }
        }
        self.clashes.insert(codes, Clashes { rows, sets });
        out.resize(out.len().max(count * LANES), 0);
        for a in area.y.0..=area.y.1 {
            let from = a * SIZE + area.z.0;
            let bad = &bad[first + spot(from)..];
            for (k, out) in out.chunks_mut(LANES).take(count).enumerate() {
                let bad = bad[k..].iter().step_by(count);
                out[from..=a * SIZE + area.z.1].iter_mut().zip(bad).for_each(|(out, bad)| *out = !bad & area.x);
            }
        }
        self.bad = bad;
    }

    fn allowed(&self, state: &State, atoms: &[(Atom, At)], new: Atom, at: At) -> bool {
        self.room(state, atoms, new, at).is_some()
    }

    /// May it go there? For glue also says, as bits, which other segments it would stick to if they were of the same material.
    fn room(&self, state: &State, atoms: &[(Atom, At)], new: Atom, at: At) -> Option<Segments> {
        let here = lane(at.0);
        let edge = SIZE as i32 - 1;
        ((1..edge).contains(&here.0) && (1..edge).contains(&here.1) && (1..LONG as i32 - 1).contains(&at.1)).then_some(())?;
        let mut touched = 0;
        for &(atom, (i, x)) in atoms {
            let to = lane(i);
            let apart = (here.0 - to.0).abs() + (here.1 - to.1).abs();
            if apart > 1 || (at.1 - x).abs() > REACH {
                continue;
            }
            let bad = |sets: [Offsets; 2]| sets[apart as usize] >> (at.1 - x + REACH) & 1 == 1;
            match (atom, new) {
                (Atom::Glue(t), Atom::Glue(s)) if s != t => {
                    if bad(self.table(atom, new, false)) {
                        return None;
                    }
                    touched |= (bad(self.tables.touch[t * self.n + s]) as Segments) << t;
                }
                _ if bad(self.table(atom, new, true)) => return None,
                _ => (),
            }
        }
        let Atom::Glue(s) = new else { return Some(0) };
        state.ties.fits(s, touched).then_some(touched)
    }

    /// Blocks that each segment moves.
    fn loads(&self, state: &State) -> Vec<usize> {
        self.heavy(&self.weights(state))
    }
    fn heavy(&self, (own, ride): &(Vec<usize>, Vec<u8>)) -> Vec<usize> {
        (0..self.n).map(|s| own[s] + self.riders(ride, s)).collect()
    }

    /// The blocks of each segment, and the pistons that it carries at each tick.
    fn weights(&self, state: &State) -> (Vec<usize>, Vec<u8>) {
        let c = self.plan.world.c as usize;
        let mut ride = vec![0u8; self.n * c];
        let glue = Lanes::new(&state.glue);
        // Every role of a column is taken once, so a role counts once, with the glue of all pistons of the column.
        let mut pistons: Vec<(usize, &Placed)> = state.pistons.iter().map(|p| (self.plan.world.pistons[p.spot].column, p)).collect();
        pistons.sort_unstable_by_key(|p| p.0);
        let mut taken = vec![];
        for column in pistons.chunk_by(|a, b| a.0 == b.0) {
            let roles = self.tables.rides[column[0].1.spot].len();
            taken.clear();
            taken.resize(roles * self.n, 0u64);
            for &(_, p) in column {
                for i in SIDE.iter().map(|&d| p.at.0.wrapping_add(d)).chain([p.at.0]) {
                    for &(s, x) in glue.at(i) {
                        let dx = x - p.at.1 + NEAR as i32 / 2;
                        if dx >= 0 && dx < NEAR as i32 {
                            let k = (s as usize * 2 + usize::from(i != p.at.0)) * NEAR + dx as usize;
                            self.tables.rides[p.spot].iter().enumerate().for_each(|(j, r)| taken[j * self.n + s as usize] |= r[k]);
                        }
                    }
                }
            }
            for (k, &ticks) in taken.iter().enumerate() {
                let mut ticks = ticks;
                while ticks != 0 {
                    ride[k % self.n * c + ticks.trailing_zeros() as usize] += 1;
                    ticks &= ticks - 1;
                }
            }
        }
        let mut own: Vec<usize> = state.glue.iter().zip(&self.plan.extra).map(|(glue, extra)| glue.len() + extra).collect();
        (0..self.n).for_each(|s| own[s] += self.ghosts(state, s).len());
        state.sources.iter().flatten().for_each(|s| own[s.segment] += 1);
        (own, ride)
    }

    /// The most pistons that segment s carries at any tick.
    fn riders(&self, ride: &[u8], s: usize) -> usize {
        let c = self.plan.world.c as usize;
        *ride[s * c..(s + 1) * c].iter().max().unwrap() as usize
    }

    /// The ticks at which segment s carries a piston that has these blocks.
    fn ticks<'b>(role: &[u64], s: usize, near: impl Iterator<Item = &'b Near>) -> u64 {
        near.filter(|n| n.segment == s).fold(0, |ticks, n| {
            let dx = n.dx + NEAR as i32 / 2;
            ticks | if (0..NEAR as i32).contains(&dx) { role[(s * 2 + n.side as usize) * NEAR + dx as usize] } else { 0 }
        })
    }

    /// What a piston costs as a rider, with each set of glue that can carry it.
    fn riding(&self, spot: usize, (own, ride): &(Vec<usize>, Vec<u8>)) -> Vec<f64> {
        let c = self.plan.world.c as usize;
        let want = &self.plan.spots[spot];
        let contact = Near { segment: self.plan.world.pistons[spot].victim, side: false, dx: want.contact };
        want.covers.iter().map(|set| {
            let mut with = ride.clone();
            for role in &self.tables.rides[spot] {
                for s in 0..self.n {
                    let ticks = Self::ticks(role, s, set.iter().chain([&contact]));
                    (0..c).for_each(|t| with[s * c + t] += (ticks >> t & 1) as u8);
                }
            }
            (0..self.n).map(|s| self.price.0[own[s] + self.riders(&with, s)] - self.price.0[own[s] + self.riders(ride, s)]).sum()
        }).collect()
    }

    fn energy(&self, loads: &[usize]) -> f64 {
        self.price.all(loads)
    }

    /// Fills `out` for segment s, for the kinds that it wants. `all`: where the flyer is. `free`: where its glue, any block, still and pulsing power may be.
    fn costs(&self, state: &State, s: usize, area: &Area, all: &Area, free: [&[u64]; 4], want: [bool; KINDS], deep: u8, out: &mut Costs) {
        out.want = want;
        out.want[GLUE] = true;
        // With so many new blocks it can only be in these lanes.
        let ghosts = self.ghosts(state, s);
        let there = [&state.glue[s][..], &ghosts].concat();
        let within = |blocks: u8| {
            let mut near = area.clone();
            near.close(&there, blocks as usize, LONG);
            near
        };
        let mut near = within(0);
        within(deep + 1).lanes(|i| out.used.push(i));
        let [free, solid, still, pulse] = free;
        let mut front = Board::new(all);
        state.glue[s].iter().for_each(|&(i, x)| front[i] |= bit(x));
        let mut cost = 0;
        if state.glue[s].is_empty() {
            area.lanes(|i| front[i] = free[i]);
            cost = 1;
        }
        for &(i, x) in &state.glue[s] {
            out.reach[GLUE].set(i, bit(x), 0);
            out.glue[i] |= bit(x);
            out.used.push(i);
        }
        for &(i, x) in &ghosts {
            front[i] |= bit(x);
            out.glue[i] |= bit(x) & free[i];
            out.used.push(i);
        }
        let mut seen = front.clone();
        let mut hung = Board::new(all);
        let mut next = Board::new(all);
        let mut any = true;
        while cost <= deep && any {
            near.lanes(|i| {
                out.reach[GLUE].set(i, front[i], cost);
                out.glue[i] |= if ghosts.is_empty() || cost > 0 { front[i] } else { 0 };
            });
            if cost == deep {
                break;
            }
            near.lanes(|i| {
                if want[PULSE] {
                    out.reach[PULSE].set(i, front[i] & pulse[i], cost + 1);
                }
                if want[ROD] {
                    out.reach[ROD].set(i, front[i] & still[i], cost + 1);
                }
            });
            near = within(cost + 1);
            any = false;
            spread(&front, &near, |i, cells| {
                next[i] = cells & free[i] & !seen[i];
                any |= next[i] != 0;
                let solid = cells & solid[i] & !hung[i];
                if want[OBSERVER] {
                    out.reach[OBSERVER].set(i, solid, cost + 1);
                }
                if want[BLOCK] {
                    out.reach[BLOCK].set(i, solid & still[i], cost + 1);
                }
                hung[i] |= solid;
            });
            near.lanes(|i| seen[i] |= next[i]);
            std::mem::swap(&mut front, &mut next);
            cost += 1;
        }
        for o in state.sources.iter().flatten().filter(|o| want[BLOCK] && o.segment == s && o.kind == Kind::Redstone) {
            out.reach[BLOCK].set(o.at.0, bit(o.at.1), 0);
            out.used.push(o.at.0);
        }
    }

    /// Joins all pieces of segment s, its power blocks included, each time by the shortest path.
    fn connect(&mut self, state: &mut State, s: usize) -> bool {
        if state.glue[s].is_empty() {
            // So far it is only a power block: start with glue beside that.
            let Some(source) = state.sources.iter().flatten().find(|o| o.segment == s) else { return true };
            let (atoms, mut beside) = (self.atoms(state), around(source.at));
            self.mixer.shuffle(&mut beside);
            if !beside.iter().any(|&at| self.put(state, &atoms, s, at)) {
                return false;
            }
        }
        let mut again = 0;
        'next: loop {
            let glue = &state.glue[s];
            if glue.len() > 128 {
                return false;
            }
            let piece = piece(&neighbours(glue), u128::MAX >> (128 - glue.len()));
            let atoms = self.atoms(state);
            let area = Area::new(&atoms);
            let (mut goal, mut missing) = (Board::new(&area), false);
            for &(i, x) in glue.iter().enumerate().filter(|g| piece >> g.0 & 1 == 0).map(|g| g.1) {
                goal[i] |= bit(x);
                missing = true;
            }
            for source in state.sources.iter().flatten().filter(|o| o.segment == s) {
                if !around(source.at).iter().any(|at| glue.contains(at)) {
                    around(source.at).iter().for_each(|&(i, x)| goal[i] |= bit(x));
                    missing = true;
                }
            }
            if !missing {
                return true;
            }
            let mut free = std::mem::take(&mut self.free);
            self.free(state, &atoms, &[Atom::Glue(s)], &area, &mut free);
            let mut front = Board::new(&area);
            for (k, &(i, x)) in state.glue[s].iter().enumerate() {
                free[i] |= bit(x);
                front[i] |= ((piece >> k & 1) as u64) << x;
            }
            let mut seen = front.clone();
            let mut layers = vec![front];
            let end = loop {
                if layers.len() > DEEP as usize {
                    break None;
                }
                let mut next = Board::new(&area);
                let (mut any, mut hits) = (false, vec![]);
                spread(layers.last().unwrap(), &area, |i, cells| {
                    next[i] = cells & free[i] & !seen[i];
                    any |= next[i] != 0;
                    let mut hit = next[i] & goal[i];
                    while hit != 0 {
                        hits.push((i, hit.trailing_zeros() as i32));
                        hit &= hit - 1;
                    }
                });
                if !hits.is_empty() {
                    break Some(hits[self.mixer.below(hits.len())]);
                }
                if !any {
                    break None;
                }
                area.lanes(|i| seen[i] |= next[i]);
                layers.push(next);
            };
            self.free = free;
            let Some(end) = end else { return false };
            // Walk back; any of the shortest paths will do.
            let (mut at, before) = (end, state.glue[s].len());
            for layer in layers.iter().rev() {
                if !state.glue[s].contains(&at) && !self.put(state, &atoms, s, at) {
                    // Every block could go there, but not all of them together. With what is known now another path may do.
                    state.glue[s].truncate(before);
                    again += 1;
                    if again > AGAIN {
                        return false;
                    }
                    continue 'next;
                }
                let back: Vec<At> = around(at).into_iter().filter(|&(i, x)| layer[i] >> x & 1 == 1).collect();
                at = back[self.mixer.below(back.len())];
            }
        }
    }

    /// Joins the pieces of these segments, and adds the images of everything that is new compared with `before`.
    fn join(&mut self, before: &State, next: &mut State, touched: &[usize]) -> Option<()> {
        if self.loose {
            return self.repeat(before, next);
        }
        touched.iter().all(|&s| self.connect(next, s)).then_some(())?;
        self.repeat(before, next)?;
        let whole = |next: &State, s: usize| {
            let glue = &next.glue[s];
            glue.is_empty() || piece(&neighbours(glue), u128::MAX >> (128 - glue.len())).count_ones() as usize == glue.len()
        };
        // The first glue of a segment that is its own image may lie apart from its image.
        if next.symmetry.is_some() && !touched.iter().all(|&s| whole(next, s)) {
            let half = next.clone();
            touched.iter().all(|&s| self.connect(next, s)).then_some(())?;
            self.repeat(&half, next)?;
        }
        Some(())
    }

    /// The glue of segment s that its pistons and observers need.
    fn needed(&self, state: &State, s: usize) -> Vec<At> {
        let pistons = state.pistons.iter().flat_map(|p| p.needs.iter().filter(|n| n.0 == s).map(|n| n.1));
        pistons.chain(state.sources.iter().flatten().filter(|o| o.segment == s).filter_map(|o| o.through)).collect()
    }

    /// Takes away the glue of segment s and its images that nothing needs.
    fn prune(&mut self, state: &mut State, s: usize) {
        if self.loose {
            for s in state.segments(s) {
                let keep = self.needed(state, s);
                state.glue[s].retain(|at| keep.contains(at));
            }
            return;
        }
        let keep = self.needed(state, s);
        let hung: Vec<At> = state.sources.iter().flatten().filter(|o| o.segment == s).map(|o| o.at).collect();
        let mut glue = std::mem::take(&mut state.glue[s]);
        self.mixer.shuffle(&mut glue);
        let next_to = neighbours(&glue);
        let which = |test: &dyn Fn(&At) -> bool| glue.iter().enumerate().fold(0u128, |set, (i, at)| set | (test(at) as u128) << i);
        let fixed = which(&|at| keep.contains(at));
        let holds: Vec<u128> = hung.iter().map(|&o| around(o)).map(|near| which(&|at| near.contains(at))).collect();
        // Blocks that are images of each other go together.
        let together: Vec<u128> = glue.iter().enumerate().map(|(i, &at)| 1 << i | if state.symmetry.is_none() { 0 } else {
            let images = state.blocks(s, at);
            if images.len() == 1 { 0 } else { which(&|&at| images.contains(&(s, at))) }
        }).collect();
        let mut there = which(&|_| true);
        loop {
            let before = there;
            for i in (0..glue.len()).filter(|&i| together[i] & fixed == 0) {
                let rest = there & !together[i];
                if rest != there && holds.iter().all(|h| h & there == 0 || h & rest != 0)
                    && ((next_to[i] & rest).count_ones() < 2 && together[i] == 1 << i || piece(&next_to, rest) == rest) {
                    there = rest;
                }
            }
            if there == before {
                break;
            }
        }
        let mut i = 0;
        glue.retain(|_| {
            i += 1;
            there >> (i - 1) & 1 == 1
        });
        for &other in &state.segments(s)[1..] {
            state.glue[other].clear();
        }
        for (to, at) in glue.iter().flat_map(|&at| state.blocks(s, at)).filter(|b| b.0 != s).collect::<Vec<_>>() {
            if !state.glue[to].contains(&at) {
                state.glue[to].push(at);
            }
        }
        state.glue[s] = glue;
    }

    /// Takes pistons out, with the glue and power that only they need. False if two materials are not enough for what is left: only a new
    /// choice can do that.
    fn remove(&mut self, state: &mut State, gone: impl Fn(&Placed) -> bool) -> bool {
        let mut touched: Segments = 0;
        state.pistons.retain(|p| {
            let gone = gone(p);
            if gone {
                p.needs.iter().for_each(|n| touched |= 1 << n.0);
            }
            !gone
        });
        for i in 0..state.sources.len() {
            if !state.pistons.iter().any(|p| p.source == i || p.plate.contains(&i)) {
                touched |= state.sources[i].take().map_or(0, |o| 1 << o.segment);
            }
        }
        for s in (0..self.n).filter(|&s| touched >> s & 1 == 1 && state.leads(s)).collect::<Vec<_>>() {
            self.prune(state, s);
        }
        self.untie(state)
    }

    /// Puts a piston where it costs least: tries the `tries` places that look cheapest. Nothing if the energy would get above `most`.
    fn insert(&mut self, state: &State, job: Job, tries: usize, most: f64) -> Option<State> {
        self.steps += 1;
        self.full = false;
        self.insert_near(state, job, tries, SHORT, most).or_else(|| if self.full { None } else { self.insert_near(state, job, tries, DEEP, most) })
    }

    /// The same, with no new glue further than `deep` from what is there.
    fn insert_near(&mut self, state: &State, job: Job, tries: usize, deep: u8, most: f64) -> Option<State> {
        let (plan, prices) = (self.plan, self.price.clone());
        let atoms = self.atoms(state);
        let all = Area::new(&atoms);
        let mut area = all.clone();
        let group = &plan.groups[job.0];
        let column = self.column(state, job);
        let options = self.spots(state, job, column);
        let weights = self.weights(state);
        let loads = self.heavy(&weights);
        let before = self.energy(&loads);
        let room = (most - before) / state.order() as f64;
        // So many blocks of a segment still fit in the energy that is left.
        let limit = deep;
        let deep: Vec<u8> = (0..self.n).map(|s| (1..=limit).take_while(|&c| prices.extra(&loads, s, c) <= room).count() as u8).collect();
        self.full |= deep.iter().any(|&d| d < limit);
        // It touches both segments, so it is close to the glue that they have.
        let far = options.iter().map(|&s| plan.spots[s].far()).max()?;
        let there: Vec<Vec<At>> = (0..self.n).map(|s| [&state.glue[s][..], &self.ghosts(state, s)].concat()).collect();
        let close = |area: &mut Area, s: usize| area.close(&there[s], deep[s] as usize + 2, deep[s] as usize + far);
        if !close(&mut area, group.victim) {
            return None;
        }
        let source = plan.spots[*options.first()?].source;
        if options.iter().all(|&s| plan.spots[s].source == source) {
            if !close(&mut area, source) {
                return None;
            }
        }
        // What the spots ask of every segment.
        let mut wants = vec![[false; KINDS]; self.n];
        for &spot in &options {
            let want = &plan.spots[spot];
            wants[plan.world.pistons[spot].victim] = [true, want.plate > 0, false, false, false];
            want.covers.iter().flatten().for_each(|n| wants[n.segment][GLUE] = true);
        }
        for f in options.iter().flat_map(|&spot| &plan.spots[spot].feeds) {
            wants[f.near.segment][f.kind()] = true;
        }
        // All places where its pistons and the blocks around them may be.
        let mut news: Vec<Atom> = options.iter().map(|&s| Atom::Piston(s)).collect();
        let wanted: Vec<usize> = (0..self.n).filter(|&s| wants[s].contains(&true) && close(&mut area.clone(), s)).collect();
        for &s in &wanted {
            let want = |of: &[usize]| of.iter().any(|&k| wants[s][k]);
            news.push(Atom::Glue(s));
            news.extend(want(&[BLOCK, OBSERVER]).then_some(Atom::Solid(s)));
            news.extend(want(&[BLOCK, ROD]).then_some(Atom::Power(s, On::Still)));
            news.extend(want(&[PULSE]).then_some(Atom::Power(s, On::Pulse)));
        }
        let mut boards = std::mem::take(&mut self.free);
        self.free(state, &atoms, &news, &area, &mut boards);
        let free: Vec<&[u64]> = boards.chunks(LANES).collect();
        let mut costs = std::mem::take(&mut self.costs);
        costs.iter_mut().for_each(|c| c.clear(&all.rows()));
        for &s in &wanted {
            let free = [Atom::Glue(s), Atom::Solid(s), Atom::Power(s, On::Still), Atom::Power(s, On::Pulse)]
                .map(|atom| news.iter().position(|&new| new == atom).map_or(&NONE[..], |i| free[i]));
            self.costs(state, s, &area, &all, free, wants[s], deep[s], &mut costs[s]);
        }
        // Of a column the first piston pays for all.
        let riding: Vec<Vec<f64>> = options.iter().map(|&s| if column.is_some() { vec![0.0; plan.spots[s].covers.len()] } else { self.riding(s, &weights) }).collect();
        let near = |at: At, n: Near, what: usize| -> f64 {
            let reach = &costs[n.segment].reach[what];
            let c = if n.side {
                SIDE.iter().map(|&d| reach.at((at.0.wrapping_add(d), at.1 + n.dx))).min().unwrap()
            } else {
                reach.at((at.0, at.1 + n.dx))
            };
            prices.extra(&loads, n.segment, c)
        };
        let mut best: Vec<(f64, usize, At)> = vec![];
        for (o, &spot) in options.iter().enumerate() {
            let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
            let contact = Near { segment: victim, side: false, dx: want.contact + want.plate };
            let face = plan.world.pistons[spot].face;
            let free = free[o];
            let powered = self.powered(&atoms, spot, &all);
            let mut noise = Mixer(self.mixer.below(1 << 30) as u64);
            // Where the glue that a piston at any x of lane i needs can be.
            let there = |i: usize, n: &Near| {
                let glue = &costs[n.segment].glue;
                let cells = if n.side { SIDE.iter().fold(0, |set, &d| set | glue[i.wrapping_add(d)]) } else { glue[i] };
                if n.dx < 0 { cells << -n.dx } else { cells >> n.dx }
            };
            area.lanes(|i| {
                let mut places = free[i] & there(i, &contact);
                if places != 0 {
                    places &= want.covers.iter().fold(0, |any, set| any | set.iter().fold(u64::MAX, |all, n| all & there(i, n)));
                }
                if atoms.is_empty() {
                    places &= if i == SIZE / 2 * SIZE + SIZE / 2 { bit(LONG as i32 / 2) } else { 0 };
                }
                while places != 0 {
                    let at = (i, places.trailing_zeros() as i32);
                    places &= places - 1;
                    let limit = if best.len() == tries { best[tries - 1].0 } else { f64::MAX };
                    let mut cost = near(at, contact, GLUE);
                    for k in 0..want.plate {
                        let block = costs[victim].at(BLOCK, (i, at.1 + want.contact + k));
                        // In a longer row the first ones hang on the last.
                        cost += if block == 0 { 0.0 } else if block == FAR && want.plate == 1 { f64::INFINITY } else { prices.extra(&loads, victim, 1) };
                    }
                    if cost >= limit {
                        continue;
                    }
                    cost += want.covers.iter().zip(&riding[o]).map(|(set, ride)| ride + set.iter().map(|&n| near(at, n, GLUE)).sum::<f64>())
                        .fold(f64::INFINITY, f64::min);
                    if cost >= limit {
                        continue;
                    }
                    if powered[i] >> at.1 & 1 == 0 {
                        cost += want.feeds.iter().map(|f| {
                            let c = &costs[f.near.segment];
                            if !f.direct {
                                return near(at, f.near, f.kind());
                            }
                            let c = behind(at, f.near.dx, face).map(|(_, p)| c.at(OBSERVER, p)).min().unwrap();
                            prices.extra(&loads, f.near.segment, c)
                        }).fold(f64::INFINITY, f64::min);
                    }
                    if cost > room {
                        self.full = true;
                        continue;
                    }
                    cost *= 1.0 + noise.below(64) as f64 / 256.0;
                    if cost < limit && self.repeats(state, job, spot, at) {
                        let place = best.partition_point(|b| b.0 <= cost);
                        best.insert(place, (cost, o, at));
                        best.truncate(tries);
                    }
                }
            });
        }
        self.free = boards;
        let looked = best.len();
        let mut found: Option<(f64, State)> = None;
        for (cost, o, at) in best {
            if found.as_ref().is_some_and(|f| f.0 - before <= cost * state.order() as f64) {
                break; // it cannot get better
            }
            if let Some(next) = self.place(state, job, options[o], at, &costs, &loads, &riding[o]) {
                let energy = self.energy(&self.loads(&next));
                self.full |= energy > most;
                if energy <= most && found.as_ref().is_none_or(|f| energy < f.0) {
                    found = Some((energy, next));
                }
            }
        }
        self.costs = costs;
        if found.is_none() && std::env::var("WHY").is_ok() {
            eprintln!("{} pistons placed, cannot place {job:?}, {} candidates, {}", state.pistons.len(), looked, self.why);
        }
        found.map(|f| f.1)
    }

    /// The column of a piston, if another one of it is there.
    fn column(&self, state: &State, job: Job) -> Option<usize> {
        state.pistons.iter().find(|p| (p.job.0, p.job.1) == (job.0, job.1)).map(|p| self.plan.world.pistons[p.spot].column)
    }

    /// The spots that a piston can have with what is known about the materials. Pistons of one column have the same roles.
    fn spots(&self, state: &State, job: Job, column: Option<usize>) -> Vec<usize> {
        let plan = self.plan;
        let fits = |s: &usize| plan.suits(*s, &state.ties.same) && state.symmetry.as_ref().is_none_or(|y| y.has(*s)) && column.is_none_or(|c| plan.world.pistons[*s].column == c);
        plan.groups[job.0].sets[&job.1].iter().copied().filter(fits).collect()
    }

    /// Where the sources that are there would fire a piston.
    fn powered(&self, atoms: &[(Atom, At)], spot: usize, all: &Area) -> Board {
        let mut out = Board::new(all);
        for feed in &self.plan.spots[spot].feeds {
            for &(_, (i, x)) in atoms.iter().filter(|a| a.0 == feed.atom()) {
                let b = bit(x - feed.near.dx);
                if feed.near.side { SIDE.iter().for_each(|&d| out[i.wrapping_add(d)] |= b) } else { out[i] |= b }
            }
        }
        out
    }

    /// Puts a piston in this very place, with the cheapest glue and power around it.
    fn place(&mut self, state: &State, job: Job, spot: usize, at: At, costs: &[Costs], loads: &[usize], riding: &[f64]) -> Option<State> {
        let (plan, prices) = (self.plan, self.price.clone());
        let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
        let mut next = state.clone();
        let places = |n: &Near| places(at, n);
        next.orbits += 1;
        next.pistons.push(Placed { job, orbit: next.orbits, spot, at, needs: Few([(0, (0, 0)); 4], 0), source: usize::MAX, plate: Few([0; 3], 0) });
        for k in 0..want.plate {
            let block = Source { segment: victim, kind: Kind::Redstone, at: (at.0, at.1 + want.contact + k), through: None };
            let there = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.at == block.at));
            let i = match there {
                Some(i) => i,
                None => {
                    let block = self.source(&mut next, block)?;
                    Self::add(&mut next, block)
                }
            };
            next.pistons.last_mut().unwrap().plate.push(i);
        }
        // Glue around it: the cheapest sets first.
        let mut covers: Vec<(f64, &Vec<Near>)> = want.covers.iter().zip(riding).map(|(set, ride)| {
            let cost: f64 = set.iter().map(|n| {
                let c = places(n).into_iter().map(|p| costs[n.segment].at(GLUE, p)).min().unwrap();
                prices.extra(loads, n.segment, c)
            }).sum::<f64>() + ride;
            (cost * (1.0 + self.mixer.below(16) as f64 / 1024.0), set)
        }).filter(|c| c.0 < f64::INFINITY).collect();
        covers.sort_by(|a, b| a.0.total_cmp(&b.0));
        let front = Near { segment: victim, side: false, dx: want.contact + want.plate };
        let power = self.options(spot, at, costs, loads);
        self.why = "glue";
        let (mut next, mut touched) = (0..ATTEMPTS).find_map(|k| {
            let (_, set) = covers.get(k / 2 % covers.len().max(1))?;
            let mut next = next.clone();
            let mut atoms = self.atoms(&next);
            let mut touched = vec![];
            for n in [&front].into_iter().chain(*set) {
                // Every block on the cheapest side that still has room.
                let s = n.segment;
                let mut sides: Vec<_> = places(n).into_iter().map(|p| (costs[s].at(GLUE, p), self.mixer.below(16), p)).collect();
                sides.sort();
                let &(_, _, p) = sides.iter().find(|&&(c, _, p)| next.glue[s].contains(&p) || (c != FAR && self.put(&mut next, &atoms, s, p)))?;
                atoms.push((Atom::Glue(s), p));
                touched.push(s);
                next.pistons.last_mut().unwrap().needs.push((s, p));
            }
            // Power: from what is there, else from the cheapest new source.
            let have = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| Self::source_atoms(o).any(|a| want.fed(at, a))));
            let source = match have {
                Some(i) => i,
                None => {
                    self.why = "source";
                    let source = power.iter().take(6).find_map(|o| self.source(&mut next, o.2.clone()))?;
                    touched.push(source.segment);
                    Self::add(&mut next, source)
                }
            };
            next.pistons.last_mut().unwrap().source = source;
            Some((next, touched))
        })?;
        touched.sort();
        touched.dedup();
        self.mixer.shuffle(&mut touched);
        self.why = "connect";
        self.join(state, &mut next, &touched)?;
        let mut touched: Vec<usize> = touched.iter().map(|&s| *next.segments(s).iter().min().unwrap()).collect();
        touched.sort();
        touched.dedup();
        touched.iter().for_each(|&s| self.prune(&mut next, s));
        Some(next)
    }

    /// New sources that would fire a piston in this place, the cheapest first.
    fn options(&mut self, spot: usize, at: At, costs: &[Costs], loads: &[usize]) -> Vec<(f64, usize, Source)> {
        let (plan, prices) = (self.plan, self.price.clone());
        let mut options: Vec<(f64, usize, Source)> = vec![];
        for f in &plan.spots[spot].feeds {
            let s = f.near.segment;
            let mut option = |c: u8, kind, at, through| if c != FAR {
                options.push((prices.extra(loads, s, c), self.mixer.below(1 << 20), Source { segment: s, kind, at, through }));
            };
            if f.direct {
                behind(at, f.near.dx, plan.world.pistons[spot].face).for_each(|(d, p)| option(costs[s].at(OBSERVER, p), Kind::Observer(d), p, None));
                continue;
            }
            for p in places(at, &f.near) {
                match (f.on, f.glue) {
                    (On::Still, false) => option(costs[s].at(BLOCK, p), Kind::Redstone, p, None),
                    (On::Still, true) => option(costs[s].at(ROD, p), Kind::Rod(0), p, Some(p)),
                    (On::Pulse, _) => option(costs[s].at(PULSE, p), Kind::Observer(0), p, Some(p)),
                }
            }
        }
        options.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        options
    }

    fn add(state: &mut State, source: Source) -> usize {
        let slot = state.sources.iter().position(Option::is_none).unwrap_or(state.sources.len());
        if slot == state.sources.len() {
            state.sources.push(None);
        }
        state.sources[slot] = Some(source);
        slot
    }

    /// Checks that a source may be where it is; an observer also gets its glue and a place behind that.
    fn source(&mut self, state: &mut State, mut source: Source) -> Option<Source> {
        let (s, atoms) = (source.segment, self.atoms(state));
        let Some(glue) = source.through else {
            return Self::source_atoms(&source).all(|(a, at)| self.allowed(state, &atoms, a, at)).then_some(source);
        };
        let new = !state.glue[s].contains(&glue);
        let still = matches!(source.kind, Kind::Rod(_));
        let touched = if new { self.room(state, &atoms, Atom::Glue(s), glue)? } else { 0 };
        self.allowed(state, &atoms, Atom::Power(s, if still { On::Still } else { On::Pulse }), glue).then_some(())?;
        let mut faces: Vec<u8> = (0..6).collect();
        self.mixer.shuffle(&mut faces);
        let face = faces.into_iter().find(|&d| {
            let at = beyond(glue, d);
            self.allowed(state, &atoms, Atom::Solid(s), at) && (!still || self.allowed(state, &atoms, Atom::Power(s, On::Still), at))
        })?;
        (source.at, source.kind) = (beyond(glue, face), if still { Kind::Rod(face ^ 1) } else { Kind::Observer(face ^ 1) });
        if new {
            Self::paste(state, s, glue, touched);
        }
        Some(source)
    }

    /// The moves of a group that are left after these shares, in all and per arrow. None if they do not go together.
    fn left(group: &Group, choice: &[Share]) -> Option<(u64, Vec<u32>)> {
        let (mut left, mut counts) = (group.moves, group.counts.clone());
        for &(arrow, set) in choice {
            if set & !left != 0 || set.count_ones() > counts[arrow] {
                return None;
            }
            left &= !set;
            counts[arrow] -= set.count_ones();
        }
        Some((left, counts))
    }

    /// Completes the choice for a group and its images at random, with what the materials allow. Returns the pistons
    /// to place.
    fn share(&mut self, state: &mut State, group: usize) -> Option<Vec<Job>> {
        let (plan, g) = (self.plan, &self.plan.groups[group]);
        let mut jobs = vec![];
        let wish = if self.alike { self.wish(state, group) } else { vec![] };
        loop {
            let (left, counts) = Self::left(g, &state.choice[group])?;
            if left == 0 {
                return Some(jobs);
            }
            let same = Some(&state.ties.same[..]);
            let mut options: Vec<Vec<(usize, Share)>> = plan.next(g, left, &counts, same).filter_map(|(share, ..)| {
                let images = state.shares(group, share);
                let here: Vec<Share> = images.iter().filter(|i| i.0 == group).map(|i| i.1).collect();
                let (left, counts) = Self::left(g, &[&state.choice[group], &here[..]].concat())?;
                plan.covers(g, left, &counts, same).then_some(images)
            }).collect();
            if options.is_empty() {
                return None;
            }
            if options.iter().any(|images| wish.contains(&images[0].1)) {
                options.retain(|images| wish.contains(&images[0].1));
            }
            let images = options.swap_remove(self.mixer.below(options.len()));
            jobs.extend((0..images[0].1.1.count_ones() as usize).map(|i| (group, images[0].1, i)));
            for (group, share) in images {
                if let Some(&source) = self.tables.apart[group].get(&share) {
                    state.ties.tie(plan.groups[group].victim, 1 << source).then_some(())?;
                }
                state.choice[group].push(share);
            }
        }
    }

    /// A flyer without blocks yet.
    fn empty(&self, symmetry: Option<Arc<Symmetry>>) -> State {
        let choice = vec![vec![]; self.plan.groups.len()];
        State { ties: self.ties(&choice).expect("the plan has materials"), choice, glue: vec![vec![]; self.n], sources: vec![], pistons: vec![], orbits: 0, symmetry, middle: (0, 0) }
    }

    fn start(&mut self, tries: usize) -> Option<State> {
        let plan = self.plan;
        let symmetry = if self.symmetric { (0..100).find_map(|_| Symmetry::random(plan, &mut self.mixer)).map(Arc::new) } else { None };
        let mut state = self.empty(symmetry);
        state.around((SIZE as i32 / 2, SIZE as i32 / 2), &mut self.mixer);
        let mut todo = vec![];
        for g in 0..plan.groups.len() {
            todo.extend(self.share(&mut state, g)?);
        }
        self.mixer.shuffle(&mut todo);
        self.finish(state, todo, tries)
    }

    /// Places the pistons that are still to do.
    fn finish(&mut self, mut state: State, mut todo: Vec<Job>, tries: usize) -> Option<State> {
        let plan = self.plan;
        let mut failed = 0;
        while !todo.is_empty() {
            // First what hangs on segments that are there.
            let there = |s: usize| !state.glue[s].is_empty();
            let sources = |job: &Job| plan.groups[job.0].sets[&job.1].iter().map(|&s| plan.spots[s].source);
            let near = |job: &Job| there(plan.groups[job.0].victim) as usize + sources(job).any(there) as usize;
            let i = (0..todo.len()).max_by_key(|&i| near(&todo[i]))?;
            let job = todo.swap_remove(i);
            self.centre(&mut state);
            if let Some(next) = self.insert(&state, job, tries, f64::INFINITY) {
                state = next;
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
            let mut close: Vec<&Placed> = state.pistons.iter().filter(|p| {
                [plan.spots[p.spot].source, plan.world.pistons[p.spot].victim].iter().any(|s| ends.contains(s))
            }).collect();
            self.mixer.shuffle(&mut close);
            let close = Self::some(close.into_iter(), 1 + self.mixer.below(3));
            self.remove(&mut state, |p| close.iter().any(|c| c.0 == p.orbit));
            todo.push(job);
            todo.extend(close.into_iter().map(|c| c.1));
        }
        Some(state)
    }

    /// The first `count` of these pistons that are not images of each other: the orbit and the job of each.
    fn some<'b>(pistons: impl Iterator<Item = &'b Placed>, count: usize) -> Vec<(usize, Job)> {
        let mut out: Vec<(usize, Job)> = vec![];
        for p in pistons {
            if out.len() < count && out.iter().all(|o| o.0 != p.orbit) {
                out.push((p.orbit, p.job));
            }
        }
        out
    }

    /// Moves everything to the middle of the board.
    fn centre(&self, state: &mut State) {
        let atoms = self.atoms(state);
        if atoms.is_empty() {
            return;
        }
        let middle = |of: &dyn Fn(At) -> i32| {
            let (low, high) = atoms.iter().map(|a| of(a.1)).fold((i32::MAX, 0), |r, v| (r.0.min(v), r.1.max(v)));
            (low + high + 1) / 2 // so that nothing gets to the outer lanes
        };
        let half = SIZE as i32 / 2;
        let (y, z, x) = (half - middle(&|a| lane(a.0).0), half - middle(&|a| lane(a.0).1), LONG as i32 / 2 - middle(&|a| a.1));
        let by = (y * SIZE as i32 + z) as usize;
        state.slide((y, z));
        let shift = |at: &mut At| *at = (at.0.wrapping_add(by), at.1 + x);
        state.glue.iter_mut().flatten().for_each(shift);
        for p in &mut state.pistons {
            shift(&mut p.at);
            p.needs.0.iter_mut().for_each(|n| shift(&mut n.1));
        }
        for source in state.sources.iter_mut().flatten() {
            shift(&mut source.at);
            source.through.iter_mut().for_each(shift);
        }
    }

    /// A place in the flyer, mostly near one of the heavy segments.
    fn somewhere(&mut self, state: &State) -> At {
        let loads = self.loads(state);
        let mut left = self.energy(&loads) * self.mixer.below(1 << 20) as f64 / f64::from(1 << 20);
        let heavy = (0..self.n).find(|&s| { left -= self.price.0[loads[s]]; left < 0.0 }).unwrap_or(0);
        let own: Vec<&Placed> = state.pistons.iter().filter(|p| self.plan.world.pistons[p.spot].victim == heavy || p.needs.iter().any(|n| n.0 == heavy)).collect();
        let mut any = || if own.is_empty() { state.pistons[self.mixer.below(state.pistons.len())].at } else { own[self.mixer.below(own.len())].at };
        (any().0, any().1)
    }

    /// The pistons, those closest to a place first.
    fn near<'b>(&mut self, state: &'b State, (i, x): At) -> Vec<&'b Placed> {
        let (y, z) = lane(i);
        let mut near: Vec<(i32, &Placed)> = state.pistons.iter().map(|p| {
            let to = lane(p.at.0);
            ((to.0 - y).abs() + (to.1 - z).abs() + (p.at.1 - x).abs() + self.mixer.below(3) as i32, p)
        }).collect();
        near.sort_by_key(|n| (n.0, n.1.job));
        near.into_iter().map(|n| n.1).collect()
    }

    /// Lets one of the squeezers change the flyer near a place.
    fn change(&mut self, state: &State, at: At, most: f64) -> Option<State> {
        let mut turn = self.mixer.below(self.mix.iter().sum());
        let which = self.mix.iter().position(|&turns| {
            let own = turn < turns;
            turn = turn.wrapping_sub(turns);
            own
        })?;
        self.used = which;
        SQUEEZERS[which].2(self, state, at, most)
    }

    /// One of the pistons closest to a place.
    fn close<'b>(&mut self, state: &'b State, at: At) -> &'b Placed {
        let near = self.near(state, at);
        near[self.mixer.below(near.len().min(6))]
    }

    /// Puts these pistons in, in any order.
    fn insert_all(&mut self, mut state: State, mut jobs: Vec<Job>, most: f64) -> Option<State> {
        self.mixer.shuffle(&mut jobs);
        for job in jobs {
            state = self.insert(&state, job, 4, most)?;
        }
        Some(state)
    }

    /// Takes some neighbouring pistons out and puts them back.
    fn replace(&mut self, state: &State, mut at: At, most: f64) -> Option<State> {
        if self.mixer.below(2) == 0 {
            at = self.close(state, at).at;
        }
        let gone = Self::some(self.near(state, at).into_iter(), 1 + self.mixer.below(6));
        let mut next = state.clone();
        self.remove(&mut next, |p| gone.iter().any(|g| g.0 == p.orbit));
        self.insert_all(next, gone.into_iter().map(|g| g.1).collect(), most)
    }

    /// Shares out some of the moves of a segment another way.
    fn reshare(&mut self, state: &State, at: At, most: f64) -> Option<State> {
        let g = self.close(state, at).job.0;
        let mut gone = state.choice[g].clone();
        self.mixer.shuffle(&mut gone);
        gone.truncate(1 + self.mixer.below(gone.len()));
        let gone: Vec<(usize, Share)> = gone.into_iter().flat_map(|share| state.shares(g, share)).collect();
        let mut next = state.clone();
        next.choice.iter_mut().enumerate().for_each(|(g, shares)| shares.retain(|&share| !gone.contains(&(g, share))));
        self.remove(&mut next, |p| gone.contains(&(p.job.0, p.job.1)));
        let jobs = self.share(&mut next, g)?;
        self.insert_all(next, jobs, most)
    }

    /// The same pistons, other glue between them.
    fn reglue(&mut self, state: &State, at: At, most: f64) -> Option<State> {
        if self.loose {
            return self.replace(state, at, most);
        }
        self.steps += 1;
        let close = self.close(state, at);
        let s = if self.mixer.below(2) == 0 { close.needs.last().unwrap().0 } else { self.plan.world.pistons[close.spot].victim };
        let mut next = state.clone();
        for s in state.segments(s) {
            let keep = self.needed(&next, s);
            next.glue[s].retain(|at| keep.contains(at));
        }
        let bare = next.clone();
        self.join(&bare, &mut next, &[s])?;
        let s = *next.segments(s).iter().min().unwrap();
        self.prune(&mut next, s);
        Some(next)
    }

    fn layout(&self, state: &State) -> Layout {
        let mut world = self.plan.world.clone();
        world.slime = self.materials(state);
        world.pistons = state.pistons.iter().map(|p| self.plan.world.pistons[p.spot].clone()).collect();
        let mut cells: Vec<Cell> = state.glue.iter().enumerate()
            .flat_map(|(segment, glue)| glue.iter().map(move |&(i, x)| Cell { segment, kind: Kind::Glue, lane: lane(i), x })).collect();
        cells.extend(state.sources.iter().flatten().map(|o| Cell { segment: o.segment, kind: o.kind, lane: lane(o.at.0), x: o.at.1 }));
        let mut layout = Layout { world, cells, pistons: state.pistons.iter().map(|p| (lane(p.at.0), p.at.1)).collect() };
        layout.carriers();
        layout
    }
}

/// Loads, the heaviest first.
fn ranked(loads: &[usize]) -> Vec<usize> {
    let mut list = loads.to_vec();
    list.sort_by(|a, b| b.cmp(a));
    list
}

/// A PL with fractions: it counts the lighter segments a little.
pub fn weight(loads: &[usize]) -> f64 {
    loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum::<f64>().log(1.6)
}

/// Steps that take a bit less than a second.
pub fn usual_steps(plan: &Plan) -> usize {
    let pistons: usize = plan.groups.iter().map(|g| g.moves.count_ones() as usize).sum();
    4_000_000 / (40 + pistons)
}

/// Changes a flyer near a place to make it lighter. Nothing if that does not work out, or if the energy would get above the last number.
type Squeezer = fn(&mut Builder, &State, At, f64) -> Option<State>;
/// All squeezers: the name, how many of the turns it gets, and what it does.
const SQUEEZERS: [(&str, usize, Squeezer); 3] = [
    ("replace", 49, |b, state, at, most| b.replace(state, at, most)),
    ("share", 7, |b, state, at, most| b.reshare(state, at, most)),
    ("glue", 8, |b, state, at, most| b.reglue(state, at, most)),
];

/// How many builders work together, each with its own random numbers.
const BUILDERS: usize = 8;
const ROUNDS: usize = 8;
/// Flyers with so many segments start from a layout of points, and are loose in the first round.
const MANY: usize = 10;
/// Such a build gets at least this part of the usual steps: the layout would take most of the time of a smaller one.
const LEAST: f64 = 1.0 / 2.0;
/// So many layouts are tried: some are too full to connect.
const PLANS: usize = 4;
/// How fast the price of a segment grows per block, in the first and in the last round.
const GROWTH: (f64, f64) = (1.4, 1.6);
/// Placements that a builder of a team does before the others get to see them.
const TURN: usize = 5;

/// The lightest layout found in about `steps` placements. After every round the worst flyers are replaced by the
/// best ones. With a `known` layout it starts from what that has of this plan: the segments that move the same.
pub fn build(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>) -> Option<Layout> {
    build_with(plan, steps, seed, known, &SQUEEZERS.map(|s| s.1), BUILDERS, None)
}

/// How light a flyer is, lower is lighter: the PL, and after the point how heavy its segments are together.
pub fn score(loads: &[usize]) -> f64 {
    let most = loads.iter().copied().max().unwrap_or(0);
    most as f64 + loads.iter().map(|&l| 1.6f64.powi(l as i32 - most as i32)).sum::<f64>() / 1e3
}

/// When a search stops and how it goes on, as the page does it too (maker.js): pairs of builds, one anew and one from the lightest flyer,
/// every pair with twice the steps of the one before, until all of it took `patience` times what it took to get to the lowest PL.
pub struct Search {
    pub patience: f64,
    /// It never stops before so much work, as a part of the usual steps.
    pub least: f64,
    /// Steps of the first builds, as a part of the usual ones.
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
        let mut part = self.first;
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
            let from = if k % 2 == 1 { best.as_ref().map(|b| &b.1.layout) } else { None }.or(known.filter(|_| best.is_none()));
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
fn build_with(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, mix: &[usize], count: usize, watch: Option<Watch>) -> Option<Layout> {
    let known = known.and_then(|layout| known::fit(plan, layout));
    crew::threads(count, async |crew| work(plan, steps, seed, known.as_ref(), mix, &crew, watch).await).swap_remove(0)
}

/// What one builder of a crew does. All of them find the same layout in the end.
pub async fn build_in(crew: &Crew<'_>, plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, watch: Watch<'_>) -> Option<Layout> {
    let known = known.and_then(|layout| known::fit(plan, layout));
    work(plan, steps, seed, known.as_ref(), &SQUEEZERS.map(|s| s.1), crew, Some(watch)).await
}

async fn work(plan: &Plan, steps: usize, seed: u64, known: Option<&Layout>, mix: &[usize], crew: &Crew<'_>, watch: Option<Watch<'_>>) -> Option<Layout> {
    let (me, count, segments) = (crew.me, crew.count, plan.world.segments.len());
    // In a large flyer several builders can work at different places: a team has one flyer, and its first builder tells about it.
    let size = (segments / 4).max(1).next_power_of_two().min(4).min(count);
    let team = me / size * size..(me / size + 1) * size;
    let number = seed * count as u64 + me as u64;
    let mut b = Builder::new(plan, plan.tables.get_or_init(|| Tables::new(plan)), mix, number);
    b.watch = watch.filter(|_| me == team.start);
    if known.is_some() {
        // Some go on with a symmetry that the flyer has, others without.
        b.symmetric = segments >= MANY && number % 2 == 0;
    }
    b.points = known.is_none() && segments >= MANY;
    let steps = if b.points { steps.max((usual_steps(plan) as f64 * LEAST) as usize * count / BUILDERS) } else { steps };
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
            found.energy = b.price.all(&b.loads(&found.state));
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
            found = sorted(crew.share(0..count, b.first(steps / count / ROUNDS, None)).await).swap_remove(me / size);
            better(&mut b, &mut found, round).await;
            // Every builder tries to connect one of the loose flyers, and of each the lightest result counts, if there is any.
            let loose: Vec<State> = all(found).await.into_iter().flatten().map(|f| f.best).collect();
            let tight = if loose.is_empty() { None } else { b.tighten(&loose[me % loose.len()]) };
            let tight = crew.share(0..count, tight).await;
            b.loose = false;
            found = sorted(tight.into_iter().skip(me / size).step_by(loose.len().max(1)).filter(|_| me / size < loose.len()).collect()).into_iter().next().flatten();
            found.iter().for_each(|found| b.tell(found));
            any = crew.share(0..count, found.is_some()).await.contains(&true);
            if any {
                break;
            }
            b.symmetric = false;
        }
        if round == 0 && !any {
            b.points = false;
            found = sorted(crew.share(0..count, b.first(steps / count / ROUNDS, known)).await).swap_remove(me / size);
            found.iter().for_each(|found| b.tell(found));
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
    Some(b.layout(&best?.best))
}

/// Changes a flyer until its team has done `steps` placements; the heat says how much heavier it may get on the way.
/// All of them start from the same state, and then everyone puts all changes together, always in the same order. `same`: numbers for that,
/// the same for the whole team.
async fn improve(b: &mut Builder<'_>, found: &mut Found, steps: usize, heat: (f64, f64), crew: &Crew<'_>, team: Range<usize>, mut same: Mixer) {
    let mut done = 0;
    b.centre(&mut found.state);
    while done < steps {
        let (from, heat) = (b.steps, heat.0 + (heat.1 - heat.0) * done as f64 / steps as f64);
        let mut new = b.turn(found, heat);
        // It is long, and nobody changes it.
        new.iter_mut().for_each(|new| new.symmetry = None);
        let news = crew.share(team.clone(), (new, b.steps - from)).await;
        std::mem::swap(&mut b.mixer, &mut same);
        let base = found.state.clone();
        let mut first = true;
        for (new, steps) in news {
            done += steps;
            let Some(new) = new.map(|new| State { symmetry: base.symmetry.clone(), ..new }) else { continue };
            let most = if team.len() > 1 { b.most(found.energy, heat) } else { f64::INFINITY };
            let next = if first { Some(new) } else { b.graft(&found.state, &base, &new) };
            first &= !next.is_some_and(|next| b.accept(found, next, most));
        }
        b.centre(&mut found.state);
        std::mem::swap(&mut b.mixer, &mut same);
    }
}

/// Where a builder is, and the best that it had.
#[derive(Clone)]
struct Found {
    state: State,
    energy: f64,
    best: State,
    rank: Vec<usize>,
}

impl Builder<'_> {
    /// The best of a few starts.
    fn first(&mut self, end: usize, known: Option<&Layout>) -> Option<Found> {
        let mut found: Option<Found> = None;
        for k in 0.. {
            // Not every graph has a symmetry that works.
            self.symmetric &= k < 10;
            if (found.is_some() && (k >= 5 || self.points)) || (found.is_none() && k >= 50 && (known.is_some() || self.steps >= end)) {
                break;
            }
            let state = match known {
                None if self.points && k < 3 => self.planned().and_then(|(state, left)| self.finish(state, left, 3)),
                None => self.start(3),
                Some(layout) => {
                    let Some((state, todo)) = self.read(layout) else { continue };
                    if std::env::var("SHOW").is_ok() {
                        eprintln!("read: loads {:?}, {} pistons missing", self.loads(&state), todo.len());
                    }
                    if self.symmetric && todo.is_empty() { self.again(&state) } else { None }.or_else(|| self.finish(state, todo, 3))
                }
            };
            let Some(state) = state else { continue };
            let loads = self.loads(&state);
            let energy = self.energy(&loads);
            if found.as_ref().is_none_or(|f| energy < f.energy) {
                found = Some(Found { best: state.clone(), state, energy, rank: ranked(&loads) });
            }
        }
        found
    }

    /// Connects the blocks of a loose flyer.
    fn tighten(&mut self, state: &State) -> Option<Found> {
        let state = self.route(state)?;
        let loads = self.loads(&state);
        Some(Found { best: state.clone(), energy: self.energy(&loads), rank: ranked(&loads), state })
    }

    fn tell(&self, found: &Found) {
        if let Some(watch) = self.watch.filter(|_| !self.loose) {
            watch(&found.rank, &|| self.layout(&found.best));
        }
    }

    /// A few changes near one place; the heat says how much heavier it may get on the way. Nothing if none worked.
    fn turn(&mut self, found: &Found, heat: f64) -> Option<State> {
        let (end, at) = (self.steps + TURN, self.somewhere(&found.state));
        let (mut energy, mut now) = (found.energy, None);
        while self.steps < end {
            let most = self.most(energy, heat);
            let Some(next) = self.change(now.as_ref().unwrap_or(&found.state), at, most) else { continue };
            let new = self.energy(&self.loads(&next));
            if new <= most {
                (energy, now) = (new, Some(next));
            }
        }
        now
    }

    /// How much heavier a flyer may get on the way, at first. What is there already should not fall apart, so there it counts how heavy one
    /// segment is. Nor should a planned one.
    fn heat(&self, known: bool) -> f64 {
        if known { (2.0 / self.n as f64).min(0.5) } else if self.points { 0.1 } else { 0.5 }
    }

    /// The energy that a flyer may get.
    fn most(&mut self, energy: f64, heat: f64) -> f64 {
        energy * (1.0 + heat * self.mixer.below(1024) as f64 / 1024.0)
    }

    /// Goes on from here if it is not too heavy.
    fn accept(&self, found: &mut Found, next: State, most: f64) -> bool {
        let loads = self.loads(&next);
        let energy = self.energy(&loads);
        if energy > most {
            return false;
        }
        (found.state, found.energy) = (next, energy);
        let rank = ranked(&loads);
        if rank < found.rank {
            (found.rank, found.best) = (rank, found.state.clone());
            self.tell(found);
        }
        true
    }

    /// Does to `state` what was done to `base` to get `new`. Both come from `base`.
    fn graft(&mut self, state: &State, base: &State, new: &State) -> Option<State> {
        let other = |a: &State, b: &State| -> Vec<Placed> {
            a.pistons.iter().filter(|p| !b.pistons.iter().any(|q| (q.job, q.spot, q.at) == (p.job, p.spot, p.at))).cloned().collect()
        };
        let (gone, come) = (other(base, new), other(new, base));
        let mut next = state.clone();
        for (g, shares) in new.choice.iter().enumerate().filter(|(g, shares)| **shares != base.choice[*g]) {
            if state.choice[g] != base.choice[g] {
                return None;
            }
            next.choice[g] = shares.clone();
        }
        self.remove(&mut next, |p| gone.iter().any(|g| g.job == p.job)).then_some(())?;
        let mut atoms = self.atoms(&next);
        let first = next.orbits + 1;
        for p in come {
            let column = |p: &Placed| self.plan.world.pistons[p.spot].column;
            // Another builder may have shared out the moves of this segment in another way.
            if !next.choice[p.job.0].contains(&p.job.1) || !self.allowed(&next, &atoms, Atom::Piston(p.spot), p.at)
                || next.pistons.iter().any(|q| (q.job.0, q.job.1) == (p.job.0, p.job.1) && column(q) != column(&p)) {
                return None;
            }
            atoms.push((Atom::Piston(p.spot), p.at));
            let there = |next: &mut State, atoms: &mut Vec<(Atom, At)>, i: usize| -> Option<usize> {
                let source = new.sources[i].as_ref().unwrap();
                let same = |o: &Source| (o.segment, o.kind, o.at, o.through) == (source.segment, source.kind, source.at, source.through);
                if let Some(i) = next.sources.iter().position(|o| o.as_ref().is_some_and(same)) {
                    return Some(i);
                }
                if let Some(glue) = source.through.filter(|glue| !next.glue[source.segment].contains(glue)) {
                    self.put(next, atoms, source.segment, glue).then_some(())?;
                    atoms.push((Atom::Glue(source.segment), glue));
                }
                Self::source_atoms(source).all(|(a, at)| self.allowed(next, atoms, a, at)).then_some(())?;
                atoms.extend(Self::source_atoms(source));
                Some(Self::add(next, source.clone()))
            };
            let source = there(&mut next, &mut atoms, p.source)?;
            let mut plate = Few([0; 3], 0);
            for &i in p.plate.iter() {
                plate.push(there(&mut next, &mut atoms, i)?);
            }
            for &(s, at) in p.needs.iter() {
                if !next.glue[s].contains(&at) {
                    self.put(&mut next, &atoms, s, at).then_some(())?;
                    atoms.push((Atom::Glue(s), at));
                }
            }
            next.pistons.push(Placed { orbit: first + p.orbit, source, plate, ..p });
        }
        next.orbits = first + new.orbits;
        for s in (0..self.n).filter(|&s| new.glue[s] != base.glue[s]) {
            for &at in &new.glue[s] {
                if !next.glue[s].contains(&at) && self.put(&mut next, &atoms, s, at) {
                    atoms.push((Atom::Glue(s), at));
                }
            }
        }
        let bare = next.clone();
        let leads: Vec<usize> = (0..self.n).filter(|&s| next.leads(s)).collect();
        self.join(&bare, &mut next, &leads)?;
        leads.iter().for_each(|&s| self.prune(&mut next, s));
        Some(next)
    }
}
