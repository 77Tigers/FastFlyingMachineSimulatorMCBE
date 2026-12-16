//! The timing of a graph, and the kinds of pistons that can carry it out.
//!
//! A move of the timing (Y moves at tick t, by a piston that X brought) becomes one or more `Spot`s: a piston with
//! exact blocks around it. `physics` decides which spots work, so a timing that cannot be built gives no spots.
use super::layout::{step, Lane, Layout};
use super::physics::{Atom, Offsets, On, Piston, Role, Track, World, REACH};
use std::collections::{BTreeMap, HashMap};
use std::sync::atomic::{AtomicUsize, Ordering};

/// In a way, the letter of segment 0; a dot is nobody.
const FIRST: u8 = b'0';

/// What `tools/graph_build.mjs` prints: a word per segment, the moves, and per move the ways that its piston can
/// spend the cycle (tick by tick: the segment that carries it).
pub struct Timing {
    /// Any segment may make the moves of any other: a move can be there several times, one is enough.
    pub free: bool,
    pub c: i32,
    pub words: Vec<Track>,
    pub moves: Vec<Move>,
}

pub struct Move {
    pub victim: usize,
    pub tick: i32,
    pub pull: bool,
    pub source: usize,
    /// Per way, for each tick: the segment that carries the piston, if any.
    pub ways: Vec<Vec<Option<usize>>>,
}

impl Timing {
    pub fn read(text: &str) -> Result<Self, String> {
        let (mut words, mut moves, mut c, mut free) = (vec![], Vec::<Move>::new(), 0, false);
        for line in text.lines() {
            let part: Vec<&str> = line.split_whitespace().collect();
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<usize>().ok()).ok_or(format!("bad line: {line}"));
            match part.first() {
                None => {}
                Some(&"free") => free = true,
                Some(&"word") => {
                    c = part[1].len() as i32;
                    words.push(Track::new(c, part[1].bytes().enumerate().fold(0, |w, (t, b)| w | ((b == b'1') as u64) << t)));
                }
                Some(&"move") => moves.push(Move { victim: number(1)?, tick: number(2)? as i32, pull: part[3] == "pull", source: number(4)?, ways: vec![] }),
                Some(&"way") => {
                    let m = moves.last_mut().ok_or("way before move")?;
                    m.ways.push(part[1].bytes().map(|b| b.checked_sub(FIRST).map(usize::from)).collect());
                }
                _ => return Err(format!("bad line: {line}")),
            }
        }
        Ok(Timing { free, c, words, moves })
    }

    pub fn write(&self) -> String {
        let mut out = String::new();
        for word in &self.words {
            out += &format!("word {}\n", (0..self.c).map(|t| if word.goes(t) { '1' } else { '0' }).collect::<String>());
        }
        for m in &self.moves {
            out += &format!("move {} {} {} {}\n", m.victim, m.tick, if m.pull { "pull" } else { "push" }, m.source);
            for way in &m.ways {
                out += &format!("way {}\n", way.iter().map(|by| by.map_or('.', |s| (FIRST + s as u8) as char)).collect::<String>());
            }
        }
        out
    }

    /// The timing that a real flyer has.
    pub fn of(layout: &Layout) -> Result<Self, String> {
        let world = &layout.world;
        let mut moves: Vec<Move> = vec![];
        for q in &world.pistons {
            for role in &q.roles {
                let tick = (role.fire + if q.sticky { 2 } else { 0 }) % world.c;
                // The last to carry it before it fired, other than the victim, brought it.
                let by = |back: i32| role.carry[(role.fire - back).rem_euclid(world.c) as usize] & !(1 << q.victim);
                let source = (1..world.c).map(by).find(|&c| c != 0).ok_or("a piston that nobody brings")?.trailing_zeros() as usize;
                let way = (0..world.c).map(|t| {
                    let carry = role.carry[t as usize];
                    let one = if carry >> source & 1 == 1 && !(world.touches(q, role, t) && carry >> q.victim & 1 == 1) { 1 << source } else { carry };
                    (one != 0).then_some(one.trailing_zeros() as usize)
                }).collect();
                let at = moves.iter().position(|m| m.victim == q.victim && m.tick == tick).unwrap_or(moves.len());
                if at == moves.len() {
                    moves.push(Move { victim: q.victim, tick, pull: q.sticky, source, ways: vec![] });
                }
                if moves[at].source != source || moves[at].pull != q.sticky {
                    return Err("pistons of different segments share a move".into());
                }
                if !moves[at].ways.contains(&way) {
                    moves[at].ways.push(way);
                }
            }
        }
        Ok(Timing { free: false, c: world.c, words: world.segments.clone(), moves })
    }
}

