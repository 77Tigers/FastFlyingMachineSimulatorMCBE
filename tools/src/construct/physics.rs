//! Everything moves along x only and the timing says when, so for two blocks only their lanes and the x offset
//! between them decide whether they ever get in each other's way. `World::clash` finds all bad offsets of two kinds
//! of block, for any order of updates within a tick. Nothing else in the constructor knows how pistons work.
//!
//! Time is in ticks (1 rt). A position holds at the start of a tick; a block that starts a move in tick t is one
//! further at the start of t+1, but still `moving` then. A piston that fires in tick e has its arm out at the start
//! of e+1 and e+2, retracts (and pulls) in e+2 and can be moved again from e+4 on. If it still has power in e+2 it stays
//! out until that is gone (`Shot::hold` ticks), and all of that is so much later.

/// A set of offsets is some numbers: the bit `offset + middle` says whether that one is in it.
pub fn middle(words: usize) -> i32 {
    32 * words as i32 - 1
}
/// The segments that may carry a piston at some tick.
#[derive(Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct Carry {
    /// All that move then may.
    pub any: bool,
    /// These may: at most one on every side of it.
    by: [u32; 6],
    count: u8,
}

impl Carry {
    pub fn add(&mut self, s: usize) {
        if !self.list().contains(&(s as u32)) {
            self.by[self.count as usize] = s as u32;
            self.count += 1;
        }
    }
    fn list(&self) -> &[u32] {
        &self.by[..self.count as usize]
    }
    /// The ones that it knows by number.
    pub fn iter(&self) -> impl Iterator<Item = usize> + '_ {
        self.list().iter().map(|&s| s as usize)
    }
    /// May this one, if it moves?
    pub fn has(&self, s: usize) -> bool {
        self.any || self.list().contains(&(s as u32))
    }
    /// The only one that may.
    pub fn alone(&self) -> Option<usize> {
        if self.any || self.count != 1 { None } else { Some(self.by[0] as usize) }
    }
    /// The same with other numbers for the segments. Those without one are gone.
    #[must_use]
    pub fn renamed(self, names: impl Fn(usize) -> Option<usize>) -> Self {
        let mut out = Carry { any: self.any, ..Carry::default() };
        self.iter().filter_map(names).for_each(|s| out.add(s));
        out
    }
}

impl std::fmt::Debug for Carry {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        if self.any { write!(f, "any") } else { write!(f, "{:?}", self.list()) }
    }
}

use super::bits::Bits;
use super::borders::Heading;
use super::layout::Kind;
use super::plan::passer;
use std::sync::Arc;

/// When something moves: one step at each tick of `moves`, repeated every `c` ticks.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Track {
    pub c: i32,
    pub moves: Bits,
    made: Vec<i32>,
}

impl Track {
    pub fn new(c: i32, moves: Bits) -> Self {
        let mut made = vec![0; c as usize + 1];
        for t in 0..c as usize {
            made[t + 1] = made[t] + i32::from(moves.has(t));
        }
        Track { c, moves, made }
    }
    pub fn goes(&self, t: i32) -> bool {
        self.moves.has(t.rem_euclid(self.c) as usize)
    }
    /// These ticks on a clock that starts t ticks later.
    pub fn later(c: i32, ticks: &Bits, t: i32) -> Bits {
        ticks.iter().map(|k| (k as i32 - t).rem_euclid(c) as usize).collect()
    }
    /// Steps made from tick 0 to the start of tick t.
    pub fn made(&self, t: i32) -> i32 {
        self.made[t.rem_euclid(self.c) as usize] + t.div_euclid(self.c) * self.made[self.c as usize]
    }
}

/// When a source gives power: a redstone block when it is still, an observer two ticks after it started a move.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum On {
    Still,
    Pulse,
}

