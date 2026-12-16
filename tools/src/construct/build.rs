//! Places the pistons of a plan with their glue and power, and keeps moving them to lighter places.
//!
//! A `State` always obeys the physics tables. The one way to change it: take some pistons out with everything that
//! only they need, and put them back one by one where they cost least. An empty state with all pistons to be put in
//! is the start.
use super::layout::{step, Cell, Kind, Lane, Layout};
use super::physics::{Atom, Offsets, On, Role, REACH};
use super::timing::{Near, Plan};
use std::cell::RefCell;

/// Lanes per side of the board, and positions along x (the bits of a u128). Nothing stands on the outer lanes.
const SIZE: usize = 26;
const LANES: usize = SIZE * SIZE;
const FAR: u8 = 255;
/// Free room around the flyer where new blocks may go.
const ROOM: usize = 2;
/// The longest path of new glue.
const DEEP: u8 = 24;
/// Ways to choose the blocks around a piston, before its place is given up.
const ATTEMPTS: usize = 8;
/// Glue this far along x (half of it each way) can touch a piston at some tick.
const NEAR: usize = 41;

type Board = Vec<u128>;
/// Lane number and x.
type At = (usize, i32);
/// Group and place in its option.
type Job = (usize, usize);

const SIDE: [usize; 4] = [SIZE, SIZE.wrapping_neg(), 1, 1usize.wrapping_neg()];

fn bit(x: i32) -> u128 {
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
    spot: usize,
    at: At,
    /// Glue that it needs, with its segment.
    needs: Vec<(usize, At)>,
    /// The sources that it needs: its power, and the redstone block that it pushes, if any.
    source: usize,
    plate: Option<usize>,
}

#[derive(Clone)]
struct Source {
    segment: usize,
    kind: Kind,
    at: At,
    /// The glue that an observer powers through.
    through: Option<At>,
}

#[derive(Clone)]
struct State {
    choice: Vec<usize>,
    slime: u64,
    glue: Vec<Vec<At>>,
    sources: Vec<Option<Source>>,
    pistons: Vec<Placed>,
}

struct Builder<'a> {
    plan: &'a Plan,
    n: usize,
    /// Offsets that clash, per pair of atoms and for both materials: filled in when first needed.
    tables: RefCell<Vec<Option<[Offsets; 2]>>>,
    /// The ticks at which glue takes a piston along: per spot and role, see `ride`.
    rides: Vec<Vec<Vec<u64>>>,
    /// What a segment of this weight costs.
    price: Vec<f64>,
    mixer: Mixer,
    steps: usize,
    why: &'static str,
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

/// The box in which blocks are placed.
struct Area {
    y: (usize, usize),
    z: (usize, usize),
    x: u128,
}

