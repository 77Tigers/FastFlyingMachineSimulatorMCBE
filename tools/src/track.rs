//! Follows every block of a flyer through its moves, for the tools that say what a flyer does.
//! Uses only the public traced simulator; piston arms are not followed.
use crate::{power, Result};
use fastflyer::{debug::TickTrace, Block, Coord, Flyer, Kind};
use std::collections::{BTreeMap, BTreeSet};

pub const DIRECTIONS: [(i64, i64, i64); 6] = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)];
pub const FACINGS: [&str; 6] = ["+x", "-x", "+y", "-y", "+z", "-z"];
/// Short names by `Kind`.
pub const KINDS: [&str; 11] = ["air", "sl", "ho", "st", "gl", "gz", "RB", "ob", "rod", "P", "arm"];

pub fn beside(c: Coord, direction: usize) -> Coord {
    let (x, y, z) = DIRECTIONS[direction];
    Coord::new(c.x + x, c.y + y, c.z + z)
}

pub fn is_glue(b: Block) -> bool {
    matches!(b.kind(), Kind::Slime | Kind::Honey)
}

/// `P+x` or `S-z` for pistons, the short name for anything else.
pub fn short_name(b: Block) -> String {
    if b.kind() == Kind::Piston {
        format!("{}{}", if b.sticky() { "S" } else { "P" }, FACINGS[b.direction() as usize])
    } else {
        KINDS[b.kind() as usize].to_string()
    }
}

/// The groups of `members` (indices into `cells`) that hang together by faces and that `same` allows, in the order of `members`.
pub fn components(cells: &[Coord], members: &[usize], same: impl Fn(usize, usize) -> bool) -> Vec<Vec<usize>> {
    let at: BTreeMap<Coord, usize> = members.iter().map(|&i| (cells[i], i)).collect();
    let mut seen = BTreeSet::new();
    let mut found = vec![];
    for &first in members {
        if !seen.insert(first) {
            continue;
        }
        let (mut open, mut group) = (vec![first], vec![]);
        while let Some(i) = open.pop() {
            group.push(i);
            for d in 0..6 {
                if let Some(&j) = at.get(&beside(cells[i], d)) {
                    if same(i, j) && seen.insert(j) {
                        open.push(j);
                    }
                }
            }
        }
        found.push(group);
    }
    found
}

/// One action of a piston.
pub struct Action {
    pub tick: usize,
    /// The piston, and where it is.
    pub piston: Option<usize>,
    pub at: Coord,
    pub retracts: bool,
    /// The blocks that it moves; empty if it fails.
    pub moved: Vec<usize>,
    /// What it would have moved, as far as the simulator looked, and where that was.
    pub sources: Vec<Coord>,
    pub kinds: [usize; 11],
    pub failure: Option<(Coord, &'static str)>,
    /// The blocks at the sides and the back of the piston, and those of them that are glue at rest: they carry it.
    pub around: Vec<usize>,
    pub carriers: Vec<usize>,
    /// What powers the piston at the start of the tick.
    pub power: Vec<usize>,
}

/// A flyer whose blocks have numbers: the order of their places at the start.
pub struct Tracker {
    pub flyer: Flyer,
    pub blocks: Vec<Block>,
    pub start: Vec<Coord>,
    pub now: BTreeMap<Coord, usize>,
    tick: usize,
}

impl Tracker {
    pub fn new(flyer: Flyer) -> Self {
        let (start, blocks): (Vec<Coord>, Vec<Block>) = flyer.blocks().into_iter().filter(|(_, b)| b.kind() != Kind::PistonArm).unzip();
        let now = start.iter().enumerate().map(|(i, &c)| (c, i)).collect();
        Self { flyer, blocks, start, now, tick: 0 }
    }

    /// The places by number.
    pub fn places(&self) -> BTreeMap<usize, Coord> {
        self.now.iter().map(|(&c, &i)| (i, c)).collect()
    }

    /// The pistons that have power now, and the blocks that give it.
    pub fn powered(&self) -> BTreeMap<usize, Vec<usize>> {
        let world = self.flyer.blocks().into_iter().collect();
        let numbers = |cells: BTreeSet<Coord>| cells.iter().filter_map(|c| self.now.get(c).copied()).collect();
        power::piston_power_sources(&world).into_iter().filter_map(|(c, sources)| Some((*self.now.get(&c)?, numbers(sources)))).collect()
    }

    /// Runs one tick.
    pub fn step(&mut self) -> Result<Vec<Action>> {
        let power = self.powered();
        let mut world: BTreeMap<Coord, Block> = self.flyer.blocks().into_iter().collect();
        let mut trace = TickTrace::new(&self.flyer);
        self.flyer.tick_traced(&mut trace, self.tick)?;
        let mut actions = vec![];
        for step in trace.steps {
            if let (Some(m), Some(at)) = (step.info.movement, step.info.active_piston) {
                let piston = self.now.get(&at).copied();
                let front = world.get(&at).map(|b| b.direction() as usize);
                let around: Vec<(usize, Coord)> = (0..6).filter(|&d| Some(d) != front).map(|d| beside(at, d)).filter_map(|c| Some((*self.now.get(&c)?, c))).collect();
                let carriers = around.iter().filter(|(_, c)| world.get(c).is_some_and(|&b| is_glue(b) && !b.moving())).map(|&(i, _)| i).collect();
                let mut kinds = [0; 11];
                for b in m.sources.iter().filter_map(|s| world.get(s)) {
                    kinds[b.kind() as usize] += 1;
                }
                let mut moved = vec![];
                if m.failure.is_none() {
                    let taken: Vec<(usize, Coord)> = m.sources.iter().zip(&m.destinations).filter_map(|(s, &d)| Some((self.now.remove(s)?, d))).collect();
                    for (i, d) in taken {
                        self.now.insert(d, i);
                        moved.push(i);
                    }
                }
                actions.push(Action {
                    tick: self.tick, piston, at, retracts: step.info.action == Some("retract"), moved, sources: m.sources, kinds, failure: m.failure, carriers,
                    around: around.into_iter().map(|(i, _)| i).collect(),
                    power: piston.and_then(|p| power.get(&p).cloned()).unwrap_or_default(),
                });
            }
            for change in step.changes {
                match change.cell {
                    Some(cell) => world.insert(change.pos, Block::from_cell(cell)?),
                    None => world.remove(&change.pos),
                };
            }
        }
        self.tick += 1;
        Ok(actions)
    }
}