/// What one block does to the blocks around it. A redstone block is Solid and Power, an observer is Solid and Point
/// (at the cell it faces), and glue that an observer of its own segment faces is Glue and Power. Smooth stone is Solid and Wire,
/// and glazed terracotta Slick and Wire.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Atom {
    Glue(usize),
    Solid(usize),
    /// Glue does not stick to this one, and it cannot be pulled.
    Slick(usize),
    /// What faces it would power everything around it. Glue does that as well.
    Wire(usize),
    /// Powers every piston beside it.
    Power(usize, On),
    /// Powers a piston in this very cell.
    Point(usize, On),
    /// Glue (or another `Wire`) that an observer or a lightning rod of another segment faces now and then, and then it powers what is around it: the number of
    /// both in `World::relays`. It stands for the `Point` of that observer too.
    Through(usize),
    /// Powers every piston beside it, as a redstone block does: one that goes along with different segments in turn, see `Piston::shared`. That block itself is a
    /// `Piston` of this number.
    Shared(usize),
    Piston(usize),
}

/// So long after it fired a piston can be moved.
const IN: i32 = 4;

impl Atom {
    /// Does it power pistons?
    pub fn is_power(self) -> bool {
        matches!(self, Atom::Power(..) | Atom::Point(..) | Atom::Through(_) | Atom::Shared(_))
    }
}

/// How far a piston is, so many ticks after it fired: 0 it fires, 1 it is out, for as long as power holds it there, 2 it retracts, 3 it comes in. From 4 on
/// it can be moved.
pub fn since(ticks: i32, hold: i32) -> i32 {
    if ticks < 2 { ticks } else { (ticks - hold).max(1) }
}

/// A piston fires, and for so many ticks longer than it has to power keeps it out.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Shot {
    pub fire: i32,
    pub hold: i32,
}

impl Shot {
    /// The tick at which it retracts.
    pub fn back(self) -> i32 {
        self.fire + 2 + self.hold
    }
    /// The tick at which that moves the victim.
    pub fn hits(self, pull: bool) -> i32 {
        if pull { self.back() } else { self.fire }
    }
    /// The same on a clock that starts t ticks later.
    #[must_use]
    pub fn later(self, c: i32, t: i32) -> Self {
        Shot { fire: (self.fire - t).rem_euclid(c), ..self }
    }
    /// All of these, in the order of that clock.
    pub fn all_later(c: i32, shots: &[Shot], t: i32) -> Vec<Shot> {
        let mut out: Vec<Shot> = shots.iter().map(|shot| shot.later(c, t)).collect();
        out.sort_unstable();
        out
    }
}

/// One way a piston can spend a cycle.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Role {
    pub track: Track,
    /// In the order of the cycle. In a long cycle there is time for more than one, each time at the same block of its victim.
    pub shots: Vec<Shot>,
    /// Where it is at tick 0, compared with the piston's own x.
    pub x: i32,
    /// For every tick: the segments that may carry it then. Most pistons of a plan share it with others.
    pub carry: Arc<Vec<Carry>>,
    /// Ticks where it may have power although another piston of its column fires.
    pub wait: Bits,
    /// Ticks at which it shoves its victim: it is right behind that and in, and goes along with its source. The victim has to move then too.
    pub shoves: Bits,
    /// It fires just when this segment goes, which would take it along: of two pistons in different chunks one fires before its carrier goes, and the other goes along, see `Layout::borders`.
    pub leaves: Option<usize>,
}

