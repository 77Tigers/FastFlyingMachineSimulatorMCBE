//! The pistons of one arrow: for some of its moves, made by one piston or by a column of pistons that take turns, the blocks around them that
//! work.
//!
//! A piston can make a move in several ways, and in a long cycle more moves after that one (`behaviours`). All that a column does hangs on the block that it pushes or pulls, so here that one is the
//! origin (at tick 0), and what a piston needs for one move in one way is only worked out once (`Part`). Then ways are put together as long as there is
//! glue that can carry them all and something that can power them all.
use super::behaviours::{behaviours, Behaviour, Job};
use super::build::{code, Quick};
use super::bits::{covers, sorted, Bits};
use super::layout::{step, Kind, Lane};
use super::physics::{Atom, Carry, Link, On, Piston, Role, Shot, Track, World};
use super::plan::{Feed, Near, Plan, Race, Share, Spot};
use super::team::Racers;
use super::timing::{Timing, Without};
use std::collections::{BTreeMap, HashMap};
use std::hash::BuildHasherDefault;
use std::sync::{Arc, Mutex, OnceLock};

/// A block near a piston: its lane and x, from the origin.
type Block = (Atom, Lane, i32);

/// All places for something, each with the blocks that go there.
type Places = Vec<Vec<Block>>;

/// The lanes in which a block can be that is near a piston.
fn lanes(near: &Near) -> Vec<Lane> {
    if near.side { vec![(1, 0), (-1, 0), (0, 1), (0, -1)] } else { vec![(0, 0)] }
}

/// A piston that makes one move in one way, and maybe others after it.
struct Part {
    piston: Piston,
    /// The moves that it makes, besides those that it shoves.
    ticks: Bits,
    /// Per role: the ticks at which it touches what it pushes without firing: it may have power then, if another one of its column fires.
    touch: Vec<Bits>,
    /// For every shot the roles and ticks of which its source has to carry it at one: when it brings it.
    brings: Vec<Vec<(usize, usize)>>,
    /// The ticks between that and the shot, at which only its victim may carry it.
    after: Bits,
    /// Per role: the ticks at which something has to carry it, besides the glue that it pushes or pulls, or the redstone block in its place.
    open: Vec<[Bits; 2]>,
    /// The cells of the arrow that may have glue, and per role and tick those that carry it then.
    free: Bits,
    carry: Vec<Vec<Bits>>,
    /// For each of both `open`: what it needs one of, besides what is not `free`, the rarest first.
    needs: [Vec<Bits>; 2],
    /// The feeds of the arrow that work, if its column is the right one.
    feeds: Bits,
    /// How many blocks may be between it and the glue that it pushes, if its column is the right one.
    rows: Bits,
    /// Which blocks are in its way, and when power in a place would be wrong, of those that were asked for.
    clashes: HashMap<Block, bool>,
    wrong: HashMap<Block, Vec<Bits>>,
}

impl Part {
    /// Everything that pistons can do to make this move and up to `most` in all, when segment `source` brings them.
    fn all(world: &World, without: Without, source: usize, job: Job, most: usize, known: &Known) -> Vec<Self> {
        known.behaviours(world, without, job).iter().filter(|does| does.shots.len() <= most).flat_map(|does| {
            let courses: Vec<_> = does.courses.iter().map(|moves| (moves.clone(), does.shots.clone())).collect();
            Self::new(world, source, job, &courses, &does.shoves, None)
        }).collect()
    }

