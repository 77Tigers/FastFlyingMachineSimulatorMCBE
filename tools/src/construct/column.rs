//! The pistons of one arrow: for some of its moves, made by one piston or by a column of pistons that take turns, the blocks around them that
//! work.
//!
//! A piston can make a move in several ways. All that a column does hangs on the block that it pushes or pulls, so here that one is the origin
//! (at tick 0), and what a piston needs for one move in one way is only worked out once (`Part`). Then ways are put together as long as there is
//! glue that can carry them all and something that can power them all.
use super::bits::Bits;
use super::layout::{step, Lane};
use super::orders::Orders;
use super::physics::{Atom, Carry, Link, On, Piston, Role, Track, World};
use super::plan::{Feed, Near, Plan, Share, Spot};
use super::timing::{Move, Way, Without};
use std::collections::{BTreeMap, HashMap, HashSet};

/// So many steps at most to find the pistons for a move that go along by chance: about a second. Those found until then are right too.
const MOST: usize = 2_000_000;

/// A block near a piston: its lane and x, from the origin.
type Block = (Atom, Lane, i32);

/// A piston that makes one move in one way.
struct Part {
    piston: Piston,
    tick: usize,
    /// Per role: the ticks at which it touches what it pushes without firing: it may have power then, if another one of its column fires.
    touch: Vec<Bits>,
    /// The tick at which its source brings it.
    brings: usize,
    /// The ticks at which something has to carry it, besides the glue that it pushes or pulls, or the redstone block in its place.
    open: [Bits; 2],
    /// The cells of the arrow that may have glue, and for every tick those that carry it then.
    free: Bits,
    carry: Vec<Bits>,
    /// For each of both `open`: what it needs one of, besides what is not `free`, the rarest first.
    needs: [Vec<Bits>; 2],
    /// The feeds of the arrow that work, if its column is the right one.
    feeds: Bits,
    /// How many blocks may be between it and the glue that it pushes, if its column is the right one.
    rows: Bits,
    /// Which blocks are in its way, and when power in a place would be wrong, of those that were asked for.
    clashes: HashMap<Block, bool>,
    wrong: HashMap<Block, Vec<Bits>>,
    /// If it goes along by chance, with a role for every way in which it can go: the sets of glue with which it does.
    sets: Vec<Vec<Near>>,
}

impl Part {
    fn new(world: &World, m: &Move, way: &Way) -> Self {
        let (c, face) = (world.c, if m.pull { -1 } else { 1 });
        let track = Track::new(c, way.by.iter().enumerate().filter(|b| b.1.is_some()).map(|b| b.0).collect());
        let fire = (m.tick - if m.pull { 2 + way.hold } else { 0 }).rem_euclid(c);
        let ago = (1..c).find(|ago| way.by[(fire - ago).rem_euclid(c) as usize] == Some(m.source)).unwrap_or(0);
        let mut role = Role { track, fire, hold: way.hold, x: 0, carry: vec![Carry::default(); c as usize], wait: Bits::default(), ago, shoves: way.shoves.clone() };
        let mut piston = Piston { sticky: m.pull, face, victim: m.victim, column: 0, roles: vec![] };
        role.x = -world.contact(&piston, &role);
        let mut touch = Bits::default();
        // Any segments that move may carry it, in any order, until its source has brought it; from then on only both of its arrow. But a pusher that
        // touches its victim goes with that only: others would push it into the victim.
        for t in (0..c).filter(|&t| role.track.goes(t)) {
            let shoves = way.shoves.has(t as usize);
            let pushes = !shoves && !m.pull && world.contact(&piston, &role) + world.segments[m.victim].made(t) == role.at(t) + face;
            let carry = &mut role.carry[t as usize];
            let goes = |s: &usize| world.segments[*s].goes(t);
            [m.victim].into_iter().filter(goes).for_each(|s| carry.add(s));
            if pushes {
                if t != fire {
                    touch.add(t as usize);
                }
            } else {
                [m.source].into_iter().filter(goes).for_each(|s| carry.add(s));
                carry.any = !shoves && (fire - t).rem_euclid(c) >= ago;
            }
        }
        let brings = (fire - ago).rem_euclid(c) as usize;
        let open = [Atom::Glue(m.victim), Atom::Solid(m.victim)].map(|a| role.track.moves.clone().minus(&world.carried(a, &role, false, 0)).or(&Bits::one(brings)).or(&way.shoves));
        piston.roles.push(role);
        Part { piston, tick: m.tick as usize, touch: vec![touch], brings, open, free: Bits::default(), carry: vec![Bits::default(); c as usize], needs: [vec![], vec![]], feeds: Bits::default(), rows: Bits::default(), clashes: HashMap::new(), wrong: HashMap::new(), sets: vec![] }
    }