impl Role {
    /// The same with new numbers for the segments.
    #[must_use]
    pub fn renamed(&self, names: impl Fn(usize) -> Option<usize>) -> Self {
        Role { carry: Arc::new(self.carry.iter().map(|c| c.renamed(&names)).collect()), leaves: self.leaves.and_then(&names), ..self.clone() }
    }
    pub fn at(&self, t: i32) -> i32 {
        self.x + self.track.made(t)
    }
    /// The ticks at which another piston in this lane, right behind it, pushes this one along. `d`: x of the other minus its own.
    pub fn shoved(&self, behind: &Role, d: i32) -> Bits {
        (0..self.track.c).filter(|&t| self.track.goes(t) && behind.track.goes(t) && d + behind.at(t) == self.at(t) - 1).map(|t| t as usize).collect()
    }
    /// The first tick at which it fires. No other piston of its column does so then.
    pub fn fire(&self) -> i32 {
        self.shots[0].fire
    }
    /// The last shot up to the start of tick t.
    pub fn last(&self, t: i32) -> Shot {
        *self.shots.iter().min_by_key(|shot| (t - shot.fire).rem_euclid(self.track.c)).expect("it fires")
    }
    /// The first shot after tick t.
    pub fn next(&self, t: i32) -> Shot {
        *self.shots.iter().min_by_key(|shot| (shot.fire - t - 1).rem_euclid(self.track.c)).expect("it fires")
    }
    /// The segments that bring it to its victim for this shot: the last ones other than that to carry it before. If there are several, they move at the
    /// same tick, and it depends on the order of updates which of them takes it along.
    pub fn sources(&self, victim: usize, shot: Shot) -> Option<Bits> {
        let by = |back: i32| self.carry[(shot.fire - back).rem_euclid(self.track.c) as usize].iter().filter(|&s| s != victim).collect::<Bits>();
        (1..self.track.c).map(by).find(|all| !all.is_empty())
    }
    /// Ticks since it fired, 0..c, where it is still 1 for as long as power keeps it out. What never fires can always be moved.
    pub fn since(&self, t: i32) -> i32 {
        if self.shots.is_empty() { return IN; }
        let shot = self.last(t);
        since((t - shot.fire).rem_euclid(self.track.c), shot.hold)
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Piston {
    pub sticky: bool,
    /// +1 or -1: the x direction it faces.
    pub face: i32,
    pub victim: usize,
    /// Pistons of one column swap roles at random, so two of them never have the same one.
    pub column: usize,
    /// None: it is no piston, but a block that is right behind the victim. That pushes it along when it moves itself.
    /// In a real flyer there may be several for one tick at which it fires: then it depends on the order of updates where it goes along.
    pub roles: Vec<Role>,
}

impl Piston {
    /// A redstone block that moves like this, whoever takes it along: like a piston, but it never fires. `victim` is one of those that do.
    pub fn shared(track: Track, victim: usize, column: usize) -> Self {
        let carry = Arc::new((0..track.c).map(|t| Carry { any: track.goes(t), ..Carry::default() }).collect());
        Piston { sticky: false, face: 1, victim, column, roles: vec![Role { track, shots: vec![], x: 0, carry, wait: Bits::default(), shoves: Bits::default(), leaves: None }] }
    }
    pub fn is_shared(&self) -> bool {
        self.roles.first().is_some_and(|role| role.shots.is_empty())
    }
    /// The same on a clock that starts t ticks later, 0..c, with its roles in the order of that, and how much further it is then.
    pub fn later(&self, c: i32, t: i32) -> (Self, i32) {
        let mut out = self.clone();
        out.roles.sort_by_key(|role| (role.shots.iter().map(|shot| shot.later(c, t).fire).min(), Track::later(c, &role.track.moves, t)));
        let first = out.roles[0].at(t);
        for r in &mut out.roles {
            (r.x, r.shots) = (r.at(t) - first, Shot::all_later(c, &r.shots, t));
            r.track = Track::new(c, Track::later(c, &r.track.moves, t));
            (r.wait, r.shoves) = (Track::later(c, &r.wait, t), Track::later(c, &r.shoves, t));
            Arc::make_mut(&mut r.carry).rotate_left(t as usize);
        }
        (out, first)
    }

    /// Its roles, those with the same tick at which it fires together: they come one after the other.
    pub fn firings(&self) -> impl Iterator<Item = &[Role]> {
        self.roles.chunk_by(|a, b| a.shots.first().map(|shot| shot.fire) == b.shots.first().map(|shot| shot.fire))
    }

    /// At the start of tick t it may still be on its way, or not be back in yet. If something takes it along then, it depends on the order of updates
    /// whether it goes. Is that so for this role, and can it do the other thing as well?
    pub fn either(&self, role: &Role, t: i32) -> bool {
        if role.shots.is_empty() { return false; }
        let fire = role.last(t).fire;
        let before = |o: &Role| (0..(t - fire).rem_euclid(role.track.c)).all(|k| o.track.goes(fire + k) == role.track.goes(fire + k));
        (role.since(t) == 3 || role.since(t) > 3 && role.track.goes(t - 1))
            && self.roles.iter().any(|o| o.fire() == role.fire() && o.track.goes(t) != role.track.goes(t) && before(o))
    }
}

#[derive(Clone)]
pub struct World {
    pub c: i32,
    pub heading: Heading,
    pub segments: Vec<Track>,
    /// Segments with the same material stick together.
    pub slime: Vec<bool>,
    pub pistons: Vec<Piston>,
    /// Where one stroke moves more than one segment.
    pub together: Vec<Joint>,
    /// The blocks that pass on power of another segment, or those that may do so if a plan has them.
    pub relays: Vec<Link>,
}

/// A move in which a piston takes more along than the segment `of` that it pushes or pulls.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Joint {
    pub of: usize,
    pub with: usize,
    pub tick: usize,
    /// Only so many blocks of the other one, none of them glue: that moves then too, and the first of both takes them. None: all of it.
    pub blocks: Option<usize>,
}

/// What an observer or a lightning rod faces, when that is not glue of its own segment.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Link {
    pub from: usize,
    pub on: On,
    pub to: usize,
    /// So much further than the block is the place that `from` faces, at tick 0.
    pub ahead: i32,
}

