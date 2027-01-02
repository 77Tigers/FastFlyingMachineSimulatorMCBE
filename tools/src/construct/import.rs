//! Reads the layout and the timing of a real flyer by running it.
use super::bits::Bits;
use super::borders::Heading;
use super::layout::{step, Cell, Kind, Lane, Layout};
use super::physics::{Atom, Carry, Joint, Link, Piston, Role, Shot, Track, World};
use fastflyer::{Coord, Flyer, Kind as Block};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

/// Ticks before it is watched: by then it does the same in every cycle.
const WARM: usize = 240;
/// Cycles to watch: pistons that take turns have done everything by then.
const CYCLES: usize = 60;
/// A flyer that did not repeat itself four times in so many ticks is taken to have no cycle.
const LONG: usize = 1 << 14;

struct Seen {
    block: fastflyer::Block,
    /// Where it faces, for a flyer that is turned so that it goes along x.
    face: u8,
    lane: Lane,
    /// x at the start of every tick, and whether it starts a move then.
    x: Vec<i32>,
    moved: Vec<bool>,
    /// Which piston moved it, the last time.
    by: Vec<usize>,
    fired: Vec<bool>,
    /// Whether it is back in after this tick.
    back: Vec<bool>,
}

/// Which way a flyer goes, by its pistons.
fn heading(flyer: &Flyer) -> Heading {
    let up = flyer.blocks().iter().any(|(_, b)| b.kind() == Block::Piston && (2..4).contains(&b.direction()));
    if up { Heading::Up } else { Heading::Sideways }
}

/// Follows every block, arms left out, for `ticks` ticks after a warm-up, which is at least as long if that is more than the usual.
fn watch(flyer: &Flyer, ticks: usize) -> Result<Vec<Seen>, String> {
    let (mut f, heading) = (fastsim::clone_flyer(flyer), heading(flyer));
    for _ in 0..if ticks > 1024 { WARM.max(ticks) } else { WARM } {
        f.tick().map_err(|e| e.to_string())?;
    }
    let mut seen = Vec::new();
    let mut at: BTreeMap<Coord, usize> = BTreeMap::new();
    for (p, block) in f.blocks() {
        let p = heading.turn(p);
        if block.kind() != Block::PistonArm {
            at.insert(p, seen.len());
            seen.push(Seen { block, face: heading.face(block.direction()), lane: (p.y as i32, p.z as i32), x: vec![p.x as i32], moved: vec![], by: vec![], fired: vec![], back: vec![] });
        }
    }
    for _ in 0..ticks {
        let report = f.tick().map_err(|e| e.to_string())?;
        if report.extension_failures > 0 {
            return Err("a piston fails to extend".into());
        }
        let (mut went, mut fired, mut back, mut from, mut to) = (BTreeMap::new(), BTreeSet::new(), BTreeSet::new(), vec![], vec![]);
        for (p, block) in f.blocks() {
            if block.kind() != Block::Piston || block.moving() || (block.state() != 1 && block.state() != 3) {
                continue;
            }
            let (held, p) = (f.piston_blocks(p), heading.turn(p));
            if block.state() == 1 { &mut fired } else { &mut back }.insert(p);
            let face = match heading.face(block.direction()) {
                0 => 1,
                1 => -1,
                _ => return Err("a piston faces sideways".into()),
            };
            let step = if block.state() == 1 { face } else { -face };
            for q in held.iter().map(|&q| heading.turn(q)) {
                if step != 1 {
                    return Err("a block moves backwards".into());
                }
                from.push((Coord::new(q.x - step, q.y, q.z), at[&p]));
                to.push(q);
            }
        }
        let moved: Vec<_> = from.iter().map(|(p, _)| at.remove(p).ok_or("lost a block")).collect::<Result<_, _>>()?;
        for ((&id, q), (_, piston)) in moved.iter().zip(to).zip(from) {
            at.insert(q, id);
            went.insert(id, piston);
        }
        for (p, &id) in &at {
            let s = &mut seen[id];
            s.x.push(p.x as i32);
            s.moved.push(went.contains_key(&id));
            s.by.push(went.get(&id).copied().unwrap_or(usize::MAX));
            s.fired.push(fired.contains(p));
            s.back.push(back.contains(p));
        }
    }
    Ok(seen)
}