    /// The same for one behaviour: `courses` are the ways in which it can spend a cycle, each with its shots. `race`: when the segment that brings it goes, it either fires before that, in the first of two ways, or goes
    /// along, in the second one.
    fn new(world: &World, source: usize, job: Job, courses: &[(Bits, Vec<Shot>)], shoves: &Bits, race: Option<i32>) -> Vec<Self> {
        let (c, victim, own) = (world.c, &world.segments[job.victim], &world.segments[source]);
        let mut piston = Piston { sticky: job.pull, face: if job.pull { -1 } else { 1 }, victim: job.victim, column: 0, roles: vec![] };
        let (mut touch, mut open, mut brings) = (vec![], vec![], vec![vec![]; courses[0].1.len()]);
        for (r, (moves, shots)) in courses.iter().enumerate() {
            let mut role = Role { track: Track::new(c, moves.clone()), shots: shots.clone(), x: 0, carry: Arc::default(), wait: Bits::default(), shoves: shoves.clone(), leaves: None };
            role.x = -world.contact(&piston, &role);
            // Any segments that move may carry it, in any order. But a pusher that touches its victim goes with that only: others would push it into the
            // victim.
            let mut by = vec![Carry::default(); c as usize];
            let touches: Bits = moves.iter().filter(|&t| !job.pull && !role.shoves.has(t) && world.touches(&piston, &role, t as i32)).collect();
            for t in moves.iter() {
                let carry = &mut by[t];
                if victim.goes(t as i32) { carry.add(job.victim); }
                if !touches.has(t) {
                    if own.goes(t as i32) { carry.add(source); }
                    carry.any = !role.shoves.has(t);
                }
            }
            // It has power already when its carrier goes, and nobody else may take it along then.
            if let Some(t) = race.map(|t| t as usize) {
                if moves.has(t) {
                    by[t] = Carry::default();
                    by[t].add(source);
                    role.wait.add(t);
                } else { role.leaves = Some(source); }
            }
            role.carry = Arc::new(by);
            // Backwards from when it fires, for as long as the victim alone can carry it from there.
            for (shot, brings) in shots.iter().zip(&mut brings) {
                for t in (1..c).map(|ago| (shot.fire - ago).rem_euclid(c) as usize).filter(|&t| moves.has(t)) {
                    if own.goes(t as i32) && !touches.has(t) { brings.push((r, t)); }
                    if !victim.goes(t as i32) { break; }
                }
            }
            open.push([Atom::Glue(job.victim), Atom::Solid(job.victim)].map(|a| moves.clone().minus(&world.carried(a, &role, false, 0)).or(&role.shoves)));
            touch.push(touches);
            piston.roles.push(role);
        }
        // The source brings it when no other one but the victim carries it later. If it can go in several ways, others may bring it too, now and then.
        let (sure, shots) = (piston.roles.len() == 1, &courses[0].1);
        let choices = brings.into_iter().filter(|_| sure).fold(vec![vec![]], |some: Vec<Vec<Vec<_>>>, shot| {
            some.iter().flat_map(|some| shot.iter().map(|&one| [&some[..], &[vec![one]]].concat())).collect()
        });
        choices.into_iter().filter(|brings| brings.iter().all(|shot| !shot.is_empty())).map(|brings| {
            let (mut piston, mut after) = (piston.clone(), Bits::default());
            if sure {
                let ago = |shot: &Shot, t: usize| (shot.fire - t as i32).rem_euclid(c);
                after = courses[0].0.iter().filter(|&t| shots.iter().zip(&brings).any(|(shot, brings)| ago(shot, t) < ago(shot, brings[0].1))).collect();
                let carry = Arc::make_mut(&mut piston.roles[0].carry);
                after.iter().for_each(|t| carry[t].any = false);
            }
            let carry = vec![vec![Bits::default(); c as usize]; piston.roles.len()];
            let ticks = piston.roles.iter().flat_map(|role| &role.shots).map(|shot| shot.hits(job.pull).rem_euclid(c) as usize).collect();
            Part { piston, ticks, touch: touch.clone(), brings, after, open: open.clone(), free: Bits::default(), carry, needs: [vec![], vec![]], feeds: Bits::default(), rows: Bits::default(), clashes: HashMap::new(), wrong: HashMap::new() }
        }).collect()
    }

    fn role(&self) -> &Role {
        &self.piston.roles[0]
    }
    /// May it have this power, if the others of its column make the right ones of all these moves?
    fn waits(&self, atom: Atom, world: &World, side: bool, dx: i32, moves: &Bits) -> bool {
        self.piston.roles.iter().zip(&self.touch).all(|(role, touch)| world.trouble_in(atom, &self.piston, role, side, dx).within(&touch.clone().and(moves).or(&role.wait)))
    }
}

/// What pistons can do, for the arrows of one plan. It is the same whoever brings them, and at whatever time of the cycle: so it is worked out for the
/// first arrow that asks for it. Per move: whether it is a pull, and the words of the victim and of all others from its tick on.
pub(super) struct Known<'k> {
    /// Of all plans.
    racers: &'k Racers,
    behaviours: Mutex<HashMap<(bool, Bits, Vec<Bits>), Arc<OnceLock<Vec<Behaviour>>>>>,
}