    /// Pistons for this move of which only chance says when they go along.
    fn by_chance(world: &World, m: &Move) -> Vec<Self> {
        let (c, mut out) = (world.c, Vec::<Part>::new());
        for (hold, plate) in (0..=(c - 2 * world.steps() - 4).max(0)).flat_map(|hold| [(hold, false), (hold, true)]).filter(|k| !(k.1 && m.pull)) {
            let mut orders = Orders::new(&world.segments, m.victim, m.tick, m.pull, hold, plate);
            orders.most = MOST;
            for spot in orders.all().0.iter().filter(|spot| spot.courses.len() > 1 && spot.shoves.is_empty()) {
                let (mut piston, mut glue) = orders.piston(spot);
                glue.sort_unstable();
                let fire = piston.roles[0].fire;
                // At least sometimes the source is the last one to carry it before it fires.
                let last = |role: &Role| (1..c).map(|ago| (fire - ago).rem_euclid(c)).find_map(|t| {
                    let carry = role.carry[t as usize];
                    let others = carry.iter().any(|s| s != m.victim);
                    others.then(|| carry.has(m.source).then_some(t as usize))
                }).flatten();
                let Some(brings) = piston.roles.iter().find_map(last) else { continue };
                let touch = piston.roles.iter().map(|role| role.track.moves.iter().filter(|&t| {
                    !m.pull && t as i32 != fire && world.touches(&piston, role, t as i32) && role.carry[t].alone() == Some(m.victim)
                }).collect()).collect();
                for carry in piston.roles.iter_mut().flat_map(|role| &mut role.carry) {
                    let others = carry.iter().any(|s| s != m.victim && s != m.source);
                    carry.any = others;
                }
                let lives = |q: &Piston| q.roles.iter().map(|r| (r.track.moves.clone(), r.carry.clone())).collect::<Vec<_>>();
                let rows = Bits::one(usize::from(plate));
                if let Some(same) = out.iter_mut().find(|p| p.rows == rows && p.role().hold == hold && lives(&p.piston) == lives(&piston)) {
                    same.sets.push(glue);
                    continue;
                }
                out.push(Part { piston, tick: m.tick as usize, touch, brings, open: [Bits::default(), Bits::default()], free: Bits::default(), carry: vec![Bits::default(); c as usize], needs: [vec![], vec![]], feeds: Bits::default(), rows, clashes: HashMap::new(), wrong: HashMap::new(), sets: vec![glue] });
            }
        }
        out
    }
    fn role(&self) -> &Role {
        &self.piston.roles[0]
    }
    /// May it have this power, if the others of its column make the right ones of all these moves?
    fn waits(&self, atom: Atom, world: &World, side: bool, dx: i32, moves: &Bits) -> bool {
        self.piston.roles.iter().zip(&self.touch).all(|(role, touch)| world.trouble_in(atom, &self.piston, role, side, dx).within(&touch.clone().and(moves)))
    }
}

/// Some moves and a way for each: what is being put together. Every part is the number of a move and of a way.
struct Column {
    parts: Vec<(usize, usize)>,
    /// The cells that may have glue, and the feeds that work for all.
    free: Bits,
    feeds: Bits,
    /// What may work for all of them, see `Part::rows`.
    rows: Bits,
    /// Per part and role: the ticks at which it may have power although another one fires.
    waits: Vec<Vec<Bits>>,
    /// See `Part::sets`: those that all of them have.
    sets: Vec<Vec<Near>>,
}

