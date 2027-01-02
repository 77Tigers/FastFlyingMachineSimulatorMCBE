//! What the estimate counts on: every way in which a piston, or just a block of the source, can make a move, with the glue for it and who carries it when. Out of `behaviours`, as
//! the builder's pistons are, but without all that depends on what is around it.
use super::behaviours::{behaviours, Behaviour, Job};
use super::bits::{covers, Bits};
use super::physics::{Shot, Track, World};
use super::plan::Near;
use super::team::Racer;
use std::collections::HashSet;

/// Ways with up to so many blocks of glue beside a piston are compared. Ones with more only count if there are none with fewer.
const GLUE: usize = 3;

/// How a piston spends its cycle. All ticks count from the one at which it makes its move, and segments are numbered as in the list for `ways`.
#[derive(Clone, Debug)]
pub struct Way {
    /// Is there no piston at all? Then a block of the source is right behind the victim and pushes it; where the piston would be.
    pub bump: bool,
    /// For so many ticks more than needed it has power and stays out.
    pub hold: i32,
    /// In a long cycle it can fire again before the next one: when, and how long it stays out then.
    pub later: Vec<Shot>,
    /// So long before its move it fires.
    pub lead: i32,
    /// Where the glue is that it pushes or pulls, from where it fires.
    pub contact: i32,
    /// The ticks at which it moves, for every way in which it can go: more than one only where the order of updates decides.
    pub courses: Vec<Bits>,
    /// The ticks at which it shoves or bumps its victim, which are other moves that it makes.
    pub shoves: Bits,
    /// The other moves that it makes as it fires again.
    pub again: Bits,
    /// The glue that it needs besides that.
    pub glue: Vec<Near>,
    /// Per course and per segment: the ticks at which that carries it.
    pub rides: Vec<Vec<Bits>>,
    /// Is it one of a pair? Then it goes in the first of two courses or in the second one, and the other piston in the other.
    pub pair: Option<Toss>,
}

/// What decides about a pair (see `team::Racer`), on the clock of a `Way`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Toss {
    /// When both carriers go and one of the two fires.
    pub tick: i32,
    /// What the piston does in the other course, in the same cycle as that or the next one: when it fires, and how much longer than needed it stays out.
    pub other: Shot,
}

impl Way {
    fn new(words: &[Track], pull: bool, does: &Behaviour, glue: &[usize]) -> Self {
        let (c, first) = (words[0].c, first(words, pull, does));
        let hold = first.hold;
        let (lead, contact) = (lead(pull, hold), contact(words, pull, hold));
        let made = |s: usize, tau: i32| words[s].made(tau - lead) - words[s].made(-lead);
        let mut there: Vec<Near> = glue.iter().map(|&i| does.places[i]).collect();
        // What it pulls is always glue, what it pushes only if that has to carry it.
        if pull && !there.contains(&contact) {
            there.push(contact);
        }
        let rides = does.courses.iter().map(|moves| {
            let (mut rides, mut p) = (vec![Bits::default(); words.len()], 0);
            for tau in 0..c {
                let tick = (tau - lead).rem_euclid(c) as usize;
                if !moves.has(tick) {
                    continue;
                }
                for near in there.iter().filter(|near| words[near.segment].goes(tick as i32)) {
                    let gap = near.dx + made(near.segment, tau) - p;
                    if if near.side { gap == 0 } else { gap.abs() == 1 } {
                        rides[near.segment].add(tick);
                    }
                }
                p += 1;
            }
            rides
        }).collect();
        let later: Vec<Shot> = does.shots.iter().filter(|shot| **shot != first).map(|shot| Shot { fire: -lead + (shot.fire + lead).rem_euclid(c), ..*shot }).collect();
        let again = later.iter().map(|shot| shot.hits(pull).rem_euclid(c) as usize).collect();
        Way { bump: false, hold, later, lead, contact: contact.dx, courses: does.courses.clone(), shoves: does.shoves.clone(), again, glue: there.into_iter().filter(|near| *near != contact).collect(), rides, pair: None }
    }

    /// A block of segment 1 that pushes segment 0 at tick 0 when both move, if it is never in the way.
    fn bump(world: &World) -> Option<Self> {
        let mut pushes = world.bumps(1, 0, 1).filter(|pushes| pushes.has(0))?;
        pushes.remove(0);
        let behind = Near { segment: 1, side: false, dx: 0 };
        Some(Way { bump: true, hold: 0, later: vec![], lead: 0, contact: 1, courses: vec![Bits::default()], shoves: pushes, again: Bits::default(), glue: vec![behind], rides: vec![vec![Bits::default(); world.segments.len()]], pair: None })
    }

    /// Is segment 1 the last one to carry it before it fires, besides its victim? If it can go in several ways, at least in one of them.
    fn brought(&self, c: i32) -> bool {
        self.rides.iter().any(|rides| {
            let last = |ticks: &Bits| ticks.iter().map(|t| (t as i32 + self.lead).rem_euclid(c)).max();
            last(&rides[1]) > None && rides[2..].iter().all(|other| last(other) <= last(&rides[1]))
        })
    }

    /// How far past this glue of segment z the glue is that it acts on, both taken back to tick 0. `start`: the tick at which it fires.
    pub fn ahead(&self, near: Near, start: i32, victim: &Track, z: &Track) -> i32 {
        self.contact - victim.made(start) - near.dx + z.made(start)
    }

