//! The pistons of one arrow: for some of its moves, made by one piston or by a column of pistons that take turns, the blocks around them that
//! work.
//!
//! A piston can make a move in several ways. All that a column does hangs on the block that it pushes or pulls, so here that one is the origin
//! (at tick 0), and what a piston needs for one move in one way is only worked out once (`Part`). Then ways are put together as long as there is
//! glue that can carry them all and something that can power them all.
use super::bits::Bits;
use super::build::Mixer;
use super::layout::{step, Lane};
use super::physics::{Atom, Carry, On, Piston, Role, Track, World};
use super::plan::{Feed, Near, Plan, Share, Spot};
use super::timing::{Move, Way, Without};
use std::collections::{HashMap, HashSet};

/// When the moves of an arrow can be shared in more ways than this, only some of them are tried.
const MANY: usize = 300;

/// A block near a piston: its lane and x, from the origin.
type Block = (Atom, Lane, i32);

/// A piston that makes one move in one way.
struct Part {
    piston: Piston,
    tick: usize,
    /// The ticks at which it touches what it pushes without firing: it may have power then, if another one of its column fires.
    touch: Bits,
    /// The tick at which its source brings it.
    brings: usize,
    /// The ticks at which something has to carry it, besides the glue that it pushes or pulls, or the redstone block in its place.
    open: [Bits; 2],
    /// The cells of the arrow that may have glue, and for every tick those that carry it then.
    free: Bits,
    carry: Vec<Bits>,
    /// Per feed of the arrow: where it would have to be, if that works.
    feeds: Vec<Option<i32>>,
    /// Which blocks are in its way, and when power in a place would be wrong, of those that were asked for.
    clashes: HashMap<Block, bool>,
    wrong: HashMap<Block, Bits>,
}

impl Part {
    fn new(world: &World, m: &Move, way: &Way) -> Self {
        let (c, face) = (world.c, if m.pull { -1 } else { 1 });
        let track = Track::new(c, way.by.iter().enumerate().filter(|b| b.1.is_some()).map(|b| b.0).collect());
        let fire = (m.tick - if m.pull { 2 + way.hold } else { 0 }).rem_euclid(c);
        let ago = (1..c).find(|ago| way.by[(fire - ago).rem_euclid(c) as usize] == Some(m.source)).unwrap_or(0);
        let mut role = Role { track, fire, hold: way.hold, x: 0, carry: vec![Carry::default(); c as usize], wait: Bits::default(), ago };
        let mut piston = Piston { sticky: m.pull, face, victim: m.victim, column: 0, roles: vec![] };
        role.x = -world.contact(&piston, &role);
        let mut touch = Bits::default();
        // Any segments that move may carry it, in any order, until its source brings it; from then on only both of its arrow. But a pusher that
        // touches its victim goes with that only: others would push it into the victim.
        for t in (0..c).filter(|&t| role.track.goes(t)) {
            let pushes = !m.pull && world.contact(&piston, &role) + world.segments[m.victim].made(t) == role.at(t) + face;
            let carry = &mut role.carry[t as usize];
            carry.add(m.victim);
            if pushes {
                if t != fire {
                    touch.add(t as usize);
                }
            } else {
                carry.add(m.source);
                carry.any = (fire - t).rem_euclid(c) > ago;
            }
        }
        let brings = (fire - ago).rem_euclid(c) as usize;
        let open = [Atom::Glue(m.victim), Atom::Solid(m.victim)].map(|a| role.track.moves.clone().minus(&world.carried(a, &role, false, 0)).or(&Bits::one(brings)));
        piston.roles.push(role);
        Part { piston, tick: m.tick as usize, touch, brings, open, free: Bits::default(), carry: vec![Bits::default(); c as usize], feeds: vec![], clashes: HashMap::new(), wrong: HashMap::new() }
    }
    fn role(&self) -> &Role {
        &self.piston.roles[0]
    }
}

/// Some moves and a way for each: what is being put together. Every part is the number of a move and of a way.
struct Column {
    parts: Vec<(usize, usize)>,
    /// Per part: the ticks at which it may have power although another one fires.
    waits: Vec<Bits>,
    /// The cells that may have glue, and the feeds that work for all.
    free: Bits,
    feeds: Vec<Option<i32>>,
}