/// A block of a segment, seen from the piston: in a lane beside it or in its own, `dx` further (at tick 0).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Near {
    pub segment: usize,
    pub side: bool,
    pub dx: i32,
}

/// Power for a piston from beside it: from a redstone block or through glue, or from an observer that faces it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Feed {
    pub on: On,
    pub direct: bool,
    pub near: Near,
}

impl Feed {
    pub fn atom(&self) -> Atom {
        if self.direct { Atom::Point(self.near.segment, self.on) } else { Atom::Power(self.near.segment, self.on) }
    }
}

/// A piston with everything it needs. `World::pistons` has the piston of every spot, with the same number.
#[derive(Clone, Debug)]
pub struct Spot {
    /// The segment that brings the piston.
    pub source: usize,
    /// The block of the victim that it pushes or pulls, in its own lane.
    pub contact: i32,
    /// Redstone blocks from there on, before the glue that they push: the piston does not stick to its victim then.
    pub plate: i32,
    /// Sets of glue that carry it; one set is enough.
    pub covers: Vec<Vec<Near>>,
    pub feeds: Vec<Feed>,
    /// Also works if both segments are of the same material.
    pub same: bool,
}

/// Moves of one segment that the pistons of an arrow have to make: ticks as bits. They can be shared out in several
/// ways: each piston its own move, or columns that fire in random order. If the arrows are free, all moves of the
/// segment, whoever brings the pistons.
pub struct Group {
    pub victim: usize,
    pub moves: u64,
    /// Per set of moves that one piston or column can make: the spots for its pistons. All pistons of a column must
    /// be of the same `Piston::column`.
    pub sets: BTreeMap<u64, Vec<usize>>,
}

pub struct Plan {
    pub world: World,
    pub spots: Vec<Spot>,
    pub groups: Vec<Group>,
    /// Per segment: its knot, the segments whose materials follow from each other, and which of both it has in there.
    pub knots: Vec<(usize, bool)>,
    /// Offsets that clash, for pairs that were asked for: of blocks, and of the piston at hand with blocks.
    known: [HashMap<(Atom, Atom, bool), Offsets>; 2],
}

/// A block near a piston: its lane and x, from the piston at tick 0.
type Block = (Atom, Lane, i32);

/// The most ways to keep for one piston or column.
const WAYS: usize = 6;