/// In how many of these cycles every piston fires at least once. Some may do so more often than others, as long as all have their turn.
fn rounds(seen: &[Seen], c: usize) -> Result<usize, String> {
    let pistons: Vec<&Seen> = seen.iter().filter(|s| s.block.kind() == Block::Piston).collect();
    let cycles = seen.first().map_or(0, |s| s.moved.len()) / c;
    let fires = pistons.iter().flat_map(|s| &s.fired[..cycles * c]).filter(|&&f| f).count();
    let turns = pistons.len() * cycles;
    if fires == 0 || turns > fires && !turns.is_multiple_of(fires) {
        return Err(format!("{} pistons fire {fires} times in {cycles} cycles", pistons.len()));
    }
    Ok((turns / fires).max(1))
}

fn glue(s: &Seen) -> bool {
    matches!(s.block.kind(), Block::Slime | Block::Honey)
}

/// Which block is where at the start.
type Places = BTreeMap<(Lane, i32), usize>;

/// The shortest cycle after which all glue repeats its moves and every piston has had its turn, and what happens in many of those.
fn cycles(flyer: &Flyer) -> Result<(usize, Vec<Seen>), String> {
    let mut ticks = 256;
    while ticks <= LONG {
        let seen = watch(flyer, ticks)?;
        let repeats = |c: &usize| seen.iter().filter(|s| glue(s)).all(|s| (*c..ticks).all(|t| s.moved[t] == s.moved[t - c]));
        if let Some(c) = (1..=ticks / 4).find(repeats) {
            let c = rounds(&seen, c)? * c;
            return Ok((c, watch(flyer, c * CYCLES)?));
        }
        ticks *= 2;
    }
    Err("it does not repeat itself".into())
}

/// Segments: glue that hangs together. Returns how each moves, whether it is slime, and per block its segment, if it is glue.
fn segments(seen: &[Seen], place: &Places, c: usize) -> (Vec<Track>, Vec<bool>, Vec<usize>) {
    let mut segment = vec![usize::MAX; seen.len()];
    let (mut segments, mut slime) = (vec![], vec![]);
    for i in 0..seen.len() {
        if !glue(&seen[i]) || segment[i] != usize::MAX {
            continue;
        }
        segment[i] = segments.len();
        let mut front = vec![i];
        while let Some(j) = front.pop() {
            for d in 0..6 {
                if let Some(&k) = place.get(&step(seen[j].lane, seen[j].x[0], d)) {
                    if segment[k] == usize::MAX && seen[k].block.kind() == seen[i].block.kind() {
                        segment[k] = segments.len();
                        front.push(k);
                    }
                }
            }
        }
        segments.push(Track::new(c as i32, (0..c).filter(|&t| seen[i].moved[t]).collect()));
        slime.push(seen[i].block.kind() == Block::Slime);
    }
    (segments, slime, segment)
}

/// All blocks but pistons. Those that are not glue get their segment here. The second list: redstone blocks that go along with several segments in turn.
fn blocks(seen: &[Seen], place: &Places, segment: &mut [usize]) -> Result<(Vec<Cell>, Vec<usize>), String> {
    let mut cells = vec![];
    for (i, s) in seen.iter().enumerate() {
        let kind = match s.block.kind() {
            Block::Slime | Block::Honey => Kind::Glue,
            Block::RedstoneBlock => Kind::Redstone,
            Block::Observer => Kind::Observer(s.face),
            Block::Rod => Kind::Rod(s.face),
            Block::SmoothStone => Kind::Stone,
            Block::Glass => Kind::Glass,
            Block::GlazedTerracotta => Kind::Terracotta,
            Block::Piston | Block::PistonArm => continue,
        };
        cells.push((i, kind));
    }
    // Another block goes along with glue that touches it, or with any block behind it.
    let mut left: Vec<(usize, Kind)> = cells.iter().copied().filter(|c| c.1 != Kind::Glue).collect();
    while !left.is_empty() {
        let before = left.len();
        left.retain(|&(i, kind)| {
            let s = &seen[i];
            let with = |d: u8| place.get(&step(s.lane, s.x[0], d)).copied().filter(|&j| segment[j] != usize::MAX && seen[j].moved == s.moved);
            // It pushes what is in front of it, so it belongs to other glue if there is any.
            let front = with(0).map(|j| segment[j]);
            let mut beside: Vec<usize> = (0..6).filter(|_| kind != Kind::Terracotta).filter_map(with).filter(|&j| glue(&seen[j])).collect();
            beside.sort_by_key(|&j| Some(segment[j]) == front);
            let holds = beside.first().copied().or(with(1));
            !holds.is_some_and(|j| { segment[i] = segment[j]; true })
        });
        if left.len() == before {
            break;
        }
    }
    if left.iter().any(|one| one.1 != Kind::Redstone) {
        return Err("a block that is not redstone goes along with several segments in turn".into());
    }
    let cells = cells.into_iter().filter(|one| !left.contains(one)).map(|(i, kind)| Cell { segment: segment[i], kind, lane: seen[i].lane, x: seen[i].x[0] }).collect();
    Ok((cells, left.into_iter().map(|one| one.0).collect()))
}