impl<'k> Known<'k> {
    pub(super) fn new(racers: &'k Racers) -> Self {
        Known { racers, behaviours: Mutex::default() }
    }
    fn behaviours(&self, world: &World, without: Without, job: Job) -> Vec<Behaviour> {
        let (c, from) = (world.c, |s: usize| Track::later(world.c, &world.segments[s].moves, job.tick));
        let mut others: Vec<Bits> = (0..world.segments.len()).filter(|&s| s != job.victim).map(from).collect();
        others.sort();
        others.dedup();
        let words = [from(job.victim)].into_iter().chain(others.iter().cloned()).map(|word| Track::new(c, word)).collect();
        let found = Arc::clone(self.behaviours.lock().unwrap().entry((job.pull, from(job.victim), others)).or_default());
        let found = found.get_or_init(|| {
            let (mut world, job) = (World::new(c, words), Job { victim: 0, tick: 0, ..job });
            (0..world.segments.len()).for_each(|to| relays(&mut world, without, to, &[job]));
            // Here it does not matter what the power goes through.
            let mut feeds = feeds(&world, without);
            feeds.dedup_by(|b, a| b.relay.is_some() && b.relay == a.relay && b.near == a.near);
            behaviours(&world, job, &job.volleys(&world.segments[0]), Some(&feeds))
        });
        let back = |ticks: &Bits| Track::later(c, ticks, -job.tick);
        // The first of its moves in this cycle is the one that was asked for.
        let first = |does: &&Behaviour| does.shots.iter().all(|shot| shot.hits(job.pull).rem_euclid(c) + job.tick < c);
        found.iter().filter(first).map(|does| {
            let mut courses: Vec<Bits> = does.courses.iter().map(back).collect();
            courses.sort();
            Behaviour { shots: Shot::all_later(c, &does.shots, -job.tick), courses, shoves: back(&does.shoves), ..does.clone() }
        }).collect()
    }
}

/// Some moves and a way for each: what is being put together. Every part is the number of a move and of a way.
#[derive(Clone)]
struct Column {
    parts: Vec<(usize, usize)>,
    /// The cells that may have glue, and the feeds that work for all.
    free: Bits,
    feeds: Bits,
    /// What may work for all of them, see `Part::rows`.
    rows: Bits,
    /// Per part and role: the ticks at which it may have power although another one fires.
    waits: Vec<Vec<Bits>>,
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
    clashes: HashMap<u64, bool, BuildHasherDefault<Quick>>,
}

/// What was found for some moves: the spots of every column.
type Found = BTreeMap<(usize, Vec<usize>, Bits), Vec<Vec<(Piston, Spot)>>>;

/// Adds a group to the plan for the only arrow of a timing.
pub(super) fn arrow(plan: &mut Plan, timing: &Timing, known: &Known) {
    let (&(victim, source, pull), &count) = timing.arrows.first_key_value().expect("an arrow");
    let (mut world, moves) = (plan.world.clone(), plan.world.segments[victim].moves.clone());
    let jobs: Vec<Job> = moves.iter().map(|t| Job { victim, tick: t as i32, pull }).collect();
    (0..world.segments.len()).for_each(|to| relays(&mut world, plan.without, to, &jobs));
    plan.world.relays.clone_from(&world.relays);
    let most = count.unwrap_or(moves.count());
    let mut parts: Vec<Vec<Part>> = jobs.iter().map(|&job| Part::all(&world, plan.without, source, job, most, known)).collect();
    // After those for every move the ones of pairs.
    let racers = known.racers.get(world.heading, &world.segments[victim], &world.segments[source], pull);
    parts.push(racers.iter().flat_map(|one| Part::new(&world, source, jobs[0], &[&one.first, &one.second].map(|(moves, shot)| (moves.clone(), vec![*shot])), &Bits::default(), Some(one.tick))).collect());
    let mut arrow = Arrow::new(&world, plan.without, (victim, source, pull), parts, most);
    let (free, feeds, rows) = (Bits::all(arrow.cells.len()), Bits::all(arrow.feeds.len()), Bits::all(arrow.rows() as usize + 1));
    let (all, mut found) = (arrow.parts[..jobs.len()].iter().enumerate().flat_map(|(m, ways)| (0..ways.len()).map(move |way| (m, way))).collect::<Vec<_>>(), Found::new());
    let empty = Column { parts: vec![], free, feeds, rows, waits: vec![] };
    arrow.columns(&empty, &all, &mut found);
    let mut pairs: BTreeMap<Race, Vec<Vec<(Piston, Spot)>>> = BTreeMap::new();
    for way in 0..arrow.parts[jobs.len()].len() {
        let Some(column) = arrow.with(&empty, (jobs.len(), way)) else { continue };
        let [first, second] = &arrow.parts[jobs.len()][way].piston.roles[..] else { unreachable!("a racer has two ways") };
        let race = Race { tick: first.fire() as usize, hits: [first, second].map(|role| role.shots[0].hits(pull).rem_euclid(world.c) as usize) };
        pairs.entry(race).or_default().extend(Some(arrow.spots(&column)).filter(|spots| !spots.is_empty()));
    }
    let mut shares = vec![];
    // All spots with the same ways are for the same columns.
    let mut add = |spots: Vec<Vec<(Piston, Spot)>>| {
        let first = plan.spots.len();
        for (column, (piston, spot)) in spots.into_iter().enumerate().flat_map(|(k, same)| same.into_iter().map(move |one| (first + k, one))) {
            plan.world.pistons.push(Piston { column, ..piston });
            plan.spots.push(spot);
        }
        (first..plan.spots.len()).collect::<Vec<usize>>()
    };
    for (race, spots) in pairs {
        // Half of a pair: `Plan::with` looks for the other half.
        shares.push(Share { arrows: vec![0], moves: race.hits.into_iter().collect(), shoves: Bits::default(), by: None, pistons: 2, race: Some(race), spots: add(spots) });
    }
    for ((pistons, made, shoves), spots) in found {
        let spots = add(spots);
        let by = (!shoves.is_empty()).then_some(source);
        let moves = made.into_iter().collect::<Bits>().or(&shoves);
        shares.push(Share { arrows: vec![0; moves.count()], moves, shoves, by, pistons, race: None, spots });
    }
    // Blocks of the source can push it too, as far as it moves right then.
    for d in if pull { 0..0 } else { -world.reach()..world.reach() + 1 } {
        let Some(moves) = world.bumps(source, victim, d).filter(|moves| moves.count() <= most) else { continue };
        let first = plan.spots.len();
        for plate in 0..if plan.without.has("redstone") { 1 } else { 2 } {
            plan.world.pistons.push(Piston { sticky: false, face: 1, victim, column: plan.spots.len(), roles: vec![] });
            let behind = Near { segment: source, side: false, dx: -1 };
            plan.spots.push(Spot { source, contact: d - 1, plate, covers: Arc::new(vec![vec![behind]]), feeds: Arc::default(), shared: vec![], same: true, kind: 0 });
        }
        shares.push(Share { arrows: vec![0; moves.count()], shoves: moves.clone(), moves, by: Some(source), pistons: 1, race: None, spots: (first..plan.spots.len()).collect() });
    }
    plan.groups.push(super::plan::Group { victim, moves, counts: vec![], arrows: vec![], shares });
}