struct Arrow<'a> {
    world: &'a World,
    without: Without,
    victim: usize,
    source: usize,
    pull: bool,
    /// So many moves at most.
    most: usize,
    /// Per move and way.
    parts: Vec<Vec<Part>>,
    /// Where glue can carry any of them, the source first, and which of these are for the source.
    cells: Vec<Near>,
    own: Bits,
    /// What could power any of them, and where.
    feeds: Vec<Feed>,
    /// Which pairs of blocks clash at an offset, of those that were asked for.
    clashes: HashMap<(Atom, Atom, bool, i32), bool>,
}

/// What was found for some moves: the spots of every column.
type Found = BTreeMap<(usize, Vec<usize>, Bits), Vec<Vec<(Piston, Spot)>>>;

/// Adds a group to the plan for one arrow: pistons that make at most `count` of these moves.
pub(super) fn arrow(plan: &mut Plan, moves: &[Move], count: usize) {
    let mut world = plan.world.clone();
    relays(&mut world, plan.without, moves);
    plan.world.relays.clone_from(&world.relays);
    let mut arrow = Arrow { most: count, ..Arrow::new(&world, plan.without, moves) };
    // Sticky pistons cannot wait for each other.
    let most = if moves[0].pull { count.min(1) } else { count };
    let (free, feeds, rows) = (Bits::all(arrow.cells.len()), Bits::all(arrow.feeds.len()), Bits::all(arrow.rows() as usize + 1));
    let (all, mut found) = (arrow.parts.iter().enumerate().flat_map(|(m, ways)| (0..ways.len()).map(move |way| (m, way))).collect::<Vec<_>>(), Found::new());
    arrow.columns(&Column { parts: vec![], free, feeds, rows, waits: vec![], sets: vec![] }, &all, most, &mut found);
    let mut shares = vec![];
    for ((pistons, part, shoves), spots) in found {
        let first = plan.spots.len();
        // All spots with the same ways are for the same columns.
        for (column, (piston, spot)) in spots.into_iter().enumerate().flat_map(|(k, same)| same.into_iter().map(move |one| (first + k, one))) {
            plan.world.pistons.push(Piston { column, ..piston });
            plan.spots.push(spot);
        }
        shares.push(Share { arrow: 0, moves: part.iter().map(|&i| moves[i].tick as usize).collect::<Bits>().or(&shoves), shoves, pistons, spots: (first..plan.spots.len()).collect() });
    }
    plan.groups.push(super::plan::Group { victim: moves[0].victim, moves: moves.iter().map(|m| m.tick as usize).collect(), counts: vec![], arrows: vec![], shares });
}

/// What may power these pistons through the glue of the segment that brings them: an observer or a lightning rod of another one that faces it.
fn relays(world: &mut World, without: Without, moves: &[Move]) {
    let to = moves[0].source;
    for (on, block) in [(On::Still, "rod"), (On::Pulse, "observer")] {
        for from in (0..world.segments.len()).filter(|&s| s != to && !without.has(block)) {
            for (m, way) in moves.iter().flat_map(|m| m.ways.iter().map(move |way| (m, way))) {
                let t = m.tick - if m.pull { 2 + way.hold } else { 0 };
                let link = Link { from, on, to, ahead: world.segments[to].made(t) - world.segments[from].made(t) };
                if world.powers(from, on, t) && !world.segments[to].goes(t - 1) && !world.relays.contains(&link) {
                    world.relays.push(link);
                }
            }
        }
    }
}