/// What a piston does in its cycles, and its x at tick 0 if it had never moved before it fires in the first one.
fn piston(s: &Seen, seen: &[Seen], segment: &[usize], c: usize) -> Result<(Piston, i32), String> {
    let (sticky, face) = (s.block.sticky(), if s.face == 0 { 1 } else { -1 });
    let fires: Vec<usize> = (0..s.fired.len()).filter(|&t| s.fired[t]).collect();
    let mut roles: Vec<Role> = vec![];
    let mut victim = None;
    // First the times after which it did not fire again before the cycle was over: then all that it did is known.
    let next = |k: usize| fires.get(k + 1).copied().unwrap_or(usize::MAX);
    let (whole, cut): (Vec<usize>, Vec<usize>) = (0..fires.len()).filter(|&k| fires[k] + 2 * c <= s.fired.len()).partition(|&k| next(k) >= fires[k] + c);
    let known: BTreeSet<usize> = whole.iter().map(|&k| fires[k] % c).collect();
    for k in whole.into_iter().chain(cut.into_iter().filter(|&k| !known.contains(&(fires[k] % c)))) {
        let fired = fires[k];
        let back = (fired..fired + c).find(|&t| s.back[t]).ok_or("a piston stays out")?;
        let (at, ahead) = if sticky { (back, 2 * face) } else { (fired, face) };
        // A push goes on through pistons that are in.
        let hit = (0..).map_while(|k| seen.iter().position(|b| b.lane == s.lane && b.x[at] == s.x[at] + ahead + k)).find(|&hit| sticky || segment[hit] != usize::MAX)
            .ok_or("a piston fires at nothing")?;
        if segment[hit] == usize::MAX {
            return Err("a piston moves another piston".into());
        }
        if victim.replace(segment[hit]).is_some_and(|v| v != segment[hit]) {
            return Err("a piston has several victims".into());
        }
        // Of pistons that take turns one may always fire again before the cycle is over. If it did not, it would stay with its victim.
        let moves = (fired..fired + c).filter(|&t| if t < next(k) { s.moved[t] } else { seen[hit].moved[t] }).map(|t| t % c).collect();
        let track = Track::new(c as i32, moves);
        let (shots, x) = (vec![Shot { fire: (fired % c) as i32, hold: (back - fired) as i32 - 2 }], s.x[fired] - track.made(fired as i32));
        if roles.iter().any(|r| r.shots == shots && r.track == track && r.x == x) {
            continue;
        }
        roles.push(Role { track, shots, x, carry: Arc::default(), wait: Bits::default(), shoves: Bits::default(), leaves: None });
    }
    let x = roles.first().ok_or("a piston does not fire")?.x;
    for role in &mut roles {
        role.x -= x;
    }
    Ok((Piston { sticky, face, victim: victim.unwrap(), column: 0, roles }, x))
}

/// Where pistons take blocks of other segments along with their victims. `victims`: per block that is a piston.
fn joints(seen: &[Seen], segment: &[usize], victims: &BTreeMap<usize, usize>, c: usize) -> Vec<Joint> {
    // Per tick, piston and segment: how many blocks went, and whether there was glue among them. Then all of the segment went.
    let mut strokes: BTreeMap<(usize, usize, usize), (usize, bool)> = BTreeMap::new();
    for (i, s) in seen.iter().enumerate().filter(|&(i, _)| segment[i] != usize::MAX) {
        for t in (0..s.by.len()).filter(|&t| s.moved[t]) {
            let (blocks, all) = strokes.entry((t, s.by[t], segment[i])).or_default();
            *blocks += 1;
            *all |= glue(s);
        }
    }
    let mut together: Vec<Joint> = vec![];
    for ((t, piston, with), (blocks, all)) in strokes {
        let (of, tick, blocks) = (victims[&piston], t % c, (!all).then_some(blocks));
        if of != with {
            match together.iter_mut().find(|j| (j.of, j.with, j.tick) == (of, with, tick)) {
                Some(j) => j.blocks = j.blocks.zip(blocks).map(|(a, b)| a.max(b)),
                None => together.push(Joint { of, with, tick, blocks }),
            }
        }
    }
    together
}