/// Everything that could power a piston. The places come later.
fn feeds(world: &World, without: Without) -> Vec<Feed> {
    let mut out = vec![];
    for segment in 0..world.segments.len() {
        let glue = Some(Kind::Glue);
        for (on, through, direct, block) in [(On::Still, None, false, "redstone"), (On::Still, glue, false, "rod"), (On::Pulse, glue, false, "observer"), (On::Pulse, None, true, "observer")] {
            let sides = if direct { &[false][..] } else { &[true, false] }.iter().filter(|_| !without.has(block));
            out.extend(sides.map(|&side| Feed { on, direct, through, near: Near { segment, side, dx: 0 }, relay: None }));
        }
    }
    for (r, link) in world.relays.iter().enumerate() {
        for side in [true, false] {
            out.extend(passers(world, without, *link).map(|kind| Feed { on: link.on, direct: false, through: Some(kind), near: Near { segment: link.to, side, dx: 0 }, relay: Some(r) }));
        }
    }
    out
}

/// What this link can go through. Glue of the same segment is no link.
fn passers(world: &World, without: Without, link: Link) -> impl Iterator<Item = Kind> + '_ {
    let fits = move |&kind: &Kind| if kind == Kind::Glue { link.from != link.to } else { !without.bars(kind, true) };
    [Kind::Glue, Kind::Stone, Kind::Terracotta].into_iter().filter(fits).filter(move |&kind| world.may_face(link, kind, true))
}

/// What may power these pistons through a block of this segment: an observer or a lightning rod that faces it.
fn relays(world: &mut World, without: Without, to: usize, jobs: &[Job]) {
    for (on, block) in [(On::Still, "rod"), (On::Pulse, "observer")] {
        for from in (0..world.segments.len()).filter(|_| !without.has(block)) {
            for t in jobs.iter().flat_map(|job| job.shots(&world.segments[job.victim])).map(|shot| shot.fire.rem_euclid(world.c)).collect::<Vec<_>>() {
                let link = Link { from, on, to, ahead: world.segments[to].made(t) - world.segments[from].made(t) };
                if world.powers(from, on, t) && !world.segments[to].goes(t - 1) && !world.relays.contains(&link) && passers(world, without, link).next().is_some() {
                    world.relays.push(link);
                }
            }
        }
    }
}