struct Arrow<'a> {
    world: &'a World,
    without: Without,
    victim: usize,
    source: usize,
    /// Per move and way.
    parts: Vec<Vec<Part>>,
    /// Where glue can carry any of them, the source first, and which of these are for the source.
    cells: Vec<Near>,
    own: Bits,
    feeds: Vec<Feed>,
    /// Which pairs of blocks clash at an offset, of those that were asked for.
    clashes: HashMap<(Atom, Atom, bool, i32), bool>,
}

/// The sets of at most `most` of `n` moves that pistons may share. Of a long list of moves there are far too many: then the small sets, those that
/// follow each other, and what random ways to divide all moves are made of. With every set also those that are as many moves later, for the images
/// of a flyer with symmetry.
fn parts(n: usize, most: usize) -> Vec<Vec<usize>> {
    let mut all: Vec<Vec<usize>> = (0..n).map(|i| vec![i]).collect();
    let mut before = 0;
    for _ in 1..most {
        let more: Vec<Vec<usize>> = all[before..].iter().flat_map(|part| (part[part.len() - 1] + 1..n).map(|i| [&part[..], &[i]].concat())).collect();
        if all.len() + more.len() > MANY {
            break;
        }
        before = all.len();
        all.extend(more);
    }
    let small = all.last().map_or(0, Vec::len);
    if small == most {
        return all;
    }
    let mut seen: HashSet<Vec<usize>> = all.iter().cloned().collect();
    let mut add = |part: &[usize]| for later in 0..n {
        let mut part: Vec<usize> = part.iter().map(|i| (i + later) % n).collect();
        part.sort();
        if seen.insert(part.clone()) {
            all.push(part);
        }
    };
    (small + 1..=most).for_each(|length| add(&(0..length).collect::<Vec<_>>()));
    let mut mixer = Mixer(0);
    for _ in 0..MANY / n {
        let mut order: Vec<usize> = (0..n).collect();
        mixer.shuffle(&mut order);
        order.chunks(small + 1 + mixer.below(most - small)).for_each(&mut add);
    }
    all
}

/// Adds a group to the plan for one arrow: pistons that make at most `count` of these moves.
pub(super) fn arrow(plan: &mut Plan, moves: &[Move], count: usize) {
    let world = plan.world.clone();
    let mut arrow = Arrow::new(&world, plan.without, moves);
    let mut shares = vec![];
    // Sticky pistons cannot wait for each other.
    for part in parts(moves.len(), if moves[0].pull { 1 } else { count.min(moves.len()) }) {
        let (first, mut spots) = (plan.spots.len(), vec![]);
        arrow.ways(&part, &mut vec![], &mut spots);
        // All spots with the same ways are for the same columns.
        for (column, (piston, spot)) in spots.into_iter().enumerate().flat_map(|(k, same)| same.into_iter().map(move |one| (first + k, one))) {
            plan.world.pistons.push(Piston { column, ..piston });
            plan.spots.push(spot);
        }
        if plan.spots.len() > first {
            shares.push(Share { arrow: 0, moves: part.iter().map(|&i| moves[i].tick as usize).collect(), spots: (first..plan.spots.len()).collect() });
        }
    }
    plan.groups.push(super::plan::Group { victim: moves[0].victim, moves: moves.iter().map(|m| m.tick as usize).collect(), counts: vec![], arrows: vec![], shares });
}