impl Plan {
    pub fn new(timing: &Timing) -> Result<Self, String> {
        let mut arrows: BTreeMap<_, Vec<&Move>> = BTreeMap::new();
        timing.moves.iter().for_each(|m| arrows.entry((m.victim, m.source, m.pull)).or_default().push(m));
        let arrows: Vec<_> = arrows.into_iter().collect();
        // Every arrow has its own plan, made by any of some threads. Then they are put together.
        let next = AtomicUsize::new(0);
        let work = || {
            let mut known = [HashMap::new(), HashMap::new()];
            std::iter::from_fn(|| {
                let i = next.fetch_add(1, Ordering::Relaxed);
                let mut part = Plan::empty(timing);
                part.known = std::mem::take(&mut known);
                part.arrow(&arrows.get(i)?.1);
                known = std::mem::take(&mut part.known);
                Some((i, part))
            }).collect::<Vec<_>>()
        };
        let mut parts: Vec<(usize, Plan)> = std::thread::scope(|scope| {
            let threads: Vec<_> = (0..8.min(arrows.len())).map(|_| scope.spawn(work)).collect();
            threads.into_iter().flat_map(|t| t.join().unwrap()).collect()
        });
        parts.sort_by_key(|p| p.0);
        let mut plan = Plan::empty(timing);
        for (i, part) in parts {
            let ((victim, source, pull), moves) = &arrows[i];
            let group = part.groups.into_iter().next().unwrap();
            if !timing.free && !plan.covers(&group, group.moves, None) {
                let at: Vec<_> = moves.iter().map(|m| m.tick).collect();
                return Err(format!("no piston of segment {source} can {} segment {victim} at ticks {at:?}", if *pull { "pull" } else { "push" }));
            }
            let from = plan.spots.len();
            plan.spots.extend(part.spots);
            plan.world.pistons.extend(part.world.pistons.into_iter().map(|p| Piston { column: p.column + from, ..p }));
            let g = match plan.groups.iter().position(|g| timing.free && g.victim == *victim) {
                Some(g) => g,
                None => {
                    plan.groups.push(Group { victim: *victim, moves: 0, sets: BTreeMap::new() });
                    plan.groups.len() - 1
                }
            };
            plan.groups[g].moves |= group.moves;
            for (set, spots) in group.sets {
                plan.groups[g].sets.entry(set).or_default().extend(spots.into_iter().map(|s| s + from));
            }
        }
        plan.groups.sort_by_key(|g| g.victim);
        if let Some(g) = plan.groups.iter().find(|g| !plan.covers(g, g.moves, None)) {
            return Err(format!("nothing can move segment {} at all its ticks", g.victim));
        }
        plan.knots = plan.tie()?;
        Ok(plan)
    }

    fn empty(timing: &Timing) -> Self {
        let world = World { c: timing.c, segments: timing.words.clone(), slime: vec![true; timing.words.len()], pistons: vec![] };
        Plan { world, spots: vec![], groups: vec![], knots: vec![], known: [HashMap::new(), HashMap::new()] }
    }

    /// Adds the group of one arrow: all these moves, by pistons of one segment.
    fn arrow(&mut self, moves: &[&Move]) {
        let all = moves.iter().fold(0, |set, m| set | 1u64 << m.tick);
        let mut sets = BTreeMap::new();
        for part in 1u64..1 << moves.len() {
            if moves[0].pull && part.count_ones() > 1 {
                continue; // sticky pistons cannot wait for each other
            }
            let some: Vec<&Move> = (0..moves.len()).filter(|i| part >> i & 1 == 1).map(|i| moves[i]).collect();
            let spots = self.column(&some);
            if !spots.is_empty() {
                sets.insert(some.iter().fold(0, |set, m| set | 1 << m.tick), spots);
            }
        }
        self.groups.push(Group { victim: moves[0].victim, moves: all, sets });
    }

    /// Does this spot work with these materials (as bits)?
    pub fn suits(&self, spot: usize, slime: u64) -> bool {
        let (a, b) = (self.spots[spot].source, self.world.pistons[spot].victim);
        self.spots[spot].same || slime >> a & 1 != slime >> b & 1
    }

    /// Can the sets of a group make all of these moves? `slime`: with these materials.
    pub fn covers(&self, group: &Group, moves: u64, slime: Option<u64>) -> bool {
        moves == 0 || group.sets.iter().any(|(&set, spots)| set & !moves == 0 && set >> moves.trailing_zeros() & 1 == 1
            && slime.is_none_or(|slime| spots.iter().any(|&s| self.suits(s, slime))) && self.covers(group, moves & !set, slime))
    }

    /// The segments that bring pistons to a group.
    fn bringers(&self, group: &Group) -> Vec<usize> {
        let mut all: Vec<usize> = group.sets.values().flatten().map(|&s| self.spots[s].source).collect();
        all.sort();
        all.dedup();
        all
    }