impl<'a> Arrow<'a> {
    fn new(world: &'a World, without: Without, (victim, source, pull): (usize, usize, bool), mut parts: Vec<Vec<Part>>, most: usize) -> Self {
        let (n, ticks) = (world.segments.len(), &world.segments[victim].moves);
        let mut arrow = Arrow { world, without, victim, source, pull, most, parts: vec![], cells: vec![], own: Bits::default(), feeds: vec![], clashes: HashMap::default() };
        for feed in feeds(world, without) {
            let (Near { segment, side, .. }, first) = (feed.near, arrow.feeds.len());
            for p in parts.iter_mut().flatten() {
                let dx = world.beside(segment, p.role(), feed.gap(p.piston.face));
                let fits = |p: &Part| p.waits(feed.atom(), world, side, dx, ticks) && feed.passer().is_none_or(|block| world.trouble(block, &p.piston, side, dx).next().is_none());
                if p.piston.roles.iter().all(|role| world.fires(feed.atom(), &p.piston, role, side, dx)) && fits(p) {
                    let known = arrow.feeds[first..].iter().position(|f| f.near.dx == dx);
                    p.feeds.add(first + known.unwrap_or_else(|| {
                        arrow.feeds.push(Feed { near: Near { dx, ..feed.near }, ..feed });
                        arrow.feeds.len() - 1 - first
                    }));
                }
            }
        }
        // Without power or without glue of the source to bring it a piston is of no use. Most are gone then, before the rest takes long.
        for ways in &mut parts { ways.retain(|p| !p.feeds.is_empty()); }
        for segment in [source].into_iter().chain((0..n).filter(|&s| s != source)) {
            for side in [true, false] {
                // Per role of every part: where it would carry that, and when. The places where any of that is of use become cells.
                let carriers: Vec<Vec<Vec<(usize, usize)>>> = parts.iter().flatten().map(|p| p.piston.roles.iter().map(|role| world.carriers(segment, role, side)).collect()).collect();
                let useful: Bits = parts.iter().flatten().zip(&carriers).flat_map(|(p, roles)| roles.iter().enumerate().flat_map(move |(r, at)| at.iter().filter(move |&&(_, t)| {
                    p.open[r].iter().any(|open| open.has(t)) || segment == source && p.brings.iter().any(|shot| shot.contains(&(r, t)))
                }))).map(|one| one.0).collect();
                let (first, offset) = (arrow.cells.len(), |place: usize| place as i32 - world.reach());
                let places: Vec<usize> = useful.iter().filter(|&place| side || offset(place) != 0).collect();
                arrow.cells.extend(places.iter().map(|&place| Near { segment, side, dx: offset(place) }));
                if segment == source {
                    (first..arrow.cells.len()).for_each(|cell| arrow.own.add(cell));
                }
                for (p, roles) in parts.iter_mut().flatten().zip(&carriers) {
                    // Right behind a piston any block will do.
                    let [glue, any] = [Atom::Glue(segment), Atom::Solid(segment)].map(|atom| world.hits(atom, &p.piston, side));
                    let late: Bits = roles[0].iter().filter(|&&(_, t)| segment == source && p.after.has(t)).map(|one| one.0).collect();
                    let fits = |&place: &usize| !late.has(place) && !if !side && offset(place) < p.role().x { &any } else { &glue }.has(place);
                    let free: Vec<Option<usize>> = places.iter().enumerate().map(|(i, place)| fits(place).then_some(first + i)).collect();
                    free.iter().flatten().for_each(|&cell| p.free.add(cell));
                    for (carry, at) in p.carry.iter_mut().zip(roles) {
                        for &(place, t) in at {
                            if let Some(cell) = places.binary_search(&place).ok().and_then(|i| free[i]) { carry[t].add(cell); }
                        }
                    }
                }
            }
            if segment == source {
                for ways in &mut parts { ways.retain(|p| p.brings.iter().all(|shot| shot.iter().any(|&(r, t)| !p.carry[r][t].is_empty()))); }
            }
        }
        for p in parts.iter_mut().flatten() {
            let brought = |shot: &Vec<(usize, usize)>| shot.iter().fold(Bits::default(), |all, &(r, t)| all.or(&p.carry[r][t])).and(&arrow.own);
            p.needs = [0, 1].map(|row| {
                let open = p.open.iter().enumerate().flat_map(|(r, open)| open[row].iter().map(move |t| (r, t)));
                sorted(open.map(|at| arrow.carriers(p, at)).chain(p.brings.iter().map(brought)).map(|cells| cells.and(&p.free)).collect())
            });
            let fits = |atom, dx| world.trouble(atom, &p.piston, false, dx).next().is_none();
            p.rows = (0..=arrow.rows()).take_while(|&row| row == 0 || fits(Atom::Solid(victim), row - 1))
                .filter(|&row| fits(Atom::Glue(victim), row)).map(|row| row as usize).collect();
        }
        arrow.parts = parts;
        arrow
    }