impl<'a> Arrow<'a> {
    fn new(world: &'a World, without: Without, moves: &[Move]) -> Self {
        let (victim, source, n) = (moves[0].victim, moves[0].source, world.segments.len());
        let mut parts: Vec<Vec<Part>> = moves.iter().map(|m| m.ways.iter().map(|way| Part::new(world, m, way)).collect()).collect();
        let mut arrow = Arrow { world, without, victim, source, parts: vec![], cells: vec![], own: Bits::default(), feeds: vec![], clashes: HashMap::new() };
        for segment in [source].into_iter().chain((0..n).filter(|&s| s != source)) {
            for side in [true, false] {
                let carriers: Vec<Vec<Bits>> = parts.iter().flatten().map(|p| world.carriers(segment, p.role(), side)).collect();
                for dx in (-world.reach()..=world.reach()).filter(|&dx| side || dx != 0) {
                    let ticks = || carriers.iter().map(|ticks| &ticks[(dx + world.reach()) as usize]);
                    if !parts.iter().flatten().zip(ticks()).any(|(p, ticks)| p.open.iter().any(|open| open.meets(ticks))) {
                        continue;
                    }
                    let cell = arrow.cells.len();
                    arrow.cells.push(Near { segment, side, dx });
                    if segment == source {
                        arrow.own.add(cell);
                    }
                    for (p, ticks) in parts.iter_mut().flatten().zip(ticks()) {
                        if world.trouble(Atom::Glue(segment), &p.piston, side, dx).next().is_none() {
                            p.free.add(cell);
                            ticks.iter().for_each(|t| p.carry[t].add(cell));
                        }
                    }
                }
            }
        }
        for segment in 0..n {
            for (on, glue, direct, block) in [(On::Still, false, false, "redstone"), (On::Still, true, false, "rod"), (On::Pulse, true, false, "observer"), (On::Pulse, false, true, "observer")] {
                for side in if direct { &[false][..] } else { &[true, false] }.iter().copied().filter(|_| !without.has(block)) {
                    let feed = Feed { on, direct, glue, near: Near { segment, side, dx: 0 } };
                    arrow.feeds.push(feed);
                    for p in parts.iter_mut().flatten() {
                        // It is beside the piston, behind it or (an observer) faces it when that fires: only one place is.
                        let dx = world.beside(segment, p.role(), if side || direct { 0 } else { -p.piston.face });
                        p.feeds.push(world.fires(feed.atom(), &p.piston, p.role(), side, dx).then_some(dx));
                    }
                }
            }
        }
        arrow.parts = parts;
        arrow
    }

    /// All ways in which a column can make these moves: the spots of each. `chosen`: the ways of the first of them.
    fn ways(&mut self, moves: &[usize], chosen: &mut Vec<usize>, out: &mut Vec<Vec<(Piston, Spot)>>) {
        let Some(column) = self.column(moves, chosen) else { return };
        if chosen.len() == moves.len() {
            let spots = self.spots(&column);
            if !spots.is_empty() {
                out.push(spots);
            }
            return;
        }
        for way in 0..self.parts[moves[chosen.len()]].len() {
            chosen.push(way);
            self.ways(moves, chosen, out);
            chosen.pop();
        }
    }

    /// Puts the first of these moves together. None if it is clear already that there is no glue or no power for them.
    fn column(&self, moves: &[usize], ways: &[usize]) -> Option<Column> {
        let parts: Vec<(usize, usize)> = moves.iter().copied().zip(ways.iter().copied()).collect();
        let all = || parts.iter().map(|&(m, way)| &self.parts[m][way]);
        let ticks: Bits = moves.iter().map(|&m| self.parts[m][0].tick).collect();
        let free = all().fold(Bits::all(self.cells.len()), |free, p| free.and(&p.free));
        let mut feeds: Vec<Option<i32>> = all().next().map_or(vec![], |p| p.feeds.clone());
        for p in all().skip(1) {
            feeds.iter_mut().zip(&p.feeds).filter(|(a, b)| **a != **b).for_each(|(a, _)| *a = None);
        }
        let carried = |k: usize| all().all(|p| p.open[k].iter().all(|t| if t == p.brings { p.carry[t].clone().and(&self.own).meets(&free) } else { p.carry[t].meets(&free) }));
        if !parts.is_empty() && (feeds.iter().all(Option::is_none) || !(0..2).any(carried)) {
            return None;
        }
        let waits = all().map(|p| p.touch.clone().and(&ticks)).collect();
        Some(Column { parts, waits, free, feeds })
    }

    /// Does this block get in the way of one of them?
    fn hit(&mut self, column: &Column, block: Block) -> bool {
        let (atom, lane, dx) = block;
        let (world, side) = (self.world, lane != (0, 0));
        column.parts.iter().zip(&column.waits).any(|(&(m, way), wait)| {
            let p = &mut self.parts[m][way];
            let key = (atom, (side as i32, 0), dx);
            if matches!(atom, Atom::Power(..) | Atom::Point(..)) {
                !p.wrong.entry(key).or_insert_with(|| world.trouble(atom, &p.piston, side, dx).collect()).within(wait)
            } else {
                *p.clashes.entry(key).or_insert_with(|| world.trouble(atom, &p.piston, side, dx).next().is_some())
            }
        })
    }