impl World {
    /// Only segments that move like this, all of slime.
    pub fn new(c: i32, segments: Vec<Track>) -> Self {
        World { c, heading: Heading::Sideways, slime: vec![true; segments.len()], segments, pistons: vec![], together: vec![], relays: vec![] }
    }

    pub fn powers(&self, z: usize, on: On, t: i32) -> bool {
        match on {
            On::Still => !self.segments[z].goes(t - 1),
            On::Pulse => self.segments[z].goes(t - 2),
        }
    }

    /// Can an observer or a lightning rod face this block? Not if that is in its way at some other moment on every side. `joined`: when one stroke moves both
    /// whenever both move.
    pub fn may_face(&self, link: Link, kind: Kind, joined: bool) -> bool {
        if link.from == link.to {
            return true;
        }
        let (from, to) = (&self.segments[link.from], &self.segments[link.to]);
        let together = from.moves.clone().and(&to.moves).iter().filter(|_| joined).map(|tick| Joint { of: 0, with: 1, tick, blocks: None }).collect();
        let both = World { together, ..World::new(self.c, vec![from.clone(), to.clone()]) };
        (0..6).any(|d| {
            let ((y, z), x) = super::layout::step((0, 0), link.ahead, d);
            !both.clashes(passer(kind, 1), Atom::Solid(0), (y, z) != (0, 0), x)
        })
    }

    /// The ticks at which a block of segment s pushes one of segment v, without a piston, if that is `d` further at tick 0. None if it never does, or would also
    /// push when v has to stay.
    pub fn bumps(&self, s: usize, v: usize, d: i32) -> Option<Bits> {
        let (own, other) = (&self.segments[s], &self.segments[v]);
        let gap = |t: i32| d + other.made(t) - own.made(t);
        let hits: Bits = (0..self.c).filter(|&t| own.goes(t) && gap(t) == 1).map(|t| t as usize).collect();
        (!hits.is_empty() && hits.within(&other.moves) && (0..self.c).all(|t| gap(t) >= 1)).then_some(hits)
    }

    /// May a piston move blocks of both segments at tick t?
    pub fn joined(&self, s: usize, f: usize, t: i32) -> bool {
        let mut now = self.together.iter().filter(|j| j.tick == t as usize);
        // Both may be shoved by a third one.
        s == f || now.clone().any(|j| (j.of, j.with) == (s, f) || (j.of, j.with) == (f, s) || j.with == s && now.any(|k| (k.of, k.with) == (j.of, f)))
    }

    /// When a source gives power, and the segment that it goes along with.
    fn live(&self, a: Atom, t: i32) -> bool {
        match a {
            Atom::Power(z, on) | Atom::Point(z, on) => self.powers(z, on, t),
            Atom::Shared(q) => !self.pistons[q].roles[0].track.goes(t - 1),
            Atom::Through(r) => {
                let Link { from, on, to, ahead } = self.relays[r];
                self.powers(from, on, t) && !self.segments[to].goes(t - 1) && ahead + self.segments[from].made(t) == self.segments[to].made(t)
            }
            _ => false,
        }
    }

    /// How often the pistons for segment s fire per cycle, if all that a column can do is done equally often.
    pub fn shots(&self, s: usize) -> usize {
        let mine: Vec<&Piston> = self.pistons.iter().filter(|q| q.victim == s).collect();
        let first = |q: &&&Piston| mine.iter().find(|p| p.column == q.column).is_some_and(|p| std::ptr::eq(*p, **q));
        mine.iter().filter(first).map(|q| {
            let pistons = mine.iter().filter(|p| p.column == q.column).count();
            pistons * q.firings().map(|roles| roles[0].shots.len()).sum::<usize>() / q.firings().count()
        }).sum()
    }

