//! A flyer as segments and pistons, all placed as they are at tick 0 of the cycle.
use super::bits::Bits;
use super::borders::Borders;
use super::loads::Riders;
use super::physics::{middle, Atom, Joint, Link, On, Piston, Role, Track, World};
use std::collections::{BTreeMap, BTreeSet};

/// So many lanes apart nothing that a flyer does can matter to another one.
const APART: i32 = 4;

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
    /// Smooth stone: does nothing itself, but passes on the power of what faces it, as glue does.
    Stone,
    /// Does nothing.
    Glass,
    /// Glazed terracotta: passes power on too, and glue does not stick to it, so only what is behind it takes it along.
    Terracotta,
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
    /// What `loads` gives, if that had to be counted while it flew: for real flyers with pistons that go along by chance.
    pub counted: Option<Vec<usize>>,
}

impl Layout {
    /// Everything the blocks do to their surroundings.
    pub fn atoms(&self) -> Vec<(Atom, Lane, i32)> {
        let wires: BTreeSet<_> = self.cells.iter().filter(|c| matches!(c.kind, Kind::Glue | Kind::Stone | Kind::Terracotta)).map(|c| (c.segment, c.lane, c.x)).collect();
        let mut out = Vec::new();
        for cell in &self.cells {
            let s = cell.segment;
            match cell.kind {
                Kind::Glue => out.push((Atom::Glue(s), cell.lane, cell.x)),
                Kind::Stone => out.extend([(Atom::Solid(s), cell.lane, cell.x), (Atom::Wire(s), cell.lane, cell.x)]),
                Kind::Glass => out.push((Atom::Solid(s), cell.lane, cell.x)),
                Kind::Terracotta => out.extend([(Atom::Slick(s), cell.lane, cell.x), (Atom::Wire(s), cell.lane, cell.x)]),
                Kind::Redstone | Kind::Rod(_) | Kind::Observer(_) => {
                    out.push((Atom::Solid(s), cell.lane, cell.x));
                    if !matches!(cell.kind, Kind::Observer(_)) {
                        out.push((Atom::Power(s, On::Still), cell.lane, cell.x));
                    }
                    if let Kind::Rod(direction) | Kind::Observer(direction) = cell.kind {
                        let on = if matches!(cell.kind, Kind::Rod(_)) { On::Still } else { On::Pulse };
                        let (lane, x) = step(cell.lane, cell.x, direction);
                        let through = |(r, link): (usize, &Link)| {
                            let there = (link.from, link.on) == (s, on) && wires.contains(&(link.to, lane, x - link.ahead));
                            there.then_some((Atom::Through(r), lane, x - link.ahead))
                        };
                        let before = out.len();
                        if wires.contains(&(s, lane, x)) {
                            out.push((Atom::Power(s, on), lane, x));
                        } else {
                            out.extend(self.world.relays.iter().enumerate().filter_map(through));
                        }
                        if out.len() == before { out.push((Atom::Point(s, on), lane, x)); }
                    }
                }
            }
        }
        out.extend(self.pistons.iter().enumerate().map(|(q, &(lane, x))| (Atom::Piston(q), lane, x)));
        out.extend(self.pistons.iter().enumerate().filter(|one| self.world.pistons[one.0].is_shared()).map(|(q, &(lane, x))| (Atom::Shared(q), lane, x)));
        out.sort();
        out.dedup();
        out
    }

    /// The pistons that make this move of a segment, also if it is shoved along with the one that they push or pull.
    fn strokes(&self, s: usize, tick: usize) -> Vec<usize> {
        let (world, c) = (&self.world, self.world.c);
        let own = |s: usize| (0..world.pistons.len()).filter(|&q| {
            let q = &world.pistons[q];
            q.victim == s && q.roles.iter().flat_map(|r| &r.shots).any(|shot| shot.hits(q.sticky).rem_euclid(c) as usize == tick)
        }).collect::<Vec<_>>();
        let all = own(s);
        if all.is_empty() { world.together.iter().filter(|j| (j.with, j.tick) == (s, tick)).flat_map(|j| own(j.of)).collect() } else { all }
    }