    /// The spots for a column, with more and more redstone blocks between the pistons and the glue that they push.
    fn spots(&mut self, column: &Column) -> Vec<(Piston, Spot)> {
        let (victim, here) = (self.victim, (0, 0));
        let first = |p: &(usize, usize)| &self.parts[p.0][p.1];
        let start = first(&column.parts[0]).role().x;
        let roles = column.parts.iter().zip(&column.waits).map(|(p, wait)| {
            let role = first(p).role();
            Role { x: role.x - start, wait: wait.clone(), ..role.clone() }
        }).collect();
        let piston = Piston { roles, ..first(&column.parts[0]).piston.clone() };
        let rows = if piston.sticky || self.without.has("redstone") { 0 } else { self.world.reach() };
        let (mut out, mut around) = (vec![], [None, None]);
        for row in 0..=rows {
            // Longer rows only if nothing else works.
            if row > 1 && !out.is_empty() || row > 0 && [Atom::Solid(victim), Atom::Power(victim, On::Still)].into_iter().any(|a| self.hit(column, (a, here, row - 1))) {
                break;
            }
            if self.hit(column, (Atom::Glue(victim), here, row)) {
                continue;
            }
            let k = row.min(1) as usize;
            if around[k].is_none() {
                around[k] = Some((self.covers(column, k), self.powers(column)));
            }
            let (covers, feeds) = around[k].clone().unwrap();
            let pairs: Vec<Vec<bool>> = covers.iter().map(|c| feeds.iter().map(|f| self.fit(column, row, c, f, false)).collect()).collect();
            let covers: Vec<_> = covers.iter().zip(&pairs).filter(|p| p.1.contains(&true)).map(|p| p.0.clone()).collect();
            let feeds: Vec<_> = feeds.iter().enumerate().filter(|f| pairs.iter().any(|p| p[f.0])).map(|f| *f.1).collect();
            let same = covers.iter().any(|c| feeds.iter().any(|f| self.fit(column, row, c, f, true)));
            if !covers.is_empty() && (same || self.without.glue().is_none()) {
                // From here on all places count from where the piston is at tick 0.
                let moved = |n: &Near| Near { dx: n.dx - start, ..*n };
                let covers = covers.iter().map(|c| c.iter().map(moved).collect()).collect();
                let feeds = feeds.iter().map(|f| Feed { near: moved(&f.near), ..*f }).collect();
                out.push((piston.clone(), Spot { source: self.source, contact: -start, plate: row, covers, feeds, same, kind: 0 }));
            }
        }
        out
    }

    /// The smallest sets of glue that carry all of them all the time, the source at the tick at which it brings them. Two segments that share the
    /// work may be better than one, so sets of two are always among them.
    fn covers(&self, column: &Column, row: usize) -> Vec<Vec<Near>> {
        // What has to be done, and the cells that can do it.
        let mut needs: Vec<Bits> = column.parts.iter().map(|&(m, way)| &self.parts[m][way]).flat_map(|p| p.open[row].iter().map(|t| {
            let cells = p.carry[t].clone().and(&column.free);
            if t == p.brings { cells.and(&self.own) } else { cells }
        })).collect();
        needs.sort_by(|a, b| (a.count(), a).cmp(&(b.count(), b)));
        needs.dedup();
        let mut covers: Vec<Vec<usize>> = vec![];
        if needs[0].is_empty() {
            return vec![];
        }
        for size in 1.. {
            let mut more = vec![];
            cover(&needs, size, &mut vec![], &mut more);
            more.sort();
            more.dedup();
            more.retain(|set| !covers.iter().any(|less| less.iter().all(|cell| set.contains(cell))));
            covers.extend(more);
            if size > 1 && !covers.is_empty() {
                break;
            }
        }
        covers.into_iter().map(|set| set.into_iter().map(|cell| self.cells[cell]).collect()).collect()
    }