    /// The moves that a segment makes per cycle.
    pub fn steps(&self) -> i32 {
        self.segments.first().map_or(0, |s| s.made(self.c))
    }

    /// Things that are further apart than this along x never meet.
    pub fn reach(&self) -> i32 {
        2 * self.steps() + 5
    }

    /// How many numbers a set of offsets needs.
    pub fn words(&self) -> usize {
        (self.reach() as usize + 1).div_ceil(32)
    }

    /// Offsets `x of b - x of a` (at tick 0) that go wrong at some tick, when b is in the lane of `a` or beside it, as a set.
    pub fn clash(&self, a: Atom, b: Atom, side: bool, out: &mut [u64]) {
        out.fill(0);
        let (middle, reach) = (middle(out.len()), self.reach());
        for (i, j) in (0..self.roles(a)).flat_map(|i| (0..self.roles(b)).map(move |j| (i, j))) {
            for t in 0..self.c {
                // Things that are further apart than this do nothing to each other.
                // What something faces may be anywhere.
                let far = if matches!(a, Atom::Through(_)) || matches!(b, Atom::Through(_)) { reach } else { 2 };
                for gap in if side { 0..=0 } else { -far..=far } {
                    let d = gap + self.made(a, i, t) - self.made(b, j, t);
                    let bit = (d + middle) as usize;
                    if d.abs() <= reach && out[bit / 64] >> (bit % 64) & 1 == 0 && self.bad_then((a, i), (b, j), side, d, t) {
                        out[bit / 64] |= 1 << (bit % 64);
                    }
                }
            }
        }
    }

    /// How many ways it has to spend a cycle.
    fn roles(&self, a: Atom) -> usize {
        if let Atom::Piston(q) = a { self.pistons[q].roles.len() } else { 1 }
    }