    /// So many blocks may be between a piston and the glue that it pushes.
    fn rows(&self) -> i32 {
        if self.pull || self.without.has("redstone") { 0 } else { self.world.reach() }
    }

    /// Finds all columns that start with these parts and go on with some of `more`.
    fn columns(&mut self, column: &Column, more: &[(usize, usize)], found: &mut Found) {
        // Some may only have power while another one fires. If no others that are left do so at the right ticks, no longer column works either.
        let hope = Column { waits: self.waits(&column.parts, column.parts.iter().chain(more)), ..column.clone() };
        if self.powers(&hope).is_empty() {
            return;
        }
        if !column.parts.is_empty() {
            let spots = self.spots(column);
            if !spots.is_empty() {
                found.entry((column.parts.len(), self.ticks(&column.parts).iter().collect(), self.shoves(column))).or_default().push(spots);
            }
        }
        // One that shoves takes no turns with others, and sticky pistons cannot wait for each other.
        if !column.parts.is_empty() && self.pull || !self.shoves(column).is_empty() {
            return;
        }
        // What does not go with this column never goes with a longer one.
        let next: Vec<(usize, Column)> = more.iter().enumerate().filter_map(|(i, &one)| Some((i, self.with(column, one)?))).collect();
        let more: Vec<(usize, usize)> = next.iter().map(|n| more[n.0]).collect();
        for (i, (_, column)) in next.iter().enumerate() {
            let later = i + more[i..].partition_point(|one| one.0 == more[i].0);
            self.columns(column, &more[later..], found);
        }
    }

    /// A column with one part more. None if it is clear already that there is no glue or no power for all of them.
    fn with(&self, column: &Column, (m, way): (usize, usize)) -> Option<Column> {
        let new = &self.parts[m][way];
        let shoves = &new.role().shoves;
        let before = self.ticks(&column.parts);
        // Of both moves of a pair one is made by somebody else's piston.
        let made = if new.role().leaves.is_some() { 1 } else { new.ticks.count() };
        if new.ticks.meets(&before) || before.count() + made + shoves.count() > self.most || !shoves.is_empty() && !column.parts.is_empty() || !column.feeds.meets(&new.feeds) {
            return None;
        }
        let (free, rows) = (column.free.clone().and(&new.free), column.rows.clone().and(&new.rows));
        let parts: Vec<(usize, usize)> = column.parts.iter().copied().chain([(m, way)]).collect();
        let all = || parts.iter().map(|&(m, way)| &self.parts[m][way]);
        let plates = rows.iter().last()?.min(1);
        if !(1 - usize::from(rows.has(0))..=plates).any(|row| all().all(|p| p.needs[row].iter().all(|cells| cells.meets(&free)))) {
            return None;
        }
        Some(Column { feeds: column.feeds.clone().and(&new.feeds), free, rows, waits: self.waits(&parts, &parts), parts })
    }