/// The most blocks that a piston moved at once, per segment of the `n` that was its victim.
fn strokes(seen: &[Seen], victims: &BTreeMap<usize, usize>, n: usize) -> Vec<usize> {
    let mut sizes: BTreeMap<(usize, usize), usize> = BTreeMap::new();
    for (t, &by) in seen.iter().flat_map(|s| s.by.iter().enumerate()).filter(|(_, by)| victims.contains_key(by)) {
        *sizes.entry((t, by)).or_default() += 1;
    }
    let mut most = vec![0; n];
    for ((_, by), size) in sizes { most[victims[&by]] = size.max(most[victims[&by]]); }
    most
}

/// The layout of a flyer. An error says why the constructor cannot describe it.
pub fn layout(flyer: &Flyer) -> Result<Layout, String> {
    let (c, seen) = cycles(flyer)?;
    let place: Places = seen.iter().enumerate().map(|(i, s)| ((s.lane, s.x[0]), i)).collect();
    let (segments, slime, mut segment) = segments(&seen, &place, c);
    let (cells, shared) = blocks(&seen, &place, &mut segment)?;
    // The number of every piston, by its block.
    let (mut pistons, mut places, mut number) = (vec![], vec![], BTreeMap::new());
    for (i, s) in seen.iter().enumerate().filter(|(_, s)| s.block.kind() == Block::Piston) {
        let (piston, x) = piston(s, &seen, &segment, c)?;
        number.insert(i, pistons.len());
        pistons.push(piston);
        places.push((s.lane, x));
    }
    complete(&mut pistons);
    let seen_by: Vec<&Seen> = number.keys().map(|&i| &seen[i]).collect();
    volleys(&mut pistons, &seen_by, c);
    let victims: BTreeMap<usize, usize> = number.iter().map(|(&i, &q)| (i, pistons[q].victim)).collect();
    let together = joints(&seen, &segment, &victims, c);
    // Where pistons go along by chance, what a piston moves at most has to be counted.
    let chance = |q: &Piston| q.roles.iter().enumerate().any(|(i, r)| q.roles[..i].iter().any(|o| o.fire() == r.fire()));
    let some: Vec<usize> = (0..pistons.len()).filter(|&q| chance(&pistons[q])).collect();
    for i in shared {
        let track = Track::new(c as i32, (0..c).filter(|&t| seen[i].moved[t]).collect());
        if track.moves.count() != segments[0].moves.count() || (0..seen[i].moved.len()).any(|t| seen[i].moved[t] != track.goes(t as i32)) {
            return Err("a redstone block does not repeat its moves".into());
        }
        // Whom it goes along with is known later.
        pistons.push(Piston::shared(track, 0, 0));
        places.push((seen[i].lane, seen[i].x[0]));
    }
    let counted = (!some.is_empty()).then(|| strokes(&seen, &victims, segments.len()));
    let mut out = Layout { world: World { slime, pistons, together, heading: heading(flyer), ..World::new(c as i32, segments) }, cells, pistons: places, counted };
    out.relays();
    for q in some { out.wander(q); }
    out.settle();
    out.shoves();
    Ok(out)
}

/// Only one piston makes each move of a segment, so pistons with the same victim that were both seen to fire at some tick stand in for each
/// other, and what one of them did the other may do too. With many of them it takes very long before each has done everything.
fn complete(pistons: &mut [Piston]) {
    loop {
        let mut done = true;
        for q in 0..pistons.len() {
            for p in 0..pistons.len() {
                let (one, two) = (&pistons[q], &pistons[p]);
                if (one.victim, one.sticky, one.face) != (two.victim, two.sticky, two.face) || one.roles.len().min(two.roles.len()) < 2 {
                    continue;
                }
                let pairs = one.roles.iter().flat_map(|r| two.roles.iter().map(move |o| (r, o)));
                let Some(far) = pairs.into_iter().find(|(r, o)| r.fire() == o.fire() && r.track == o.track).map(|(r, o)| r.x - o.x) else { continue };
                let new: Vec<Role> = two.roles.iter().filter(|o| one.roles.iter().all(|r| r.fire() != o.fire())).map(|o| Role { x: o.x + far, ..o.clone() }).collect();
                done &= new.is_empty();
                pistons[q].roles.extend(new);
            }
        }
        if done {
            return;
        }
    }
}