impl Area {
    fn new(atoms: &[(Atom, At)]) -> Self {
        let middle = [(Atom::Glue(0), (SIZE / 2 * SIZE + SIZE / 2, 64))];
        let (mut y, mut z, mut x) = ((SIZE, 0), (SIZE, 0), (127, 0));
        for &(_, at) in if atoms.is_empty() { &middle } else { atoms } {
            let (a, b) = (at.0 / SIZE, at.0 % SIZE);
            y = (y.0.min(a), y.1.max(a));
            z = (z.0.min(b), z.1.max(b));
            x = (x.0.min(at.1), x.1.max(at.1));
        }
        let wide = |r: (usize, usize)| (r.0.saturating_sub(ROOM).max(1), (r.1 + ROOM).min(SIZE - 2));
        let (from, to) = ((x.0 - 4).max(REACH + 1), (x.1 + 4).min(126 - REACH));
        Area { y: wide(y), z: wide(z), x: (bit(to + 1) - 1) & !(bit(from) - 1) }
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
struct Reach(Vec<u8>);
impl Reach {
    fn new() -> Self {
        Reach(vec![FAR; LANES * 128])
    }
    fn at(&self, at: At) -> u8 {
        self.0[at.0 * 128 + at.1 as usize]
    }
    fn set(&mut self, i: usize, mut cells: u128, value: u8) {
        while cells != 0 {
            self.0[i * 128 + cells.trailing_zeros() as usize] = value;
            cells &= cells - 1;
        }
    }
}

/// For one segment: its glue, a redstone block or an observer that hangs on it, and glue with an observer behind it.
struct Costs {
    glue: Reach,
    block: Reach,
    observer: Reach,
    pulse: Reach,
}

/// All places next to `from`.
fn spread(from: &Board, area: &Area, mut each: impl FnMut(usize, u128)) {
    area.lanes(|i| {
        let f = from[i];
        each(i, f << 1 | f >> 1 | SIDE.iter().fold(0, |s, &d| s | from[i.wrapping_add(d)]));
    });
}

/// Is the glue still in one piece without block i?
fn joined(glue: &[At], i: usize) -> bool {
    let mut seen = vec![false; glue.len()];
    let start = usize::from(i == 0);
    (seen[i], seen[start]) = (true, true);
    let (mut todo, mut count) = (vec![start], 2);
    while let Some(a) = todo.pop() {
        for j in 0..glue.len() {
            if !seen[j] && around(glue[a]).contains(&glue[j]) {
                seen[j] = true;
                count += 1;
                todo.push(j);
            }
        }
    }
    count == glue.len()
}

impl<'a> Builder<'a> {
    fn new(plan: &'a Plan, seed: u64) -> Self {
        let n = plan.world.segments.len();
        let all = 5 * n + plan.spots.len();
        let ride = |r: &Role| (0..n * 2 * NEAR).map(|i| {
            let (segment, side, dx) = (i / 2 / NEAR, i / NEAR % 2 == 1, (i % NEAR) as i32 - NEAR as i32 / 2);
            plan.world.carried(Atom::Glue(segment), r, side, dx)
        }).collect();
        let rides = plan.world.pistons.iter().map(|q| q.roles.iter().map(ride).collect()).collect();
        let mut price = vec![1.0];
        for i in 0..250 {
            price.push(price[i] * 2.0);
        }
        Builder { plan, n, tables: RefCell::new(vec![None; 2 * all * all]), rides, price, mixer: Mixer(seed), steps: 0, why: "" }
    }

    /// Bad offsets `x of b - x of a`, in the same lane and beside it. `same`: both stick to each other.
    fn table(&self, a: Atom, b: Atom, same: bool) -> [Offsets; 2] {
        let all = 5 * self.n + self.plan.spots.len();
        let i = (code(self.n, a) * all + code(self.n, b)) * 2 + same as usize;
        if let Some(t) = self.tables.borrow()[i] {
            return t;
        }
        let world = &self.plan.world;
        let made = match (a, b) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => [world.clash(Atom::Solid(s), Atom::Solid(f), false), 0],
            _ => [world.clash(a, b, false), world.clash(a, b, true)],
        };
        self.tables.borrow_mut()[i] = Some(made);
        made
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

    fn source_atoms(source: &Source) -> [(Atom, At); 2] {
        let s = source.segment;
        [(Atom::Solid(s), source.at), match (source.kind, source.through) {
            (Kind::Observer(_), Some(glue)) => (Atom::Power(s, On::Pulse), glue),
            (Kind::Observer(d), None) => (Atom::Point(s, On::Pulse), beyond(source.at, d)),
            _ => (Atom::Power(s, On::Still), source.at),
        }]
    }

    fn sticks(state: &State, a: Atom, b: Atom) -> bool {
        match (a, b) {
            (Atom::Glue(a), Atom::Glue(b)) => state.slime >> a & 1 == state.slime >> b & 1,
            _ => true,
        }
    }

    /// Where `new` may go within the area.
    fn free(&self, state: &State, atoms: &[(Atom, At)], new: Atom, area: &Area) -> Board {
        let mut bad = vec![0u128; LANES];
        for &(atom, (i, x)) in atoms {
            let [line, side] = self.table(atom, new, Self::sticks(state, atom, new));
            let put = |set: Offsets| (set as u128) << (x - REACH);
            bad[i] |= put(line);
            if side != 0 {
                for d in SIDE {
                    bad[i.wrapping_add(d)] |= put(side);
                }
            }
        }
        let mut free = vec![0; LANES];
        area.lanes(|i| free[i] = !bad[i] & area.x);
        free
    }

    fn allowed(&self, state: &State, atoms: &[(Atom, At)], new: Atom, at: At) -> bool {
        let here = lane(at.0);
        atoms.iter().all(|&(atom, (i, x))| {
            let to = lane(i);
            let apart = (here.0 - to.0).abs() + (here.1 - to.1).abs();
            apart > 1 || (at.1 - x).abs() > REACH
                || self.table(atom, new, Self::sticks(state, atom, new))[apart as usize] >> (at.1 - x + REACH) & 1 == 0
        })
    }

    /// Blocks that each segment moves.
    fn loads(&self, state: &State) -> Vec<usize> {
        let c = self.plan.world.c as usize;
        let mut ride = vec![0u8; self.n * c];
        // Every role of a column is taken once, so a role counts once, with the glue of all pistons of the column.
        let mut taken: Vec<(usize, usize, u64)> = vec![];
        for p in &state.pistons {
            let column = self.plan.world.pistons[p.spot].column;
            for (j, rides) in self.rides[p.spot].iter().enumerate() {
                for s in 0..self.n {
                    let mut ticks = 0;
                    for &(i, x) in &state.glue[s] {
                        let dx = x - p.at.1 + NEAR as i32 / 2;
                        if dx < 0 || dx >= NEAR as i32 || (i != p.at.0 && !SIDE.iter().any(|&d| p.at.0.wrapping_add(d) == i)) {
                            continue;
                        }
                        ticks |= rides[(s * 2 + usize::from(i != p.at.0)) * NEAR + dx as usize];
                    }
                    if ticks != 0 {
                        taken.push((column * 64 + j, s, ticks));
                    }
                }
            }
        }
        taken.sort();
        for (k, &(role, s, ticks)) in taken.iter().enumerate() {
            let before = taken[..k].iter().rev().take_while(|t| (t.0, t.1) == (role, s)).fold(0, |set, t| set | t.2);
            (0..c).for_each(|t| ride[s * c + t] += ((ticks & !before) >> t & 1) as u8);
        }
        let mut own: Vec<usize> = state.glue.iter().map(Vec::len).collect();
        state.sources.iter().flatten().for_each(|s| own[s.segment] += 1);
        (0..self.n).map(|s| own[s] + *ride[s * c..(s + 1) * c].iter().max().unwrap() as usize).collect()
    }

    fn energy(&self, loads: &[usize]) -> f64 {
        loads.iter().map(|&l| self.price[l]).sum()
    }

    fn costs(&self, state: &State, atoms: &[(Atom, At)], s: usize, area: &Area) -> Costs {
        let free = self.free(state, atoms, Atom::Glue(s), area);
        let solid = self.free(state, atoms, Atom::Solid(s), area);
        let still = self.free(state, atoms, Atom::Power(s, On::Still), area);
        let pulse = self.free(state, atoms, Atom::Power(s, On::Pulse), area);
        let mut out = Costs { glue: Reach::new(), block: Reach::new(), observer: Reach::new(), pulse: Reach::new() };
        let mut front = vec![0u128; LANES];
        state.glue[s].iter().for_each(|&(i, x)| front[i] |= bit(x));
        let mut cost = 0;
        if state.glue[s].is_empty() {
            (front, cost) = (free.clone(), 1);
        }
        let mut seen = front.clone();
        let mut hung = vec![0u128; LANES];
        while cost < DEEP && front.iter().any(|&f| f != 0) {
            area.lanes(|i| {
                out.glue.set(i, front[i], cost);
                out.pulse.set(i, front[i] & pulse[i], cost + 1);
            });
            let mut next = vec![0u128; LANES];
            spread(&front, area, |i, cells| {
                next[i] = cells & free[i] & !seen[i];
                let solid = cells & solid[i] & !hung[i];
                out.observer.set(i, solid, cost + 1);
                out.block.set(i, solid & still[i], cost + 1);
                hung[i] |= solid;
            });
            area.lanes(|i| seen[i] |= next[i]);
            (front, cost) = (next, cost + 1);
        }
        out
    }

    /// Joins all pieces of segment s, its power blocks included, each time by the shortest path.
    fn connect(&mut self, state: &mut State, s: usize) -> bool {
        loop {
            let glue = &state.glue[s];
            if glue.is_empty() {
                return false;
            }
            let mut piece = vec![false; glue.len()];
            let mut todo = vec![0];
            piece[0] = true;
            while let Some(i) = todo.pop() {
                for j in 0..glue.len() {
                    if !piece[j] && around(glue[i]).contains(&glue[j]) {
                        piece[j] = true;
                        todo.push(j);
                    }
                }
            }
            let (mut goal, mut missing) = (vec![0u128; LANES], false);
            for &(i, x) in glue.iter().zip(&piece).filter(|g| !g.1).map(|g| g.0) {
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
            let atoms = self.atoms(state);
            let area = Area::new(&atoms);
            let mut free = self.free(state, &atoms, Atom::Glue(s), &area);
            let mut front = vec![0u128; LANES];
            for (&(i, x), &p) in state.glue[s].iter().zip(&piece) {
                free[i] |= bit(x);
                front[i] |= if p { bit(x) } else { 0 };
            }
            let mut seen = front.clone();
            let mut layers = vec![front];
            let end = loop {
                if layers.len() > DEEP as usize {
                    return false;
                }
                let mut next = vec![0u128; LANES];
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
                    break hits[self.mixer.below(hits.len())];
                }
                if !any {
                    return false;
                }
                area.lanes(|i| seen[i] |= next[i]);
                layers.push(next);
            };
            // Walk back; any of the shortest paths will do.
            let mut at = end;
            for layer in layers.iter().rev() {
                if !state.glue[s].contains(&at) {
                    state.glue[s].push(at);
                }
                let back: Vec<At> = around(at).into_iter().filter(|&(i, x)| layer[i] >> x & 1 == 1).collect();
                at = back[self.mixer.below(back.len())];
            }
        }
    }

    /// Takes away the glue of segment s that nothing needs.
    fn prune(&mut self, state: &mut State, s: usize) {
        let mut keep: Vec<At> = state.pistons.iter().flat_map(|p| p.needs.iter().filter(|n| n.0 == s).map(|n| n.1)).collect();
        keep.extend(state.sources.iter().flatten().filter(|o| o.segment == s).filter_map(|o| o.through));
        let hung: Vec<At> = state.sources.iter().flatten().filter(|o| o.segment == s).map(|o| o.at).collect();
        let glue = &mut state.glue[s];
        self.mixer.shuffle(glue);
        let mut again = true;
        while again {
            again = false;
            let mut i = 0;
            while i < glue.len() {
                let at = glue[i];
                let near = around(at).iter().filter(|n| glue.contains(n)).count();
                let held = |o: &At| !around(*o).contains(&at) || around(*o).iter().any(|n| *n != at && glue.contains(n));
                if !keep.contains(&at) && hung.iter().all(held) && (near < 2 || joined(glue, i)) {
                    glue.swap_remove(i);
                    again = true;
                } else {
                    i += 1;
                }
            }
        }
    }

    /// Takes pistons out, with the glue and power that only they need.
    fn remove(&mut self, state: &mut State, gone: impl Fn(&Placed) -> bool) {
        state.pistons.retain(|p| !gone(p));
        for i in 0..state.sources.len() {
            if !state.pistons.iter().any(|p| p.source == i || p.plate == Some(i)) {
                state.sources[i] = None;
            }
        }
        for s in 0..self.n {
            self.prune(state, s);
        }
    }

    /// Puts a piston where it costs least: tries the `tries` places that look cheapest.
    fn insert(&mut self, state: &State, job: Job, tries: usize) -> Option<State> {
        self.steps += 1;
        let plan = self.plan;
        let atoms = self.atoms(state);
        let area = Area::new(&atoms);
        let costs: Vec<Costs> = (0..self.n).map(|s| self.costs(state, &atoms, s, &area)).collect();
        let price: Vec<f64> = self.loads(state).iter().map(|&l| self.price[l + 1] - self.price[l]).collect();
        let near = |at: At, n: Near, reach: &Reach| -> f64 {
            let c = if n.side {
                SIDE.iter().map(|&d| reach.at((at.0.wrapping_add(d), at.1 + n.dx))).min().unwrap()
            } else {
                reach.at((at.0, at.1 + n.dx))
            };
            if c == FAR { f64::INFINITY } else { c as f64 * price[n.segment] }
        };
        let mut best: Vec<(f64, usize, At)> = vec![];
        for &spot in &plan.groups[job.0].options[state.choice[job.0]][job.1] {
            let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
            let contact = Near { segment: victim, side: false, dx: want.contact + want.plate as i32 };
            let face = plan.world.pistons[spot].face;
            let free = self.free(state, &atoms, Atom::Piston(spot), &area);
            let powered = self.powered(&atoms, spot);
            let mut noise = Mixer(self.mixer.below(1 << 30) as u64);
            area.lanes(|i| {
                let mut places = free[i];
                if atoms.is_empty() {
                    places &= if i == SIZE / 2 * SIZE + SIZE / 2 { bit(64) } else { 0 };
                }
                while places != 0 {
                    let at = (i, places.trailing_zeros() as i32);
                    places &= places - 1;
                    let limit = if best.len() == tries { best[tries - 1].0 } else { f64::MAX };
                    let mut cost = near(at, contact, &costs[victim].glue);
                    if want.plate {
                        let block = costs[victim].block.at((i, at.1 + want.contact));
                        cost += if block == FAR { f64::INFINITY } else { price[victim] };
                    }
                    if cost >= limit {
                        continue;
                    }
                    cost += want.covers.iter().map(|set| set.iter().map(|&n| near(at, n, &costs[n.segment].glue)).sum())
                        .fold(f64::INFINITY, f64::min);
                    if cost >= limit {
                        continue;
                    }
                    if powered[i] >> at.1 & 1 == 0 {
                        cost += want.feeds.iter().map(|f| {
                            let c = &costs[f.near.segment];
                            match (f.direct, f.on) {
                                (true, _) => {
                                    let c = behind(at, f.near.dx, face).map(|(_, p)| c.observer.at(p)).min().unwrap();
                                    if c == FAR { f64::INFINITY } else { c as f64 * price[f.near.segment] }
                                }
                                (false, On::Still) => near(at, f.near, &c.block),
                                (false, On::Pulse) => near(at, f.near, &c.pulse),
                            }
                        }).fold(f64::INFINITY, f64::min);
                    }
                    cost *= 1.0 + noise.below(64) as f64 / 256.0;
                    if cost < limit {
                        let place = best.partition_point(|b| b.0 <= cost);
                        best.insert(place, (cost, spot, at));
                        best.truncate(tries);
                    }
                }
            });
        }
        let looked = best.len();
        let mut found: Option<(f64, State)> = None;
        for (_, spot, at) in best {
            if let Some(next) = self.place(state, job, spot, at, &costs, &price) {
                let energy = self.energy(&self.loads(&next));
                if found.as_ref().is_none_or(|f| energy < f.0) {
                    found = Some((energy, next));
                }
            }
        }
        if found.is_none() && std::env::var("WHY").is_ok() {
            eprintln!("{} pistons placed, cannot place {job:?}, {} candidates, {}", state.pistons.len(), looked, self.why);
        }
        found.map(|f| f.1)
    }

    /// Where the sources that are there would fire a piston.
    fn powered(&self, atoms: &[(Atom, At)], spot: usize) -> Board {
        let mut out = vec![0u128; LANES];
        for feed in &self.plan.spots[spot].feeds {
            for &(_, (i, x)) in atoms.iter().filter(|a| a.0 == feed.atom()) {
                let b = bit(x - feed.near.dx);
                if feed.near.side { SIDE.iter().for_each(|&d| out[i.wrapping_add(d)] |= b) } else { out[i] |= b }
            }
        }
        out
    }

    /// Puts a piston in this very place, with the cheapest glue and power around it.
    fn place(&mut self, state: &State, job: Job, spot: usize, at: At, costs: &[Costs], price: &[f64]) -> Option<State> {
        let plan = self.plan;
        let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
        let mut next = state.clone();
        let places = |n: &Near| places(at, n);
        next.pistons.push(Placed { job, spot, at, needs: vec![], source: usize::MAX, plate: None });
        if want.plate {
            let block = Source { segment: victim, kind: Kind::Redstone, at: (at.0, at.1 + want.contact), through: None };
            let there = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.at == block.at));
            let i = match there {
                Some(i) => i,
                None => {
                    let block = self.source(&mut next, block)?;
                    Self::add(&mut next, block)
                }
            };
            next.pistons.last_mut().unwrap().plate = Some(i);
        }
        // Glue around it: the cheapest sets first.
        let mut covers: Vec<(f64, &Vec<Near>)> = want.covers.iter().map(|set| {
            let cost: f64 = set.iter().map(|n| {
                let c = places(n).into_iter().map(|p| costs[n.segment].glue.at(p)).min().unwrap();
                if c == FAR { f64::INFINITY } else { c as f64 * price[n.segment] }
            }).sum();
            (cost * (1.0 + self.mixer.below(16) as f64 / 1024.0), set)
        }).filter(|c| c.0 < f64::INFINITY).collect();
        covers.sort_by(|a, b| a.0.total_cmp(&b.0));
        let front = Near { segment: victim, side: false, dx: want.contact + want.plate as i32 };
        let power = self.options(spot, at, costs, price);
        self.why = "glue";
        let (mut next, mut touched) = (0..ATTEMPTS).find_map(|k| {
            let (_, set) = covers.get(k / 2 % covers.len().max(1))?;
            let mut next = next.clone();
            let mut atoms = self.atoms(&next);
            let mut touched = vec![];
            for n in [&front].into_iter().chain(*set) {
                // Every block on the cheapest side that still has room.
                let s = n.segment;
                let mut sides: Vec<_> = places(n).into_iter().map(|p| (costs[s].glue.at(p), self.mixer.below(16), p)).collect();
                sides.sort();
                let &(_, _, p) = sides.iter().find(|&&(c, _, p)| next.glue[s].contains(&p) || (c != FAR && self.allowed(&next, &atoms, Atom::Glue(s), p)))?;
                atoms.push((Atom::Glue(s), p));
                touched.push(s);
                if !next.glue[s].contains(&p) {
                    next.glue[s].push(p);
                }
                next.pistons.last_mut().unwrap().needs.push((s, p));
            }
            // Power: from what is there, else from the cheapest new source.
            let feeds = |(atom, (i, x)): (Atom, At)| want.feeds.iter().any(|f| atom == f.atom() && x == at.1 + f.near.dx
                && if f.near.side { SIDE.iter().any(|&d| at.0.wrapping_add(d) == i) } else { i == at.0 });
            let have = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| Self::source_atoms(o).into_iter().any(feeds)));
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
        if !touched.iter().all(|&s| self.connect(&mut next, s)) {
            return None;
        }
        touched.iter().for_each(|&s| self.prune(&mut next, s));
        Some(next)
    }

