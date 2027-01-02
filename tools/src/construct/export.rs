//! Writes a layout as a `.flyer`, and runs it.
use super::layout::{Cell, Kind, Layout};
use super::borders::{phases, Heading};
use fastflyer::{Block, Coord, Flyer, Kind as Type};
use std::collections::BTreeMap;

impl Layout {
    /// The tick at which the fewest blocks are on their way.
    fn quiet(&self) -> i32 {
        let moving = |t: &i32| self.cells.iter().filter(|c| self.world.segments[c.segment].goes(t - 1)).count();
        (0..self.world.c).min_by_key(moving).unwrap_or(0)
    }

    /// Per segment a block of its glue in `flyer()`, as x, y and z from the corner of the flyer.
    pub fn marks(&self) -> Vec<[i32; 3]> {
        let (t, flyer) = (self.quiet(), self.flyer(self.cells.len() + self.pistons.len()));
        let heading = self.world.heading;
        let low = |of: &dyn Fn(Coord) -> i64| flyer.blocks().into_iter().map(|(p, _)| of(p)).min().unwrap_or(0);
        let corner = Coord::new(low(&|p| p.x), low(&|p| p.y), low(&|p| p.z));
        (0..self.world.segments.len()).map(|s| {
            let glue = self.cells.iter().find(|c| c.segment == s && c.kind == Kind::Glue);
            glue.map_or([-1; 3], |c| {
                let p = heading.turn(Coord::new((c.x + self.world.segments[s].made(t)).into(), c.lane.0.into(), c.lane.1.into()));
                [p.x - corner.x, p.y - corner.y, p.z - corner.z].map(|v| v as i32)
            })
        }).collect()
    }

    /// The flyer at the start of its quiet tick.
    pub fn flyer(&self, limit: usize) -> Flyer {
        let (world, t) = (&self.world, self.quiet());
        let mut f = Flyer::new(0, 0, 0, limit as u64).unwrap();
        let place = |lane: (i32, i32), x: i32| world.heading.turn(Coord::new(x.into(), lane.0.into(), lane.1.into()));
        if let Some(border) = self.borders().ok().filter(|_| world.heading.has_borders()).and_then(|borders| borders.first()) { (f.phase_x, f.phase_z) = phases(border); }
        // Blocks that each segment took along a tick ago.
        let mut taken = vec![vec![]; world.segments.len()];
        for cell in &self.cells {
            let word = &world.segments[cell.segment];
            let (at, going) = (place(cell.lane, cell.x + word.made(t)), word.goes(t - 1));
            let block = match cell.kind {
                Kind::Glue => Block::plain(if world.slime[cell.segment] { Type::Slime } else { Type::Honey }, going),
                Kind::Redstone => Block::plain(Type::RedstoneBlock, going),
                Kind::Observer(d) => Block::observer(world.heading.face(d), word.goes(t - 2), going),
                Kind::Rod(d) => Block::rod(world.heading.face(d), going),
                Kind::Stone => Block::plain(Type::SmoothStone, going),
                Kind::Glass => Block::plain(Type::Glass, going),
                Kind::Terracotta => Block::plain(Type::GlazedTerracotta, going),
            };
            f.set(at, block.unwrap());
            if going {
                taken[cell.segment].push(at);
            }
        }
        let (mut ranks, mut owners) = (BTreeMap::new(), vec![]);
        for (q, &(lane, x)) in world.pistons.iter().zip(&self.pistons) {
            let rank = ranks.entry(q.column).or_insert(0);
            // Everyone fires at another tick; which of its ways it goes until then does not matter.
            let role = &q.firings().nth(*rank % q.firings().count()).expect("it fires")[0];
            *rank += 1;
            let (since, going) = (role.since(t), role.track.goes(t - 1));
            if q.is_shared() {
                let at = place(lane, x + role.x + role.track.made(t));
                f.set(at, Block::plain(Type::RedstoneBlock, going).unwrap());
                if let Some(s) = role.carry[(t - 1).rem_euclid(world.c) as usize].iter().min().filter(|_| going) { taken[s].push(at); }
                continue;
            }
            let x = x + role.x + role.track.made(t);
            let state = match since {
                1 if t != (role.last(t).fire + 1).rem_euclid(world.c) => 2, // still out
                0..4 => since as u8,
                _ => 0,
            };
            f.set(place(lane, x), Block::piston(world.heading.face(u8::from(q.face != 1)), q.sticky, false, state, going).unwrap());
            if state == 1 || state == 2 {
                f.set(place(lane, x + q.face), Block::plain(Type::PistonArm, false).unwrap());
            }
            if let Some(s) = role.carry[(t - 1).rem_euclid(world.c) as usize].iter().min().filter(|_| going) {
                taken[s].push(place(lane, x));
            }
            if state == if q.sticky { 3 } else { 1 } {
                owners.push((place(lane, x), q.victim));
            }
        }
        for (owner, victim) in owners {
            // With those of segments that the same stroke moves.
            let with = world.together.iter().filter(|j| (j.of, j.tick as i32) == (victim, (t - 1).rem_euclid(world.c))).map(|j| j.with);
            let blocks = [victim].into_iter().chain(with).flat_map(|s| std::mem::take(&mut taken[s])).collect();
            f.set_piston_blocks(owner, blocks).unwrap();
        }
        f
    }