/// Where fewer pistons than there are shots take turns, some of them fire several times per cycle: puts together what they do from one shot to the next, in
/// a way that some of them did.
fn volleys(pistons: &mut [Piston], seen: &[&Seen], c: usize) {
    let fires = |q: &Piston| q.roles.iter().map(Role::fire).collect::<BTreeSet<i32>>();
    let mut groups: BTreeMap<_, Vec<usize>> = BTreeMap::new();
    for (q, piston) in pistons.iter().enumerate() {
        groups.entry((piston.victim, piston.sticky, fires(piston))).or_default().push(q);
    }
    for ((_, _, fires), group) in groups {
        let fires: Vec<i32> = fires.into_iter().collect();
        if group.len() >= fires.len() { continue; }
        // Those that some piston fired at one after the other, in the same cycle and from one to the next.
        let (mut after, mut again) = (vec![Bits::default(); fires.len()], vec![Bits::default(); fires.len()]);
        for &q in &group {
            let shots: Vec<usize> = (0..seen[q].fired.len()).filter(|&t| seen[q].fired[t]).collect();
            for pair in shots.windows(2).filter(|pair| pair[1] - pair[0] <= c) {
                let [one, two] = [pair[0], pair[1]].map(|t| fires.iter().position(|&fire| fire == (t % c) as i32));
                if let (Some(one), Some(two)) = (one, two) { (if one < two { &mut after } else { &mut again })[one].add(two); }
            }
        }
        // If nobody was seen to start the next cycle like that, what was seen in one cycle has to do.
        let any = vec![Bits::all(fires.len()); fires.len()];
        let Some(chains) = [&again, &any].into_iter().find_map(|again| chains(fires.len(), group.len(), &after, again, &mut vec![])) else { continue };
        for q in group {
            let legs = std::mem::take(&mut pistons[q].roles);
            let leg = |k: usize| legs.iter().find(|r| r.fire() == fires[k]).expect("all of a group fire then");
            pistons[q].roles = chains.iter().map(|chain| {
                let chain: Vec<&Role> = chain.iter().map(|&k| leg(k)).collect();
                let of = |t: i32| chain.iter().rfind(|leg| leg.fire() <= t).expect("the first one is before it");
                let start = chain[0].fire();
                let moves = (start..start + c as i32).filter(|&t| of(t).track.goes(t)).map(|t| t.rem_euclid(c as i32) as usize).collect();
                let track = Track::new(c as i32, moves);
                Role { x: chain[0].at(start) - track.made(start), track, shots: chain.iter().map(|leg| leg.shots[0]).collect(), ..chain[0].clone() }
            }).collect();
        }
    }
}

/// Shares out `count` shots over so many pistons: what each of them fires at, one after the other. `after`: what may follow in the same cycle, and `again`: with what the next one may start.
fn chains(count: usize, pistons: usize, after: &[Bits], again: &[Bits], some: &mut Vec<Vec<usize>>) -> Option<Vec<Vec<usize>>> {
    let new = some.iter().map(Vec::len).sum();
    if new == count {
        let whole = some.len() == pistons && some.iter().all(|chain| again[chain[chain.len() - 1]].has(chain[0]));
        return whole.then(|| some.clone());
    }
    for k in 0..some.len() {
        if !after[*some[k].last().expect("no chain is empty")].has(new) { continue; }
        some[k].push(new);
        let found = chains(count, pistons, after, again, some);
        some[k].pop();
        if found.is_some() { return found; }
    }
    if some.len() == pistons { return None; }
    some.push(vec![new]);
    let found = chains(count, pistons, after, again, some);
    some.pop();
    found
}