    /// Pairs of segments that share pistons.
    pub fn pairs(&self) -> Vec<(usize, usize)> {
        self.groups.iter().flat_map(|g| self.bringers(g).into_iter().map(|s| (s, g.victim))).collect()
    }

    fn tie(&self) -> Result<Vec<(usize, bool)>, String> {
        let n = self.world.segments.len();
        let apart: Vec<(usize, usize)> = self.groups.iter().filter(|g| !self.covers(g, g.moves, Some(0)))
            .filter_map(|g| if let [source] = self.bringers(g)[..] { Some((source, g.victim)) } else { None }).collect();
        let mut knots: Vec<Option<(usize, bool)>> = vec![None; n];
        for first in 0..n {
            if knots[first].is_some() {
                continue;
            }
            knots[first] = Some((first, false));
            let mut todo = vec![first];
            while let Some(a) = todo.pop() {
                let mine = knots[a].unwrap().1;
                for b in apart.iter().filter_map(|&(s, v)| if s == a { Some(v) } else if v == a { Some(s) } else { None }) {
                    match knots[b] {
                        None => {
                            knots[b] = Some((first, !mine));
                            todo.push(b);
                        }
                        Some((_, other)) if other == mine => return Err("it needs a third material".into()),
                        _ => {}
                    }
                }
            }
        }
        Ok(knots.into_iter().flatten().collect())
    }

    /// Spots for pistons that share these moves at random (one move: a piston of its own).
    fn column(&mut self, moves: &[&Move]) -> Vec<usize> {
        let mut choices: Vec<Vec<&Vec<Option<usize>>>> = vec![vec![]];
        for m in moves {
            choices = choices.iter().flat_map(|c| m.ways.iter().map(move |w| [c.clone(), vec![w]].concat())).collect();
            choices.truncate(400);
        }
        let (mut out, mut count) = (vec![], 0);
        for ways in choices {
            if count == WAYS {
                break;
            }
            let (first, column) = (moves[0], self.world.pistons.len());
            let face = if first.pull { -1 } else { 1 };
            let mut roles: Vec<Role> = moves.iter().zip(&ways).map(|(m, way)| {
                let track = Track::new(self.world.c, way.iter().enumerate().fold(0, |w, (t, by)| w | (by.is_some() as u64) << t));
                let fire = (m.tick - if m.pull { 2 } else { 0 }).rem_euclid(self.world.c);
                Role { track, fire, x: 0, carry: vec![0; self.world.c as usize], wait: 0 }
            }).collect();
            let mut piston = Piston { sticky: first.pull, face, victim: first.victim, column, roles: vec![] };
            // Every role must act on the same block: shift the others to the contact of the first.
            let contacts: Vec<i32> = roles.iter().map(|r| self.world.contact(&piston, r)).collect();
            for (role, contact) in roles.iter_mut().zip(&contacts) {
                role.x = contacts[0] - contact;
            }
            for role in &mut roles {
                // Both segments of the arrow may carry it, in any order. But a pusher that touches its victim goes with
                // that only: the other would push it into the victim.
                for t in (0..self.world.c).filter(|&t| role.track.goes(t)) {
                    let touches = !first.pull && self.world.touches(&piston, role, t);
                    role.carry[t as usize] = if touches { 1 << first.victim } else { 1 << first.victim | 1 << first.source };
                    if touches && role.fire != t && moves.iter().any(|m| m.tick == t) {
                        role.wait |= 1 << t;
                    }
                }
            }
            piston.roles = roles;
            // Longer rows of redstone only if nothing else works.
            let mut spots: Vec<usize> = vec![];
            for plate in 0..=if first.pull { 0 } else { 3 } {
                if plate < 2 || spots.is_empty() {
                    spots.extend(self.spot(piston.clone(), contacts[0], plate, first.source));
                }
            }
            count += !spots.is_empty() as usize;
            out.extend(spots);
        }
        out
    }