    /// Where the chunk borders can be. That matters to pairs of pistons of which one fires just before its carrier goes, while the other one goes along with its own: each of both has to be in the chunk of whoever
    /// moves the carrier of the other one, and those in two different chunks. Then whichever chunk has its turn first, exactly one fires. An error says why no border can help.
    pub fn borders(&self) -> Result<Borders, String> {
        let (world, mut borders) = (&self.world, Borders::default());
        for (q, piston) in world.pistons.iter().enumerate() {
            for (role, carrier) in piston.roles.iter().filter_map(|role| Some((role, role.leaves?))) {
                let races = |p: &Piston| p.column == piston.column && p.roles.iter().any(|r| r.leaves.is_some() && r.fire() == role.fire());
                let mates: Vec<usize> = (0..world.pistons.len()).filter(|&p| p != q && races(&world.pistons[p])).collect();
                let (&[mate], movers) = (&mates[..], self.strokes(carrier, role.fire() as usize)) else { return Err(format!("piston {q} fires when its carrier goes, and {} others take turns with it", mates.len())) };
                if !world.heading.has_borders() || movers.is_empty() { return Err(format!("piston {q} fires when its carrier goes, and no chunk border is between it and what moves that")); }
                let lane = |q: usize| self.pistons[q].0;
                borders.keep(lane(q), lane(mate), false);
                for mover in movers { borders.keep(lane(mate), lane(mover), true); }
            }
        }
        if borders.is_empty() { Err("there is no place for the chunk borders that its pairs need".into()) } else { Ok(borders) }
    }