    /// Does it really fly with this push limit? It gets so many starts, each with other random numbers and, unless it needs the chunk borders where they are, at another place, and flies so many cycles.
    pub fn flies(&self, limit: usize, starts: u64, cycles: i64) -> bool {
        let (flyer, c) = (self.flyer(limit), self.world.c);
        let step = self.world.steps();
        let pairs = self.world.pistons.iter().flat_map(|q| &q.roles).any(|role| role.leaves.is_some());
        let place = |s: u64| if pairs { (flyer.phase_x, flyer.phase_z) } else { ((s * 5 % 16) as u8, (s * 3 % 16) as u8) };
        (0..starts).all(|s| { let (x, z) = place(s); flies(&flyer, self.world.heading, c, step, cycles, (s, x, z)) })
    }

    /// Why nobody should get to see this flyer, if it does not fly by the physics or in the simulator.
    pub fn broken(&self) -> Option<String> {
        self.problems().into_iter().next().or_else(|| (!self.flies(self.limit(), 4, 20)).then(|| "no reason found".into()))
    }
}

impl Layout {
    /// The first cell that is not where its timing says within so many cycles, and the tick.
    pub fn stray(&self, limit: usize, cycles: i32) -> Option<(i32, Cell)> {
        let (mut f, from) = (self.flyer(limit), self.quiet());
        (from..from + cycles * self.world.c).find_map(|t| {
            let there = |c: &&Cell| f.get(self.world.heading.turn(Coord::new((c.x + self.world.segments[c.segment].made(t)).into(), c.lane.0.into(), c.lane.1.into()))).is_some_and(|b| b.kind() != Type::Piston);
            let lost = self.cells.iter().find(|c| !there(c)).copied();
            f.tick().ok();
            lost.map(|c| (t, c))
        })
    }
}

/// Does it fly `cycles` cycles of `c` ticks, `step` blocks each, without a single failure?
fn flies(flyer: &Flyer, heading: Heading, c: i32, step: i32, cycles: i64, sample: (u64, u8, u8)) -> bool {
    let mut f = fastsim::clone_flyer(flyer);
    (f.rng_state, f.phase_x, f.phase_z) = sample;
    let mut f = fastsim::FastFlyer::from_flyer(&f);
    let least = |f: &fastsim::FastFlyer| match heading {
        Heading::Sideways => f.minimum_x(),
        Heading::Up => f.to_flyer().blocks().iter().map(|(p, _)| p.y).min().unwrap_or(0),
    };
    let (start, blocks) = (least(&f), f.occupied_count());
    let mut seen = fastsim::Diagnostics::default();
    (1..=cycles).all(|k| {
        (0..c).all(|_| f.tick_diagnosed(&mut seen).is_ok_and(|r| r.extension_failures == 0) && seen.failures.is_empty())
            && (least(&f) - start - k * i64::from(step)).abs() <= i64::from(step) && f.occupied_count() == blocks
    })
}