    fn spot(&mut self, piston: Piston, contact: i32, plate: i32, source: usize) -> Option<usize> {
        let id = self.world.pistons.len();
        self.world.pistons.push(piston);
        self.known[1].clear();
        let spot = self.surroundings(id, contact, plate, source);
        if spot.is_none() {
            self.world.pistons.pop();
        }
        self.spots.push(spot?);
        Some(id)
    }

    fn surroundings(&mut self, id: usize, contact: i32, plate: i32, source: usize) -> Option<Spot> {
        let (world, q) = (&self.world, &self.world.pistons[id]);
        let fits = |atom: Atom, side: bool| {
            let bad = world.clash(Atom::Piston(id), atom, side);
            move |dx: i32| dx.abs() <= REACH && bad >> (dx + REACH) & 1 == 0
        };
        let blocks = [Atom::Glue(q.victim), Atom::Solid(q.victim), Atom::Power(q.victim, On::Still)];
        if !fits(blocks[0], false)(contact + plate) || !(0..plate).all(|k| blocks[1..].iter().all(|&a| fits(a, false)(contact + k))) {
            return None;
        }
        // The ticks of each role at which nobody carries the piston yet.
        let open: Vec<u64> = q.roles.iter().map(|r| r.track.moves & !world.carried(blocks[(plate > 0) as usize], r, false, contact)).collect();
        let mut cells = vec![];
        let mut segments = vec![source, q.victim];
        segments.dedup();
        for &segment in &segments {
            for side in [true, false] {
                let fits = fits(Atom::Glue(segment), side);
                for dx in -REACH..=REACH {
                    let carried: Vec<u64> = q.roles.iter().zip(&open).map(|(r, o)| o & world.carried(Atom::Glue(segment), r, side, dx)).collect();
                    if carried.iter().any(|&c| c != 0) && fits(dx) && (side || dx != contact) {
                        cells.push((Near { segment, side, dx }, carried));
                    }
                }
            }
        }
        // The smallest sets that carry it all the time.
        let mut covers: Vec<Vec<Near>> = vec![];
        for size in 0..=3 {
            choose(&cells, size, 0, &open, &mut vec![], &mut covers);
            if !covers.is_empty() {
                break;
            }
        }
        let mut feeds = vec![];
        for segment in 0..world.segments.len() {
            for on in [On::Still, On::Pulse] {
                for (atom, side) in [(Atom::Power(segment, on), true), (Atom::Power(segment, on), false), (Atom::Point(segment, on), false)] {
                    let direct = matches!(atom, Atom::Point(..));
                    if direct && on == On::Still {
                        continue;
                    }
                    let fits = fits(atom, side);
                    // Power through glue: that glue must not disturb the piston.
                    let glue = world.clash(Atom::Piston(id), Atom::Glue(segment), side);
                    let fits = |dx: i32| fits(dx) && (direct || on == On::Still || glue >> (dx + REACH) & 1 == 0);
                    feeds.extend((-REACH..=REACH).filter(|&dx| fits(dx) && q.roles.iter().all(|r| world.fires(atom, q, r, side, dx)))
                        .map(|dx| Feed { on, direct, near: Near { segment, side, dx } }));
                }
            }
        }
        let mut spot = Spot { source, contact, plate, covers, feeds, same: false };
        let pairs: Vec<Vec<bool>> = spot.covers.iter().map(|c| spot.feeds.iter().map(|f| self.fit(id, &spot, c, f, false)).collect()).collect();
        let covers: Vec<_> = spot.covers.iter().zip(&pairs).filter(|p| p.1.contains(&true)).map(|p| p.0.clone()).collect();
        let feeds: Vec<_> = spot.feeds.iter().enumerate().filter(|f| pairs.iter().any(|p| p[f.0])).map(|f| *f.1).collect();
        (spot.covers, spot.feeds) = (covers, feeds);
        spot.same = spot.covers.iter().any(|c| spot.feeds.iter().any(|f| self.fit(id, &spot, c, f, true)));
        (!spot.covers.is_empty()).then_some(spot)
    }