    /// How far it is at the start of tick t, in role i.
    fn made(&self, a: Atom, i: usize, t: i32) -> i32 {
        match a {
            Atom::Piston(q) => self.pistons[q].roles[i].at(t),
            Atom::Shared(q) => self.pistons[q].roles[0].at(t),
            Atom::Through(r) => self.segments[self.relays[r].to].made(t),
            Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s) | Atom::Wire(s) | Atom::Power(s, _) | Atom::Point(s, _) => self.segments[s].made(t),
        }
    }

    /// The same for one offset.
    pub fn clashes(&self, a: Atom, b: Atom, side: bool, d: i32) -> bool {
        // Pistons side by side do nothing to each other.
        let apart = side && matches!((a, b), (Atom::Piston(_), Atom::Piston(_)));
        !apart && d.abs() <= self.reach() && self.bad(a, b, side, d)
    }

    fn bad(&self, a: Atom, b: Atom, side: bool, d: i32) -> bool {
        (0..self.roles(a)).any(|i| (0..self.roles(b)).any(|j| (0..self.c).any(|t| self.bad_then((a, i), (b, j), side, d, t))))
    }

    /// Does it go wrong at tick t, when a piston among them has this role?
    fn bad_then(&self, (a, i): (Atom, usize), (b, j): (Atom, usize), side: bool, d: i32, t: i32) -> bool {
        use Atom::{Power, Point, Through, Shared, Glue, Solid, Slick, Wire, Piston};
        match (a, b) {
            (Power(..) | Point(..) | Through(_) | Shared(_), Power(..) | Point(..) | Through(_) | Shared(_)) => false,
            (Shared(_), Glue(_) | Solid(_) | Slick(_) | Wire(_)) | (Glue(_) | Solid(_) | Slick(_) | Wire(_), Shared(_)) => false,
            (Through(r), Glue(s) | Wire(s)) => {
                let Link { from, on, to, ahead } = self.relays[r];
                s != from && !side && (s, d) != (to, 0) && self.powers(from, on, t) && d + self.segments[s].made(t) == ahead + self.segments[from].made(t)
            }
            (Glue(_) | Wire(_), Through(_)) => self.bad_then((b, j), (a, i), side, -d, t),
            (Through(_), Solid(_) | Slick(_)) | (Solid(_) | Slick(_), Through(_)) => false,
            (Power(..) | Wire(_), Glue(_) | Solid(_) | Slick(_) | Wire(_)) | (Glue(_) | Solid(_) | Slick(_), Power(..) | Wire(_)) => false,
            (Piston(_), Wire(_)) | (Wire(_), Power(..) | Piston(_)) => false,
            (Point(..), Solid(_) | Slick(_)) | (Solid(_) | Slick(_), Point(..)) => false,
            // Glue of another segment that the observer faces would pass the power on: then it is a `Through`.
            (Point(z, on), Glue(s) | Wire(s)) => {
                let (z_at, s_at) = (&self.segments[z], &self.segments[s]);
                z != s && !side && self.powers(z, on, t) && d + s_at.made(t) == z_at.made(t)
            }
            (Glue(_) | Wire(_), Point(..)) => self.bad_then((b, j), (a, i), side, -d, t),
            (Piston(q), Piston(p)) => {
                let (q, p) = (&self.pistons[q], &self.pistons[p]);
                !(side || q.column == p.column && i == j && !q.is_shared()) && pistons_clash(q, &q.roles[i], p, &p.roles[j], d, t)
            }
            (Piston(_), _) => self.bad_then((b, j), (a, i), side, -d, t),
            (_, Piston(q)) => self.piston_clash(a, &self.pistons[q], &self.pistons[q].roles[j], side, -d, t),
            (Glue(s) | Solid(s) | Slick(s), Glue(f) | Solid(f) | Slick(f)) => {
                if s == f {
                    return !side && d == 0;
                }
                let sticks = |own: Atom, other: Atom| match (own, other) {
                    (Glue(i), Glue(j)) => self.slime[i] == self.slime[j],
                    (Glue(_), Solid(_)) => true,
                    _ => false,
                };
                let (one, two) = (&self.segments[s], &self.segments[f]);
                let (gap, go, too) = (d + two.made(t) - one.made(t), one.goes(t), two.goes(t));
                let touch = if side { gap == 0 } else { gap.abs() == 1 };
                // Glue that sticks together is one segment, also if one stroke always moves both.
                let whole = matches!((a, b), (Glue(_), Glue(_))) && sticks(a, b) && touch && (go || too);
                (!side && gap == 0) || whole || !self.joined(s, f, t) && (!side && (go && gap == 1 || too && gap == -1)
                    || touch && (go && sticks(a, b) || too && sticks(b, a)))
            }
        }
    }

    /// `d`: x of the block `a` minus x of the piston, at tick 0. Both positions are as of the start of tick t.
    fn piston_clash(&self, a: Atom, q: &Piston, role: &Role, side: bool, d: i32, t: i32) -> bool {
        let (since, goes) = (role.since(t), role.track.goes(t));
        let gap = d + self.made(a, 0, t) - role.at(t);
        let beside = if side { gap == 0 } else { gap.abs() == 1 };
        match a {
            Atom::Power(..) | Atom::Point(..) | Atom::Through(_) | Atom::Shared(_) => {
                // Power matters when it starts to retract, and while it waits.
                let matters = !role.shots.is_empty() && (since == 2 || since > 3 && !role.wait.has(t as usize));
                matters && !role.track.goes(t - 1) && self.wakes(a, q.face, side, gap, t)
            }
            Atom::Wire(_) | Atom::Piston(_) => unreachable!(),
            Atom::Glue(seg) | Atom::Solid(seg) | Atom::Slick(seg) => {
                let (go, own) = (self.segments[seg].goes(t), seg == q.victim);
                let carry = &role.carry[t as usize];
                let alone = !carry.any && carry.iter().next().is_some() && carry.iter().all(|s| self.joined(s, seg, t));
                if !side {
                    let pulls = q.sticky && since == 2;
                    let (arm, pushes) = (gap == q.face, !q.sticky && since == 0);
                    if gap == 0
                        || (arm && since <= 2 && !(pushes && own))
                        || (go && gap + 1 == q.face && since <= 2 && !(pulls && own))
                        || (pulls && gap == 2 * q.face && !own && !matches!(a, Atom::Slick(_)))
                        || (go && gap == -1 && since <= 3)
                        || (goes && gap == 1 && !(go && (alone || own && role.shoves.has(t as usize))))
                    {
                        return true;
                    }
                }
                // Moving glue takes the piston along, and so does anything that moves in from behind.
                let takes = go && if matches!(a, Atom::Glue(_)) { beside } else { !side && gap == -1 };
                takes
                    && match since {
                        0 => (q.sticky || !own) && role.leaves != Some(seg),
                        1 | 2 => false,
                        _ if goes && role.carry[t as usize].has(seg) => since == 3 && !q.either(role, t),
                        _ => !q.either(role, t),
                    }
            }
        }
    }

    /// Does `a` power a piston at tick t that faces this way, if it is `gap` further than that?
    pub fn feeds(&self, a: Atom, face: i32, side: bool, gap: i32, t: i32) -> bool {
        let hit = match a {
            Atom::Point(..) => !side && gap == 0,
            _ if side => gap == 0,
            _ => gap.abs() == 1 && gap != face,
        };
        hit && self.live(a, t)
    }

    /// The same, also if it only does that by accident: what faces a `Through` may face the piston itself.
    pub fn wakes(&self, a: Atom, face: i32, side: bool, gap: i32, t: i32) -> bool {
        let faces = || if let Atom::Through(r) = a {
            let Link { from, on, to, ahead } = self.relays[r];
            !side && self.powers(from, on, t) && gap + ahead + self.segments[from].made(t) == self.segments[to].made(t)
        } else { false };
        self.feeds(a, face, side, gap, t) || faces()
    }

    /// The same for one of its roles.
    pub fn trouble_in(&self, a: Atom, q: &Piston, role: &Role, side: bool, d: i32) -> Bits {
        (0..self.c).filter(|&t| self.piston_clash(a, q, role, side, d, t)).map(|t| t as usize).collect()
    }

    /// The ticks at which block `a` or power from it gets in the way of a piston, `d` as in `piston_clash`.
    pub fn trouble<'a>(&'a self, a: Atom, q: &'a Piston, side: bool, d: i32) -> impl Iterator<Item = usize> + 'a {
        (0..self.c).filter(move |&t| q.roles.iter().any(|role| self.piston_clash(a, q, role, side, d, t))).map(|t| t as usize)
    }

    /// For every offset from -reach on: does glue or any other block of segment s there get in the way of a piston?
    pub fn hits(&self, a: Atom, q: &Piston, side: bool) -> Bits {
        let (Atom::Glue(s) | Atom::Solid(s)) = a else { unreachable!("only for glue and solid blocks") };
        let (reach, mut out) = (self.reach(), Bits::default());
        for (role, t) in q.roles.iter().flat_map(|role| (0..self.c).map(move |t| (role, t))) {
            // What is beside it only matters when it moves, and what is two blocks away when a piston pulls.
            let far = if side { 0 } else { 1 + i32::from(q.sticky && role.since(t) == 2) };
            for gap in if side && !self.segments[s].goes(t) { 0..0 } else { -far..far + 1 } {
                let d = gap + role.at(t) - self.segments[s].made(t);
                if d.abs() <= reach && !out.has((d + reach) as usize) && self.piston_clash(a, q, role, side, d, t) {
                    out.add((d + reach) as usize);
                }
            }
        }
        out
    }

    /// Is the piston ever where a block of segment s is? `d` as in `piston_clash`.
    pub fn inside(&self, s: usize, q: &Piston, d: i32) -> bool {
        q.roles.iter().any(|role| (0..self.c).any(|t| d + self.segments[s].made(t) == role.at(t)))
    }

    /// The ticks at which block `a` carries the piston in this role, `d` as in `piston_clash`.
    pub fn carried(&self, a: Atom, role: &Role, side: bool, d: i32) -> Bits {
        let (Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s)) = a else { return Bits::default() };
        let glue = matches!(a, Atom::Glue(_));
        (0..self.c).filter(|&t| {
            let gap = d + self.segments[s].made(t) - role.at(t);
            self.segments[s].goes(t) && role.track.goes(t)
                && if side { glue && gap == 0 } else { gap == -1 || (glue && gap == 1) }
        }).map(|t| t as usize).collect()
    }

    /// Does block `a` go away just when the piston fires in this role, while it would take that along? `d` as in `piston_clash`.
    pub fn leaves(&self, a: Atom, role: &Role, side: bool, d: i32) -> bool {
        let (Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s), Some(shot)) = (a, role.shots.first()) else { return false };
        let (glue, gap) = (matches!(a, Atom::Glue(_)), d + self.segments[s].made(shot.fire) - role.at(shot.fire));
        self.segments[s].goes(shot.fire) && !role.track.goes(shot.fire) && if side { glue && gap == 0 } else { gap == -1 || glue && gap == 1 }
    }

    /// Where glue of segment s carries the piston in this role, and when: offsets, counted from -reach, and ticks.
    pub fn carriers(&self, s: usize, role: &Role, side: bool) -> Vec<(usize, usize)> {
        let gaps = if side { &[0][..] } else { &[-1, 1] };
        (0..self.c).filter(|&t| self.segments[s].goes(t) && role.track.goes(t)).flat_map(|t| gaps.iter().filter_map(move |gap| {
            let d = gap + role.at(t) - self.segments[s].made(t);
            (d.abs() <= self.reach()).then(|| ((d + self.reach()) as usize, t as usize))
        })).collect()
    }

    /// Does source `a` power the piston for all shots of this role?
    pub fn fires(&self, a: Atom, q: &Piston, role: &Role, side: bool, d: i32) -> bool {
        role.shots.iter().all(|&shot| self.fires_for(shot, a, q, role, side, d))
    }

    /// Does it when the piston fires this shot, and as long as it has to stay out?
    pub fn fires_for(&self, shot: Shot, a: Atom, q: &Piston, role: &Role, side: bool, d: i32) -> bool {
        if !a.is_power() { return false; }
        [shot.fire].into_iter().chain(shot.fire + 2..shot.back()).all(|t| self.feeds(a, q.face, side, d + self.made(a, 0, t) - role.at(t), t))
    }

    /// The x, compared with the piston's, both at tick 0, of a block of segment z that is `gap` further than the piston when that fires for the first time.
    pub fn beside(&self, z: usize, role: &Role, gap: i32) -> i32 {
        gap + role.at(role.fire()) - self.segments[z].made(role.fire())
    }

    /// Where its victim must have a block, compared with the piston's x: both at tick 0.
    pub fn contact(&self, q: &Piston, role: &Role) -> i32 {
        let (t, ahead) = (role.shots[0].hits(q.sticky), if q.sticky { 2 * q.face } else { q.face });
        role.at(t) + ahead - self.segments[q.victim].made(t)
    }

    /// Is its victim's block right against its head at the start of tick t?
    pub fn touches(&self, q: &Piston, role: &Role, t: i32) -> bool {
        role.at(t) + q.face == self.contact(q, role) + self.segments[q.victim].made(t)
    }
}