    /// Everything that is wrong, in words. Empty: the flyer flies, whatever the order of updates.
    pub fn problems(&self) -> Vec<String> {
        let (atoms, mut out) = (self.atoms(), Vec::new());
        let mut places: Vec<_> = self.cells.iter().map(|c| (c.lane, c.x)).collect();
        places.sort_unstable();
        out.extend(places.windows(2).filter(|w| w[0] == w[1]).map(|w| format!("two blocks at {:?}", w[0])));
        out.extend(self.borders().err());
        let (reach, words) = (self.world.reach(), self.world.words());
        let mut known: BTreeMap<(Atom, Atom, bool), Vec<u64>> = BTreeMap::new();
        let mut lanes: BTreeMap<Lane, Vec<(Atom, i32)>> = BTreeMap::new();
        for &(a, at, x) in &atoms { lanes.entry(at).or_default().push((a, x)); }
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
                let who = if piston.is_shared() { format!("shared block {q} at {lane:?} x {x}") } else { format!("piston {q} at {lane:?} x {x}, fires at {}", role.fire()) };
                if !piston.is_shared() && !self.hits(q, role) {
                    out.push(format!("{who} and misses segment {}", piston.victim));
                }
                let mut carried = near.iter().fold(Bits::default(), |set, &&(a, at, ax)| set.or(&self.world.carried(a, role, at != lane, ax - x)));
                for (p, &(_, y)) in self.pistons.iter().enumerate().filter(|&(p, at)| p != q && at.0 == lane) {
                    carried = self.world.pistons[p].roles.iter().fold(carried, |set, behind| set.or(&role.shoved(behind, y - x)));
                }
                if carried != role.track.moves {
                    out.push(format!("{who}: nobody carries it at ticks {:?}", role.track.moves.clone().minus(&carried)));
                }
                if let Some(t) = (0..self.world.c).find(|&t| role.track.goes(t) && (role.track.goes(t - 1) || role.since(t) < 4) && !piston.either(role, t)) {
                    out.push(format!("{who}: it depends on the order of updates whether it goes along at tick {t}"));
                }
                for &shot in &role.shots {
                    if !near.iter().any(|&&(a, at, ax)| self.world.fires_for(shot, a, piston, role, at != lane, ax - x)) {
                        out.push(format!("piston {q} at {lane:?} x {x} has no power at {}", shot.fire));
                    }
                }
            }
        }
        out.extend(self.pushed().1.into_iter().map(|(s, t)| format!("nothing pushes segment {s} at {t}")));
        for s in 0..self.world.segments.len() {
            let (made, moves) = (self.world.shots(s), self.world.segments[s].moves.count());
            let along = self.world.together.iter().filter(|j| j.with == s && j.blocks.is_none()).count();
            if made > moves || made + along < moves {
                out.push(format!("segment {s} is hit {made} times for {moves} moves"));
            }
            if self.pieces(s) != 1 {
                out.push(format!("segment {s} is in {} pieces", self.pieces(s)));
            }
        }
        out
    }

    /// Is there something for a piston in this role to push or pull?
    // Both searches end: there are only so many pistons and cells.
    #[allow(clippy::maybe_infinite_iter)]
    fn hits(&self, q: usize, role: &Role) -> bool {
        let (piston, (lane, x)) = (&self.world.pistons[q], self.pistons[q]);
        // A push goes on through pistons that are in, if only the victim carries them.
        let passes = |k: i32| !piston.sticky && role.shots.iter().all(|shot| {
            let (t, front) = (shot.fire, x + role.at(shot.fire) + piston.face + k);
            self.world.pistons.iter().zip(&self.pistons).any(|(other, &(at, y))| at == lane && other.roles.iter().all(|r| {
                y + r.at(t) == front && r.track.goes(t) && r.since(t) > 3 && r.carry[t.rem_euclid(self.world.c) as usize].alone() == Some(piston.victim)
            }))
        });
        let hit = x + self.world.contact(piston, role) + (0..).take_while(|&k| passes(k)).count() as i32;
        // Only glue takes the rest of its segment along. Another block does if glue is right in front of it.
        let mine = |x: i32| self.cells.iter().find(|c| c.segment == piston.victim && (c.lane, c.x) == (lane, x)).map(|c| c.kind);
        let ahead = (hit..).map(mine).find(|k| *k == Some(Kind::Glue) || k.is_none());
        ahead != Some(None) && (!piston.sticky || mine(hit) == Some(Kind::Glue))
    }

    /// Which segments a stroke moves besides the one that it hits, at which tick, and which ones push them: with its own blocks, or with a pusher that is in.
    /// The second list: those that nothing there pushes.
    pub fn pushed(&self) -> (Vec<(usize, usize, usize)>, Vec<(usize, usize)>) {
        let (world, mut out, mut left) = (&self.world, vec![], vec![]);
        let mut lanes: BTreeMap<Lane, Vec<&Cell>> = BTreeMap::new();
        for cell in &self.cells { lanes.entry(cell.lane).or_default().push(cell); }
        let strokes: BTreeSet<(usize, usize)> = world.together.iter().filter(|j| j.blocks.is_none()).map(|j| (j.of, j.tick)).collect();
        for (of, tick) in strokes {
            let t = tick as i32;
            let mut todo: Vec<usize> = world.together.iter().filter(|j| (j.of, j.tick, j.blocks) == (of, tick, None)).map(|j| j.with).collect();
            let mut there = vec![of];
            loop {
                let bumps = |s: usize, v: usize| lanes.values().any(|cells| cells.iter().filter(|c| c.segment == s).any(|a| {
                    cells.iter().any(|b| b.segment == v && b.x + world.segments[v].made(t) == a.x + world.segments[s].made(t) + 1)
                }));
                let shoves = |s: usize, v: usize| world.pistons.iter().any(|q| q.victim == v && q.roles.iter().any(|r| r.shoves.has(tick) && r.carry[tick].has(s)));
                let Some(k) = (0..todo.len()).find(|&k| there.iter().any(|&s| shoves(s, todo[k]) || bumps(s, todo[k]))) else { break };
                let v = todo.swap_remove(k);
                // In another order of the pistons any other one that moves then and is right behind it does.
                out.extend((0..world.segments.len()).filter(|&s| s != v && world.segments[s].goes(t) && (shoves(s, v) || bumps(s, v))).map(|s| (s, v, tick)));
                there.push(v);
            }
            left.extend(todo.into_iter().map(|v| (v, tick)));
        }
        (out, left)
    }

    /// The same flyer for other words: segment s becomes segment `new[s]`, and its blocks and pistons go along. The others go, and
    /// segments that nothing became have no blocks yet.
    #[must_use]
    pub fn onto(&self, words: &[Track], new: &[Option<usize>]) -> Layout {
        let mut world = World { heading: self.world.heading, ..World::new(self.world.c, words.to_vec()) };
        (0..new.len()).for_each(|s| if let Some(to) = new[s] { world.slime[to] = self.world.slime[s] });
        let cells = self.cells.iter().filter_map(|c| Some(Cell { segment: new[c.segment]?, ..*c })).collect();
        let roles = |p: &Piston| p.roles.iter().map(|r| r.renamed(|s| new[s])).collect();
        let (pistons, places) = self.world.pistons.iter().zip(&self.pistons)
            .filter_map(|(p, &at)| Some((Piston { victim: new[p.victim]?, roles: roles(p), ..*p }, at))).unzip();
        world.pistons = pistons;
        world.together = self.world.together.iter().filter_map(|j| Some(Joint { of: new[j.of]?, with: new[j.with]?, ..*j })).collect();
        world.relays = self.world.relays.iter().filter_map(|l| Some(Link { from: new[l.from]?, to: new[l.to]?, ..*l })).collect();
        // What was counted holds as long as all of it is still there and moves the same.
        let old = |to: usize| new.iter().position(|&s| s == Some(to)).filter(|&s| words[to] == self.world.segments[s]);
        let counted = self.counted.as_ref().filter(|_| words.len() == new.len()).and_then(|loads| (0..words.len()).map(|to| Some(loads[old(to)?])).collect());
        Layout { world, cells, pistons: places, counted }
    }

    /// Two flyers of the same segments, each with some of them: the other one goes beside this one, as close as they fly without trouble. None if that is nowhere.
    #[must_use]
    pub fn beside(&self, other: &Layout) -> Option<Layout> {
        let ends = |one: &Layout, of: &dyn Fn(Lane, i32) -> i32| {
            let all = one.cells.iter().map(|c| (c.lane, c.x)).chain(one.pistons.iter().copied()).map(|(lane, x)| of(lane, x));
            (all.clone().min().unwrap_or(0), all.max().unwrap_or(0))
        };
        let [y, z, x]: [&dyn Fn(Lane, i32) -> i32; 3] = [&|lane, _| lane.0, &|lane, _| lane.1, &|_, x| x];
        let middle = |of: &dyn Fn(Lane, i32) -> i32| { let ((a, b), (c, d)) = (ends(self, of), ends(other, of)); (a + b - c - d) / 2 };
        let (up, down) = (|of: &dyn Fn(Lane, i32) -> i32| ends(self, of).1 - ends(other, of).0, |of: &dyn Fn(Lane, i32) -> i32| ends(self, of).0 - ends(other, of).1);
        let columns = self.world.pistons.iter().map(|p| p.column + 1).max().unwrap_or(0);
        // The shortest side first, so that many of them do not make a long row.
        let size = |of: &dyn Fn(Lane, i32) -> i32| ends(self, of).1 - ends(self, of).0;
        (1..=APART).find_map(|gap| {
            let mut sides = [(size(y), (up(y) + gap, middle(z))), (size(y), (down(y) - gap, middle(z))), (size(z), (middle(y), up(z) + gap)), (size(z), (middle(y), down(z) - gap))];
            sides.sort_by_key(|side| side.0);
            sides.into_iter().find_map(|(_, by)| {
                let to = |lane: Lane| (lane.0 + by.0, lane.1 + by.1);
                let mut both = self.clone();
                both.world.slime.iter_mut().enumerate().for_each(|(s, slime)| if other.cells.iter().any(|c| c.segment == s) { *slime = other.world.slime[s]; });
                both.cells.extend(other.cells.iter().map(|c| Cell { lane: to(c.lane), x: c.x + middle(x), ..*c }));
                both.world.pistons.extend(other.world.pistons.iter().map(|p| Piston { column: p.column + columns, ..p.clone() }));
                both.pistons.extend(other.pistons.iter().map(|&(lane, at)| (to(lane), at + middle(x))));
                both.world.together.extend(other.world.together.iter().cloned());
                both.world.relays.extend(&other.world.relays);
                both.counted = None;
                both.problems().is_empty().then_some(both)
            })
        })
    }

    /// The same flyer on a clock that starts t ticks later.
    #[must_use]
    pub fn later(&self, t: i32) -> Layout {
        let (mut out, c) = (self.clone(), self.world.c);
        let track = |old: &Track| Track::new(c, Track::later(c, &old.moves, t));
        out.world.segments = self.world.segments.iter().map(track).collect();
        out.cells.iter_mut().for_each(|cell| cell.x += self.world.segments[cell.segment].made(t));
        for (piston, at) in out.world.pistons.iter_mut().zip(&mut out.pistons) {
            let (new, further) = piston.later(c, t);
            *piston = new;
            at.1 += further;
        }
        out.world.together.iter_mut().for_each(|j| j.tick = (j.tick as i32 - t).rem_euclid(c) as usize);
        out.world.relays.iter_mut().for_each(|r| r.ahead += self.world.segments[r.from].made(t) - self.world.segments[r.to].made(t));
        out
    }

    /// The same with one segment instead of two where no piston hits one of them, and only the other one pushes it, always with a block of its own that is not glue.
    #[must_use]
    pub fn bridged(&self) -> Layout {
        let mut out = self.clone();
        let glue = |out: &Layout, at: (Lane, i32), s: usize| out.cells.iter().any(|c| (c.lane, c.x, c.segment, c.kind) == (at.0, at.1, s, Kind::Glue));
        while let Some((back, front)) = (0..out.world.segments.len()).filter(|&s| out.world.pistons.iter().all(|q| q.victim != s)).find_map(|front| {
            let blocks = out.cells.iter().filter(|b| b.segment != front && b.kind != Kind::Glue && glue(&out, (b.lane, b.x + 1), front));
            let back = blocks.map(|b| b.segment).find(|&back| out.world.segments[back].moves == out.world.segments[front].moves && out.world.slime[back] == out.world.slime[front])?;
            Some((back, front))
        }) {
            let new: Vec<_> = (0..out.world.segments.len()).map(|s| { let s = if s == front { back } else { s }; Some(s - usize::from(s > front)) }).collect();
            let words: Vec<_> = out.world.segments.iter().enumerate().filter(|one| one.0 != front).map(|one| one.1.clone()).collect();
            out = out.onto(&words, &new);
            out.world.together.retain(|j| j.of != j.with);
            out.world.relays.retain(|l| l.from != l.to);
        }
        out
    }

    /// Pieces of glue of a segment, plus its other blocks that none of it takes along.
    fn pieces(&self, s: usize) -> usize {
        let mut glue: BTreeSet<_> = self.cells.iter().filter(|c| c.segment == s && c.kind == Kind::Glue).map(|c| (c.lane, c.x)).collect();
        let near = |at: (Lane, i32)| (0..6).map(move |d| step(at.0, at.1, d));
        // Glue holds what touches it, and every block pushes the one in front of it.
        let mut held = glue.clone();
        let mut loose: Vec<&Cell> = self.cells.iter().filter(|c| c.segment == s && c.kind != Kind::Glue).collect();
        loose.sort_by_key(|c| c.x);
        loose.retain(|c| {
            let holds = held.contains(&(c.lane, c.x - 1)) || c.kind != Kind::Terracotta && near((c.lane, c.x)).any(|at| glue.contains(&at));
            if holds {
                held.insert((c.lane, c.x));
            }
            !holds
        });
        let mut pieces: Vec<BTreeSet<(Lane, i32)>> = vec![];
        while let Some(first) = glue.pop_first() {
            let (mut piece, mut front) = (BTreeSet::from([first]), vec![first]);
            while let Some(at) = front.pop() {
                let more: Vec<_> = near(at).filter(|to| glue.remove(to)).collect();
                piece.extend(&more);
                front.extend(more);
            }
            pieces.push(piece);
        }
        // Such a block takes glue in front of it along too, if no piston hits that glue: then all it needs is that something moves the block. Shoves between segments need the right piece.
        if pieces.len() > 1 && !self.world.together.iter().any(|j| j.of == s || j.with == s) {
            let struck: Vec<(Lane, i32)> = self.world.pistons.iter().zip(&self.pistons).filter(|(q, _)| q.victim == s && !q.is_shared())
                .flat_map(|(q, &(lane, x))| q.roles.iter().map(move |role| (lane, x + self.world.contact(q, role)))).collect();
            // A piston may push another block that has glue in front of it, but no further than the first glue.
            let all: BTreeSet<(Lane, i32)> = pieces.iter().flatten().copied().collect();
            let hit = |piece: &BTreeSet<(Lane, i32)>| struck.iter().any(|&(lane, x)| (x..).map(|x| (lane, x)).find(|at| !held.contains(at) || all.contains(at)).is_some_and(|at| piece.contains(&at)));
            let blocks: Vec<&Cell> = self.cells.iter().filter(|c| c.segment == s && c.kind != Kind::Glue).collect();
            if let Some(first) = pieces.iter().position(hit) {
                let mut there = pieces.swap_remove(first);
                while let Some(k) = pieces.iter().position(|piece| !hit(piece) && blocks.iter().any(|b| piece.contains(&(b.lane, b.x + 1))
                    && if b.kind == Kind::Terracotta { there.contains(&(b.lane, b.x - 1)) } else { near((b.lane, b.x)).any(|at| there.contains(&at)) })) {
                    there.extend(pieces.swap_remove(k));
                }
                pieces.push(there);
            }
        }
        pieces.len() + loose.len()
    }

    /// The push limit that it needs.
    pub fn limit(&self) -> usize {
        self.loads().into_iter().max().unwrap_or(0)
    }

    /// The most blocks that each segment moves at once: itself and the pistons it carries.
    pub fn loads(&self) -> Vec<usize> {
        if let Some(loads) = &self.counted {
            return loads.clone();
        }
        let mut own = vec![0; self.world.segments.len()];
        for cell in &self.cells {
            own[cell.segment] += 1;
        }
        let (c, riders) = (self.world.c as usize, self.riders());
        (0..own.len()).map(|s| (0..c).map(|t| {
            let more = self.world.together.iter().filter(|j| (j.of, j.tick) == (s, t)).map(|j| j.blocks.unwrap_or(own[j.with]));
            own[s] + more.sum::<usize>() + riders[s * c + t] as usize
        }).max().unwrap_or(own[s])).collect()
    }

    /// Per segment and tick: the most pistons that it carries then, with those of segments that the same stroke moves.
    pub fn riders(&self) -> Vec<u16> {
        let (n, c) = (self.world.segments.len(), self.world.c as usize);
        let mut riders = Riders::new(n, c);
        let mut columns: BTreeMap<usize, Vec<&Piston>> = BTreeMap::new();
        self.world.pistons.iter().for_each(|q| columns.entry(q.column).or_default().push(q));
        for column in columns.values() {
            riders.column(column.iter().map(|q| q.firings().count()).max().unwrap_or(0), column.len(), 0);
            for (k, q) in column.iter().enumerate() {
                for (j, role) in q.firings().enumerate().flat_map(|(j, roles)| roles.iter().map(move |role| (j, role))) {
                    for t in role.track.moves.iter() {
                        for s in role.carry[t].iter() {
                            let with = self.world.together.iter().filter(|o| (o.with, o.tick, o.blocks) == (s, t, None)).map(|o| o.of);
                            with.chain([s]).for_each(|s| riders.add(k, j, s, t / 64, 1 << (t % 64)));
                        }
                    }
                }
            }
            riders.done();
        }
        riders.most()
    }
}