    /// Do this glue and this power fit around the piston at the same time, on some side of it?
    fn fit(&mut self, id: usize, spot: &Spot, cover: &[Near], feed: &Feed, same: bool) -> bool {
        let q = &self.world.pistons[id];
        let (v, face) = (q.victim, q.face);
        let lanes = |n: &Near| if n.side { vec![(1, 0), (-1, 0), (0, 1), (0, -1)] } else { vec![(0, 0)] };
        // For every block that it needs: its options.
        let mut needs: Vec<Vec<Vec<Block>>> = vec![vec![(0..spot.plate).flat_map(|k| [Atom::Solid(v), Atom::Power(v, On::Still)].map(|a| (a, (0, 0), spot.contact + k)))
            .chain([(Atom::Glue(v), (0, 0), spot.contact + spot.plate)]).collect()]];
        needs.extend(cover.iter().map(|n| lanes(n).into_iter().map(|l| vec![(Atom::Glue(n.segment), l, n.dx)]).collect()));
        let (s, dx) = (feed.near.segment, feed.near.dx);
        needs.push(if feed.direct {
            (0..6).filter(|&d| d != if face == 1 { 0 } else { 1 }).map(|d| {
                let (l, x) = step((0, 0), dx, d);
                vec![(feed.atom(), (0, 0), dx), (Atom::Solid(s), l, x)]
            }).collect()
        } else {
            let block = if feed.on == On::Still { Atom::Solid(s) } else { Atom::Glue(s) };
            lanes(&feed.near).into_iter().map(|l| vec![(feed.atom(), l, dx), (block, l, dx)]).collect()
        });
        self.fit_rest(&needs, &mut vec![(Atom::Piston(id), (0, 0), 0)], same)
    }

    fn fit_rest(&mut self, needs: &[Vec<Vec<Block>>], have: &mut Vec<Block>, same: bool) -> bool {
        let Some((first, rest)) = needs.split_first() else { return true };
        let count = have.len();
        for option in first {
            if option.iter().all(|&new| (0..count).all(|i| !self.clash(have[i], new, same))) {
                have.extend(option);
                if self.fit_rest(rest, have, same) {
                    return true;
                }
                have.truncate(count);
            }
        }
        false
    }

    /// Do these two get in each other's way? `same`: all segments are of the same material.
    fn clash(&mut self, a: Block, b: Block, same: bool) -> bool {
        let apart = (a.1.0 - b.1.0).abs() + (a.1.1 - b.1.1).abs();
        if a == b || apart > 1 || (a.2 - b.2).abs() > REACH {
            return false;
        }
        let (one, two) = match (a.0, b.0) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => (Atom::Solid(s), Atom::Solid(f)),
            pair => pair,
        };
        let world = &self.world;
        let of_piston = matches!(one, Atom::Piston(_)) || matches!(two, Atom::Piston(_));
        let bad = self.known[of_piston as usize].entry((one, two, apart == 1)).or_insert_with(|| world.clash(one, two, apart == 1));
        *bad >> (b.2 - a.2 + REACH) & 1 == 1
    }
}

/// Sets of `left` more cells that carry all `open` ticks.
fn choose(cells: &[(Near, Vec<u64>)], left: usize, from: usize, open: &[u64], set: &mut Vec<Near>, out: &mut Vec<Vec<Near>>) {
    if open.iter().all(|&o| o == 0) {
        if left == 0 {
            out.push(set.clone());
        }
        return;
    }
    if left == 0 {
        return;
    }
    for (i, (near, carried)) in cells.iter().enumerate().skip(from) {
        if open.iter().zip(carried).any(|(o, c)| o & c != 0) {
            set.push(*near);
            let rest: Vec<u64> = open.iter().zip(carried).map(|(o, c)| o & !c).collect();
            choose(cells, left - 1, i + 1, &rest, set, out);
            set.pop();
        }
    }
}