impl<'a> Arrow<'a> {
    fn new(world: &'a World, without: Without, moves: &[Move]) -> Self {
        let (victim, source, n) = (moves[0].victim, moves[0].source, world.segments.len());
        let ticks: Bits = moves.iter().map(|m| m.tick as usize).collect();
        let mut parts: Vec<Vec<Part>> = moves.iter().map(|m| {
            let chance = if m.chance { Part::by_chance(world, m) } else { vec![] };
            m.ways.iter().map(|way| Part::new(world, m, way)).chain(chance).collect()
        }).collect();
        let mut arrow = Arrow { world, without, victim, source, pull: moves[0].pull, most: 0, parts: vec![], cells: vec![], own: Bits::default(), feeds: vec![], clashes: HashMap::new() };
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
                        // Right behind a piston any block will do.
                        let block = if !side && dx < p.role().x { Atom::Solid(segment) } else { Atom::Glue(segment) };
                        if world.trouble(block, &p.piston, side, dx).next().is_none() {
                            p.free.add(cell);
                            ticks.iter().for_each(|t| p.carry[t].add(cell));
                        }
                    }
                }
            }
        }
        let mut kinds: Vec<Feed> = vec![];
        for segment in 0..n {
            for (on, glue, direct, block) in [(On::Still, false, false, "redstone"), (On::Still, true, false, "rod"), (On::Pulse, true, false, "observer"), (On::Pulse, false, true, "observer")] {
                let sides = if direct { &[false][..] } else { &[true, false] }.iter().filter(|_| !without.has(block));
                kinds.extend(sides.map(|&side| Feed { on, direct, glue, near: Near { segment, side, dx: 0 }, relay: None }));
            }
        }
        for (r, link) in world.relays.iter().enumerate() {
            kinds.extend([true, false].map(|side| Feed { on: link.on, direct: false, glue: true, near: Near { segment: link.to, side, dx: 0 }, relay: Some(r) }));
        }
        for feed in kinds {
            let (Near { segment, side, .. }, first) = (feed.near, arrow.feeds.len());
            for p in parts.iter_mut().flatten() {
                // It is beside the piston, behind it or (an observer) faces it when that fires: only one place is.
                let dx = world.beside(segment, p.role(), if side || feed.direct { 0 } else { -p.piston.face });
                let fits = |p: &Part| p.waits(feed.atom(), world, side, dx, &ticks) && !(feed.glue && world.trouble(Atom::Glue(segment), &p.piston, side, dx).next().is_some());
                if world.fires(feed.atom(), &p.piston, p.role(), side, dx) && fits(p) {
                    let known = arrow.feeds[first..].iter().position(|f| f.near.dx == dx);
                    p.feeds.add(first + known.unwrap_or_else(|| {
                        arrow.feeds.push(Feed { near: Near { dx, ..feed.near }, ..feed });
                        arrow.feeds.len() - 1 - first
                    }));
                }
            }
        }
        for p in parts.iter_mut().flatten() {
            p.needs = [0, 1].map(|row| sorted(p.open[row].iter().map(|t| arrow.carriers(p, t).and(&p.free)).collect()));
            let fits = |atom, dx| world.trouble(atom, &p.piston, false, dx).next().is_none();
            let given = p.rows.clone();
            p.rows = (0..=arrow.rows()).take_while(|&row| row == 0 || fits(Atom::Solid(victim), row - 1))
                .filter(|&row| fits(Atom::Glue(victim), row) && (p.sets.is_empty() || given.has(row.min(1) as usize))).map(|row| row as usize).collect();
        }
        arrow.parts = parts;
        arrow
    }

    /// So many blocks may be between a piston and the glue that it pushes.
    fn rows(&self) -> i32 {
        if self.pull || self.without.has("redstone") { 0 } else { self.world.reach() }
    }

    /// Finds all columns that start with these parts and go on with some of `more`, for at most `most` moves.
    fn columns(&mut self, column: &Column, more: &[(usize, usize)], most: usize, found: &mut Found) {
        if !column.parts.is_empty() {
            let spots = self.spots(column);
            if !spots.is_empty() {
                let moves: Vec<usize> = column.parts.iter().map(|p| p.0).collect();
                found.entry((moves.len(), moves, self.shoves(column))).or_default().push(spots);
            }
        }
        // One that shoves takes no turns with others.
        if column.parts.len() == most || !self.shoves(column).is_empty() {
            return;
        }
        // What does not go with this column never goes with a longer one.
        let next: Vec<(usize, Column)> = more.iter().enumerate().filter_map(|(i, &one)| Some((i, self.with(column, one)?))).collect();
        let more: Vec<(usize, usize)> = next.iter().map(|n| more[n.0]).collect();
        for (i, (_, column)) in next.iter().enumerate() {
            let later = i + more[i..].partition_point(|one| one.0 == more[i].0);
            self.columns(column, &more[later..], most, found);
        }
    }

    /// A column with one part more. None if it is clear already that there is no glue or no power for all of them.
    fn with(&self, column: &Column, (m, way): (usize, usize)) -> Option<Column> {
        let new = &self.parts[m][way];
        let shoves = &new.role().shoves;
        // Those that go along by chance need the same glue, and nothing else.
        let sets = if column.parts.is_empty() { new.sets.clone() } else { column.sets.iter().filter(|set| new.sets.contains(set)).cloned().collect() };
        if sets.is_empty() && (!new.sets.is_empty() || !column.sets.is_empty()) {
            return None;
        }
        if !shoves.is_empty() && (!column.parts.is_empty() || shoves.count() >= self.most) || !column.feeds.meets(&new.feeds) {
            return None;
        }
        let (free, rows) = (column.free.clone().and(&new.free), column.rows.clone().and(&new.rows));
        let parts: Vec<(usize, usize)> = column.parts.iter().copied().chain([(m, way)]).collect();
        let all = || parts.iter().map(|&(m, way)| &self.parts[m][way]);
        let plates = rows.iter().last()?.min(1);
        if !(1 - usize::from(rows.has(0))..=plates).any(|row| all().all(|p| p.needs[row].iter().all(|cells| cells.meets(&free)))) {
            return None;
        }
        let ticks: Bits = all().map(|p| p.tick).collect();
        let waits = all().map(|p| p.touch.iter().map(|touch| touch.clone().and(&ticks)).collect()).collect();
        Some(Column { feeds: column.feeds.clone().and(&new.feeds), free, rows, waits, sets, parts })
    }

    fn shoves(&self, column: &Column) -> Bits {
        column.parts.iter().fold(Bits::default(), |all, &(m, way)| all.or(&self.parts[m][way].role().shoves))
    }

    /// The cells that can carry this piston at tick t.
    fn carriers(&self, p: &Part, t: usize) -> Bits {
        if t == p.brings || p.role().shoves.has(t) { p.carry[t].clone().and(&self.own) } else { p.carry[t].clone() }
    }

    /// Does this block get in the way of one of them?
    fn hit(&mut self, column: &Column, block: Block) -> bool {
        let (atom, lane, dx) = block;
        let (world, side) = (self.world, lane != (0, 0));
        column.parts.iter().zip(&column.waits).any(|(&(m, way), wait)| {
            let p = &mut self.parts[m][way];
            let key = (atom, (i32::from(side), 0), dx);
            if matches!(atom, Atom::Power(..) | Atom::Point(..) | Atom::Through(_)) {
                let wrong = p.wrong.entry(key).or_insert_with(|| p.piston.roles.iter().map(|role| world.trouble_in(atom, &p.piston, role, side, dx)).collect());
                !wrong.iter().zip(wait).all(|(wrong, wait)| wrong.within(wait))
            } else {
                *p.clashes.entry(key).or_insert_with(|| world.trouble(atom, &p.piston, side, dx).next().is_some())
            }
        })
    }

    /// The spots for a column, with more and more redstone blocks or glass between the pistons and the glue that they push.
    fn spots(&mut self, column: &Column) -> Vec<(Piston, Spot)> {
        let (victim, here) = (self.victim, (0, 0));
        let first = |p: &(usize, usize)| &self.parts[p.0][p.1];
        let start = first(&column.parts[0]).role().x;
        let roles = column.parts.iter().zip(&column.waits).flat_map(|(p, wait)| {
            first(p).piston.roles.iter().zip(wait).map(move |(role, wait)| Role { x: role.x - start, wait: wait.clone(), ..role.clone() })
        }).collect();
        let piston = Piston { roles, ..first(&column.parts[0]).piston.clone() };
        let (mut out, mut around) = (vec![], [None, None]);
        for row in 0..=self.rows() {
            // Longer rows only if nothing else works.
            if row > 1 && !out.is_empty() || row > 0 && self.hit(column, (Atom::Solid(victim), here, row - 1)) {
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

    /// The sets of glue that carry all of them all the time, the source at the tick at which it brings them, without any glue too many.
    fn covers(&self, column: &Column, row: usize) -> Vec<Vec<Near>> {
        if !column.sets.is_empty() {
            return column.sets.clone();
        }
        // What has to be done, and the cells that can do it.
        let parts = column.parts.iter().map(|&(m, way)| &self.parts[m][way]);
        let needs = sorted(parts.flat_map(|p| p.needs[row].iter().map(|cells| cells.clone().and(&column.free))).collect());
        let mut covers = HashSet::new();
        cover(&needs, &mut vec![], &mut covers);
        let mut covers: Vec<Vec<usize>> = covers.into_iter().collect();
        covers.sort_by(|a, b| (a.len(), a).cmp(&(b.len(), b)));
        covers.into_iter().map(|set| set.into_iter().map(|cell| self.cells[cell]).collect()).collect()
    }

    /// What can power all of them.
    fn powers(&mut self, column: &Column) -> Vec<Feed> {
        let mut out = vec![];
        for feed in column.feeds.iter().map(|k| self.feeds[k]).collect::<Vec<_>>() {
            let (lane, dx) = ((i32::from(feed.near.side), 0), feed.near.dx);
            // Power through glue: that glue must not disturb the piston.
            if !(self.hit(column, (feed.atom(), lane, dx)) || feed.glue && self.hit(column, (Atom::Glue(feed.near.segment), lane, dx))) {
                out.push(feed);
            }
        }
        out
    }

    /// Do this glue and this power fit around the piston at the same time, on some side of it?
    fn fit(&mut self, column: &Column, row: i32, cover: &[Near], feed: &Feed, same: bool) -> bool {
        let (v, here) = (self.victim, (0, 0));
        let first = &self.parts[column.parts[0].0][column.parts[0].1];
        let (face, x) = (first.piston.face, first.role().x);
        let lanes = |n: &Near| if n.side { vec![(1, 0), (-1, 0), (0, 1), (0, -1)] } else { vec![(0, 0)] };
        // For every block that it needs: its options.
        let mut needs: Vec<Vec<Vec<Block>>> = vec![vec![(0..row).map(|k| (Atom::Solid(v), here, k)).chain([(Atom::Glue(v), here, row)]).collect()]];
        needs.extend(cover.iter().map(|n| {
            let other = (!n.side && n.dx < x).then(|| vec![(Atom::Solid(n.segment), here, n.dx)]);
            lanes(n).into_iter().map(|l| vec![(Atom::Glue(n.segment), l, n.dx)]).chain(other).collect()
        }));
        let (s, dx) = (feed.near.segment, feed.near.dx);
        needs.push(if feed.direct {
            (0..6).filter(|&d| d != u8::from(face != 1)).map(|d| {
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

/// Sets of cells, the smallest first, each once.
fn sorted(mut sets: Vec<Bits>) -> Vec<Bits> {
    sets.sort_by(|a, b| (a.count(), a).cmp(&(b.count(), b)));
    sets.dedup();
    sets
}

/// Adds to `out` all sets of cells with one for each of `needs` and none too many. `set`: those chosen so far.
fn cover(needs: &[Bits], set: &mut Vec<usize>, out: &mut HashSet<Vec<usize>>) {
    // Every cell must do something that no other one does.
    let alone = |cell: usize| needs.iter().any(|cells| cells.has(cell) && set.iter().filter(|&&other| cells.has(other)).count() == 1);
    if !set.iter().all(|&cell| alone(cell)) {
        return;
    }
    let Some(first) = needs.iter().find(|cells| !set.iter().any(|&cell| cells.has(cell))) else {
        let mut set = set.clone();
        set.sort_unstable();
        out.insert(set);
        return;
    };
    for cell in first.iter() {
        set.push(cell);
        cover(needs, set, out);
        set.pop();
    }
}