/// Two pistons in one lane; `d`: x of p minus x of q.
fn pistons_clash(q: &Piston, qr: &Role, p: &Piston, pr: &Role, d: i32, t: i32) -> bool {
    let gap = d + pr.at(t) - qr.at(t);
    let one = |q: &Piston, qr: &Role, pr: &Role, gap: i32| {
        let (since, i) = (qr.since(t), t as usize);
        let (own, other) = (&qr.carry[i], &pr.carry[i]);
        // One that is in can be pushed along by one that goes, whatever carries it besides, or by one that fires if only the victim of that carries it.
        let ready = pr.track.goes(t) && pr.since(t) > 3 && !pr.track.goes(t - 1);
        let along = ready && (other.any || !own.any && own.iter().all(|s| other.has(s)));
        let through = ready && since == 0 && !q.sticky && (if other.any { other.has(q.victim) } else { other.alone() == Some(q.victim) });
        (since <= 2 && ((gap == q.face && !through) || (pr.track.goes(t) && gap + 1 == q.face)))
            || (q.sticky && since == 2 && gap == 2 * q.face)
            || (qr.track.goes(t) && gap == 1 && !along)
    };
    let arms = qr.since(t) <= 2 && pr.since(t) <= 2 && gap + p.face == q.face;
    gap == 0 || arms || one(q, qr, pr, gap) || one(p, pr, qr, -gap)
}