    /// Per part and role: the ticks at which it may have power, if `others` make their moves.
    fn waits<'p>(&self, parts: &[(usize, usize)], others: impl IntoIterator<Item = &'p (usize, usize)>) -> Vec<Vec<Bits>> {
        let ticks = self.ticks(others);
        parts.iter().map(|&(m, way)| {
            let p = &self.parts[m][way];
            p.touch.iter().zip(&p.piston.roles).map(|(touch, role)| touch.clone().and(&ticks).or(&role.wait)).collect()
        }).collect()
    }

    /// The moves that these make.
    fn ticks<'p>(&self, parts: impl IntoIterator<Item = &'p (usize, usize)>) -> Bits {
        parts.into_iter().fold(Bits::default(), |all, &(m, way)| all.or(&self.parts[m][way].ticks))
    }

    fn shoves(&self, column: &Column) -> Bits {
        column.parts.iter().flat_map(|&(m, way)| &self.parts[m][way].piston.roles).fold(Bits::default(), |all, role| all.or(&role.shoves))
    }

    /// The cells that can carry this piston in one of its roles at tick t.
    fn carriers(&self, p: &Part, (role, t): (usize, usize)) -> Bits {
        let carry = p.carry[role][t].clone();
        if p.piston.roles[role].shoves.has(t) { carry.and(&self.own) } else { carry }
    }

    /// Does this block get in the way of one of them?
    fn hit(&mut self, column: &Column, block: Block) -> bool {
        let (atom, lane, dx) = block;
        let (world, side) = (self.world, lane != (0, 0));
        column.parts.iter().zip(&column.waits).any(|(&(m, way), wait)| {
            let p = &mut self.parts[m][way];
            let key = (atom, (i32::from(side), 0), dx);
            if atom.is_power() {
                let wrong = p.wrong.entry(key).or_insert_with(|| p.piston.roles.iter().map(|role| world.trouble_in(atom, &p.piston, role, side, dx)).collect());
                !wrong.iter().zip(wait).all(|(wrong, wait)| wrong.within(wait))
            } else {
                *p.clashes.entry(key).or_insert_with(|| world.trouble(atom, &p.piston, side, dx).next().is_some())
            }
        })
    }

    /// The spots for a column, with more and more redstone blocks or glass between the pistons and the glue that they push.
    fn spots(&mut self, column: &Column) -> Vec<(Piston, Spot)> {
        // Most columns have no power.
        let feeds = self.powers(column);
        if feeds.is_empty() {
            return vec![];
        }
        let (victim, here) = (self.victim, (0, 0));
        let first = |p: &(usize, usize)| &self.parts[p.0][p.1];
        let start = first(&column.parts[0]).role().x;
        let roles = column.parts.iter().zip(&column.waits).flat_map(|(p, wait)| {
            first(p).piston.roles.iter().zip(wait).map(move |(role, wait)| Role { x: role.x - start, wait: wait.clone(), ..role.clone() })
        }).collect();
        let piston = Piston { roles, ..first(&column.parts[0]).piston.clone() };
        let (world, mut out) = (self.world, Vec::<(Piston, Spot)>::new());
        for row in 0..=self.rows() {
            // Longer rows only if nothing else always works.
            let sure = |feed: &Feed| feed.relay.is_none_or(|r| world.may_face(world.relays[r], feed.through.expect("a relay goes through something"), false));
            if row > 1 && out.iter().any(|one| one.1.feeds.iter().any(sure)) || row > 0 && self.hit(column, (Atom::Solid(victim), here, row - 1)) {
                break;
            }
            if self.hit(column, (Atom::Glue(victim), here, row)) {
                continue;
            }
            let contact: Vec<Block> = (0..row).map(|k| (Atom::Solid(victim), here, k)).chain([(Atom::Glue(victim), here, row)]).collect();
            // Often there is no room for the power.
            let power: Vec<(Feed, Places)> = feeds.iter().map(|feed| (*feed, Self::power(feed, piston.face).into_iter().filter(|blocks| self.fits(column, &contact, blocks)).collect::<Places>())).filter(|one| !one.1.is_empty()).collect();
            if power.is_empty() {
                continue;
            }
            let glue: Vec<Places> = (0..self.cells.len()).map(|cell| {
                let n = self.cells[cell];
                let (mut places, mut fits) = (Places::new(), |atom, lane| column.free.has(cell) && self.fits(column, &contact, &[(atom, lane, n.dx)]));
                // All lanes beside it are alike.
                if fits(Atom::Glue(n.segment), lanes(&n)[0]) { places.extend(lanes(&n).into_iter().map(|l| vec![(Atom::Glue(n.segment), l, n.dx)])); }
                if !n.side && n.dx < start && fits(Atom::Solid(n.segment), here) { places.push(vec![(Atom::Solid(n.segment), here, n.dx)]); }
                places
            }).collect();
            let covers = self.covers(column, row.min(1) as usize, &glue);
            let contact = vec![contact];
            let mut fit = |cover: &Vec<usize>, power: Option<&Places>, same| {
                self.fit(&cover.iter().map(|&cell| &glue[cell]).chain(power).chain([&contact]).map(|places| places.iter().collect()).collect::<Vec<_>>(), &[], same)
            };
            // Most glue that does not fit does so without any power too.
            let covers: Vec<_> = covers.iter().filter(|c| fit(c, None, false)).collect();
            // Glue that goes with some power, and power that goes with some glue.
            let mut good = vec![false; power.len()];
            let covers: Vec<_> = covers.into_iter().filter(|c| (0..power.len()).any(|f| { let fits = fit(c, Some(&power[f].1), false); good[f] |= fits; fits })).collect();
            let power: Vec<_> = power.iter().zip(good).filter(|(f, good)| *good || covers.iter().any(|c| fit(c, Some(&f.1), false))).map(|f| f.0).collect();
            let same = covers.iter().any(|c| power.iter().any(|f| fit(c, Some(&f.1), true)));
            if !covers.is_empty() && (same || self.without.glue().is_none()) {
                // From here on all places count from where the piston is at tick 0.
                let moved = |n: &Near| Near { dx: n.dx - start, ..*n };
                let covers = Arc::new(covers.iter().map(|c| c.iter().map(|&cell| moved(&self.cells[cell])).collect()).collect());
                let feeds = Arc::new(power.iter().map(|(f, _)| Feed { near: moved(&f.near), ..*f }).collect());
                out.push((piston.clone(), Spot { source: self.source, contact: -start, plate: row, covers, feeds, shared: vec![], same, kind: 0 }));
            }
        }
        out
    }

    /// The sets of glue that carry all of them all the time, the source at the tick at which it brings them, without any glue too many.
    /// `glue`: where each cell can be.
    fn covers(&self, column: &Column, row: usize, glue: &[Places]) -> Vec<Vec<usize>> {
        let free: Bits = column.free.iter().filter(|&cell| !glue[cell].is_empty()).collect();
        // What has to be done, and the cells that can do it.
        let parts = column.parts.iter().map(|&(m, way)| &self.parts[m][way]);
        let needs = parts.flat_map(|p| p.needs[row].iter().map(|cells| cells.clone().and(&free))).collect();
        covers(needs, usize::MAX)
    }

    /// What can power all of them.
    fn powers(&mut self, column: &Column) -> Vec<Feed> {
        let mut out = vec![];
        for feed in column.feeds.iter().map(|k| self.feeds[k]).collect::<Vec<_>>() {
            let (lane, dx) = ((i32::from(feed.near.side), 0), feed.near.dx);
            // What it goes through must not disturb the piston.
            if !(self.hit(column, (feed.atom(), lane, dx)) || feed.passer().is_some_and(|block| self.hit(column, (block, lane, dx)))) {
                out.push(feed);
            }
        }
        out
    }

    /// Where the blocks for some power can be. `face`: where the piston faces.
    fn power(feed: &Feed, face: i32) -> Places {
        let (s, dx, here) = (feed.near.segment, feed.near.dx, (0, 0));
        if feed.direct {
            (0..6).filter(|&d| d != u8::from(face != 1)).map(|d| {
                let (l, x) = step(here, dx, d);
                vec![(feed.atom(), here, dx), (Atom::Solid(s), l, x)]
            }).collect()
        } else {
            let block = feed.passer().unwrap_or(Atom::Solid(s));
            lanes(&feed.near).into_iter().map(|l| vec![(feed.atom(), l, dx), (block, l, dx)]).collect()
        }
    }

    /// Are these blocks not in the way of a piston, or of what it pushes or pulls?
    fn fits(&mut self, column: &Column, contact: &[Block], blocks: &[Block]) -> bool {
        let near = |lane: Lane| lane.0.abs() + lane.1.abs() < 2;
        !blocks.iter().any(|&new| near(new.1) && self.hit(column, new) || contact.iter().any(|&old| self.clash(old, new, false)))
    }

    /// Is there a place for each of them, all at the same time? `used`: the lanes beside the piston that have blocks by now.
    fn fit(&mut self, needs: &[Vec<&Vec<Block>>], used: &[Lane], same: bool) -> bool {
        // The one with the fewest places first: then the others lose those that do not go with it.
        let Some(first) = (0..needs.len()).min_by_key(|&i| needs[i].len()) else { return true };
        let mut fresh = false;
        needs[first].iter().any(|blocks| {
            // The lanes without blocks are all alike, so one of them is enough.
            let new = blocks.iter().map(|block| block.1).find(|lane| *lane != (0, 0) && !used.contains(lane));
            if new.is_some() && std::mem::replace(&mut fresh, true) { return false; }
            let mut left = vec![];
            for places in needs.iter().enumerate().filter(|one| one.0 != first).map(|one| one.1) {
                let places: Vec<_> = places.iter().copied().filter(|other| !blocks.iter().any(|&old| other.iter().any(|&new| self.clash(old, new, same)))).collect();
                if places.is_empty() { return false; }
                left.push(places);
            }
            self.fit(&left, &used.iter().copied().chain(new).collect::<Vec<_>>(), same)
        })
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
        let (world, n) = (self.world, self.world.segments.len());
        let key = [code(n, 0, two), apart as usize, (b.2 - a.2 + 4 * world.reach()) as usize].into_iter().fold(code(n, 0, one) as u64, |key, part| key << 16 | part as u64);
        *self.clashes.entry(key).or_insert_with(|| world.clashes(one, two, apart == 1, b.2 - a.2))
    }
}