impl Layout {
    /// Everything that a piston which goes along by chance may do: not all of that has to happen while it is watched.
    fn wander(&mut self, q: usize) {
        let (world, (lane, x), c) = (&self.world, self.pistons[q], self.world.c);
        let near: Vec<(Atom, bool, i32)> = self.atoms().into_iter().filter(|(_, at, _)| (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1)
            .map(|(a, at, y)| (a, at != lane, y - x)).collect();
        let mut roles: Vec<Role> = vec![];
        for first in &world.pistons[q].roles {
            if roles.iter().any(|r| r.fire() == first.fire()) {
                continue;
            }
            // Where it is, and the ticks at which it went along.
            let fire = first.fire();
            let mut ways = vec![(first.at(fire), Bits::default())];
            for t in fire..fire + c {
                ways = ways.into_iter().flat_map(|(at, moves)| {
                    let taken = near.iter().any(|&(a, side, d)| {
                        let (Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s)) = a else { return false };
                        let (glue, gap) = (matches!(a, Atom::Glue(_)), d + world.segments[s].made(t) - at);
                        world.segments[s].goes(t) && if side { glue && gap == 0 } else { gap == -1 || glue && gap == 1 }
                    });
                    let late = first.since(t) == 3 || t > fire && moves.has((t - 1).rem_euclid(c) as usize);
                    let (goes, stays) = (taken && first.since(t) > 2, !taken || first.since(t) < 3 || late);
                    let on = (at + 1, moves.clone().or(&Bits::one(t.rem_euclid(c) as usize)));
                    goes.then_some(on).into_iter().chain(stays.then_some((at, moves)))
                }).collect();
            }
            let back = first.at(fire + c);
            roles.extend(ways.into_iter().map(|(at, moves)| {
                let track = Track::new(c, moves);
                // One that does not get back in time is wrong, and then it is where it should not be.
                Role { x: first.at(fire) - track.made(fire) + at - back, track, ..first.clone() }
            }));
        }
        self.world.pistons[q].roles = roles;
    }

    /// Finds the blocks that pass on the power of another segment.
    pub fn relays(&mut self) {
        let (atoms, segments) = (self.atoms(), &self.world.segments);
        let mut relays = vec![];
        for &(from, lane, x) in &atoms {
            let Atom::Point(z, on) = from else { continue };
            for &(to, _, y) in atoms.iter().filter(|a| a.1 == lane) {
                let (Atom::Glue(s) | Atom::Wire(s)) = to else { continue };
                let relay = Link { from: z, on, to: s, ahead: x - y };
                if z != s && (0..self.world.c).any(|t| self.world.powers(z, on, t) && x + segments[z].made(t) == y + segments[s].made(t)) && !relays.contains(&relay) {
                    relays.push(relay);
                }
            }
        }
        self.world.relays = relays;
    }

    /// The segment of this layout, read from `flyer`, that has the glue at `place` in it: x, y and z from the corner of all glue. Blocks of a
    /// lane never pass each other, so it is the one with as many behind it, whenever that is.
    pub fn segment_at(&self, flyer: &Flyer, place: [i32; 3]) -> Option<usize> {
        let glue: Vec<Coord> = flyer.blocks().into_iter().filter(|(_, b)| matches!(b.kind(), Block::Slime | Block::Honey)).map(|b| self.world.heading.turn(b.0)).collect();
        let corner = [glue.iter().map(|p| p.x).min()?, glue.iter().map(|p| p.y).min()?, glue.iter().map(|p| p.z).min()?];
        let place = self.world.heading.turn(Coord::new(place[0].into(), place[1].into(), place[2].into()));
        let [x, y, z] = [corner[0] + place.x, corner[1] + place.y, corner[2] + place.z];
        glue.iter().any(|p| (p.x, p.y, p.z) == (x, y, z)).then_some(())?;
        let behind = glue.iter().filter(|p| (p.y, p.z) == (y, z) && p.x < x).count();
        let mut lane: Vec<&Cell> = self.cells.iter().filter(|c| c.kind == Kind::Glue && c.lane == (y as i32, z as i32)).collect();
        lane.sort_by_key(|c| c.x);
        lane.get(behind).map(|c| c.segment)
    }