    /// New sources that would fire a piston in this place, the cheapest first.
    fn options(&mut self, spot: usize, at: At, costs: &[Costs], price: &[f64]) -> Vec<(f64, usize, Source)> {
        let plan = self.plan;
        let mut options: Vec<(f64, usize, Source)> = vec![];
        for f in &plan.spots[spot].feeds {
            let s = f.near.segment;
            let mut option = |c: u8, kind, at, through| if c != FAR {
                options.push((c as f64 * price[s], self.mixer.below(1 << 20), Source { segment: s, kind, at, through }));
            };
            if f.direct {
                behind(at, f.near.dx, plan.world.pistons[spot].face).for_each(|(d, p)| option(costs[s].observer.at(p), Kind::Observer(d), p, None));
                continue;
            }
            for p in places(at, &f.near) {
                match f.on {
                    On::Still => option(costs[s].block.at(p), Kind::Redstone, p, None),
                    On::Pulse => option(costs[s].pulse.at(p), Kind::Observer(0), p, Some(p)),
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
            return Self::source_atoms(&source).into_iter().all(|(a, at)| self.allowed(state, &atoms, a, at)).then_some(source);
        };
        let new = !state.glue[s].contains(&glue);
        if (new && !self.allowed(state, &atoms, Atom::Glue(s), glue)) || !self.allowed(state, &atoms, Atom::Power(s, On::Pulse), glue) {
            return None;
        }
        let mut faces: Vec<u8> = (0..6).collect();
        self.mixer.shuffle(&mut faces);
        let face = faces.into_iter().find(|&d| self.allowed(state, &atoms, Atom::Solid(s), beyond(glue, d)))?;
        (source.at, source.kind) = (beyond(glue, face), Kind::Observer(face ^ 1));
        if new {
            state.glue[s].push(glue);
        }
        Some(source)
    }

    fn jobs(&self, choice: &[usize], group: usize) -> Vec<Job> {
        (0..self.plan.groups[group].options[choice[group]].len()).map(|i| (group, i)).collect()
    }

    /// Slime or honey for every segment, mostly different for segments that share pistons.
    fn materials(&mut self) -> u64 {
        let mut order: Vec<usize> = (0..self.n).collect();
        self.mixer.shuffle(&mut order);
        let (mut slime, mut done) = (0u64, 0u64);
        for s in order {
            let mut votes = [0, 0];
            for group in &self.plan.groups {
                let (a, b) = (group.source, group.victim);
                for (me, other) in [(a, b), (b, a)] {
                    if me == s && done >> other & 1 == 1 {
                        votes[(slime >> other & 1) as usize] += 1;
                    }
                }
            }
            let pick = if votes[0] == votes[1] { self.mixer.below(2) as u64 } else { u64::from(votes[0] > votes[1]) };
            slime |= pick << s;
            done |= 1 << s;
        }
        slime
    }

    fn start(&mut self, tries: usize) -> Option<State> {
        let groups = self.plan.groups.len();
        let choice: Vec<usize> = (0..groups).map(|g| self.mixer.below(self.plan.groups[g].options.len())).collect();
        let slime = self.materials();
        let mut state = State { choice, slime, glue: vec![vec![]; self.n], sources: vec![], pistons: vec![] };
        let mut order: Vec<_> = (0..groups).flat_map(|g| self.jobs(&state.choice, g)).collect();
        self.mixer.shuffle(&mut order);
        for job in order {
            state = self.insert(&state, job, tries)?;
        }
        Some(state)
    }

    fn change(&mut self, state: &State, tries: usize) -> Option<State> {
        let mut next = state.clone();
        let mut out: Vec<Job> = vec![];
        if self.mixer.below(8) == 0 {
            // Another way to share out the moves of a group.
            let g = self.mixer.below(self.plan.groups.len());
            next.choice[g] = self.mixer.below(self.plan.groups[g].options.len());
            self.remove(&mut next, |p| p.job.0 == g);
            out = self.jobs(&next.choice, g);
        } else {
            for _ in 0..1 + self.mixer.below(3) {
                out.push(state.pistons[self.mixer.below(state.pistons.len())].job);
            }
            out.sort();
            out.dedup();
            self.remove(&mut next, |p| out.contains(&p.job));
        }
        self.mixer.shuffle(&mut out);
        for job in out {
            next = self.insert(&next, job, tries)?;
        }
        Some(next)
    }

    fn layout(&self, state: &State) -> Layout {
        let mut world = self.plan.world.clone();
        world.slime = (0..self.n).map(|s| state.slime >> s & 1 == 1).collect();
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

/// The lightest layout found in about `steps` placements.
pub fn build(plan: &Plan, steps: usize, seed: u64) -> Option<Layout> {
    let mut b = Builder::new(plan, seed);
    let mut best: Option<(Vec<usize>, State)> = None;
    let starts = 8;
    for round in 1..=starts {
        let end = steps * round / starts;
        let Some(mut state) = (0..50).find_map(|_| b.start(3)) else { continue };
        let loads = b.loads(&state);
        let mut energy = b.energy(&loads);
        if best.as_ref().is_none_or(|(r, _)| ranked(&loads) < *r) {
            best = Some((ranked(&loads), state.clone()));
        }
        let from = b.steps;
        while b.steps < end {
            let heat = 0.5 * (end - b.steps) as f64 / (end - from) as f64;
            let Some(next) = b.change(&state, 3) else { continue };
            let loads = b.loads(&next);
            let new = b.energy(&loads);
            if new <= energy * (1.0 + heat * b.mixer.below(1024) as f64 / 1024.0) {
                (state, energy) = (next, new);
                let rank = ranked(&loads);
                if best.as_ref().is_none_or(|(r, _)| rank < *r) {
                    best = Some((rank, state.clone()));
                }
            }
        }
        if std::env::var("SHOW").is_ok() {
            eprintln!("start {round}: {:?}, best {:?}, {} steps", ranked(&b.loads(&state)), best.as_ref().map(|b| &b.0), b.steps);
        }
    }
    best.map(|(_, state)| b.layout(&state))
}
