//! A flyer as segments and pistons, all placed as they are at tick 0 of the cycle.
use super::bits::Bits;
use super::physics::{middle, Atom, On, Piston, Track, World};
use std::collections::{BTreeMap, BTreeSet};

/// (y, z): blocks never leave their lane.
pub type Lane = (i32, i32);
pub const SIDES: [Lane; 4] = [(1, 0), (-1, 0), (0, 1), (0, -1)];
/// Block directions as the simulator numbers them, as (x, y, z).
pub const DIRECTIONS: [(i32, i32, i32); 6] = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)];

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Kind {
    Glue,
    Redstone,
    /// Faces this direction.
    Observer(u8),
    /// A lightning rod: a redstone block that also powers through the glue it faces.
    Rod(u8),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Cell {
    pub segment: usize,
    pub kind: Kind,
    pub lane: Lane,
    pub x: i32,
}

pub fn step(lane: Lane, x: i32, direction: u8) -> (Lane, i32) {
    let (dx, dy, dz) = DIRECTIONS[direction as usize];
    ((lane.0 + dy, lane.1 + dz), x + dx)
}

#[derive(Clone)]
pub struct Layout {
    pub world: World,
    pub cells: Vec<Cell>,
    /// Lane and x of every piston of the world.
    pub pistons: Vec<(Lane, i32)>,
}

impl Layout {
    /// Everything the blocks do to their surroundings.
    pub fn atoms(&self) -> Vec<(Atom, Lane, i32)> {
        let glue: BTreeSet<_> = self.cells.iter().filter(|c| c.kind == Kind::Glue).map(|c| (c.segment, c.lane, c.x)).collect();
        let mut out = Vec::new();
        for cell in &self.cells {
            let s = cell.segment;
            match cell.kind {
                Kind::Glue => out.push((Atom::Glue(s), cell.lane, cell.x)),
                Kind::Redstone | Kind::Rod(_) | Kind::Observer(_) => {
                    out.push((Atom::Solid(s), cell.lane, cell.x));
                    if !matches!(cell.kind, Kind::Observer(_)) {
                        out.push((Atom::Power(s, On::Still), cell.lane, cell.x));
                    }
                    if let Kind::Rod(direction) | Kind::Observer(direction) = cell.kind {
                        let on = if matches!(cell.kind, Kind::Rod(_)) { On::Still } else { On::Pulse };
                        let (lane, x) = step(cell.lane, cell.x, direction);
                        out.push((if glue.contains(&(s, lane, x)) { Atom::Power(s, on) } else { Atom::Point(s, on) }, lane, x));
                    }
                }
            }
        }
        out.extend(self.pistons.iter().enumerate().map(|(q, &(lane, x))| (Atom::Piston(q), lane, x)));
        out.sort();
        out.dedup();
        out
    }

    /// Everything that is wrong, in words. Empty: the flyer flies, whatever the order of updates.
    pub fn problems(&self) -> Vec<String> {
        let (atoms, mut out) = (self.atoms(), Vec::new());
        let mut places: Vec<_> = self.cells.iter().map(|c| (c.lane, c.x)).collect();
        places.sort();
        out.extend(places.windows(2).filter(|w| w[0] == w[1]).map(|w| format!("two blocks at {:?}", w[0])));
        let (reach, words) = (self.world.reach(), self.world.words());
        let mut known: BTreeMap<(Atom, Atom, bool), Vec<u64>> = BTreeMap::new();
        let mut lanes: BTreeMap<Lane, Vec<(Atom, i32)>> = BTreeMap::new();
        atoms.iter().for_each(|&(a, at, x)| lanes.entry(at).or_default().push((a, x)));
        for &(a, at, x) in &atoms {
            for side in [(0, 0), (1, 0), (0, 1)] {
                let (to, apart) = ((at.0 + side.0, at.1 + side.1), side != (0, 0));
                for &(b, y) in lanes.get(&to).into_iter().flatten() {
                    let d = y - x;
                    if d.abs() > reach || (!apart && (b, y) <= (a, x)) {
                        continue;
                    }
                    let bad = known.entry((a, b, apart)).or_insert_with(|| {
                        let mut bad = vec![0; words];
                        self.world.clash(a, b, apart, &mut bad);
                        bad
                    });
                    let bit = (d + middle(words)) as usize;
                    if bad[bit / 64] >> (bit % 64) & 1 == 1 {
                        out.push(format!("{a:?} at {at:?} x {x} and {b:?} at {to:?} x {y}"));
                    }
                }
            }
        }
        for (q, piston) in self.world.pistons.iter().enumerate() {
            let (lane, x) = self.pistons[q];
            let near: Vec<_> = atoms.iter().filter(|(_, at, _)| (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1).collect();
            for role in &piston.roles {
                let contact = x + self.world.contact(piston, role);
                // Only glue takes the rest of its segment along. A power block does if glue is right in front of it.
                let mine = |x: i32| self.cells.iter().find(|c| c.segment == piston.victim && (c.lane, c.x) == (lane, x)).map(|c| c.kind);
                let ahead = (contact..).map(mine).find(|k| *k == Some(Kind::Glue) || k.is_none());
                if mine(contact).is_none() || ahead == Some(None) || (piston.sticky && mine(contact) != Some(Kind::Glue)) {
                    out.push(format!("piston {q} at {lane:?} x {x} fires at {} and misses segment {}", role.fire, piston.victim));
                }
                let carried = near.iter().fold(Bits::default(), |set, &&(a, at, ax)| set.or(&self.world.carried(a, role, at != lane, ax - x)));
                if carried != role.track.moves {
                    out.push(format!("piston {q} at {lane:?} x {x}, fires at {}: nobody carries it at ticks {:?}", role.fire, role.track.moves.clone().minus(&carried)));
                }
                if !near.iter().any(|&&(a, at, ax)| self.world.fires(a, piston, role, at != lane, ax - x)) {
                    out.push(format!("piston {q} at {lane:?} x {x} has no power at {}", role.fire));
                }
            }
        }
        for s in 0..self.world.segments.len() {
            let (made, moves) = (self.world.pistons.iter().filter(|q| q.victim == s).count(), self.world.segments[s].moves.count());
            if made != moves {
                out.push(format!("segment {s} has {made} pistons for {moves} moves"));
            }
            if self.pieces(s) != 1 {
                out.push(format!("segment {s} is in {} pieces", self.pieces(s)));
            }
        }
        out
    }

    /// The same flyer for other words: segment s becomes segment `new[s]`, and its blocks and pistons go along. The others go, and
    /// segments that nothing became have no blocks yet.
    pub fn onto(&self, words: &[Track], new: &[Option<usize>]) -> Layout {
        let mut world = World { c: self.world.c, segments: words.to_vec(), slime: vec![true; words.len()], pistons: vec![] };
        (0..new.len()).for_each(|s| if let Some(to) = new[s] { world.slime[to] = self.world.slime[s] });
        let cells = self.cells.iter().filter_map(|c| Some(Cell { segment: new[c.segment]?, ..*c })).collect();
        let (pistons, places) = self.world.pistons.iter().zip(&self.pistons)
            .filter_map(|(p, &at)| Some((Piston { victim: new[p.victim]?, ..p.clone() }, at))).unzip();
        world.pistons = pistons;
        Layout { world, cells, pistons: places }
    }

    /// The same flyer on a clock that starts t ticks later.
    pub fn later(&self, t: i32) -> Layout {
        let (mut out, c) = (self.clone(), self.world.c);
        let track = |old: &Track| Track::new(c, Track::later(c, &old.moves, t));
        out.world.segments = self.world.segments.iter().map(track).collect();
        out.cells.iter_mut().for_each(|cell| cell.x += self.world.segments[cell.segment].made(t));
        for (piston, at) in out.world.pistons.iter_mut().zip(&mut out.pistons) {
            piston.roles.iter_mut().for_each(|r| r.x += r.track.made(t));
            let first = piston.roles[0].x;
            at.1 += first;
            for r in &mut piston.roles {
                (r.x, r.track, r.fire, r.wait) = (r.x - first, track(&r.track), (r.fire - t).rem_euclid(c), Track::later(c, &r.wait, t));
                r.carry.rotate_left(t as usize);
            }
        }
        out
    }

    /// Pieces of glue of a segment, plus its other blocks that touch none of it.
    fn pieces(&self, s: usize) -> usize {
        let mut glue: Vec<_> = self.cells.iter().filter(|c| c.segment == s && c.kind == Kind::Glue).map(|c| (c.lane, c.x)).collect();
        let near = |a: &(Lane, i32), b: &(Lane, i32)| (a.0 .0 - b.0 .0).abs() + (a.0 .1 - b.0 .1).abs() + (a.1 - b.1).abs() == 1;
        let loose = self.cells.iter().filter(|c| c.segment == s && c.kind != Kind::Glue && !glue.iter().any(|g| near(g, &(c.lane, c.x)))).count();
        let mut pieces = 0;
        while let Some(first) = glue.pop() {
            pieces += 1;
            let mut front = vec![first];
            while let Some(at) = front.pop() {
                let (touching, rest) = glue.into_iter().partition::<Vec<_>, _>(|g| near(g, &at));
                front.extend(touching);
                glue = rest;
            }
        }
        pieces + loose
    }

    /// The most blocks that each segment moves at once: itself and the pistons it carries.
    pub fn loads(&self) -> Vec<usize> {
        let mut own = vec![0; self.world.segments.len()];
        for cell in &self.cells {
            own[cell.segment] += 1;
        }
        own.iter().zip(self.riders()).map(|(cells, riders)| cells + riders.into_iter().max().unwrap_or(0)).collect()
    }

    /// Per segment and tick: the most pistons that it carries then.
    pub fn riders(&self) -> Vec<Vec<usize>> {
        let riders = |s: usize, t: usize| {
            // Every role of a column is taken once, so it carries at most as many of them as it carries roles, and as it has pistons.
            let mut columns: BTreeMap<usize, (BTreeSet<usize>, usize)> = BTreeMap::new();
            for q in &self.world.pistons {
                let roles: Vec<usize> = (0..q.roles.len()).filter(|&j| q.roles[j].track.moves.has(t) && q.roles[j].carry[t].has(s)).collect();
                let (taken, pistons) = columns.entry(q.column).or_default();
                *pistons += usize::from(!roles.is_empty());
                taken.extend(roles);
            }
            columns.values().map(|(taken, pistons)| taken.len().min(*pistons)).sum::<usize>()
        };
        (0..self.world.segments.len()).map(|s| (0..self.world.c as usize).map(|t| riders(s, t)).collect()).collect()
    }
}