    /// Finds when pistons shove their victim: another segment takes them along, and one stroke moves both.
    fn shoves(&mut self) {
        for q in 0..self.world.pistons.len() {
            for r in 0..self.world.pistons[q].roles.len() {
                let (world, piston) = (&self.world, &self.world.pistons[q]);
                let role = &piston.roles[r];
                let taken = |t: usize| world.together.iter().any(|j| (j.with, j.tick, j.blocks) == (piston.victim, t, None));
                let shoves = role.track.moves.iter().filter(|&t| !piston.sticky && role.shots.iter().all(|shot| t as i32 != shot.fire) && taken(t) && world.touches(piston, role, t as i32)
                    && role.carry[t].iter().any(|s| s != piston.victim)).collect();
                self.world.pistons[q].roles[r].shoves = shoves;
            }
        }
    }

    /// Work out again who carries which piston, after blocks were placed or moved.
    pub fn settle(&mut self) {
        self.carriers();
        self.columns();
    }

    /// Who carries each piston when: every segment that touches it and moves when it does.
    pub fn carriers(&mut self) {
        let (atoms, c) = (self.atoms(), self.world.c);
        for q in 0..self.pistons.len() {
            let (lane, x) = self.pistons[q];
            for r in 0..self.world.pistons[q].roles.len() {
                let role = &self.world.pistons[q].roles[r];
                let (mut carry, mut leaves) = (vec![Carry::default(); c as usize], None);
                for &(a, at, ax) in &atoms {
                    let (Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s)) = a else { continue };
                    if (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 {
                        let ticks = self.world.carried(a, role, at != lane, ax - x);
                        ticks.iter().for_each(|t| carry[t].add(s));
                        if s != self.world.pistons[q].victim && self.world.leaves(a, role, at != lane, ax - x) { leaves = Some(s); }
                    }
                }
                let role = &mut self.world.pistons[q].roles[r];
                (role.carry, role.leaves) = (Arc::new(carry), leaves);
            }
        }
        // A piston that only another one behind it pushes along goes with what carries that.
        for _ in 0..self.pistons.len() {
            let mut more = vec![];
            for (q, &(lane, x)) in self.pistons.iter().enumerate() {
                for (p, &(_, y)) in self.pistons.iter().enumerate().filter(|&(p, at)| p != q && at.0 == lane) {
                    for (r, role) in self.world.pistons[q].roles.iter().enumerate() {
                        for behind in &self.world.pistons[p].roles {
                            let ticks = role.shoved(behind, y - x);
                            more.extend(ticks.iter().flat_map(|t| behind.carry[t].iter().map(move |s| (q, r, t, s))));
                        }
                    }
                }
            }
            more.retain(|&(q, r, t, s)| !self.world.pistons[q].roles[r].carry[t].has(s));
            if more.is_empty() {
                break;
            }
            for (q, r, t, s) in more { Arc::make_mut(&mut self.world.pistons[q].roles[r].carry)[t].add(s); }
        }
    }

    /// Pistons that push the same segment and have the same choice of firing ticks are a column. The others of
    /// a column may have power when one of them fires, as long as they ride away with their victim.
    fn columns(&mut self) {
        let keys: Vec<_> = self.world.pistons.iter().enumerate().map(|(q, p)| {
            let mut fires: Vec<_> = p.roles.iter().flat_map(|r| &r.shots).map(|shot| shot.fire).collect();
            fires.sort_unstable();
            (p.victim, p.sticky, if p.roles.len() > 1 { fires } else { vec![-1 - q as i32] })
        }).collect();
        for q in 0..keys.len() {
            let column = keys.iter().position(|k| *k == keys[q]).unwrap();
            self.world.pistons[q].column = column;
            if self.world.pistons[q].is_shared() { continue; }
            self.world.pistons[q].roles.sort_by_key(Role::fire);
            let piston = &self.world.pistons[q];
            let waits: Vec<Bits> = piston.roles.iter().map(|role| {
                let waiting = |t: i32| t >= 0 && role.shots.iter().all(|shot| t != shot.fire) && !piston.sticky && self.world.touches(piston, role, t)
                    && role.track.goes(t) && role.carry[t as usize].alone() == Some(piston.victim);
                // Or it goes along with the carrier with which it would fire otherwise.
                let late = |t: i32| role.track.goes(t) && piston.roles.iter().any(|other| other.fire() == t && other.leaves.is_some() && other.leaves == role.carry[t as usize].alone());
                keys[q].2.iter().filter(|&&t| waiting(t) || t >= 0 && late(t)).map(|&t| t as usize).collect()
            }).collect();
            for (role, wait) in self.world.pistons[q].roles.iter_mut().zip(waits) {
                role.wait = wait;
            }
        }
    }
}