    /// What can power all of them.
    fn powers(&mut self, column: &Column) -> Vec<Feed> {
        let mut out = vec![];
        for (k, dx) in column.feeds.iter().enumerate().filter_map(|(k, dx)| Some((k, (*dx)?))) {
            let feed = Feed { near: Near { dx, ..self.feeds[k].near }, ..self.feeds[k] };
            let lane = (feed.near.side as i32, 0);
            // Power through glue: that glue must not disturb the piston.
            if !self.hit(column, (feed.atom(), lane, dx)) && !(feed.glue && self.hit(column, (Atom::Glue(feed.near.segment), lane, dx))) {
                out.push(feed);
            }
        }
        out
    }

    /// Do this glue and this power fit around the piston at the same time, on some side of it?
    fn fit(&mut self, column: &Column, row: i32, cover: &[Near], feed: &Feed, same: bool) -> bool {
        let (v, here) = (self.victim, (0, 0));
        let face = self.parts[column.parts[0].0][column.parts[0].1].piston.face;
        let lanes = |n: &Near| if n.side { vec![(1, 0), (-1, 0), (0, 1), (0, -1)] } else { vec![(0, 0)] };
        // For every block that it needs: its options.
        let mut needs: Vec<Vec<Vec<Block>>> = vec![vec![(0..row).flat_map(|k| [Atom::Solid(v), Atom::Power(v, On::Still)].map(|a| (a, here, k))).chain([(Atom::Glue(v), here, row)]).collect()]];
        needs.extend(cover.iter().map(|n| lanes(n).into_iter().map(|l| vec![(Atom::Glue(n.segment), l, n.dx)]).collect()));
        let (s, dx) = (feed.near.segment, feed.near.dx);
        needs.push(if feed.direct {
            (0..6).filter(|&d| d != if face == 1 { 0 } else { 1 }).map(|d| {
                let (l, x) = step(here, dx, d);
                vec![(feed.atom(), here, dx), (Atom::Solid(s), l, x)]
            }).collect()
        } else {
            let block = if feed.glue { Atom::Glue(s) } else { Atom::Solid(s) };
            lanes(&feed.near).into_iter().map(|l| vec![(feed.atom(), l, dx), (block, l, dx)]).collect()
        });
        self.fit_rest(column, &needs, &mut vec![], same)
    }

    fn fit_rest(&mut self, column: &Column, needs: &[Vec<Vec<Block>>], have: &mut Vec<Block>, same: bool) -> bool {
        let Some((first, rest)) = needs.split_first() else { return true };
        let count = have.len();
        for option in first {
            let near = |lane: Lane| lane.0.abs() + lane.1.abs() < 2;
            if option.iter().all(|&new| !(near(new.1) && self.hit(column, new)) && (0..count).all(|i| !self.clash(have[i], new, same))) {
                have.extend(option);
                if self.fit_rest(column, rest, have, same) {
                    return true;
                }
                have.truncate(count);
            }
        }
        false
    }

    /// Do these two blocks get in each other's way? `same`: all segments are of the same material.
    fn clash(&mut self, a: Block, b: Block, same: bool) -> bool {
        let apart = (a.1.0 - b.1.0).abs() + (a.1.1 - b.1.1).abs();
        if a == b || apart > 1 {
            return false;
        }
        let (one, two) = match (a.0, b.0) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => (Atom::Solid(s), Atom::Solid(f)),
            pair => pair,
        };
        let world = self.world;
        *self.clashes.entry((one, two, apart == 1, b.2 - a.2)).or_insert_with(|| world.clashes(one, two, apart == 1, b.2 - a.2))
    }
}

/// Sets of `left` more cells that do all that is left to do: one cell for each of `needs`.
fn cover(needs: &[Bits], left: usize, set: &mut Vec<usize>, out: &mut Vec<Vec<usize>>) {
    let Some(first) = needs.iter().find(|cells| !set.iter().any(|&cell| cells.has(cell))) else {
        if left == 0 {
            let mut set = set.clone();
            set.sort();
            out.push(set);
        }
        return;
    };
    if left > 0 {
        for cell in first.iter() {
            set.push(cell);
            cover(needs, left - 1, set, out);
            set.pop();
        }
    }
}