#[cfg(test)]
mod tests {
    use super::super::{import, timing::Timing};
    use super::*;

    #[test]
    fn it_is_the_same_flyer_when_its_segments_have_other_numbers() {
        // The last four: a stroke that moves two segments whole, one that takes some blocks of another one, pistons that go along by chance, and ones that fire twice in a cycle beside one that fires once.
        for name in ["pl6/ring8_2p5", "pl16/six_segments_3p33", "pl34/ab_push_pull_7body", "pl43/mv4_symmetric_easy", "pl21/extra_piston_every_second_cycle_318"] {
            let file = format!("{}/../flyers/bank/{name}.flyer", env!("CARGO_MANIFEST_DIR"));
            let layout = import::layout(&fastflyer::Flyer::load(&file).unwrap()).unwrap();
            let n = layout.world.segments.len();
            // Segment s becomes the one after it, and back.
            let turned = |layout: &Layout, by: usize| {
                let words: Vec<Track> = (0..n).map(|to| layout.world.segments[(to + n - by) % n].clone()).collect();
                layout.onto(&words, &(0..n).map(|s| Some((s + by) % n)).collect::<Vec<_>>())
            };
            let other = turned(&layout, 1);
            assert_eq!(other.problems(), Vec::<String>::new(), "{name}");
            assert_eq!((0..n).map(|s| other.loads()[(s + 1) % n]).collect::<Vec<_>>(), layout.loads(), "{name}");
            assert_eq!(turned(&other, n - 1).world.together, layout.world.together, "{name}");
            assert!(Timing::of(&turned(&other, n - 1)).unwrap() == Timing::of(&layout).unwrap(), "{name}");
            assert!(other.flies(other.limit(), 1, 10), "{name}");
        }
    }
}