    /// All moves that it makes besides the first one.
    pub fn besides(&self) -> Bits {
        self.shoves.clone().or(&self.again)
    }

    /// Does it fire for a move so many ticks later?
    pub fn fires_for(&self, later: i32, c: i32) -> bool {
        let later = later.rem_euclid(c) as usize;
        !self.bump && (later == 0 || self.again.has(later))
    }

    /// How many blocks of segment s are among its glue.
    pub fn blocks(&self, s: usize) -> usize {
        self.glue.iter().filter(|near| near.segment == s).count()
    }
}

/// The shot that makes the move at tick 0.
fn first(words: &[Track], pull: bool, does: &Behaviour) -> Shot {
    *does.shots.iter().find(|shot| shot.hits(pull).rem_euclid(words[0].c) == 0).expect("it makes that move")
}

/// Is there room for this block of glue? In the lane of the piston only for what it acts on, and on its other side for what never comes too close.
fn room(words: &[Track], pull: bool, does: &Behaviour, near: Near) -> bool {
    let hold = first(words, pull, does).hold;
    if near.side || near == contact(words, pull, hold) {
        return true;
    }
    let (c, lead) = (words[0].c, lead(pull, hold));
    near.segment != 0 && does.courses.iter().all(|moves| {
        let mut p = 0;
        (0..c).all(|tau| {
            let far = near.dx + words[near.segment].made(tau - lead) - words[near.segment].made(-lead) - p;
            p += i32::from(moves.has((tau - lead).rem_euclid(c) as usize));
            if pull { far > 0 } else { far < 0 }
        })
    })
}

/// So long before its move a piston fires.
fn lead(pull: bool, hold: i32) -> i32 {
    if pull { 2 + hold } else { 0 }
}

/// The glue that it acts on, from where it fires.
fn contact(words: &[Track], pull: bool, hold: i32) -> Near {
    Near { segment: 0, side: false, dx: if pull { -2 - words[0].made(0) + words[0].made(-2 - hold) } else { 1 } }
}

/// The ways of the pistons of pairs to make the move of segment 0 at tick 0, if segment 1 brings one of both. The other one makes another move.
pub fn pairs(victim: &Track, carrier: &Track, pull: bool, racers: &[Racer]) -> Vec<Way> {
    let c = victim.c;
    racers.iter().flat_map(|one| [(one, &one.first, &one.second), (one, &one.second, &one.first)]).filter(|(_, own, _)| own.1.hits(pull).rem_euclid(c) == 0).map(|(one, own, other)| {
        let (Shot { hold, .. }, shot) = (own.1, other.1);
        let lead = lead(pull, hold);
        // Ticks before it fires are in the cycle before.
        let before = (-lead - one.tick).rem_euclid(c);
        let rode = (0..before).filter(|ago| own.0.has((one.tick + ago).rem_euclid(c) as usize)).count() as i32;
        // It is beside the glue of its carrier when that goes.
        let dx = carrier.made(one.tick + before) - carrier.made(one.tick) - rode;
        let rides = [own, other].map(|(moves, _)| {
            let (with, without): (Bits, Bits) = (moves.iter().filter(|&t| carrier.goes(t as i32)).collect(), moves.iter().filter(|&t| !carrier.goes(t as i32)).collect());
            vec![without, with]
        });
        Way {
            bump: false, hold, later: vec![], lead, contact: contact(std::slice::from_ref(victim), pull, hold).dx, courses: vec![own.0.clone(), other.0.clone()], shoves: Bits::default(), again: Bits::default(),
            glue: vec![Near { segment: 1, side: true, dx }], rides: rides.into(), pair: Some(Toss { tick: one.tick, other: shot }),
        }
    }).collect()
}

/// All ways to make the move of segment 0 at tick 0 with a piston that segment 1 brings. The others may carry it too. `shoves`: also those that shove it
/// at other moves, `again`: also those that fire for other moves too.
pub fn ways(words: &[Track], pull: bool, shoves: bool, again: bool) -> Vec<Way> {
    let (mut out, mut seen) = (vec![], HashSet::new());
    let (job, world) = (Job { victim: 0, tick: 0, pull }, World::new(words[0].c, words.to_vec()));
    let shots: Vec<Vec<Shot>> = if again { job.volleys(&words[0]) } else { job.shots(&words[0]).map(|shot| vec![shot]).collect() };
    for does in behaviours(&world, job, &shots, None).into_iter().filter(|does| shoves || does.shoves.is_empty()) {
        let room: Bits = (0..does.places.len()).filter(|&i| room(words, pull, &does, does.places[i])).collect();
        let needs: Vec<Bits> = does.needs.iter().map(|need| need.clone().and(&room)).collect();
        let sets = (GLUE..=needs.len().max(GLUE)).map(|most| covers(needs.clone(), most)).find(|sets| !sets.is_empty()).unwrap_or_default();
        let mut each: Vec<Way> = sets.iter().map(|glue| Way::new(words, pull, &does, glue)).filter(|way| way.brought(words[0].c)).collect();
        // Of those that go along with the same segments all the time only the one with the least glue.
        each.sort_by_key(|way| way.glue.len());
        out.extend(each.into_iter().filter(|way| seen.insert((way.hold, way.later.clone(), way.courses.clone(), way.shoves.clone(), way.rides.clone()))));
    }
    // Without a piston both weigh on whatever moves the source, as with those that shove.
    out.extend(Way::bump(&world).filter(|_| shoves && !pull && words.len() == 2));
    out
}
