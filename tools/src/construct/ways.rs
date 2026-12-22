//! What a piston can do between two segments of which only the moves are known. Time is in rt (1 tick). Segment x brings the piston, and that makes
//! a move of segment y: so it is fully described by where the glue of x is that holds it. While a segment that touches the piston starts a move,
//! the piston goes along, unless it is busy firing (4 ticks).
use super::bits::Bits;
use super::physics::Track;
use super::timing::{Move, Timing, Way, Without};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::ops::RangeInclusive;

/// How unusual a piston may be. Each has all of the ones before it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Unusual {
    No,
    /// Glue of y beside it too, and two glue blocks of x in a row.
    Glue,
    /// It may stay out for longer.
    Hold,
    /// Other segments may carry it for a part of the cycle.
    Carried,
    /// It may shove y along when x takes it while it is right behind y.
    Shoves,
}

/// How a piston spends its cycle. All ticks count from the one at which it makes its move.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Course {
    /// For so many ticks more than needed it has power and stays out.
    pub hold: i32,
    /// So many glue blocks of x in a row hold it.
    pub cells: i32,
    /// Where a glue block of y beside it is.
    pub beside: Option<i32>,
    /// When x and y carry it: both if both touch it, as either may go first. At the `rest` other segments do. The last carrier is x or y.
    pub by_x: Bits,
    pub by_y: Bits,
    pub rest: Bits,
    /// The ticks at which it shoves y, which are some of those at which x carries it.
    pub shoves: Bits,
}

impl Course {
    /// The ticks at which the piston moves.
    pub fn moves(&self) -> Bits {
        self.by_x.clone().or(&self.by_y).or(&self.rest)
    }
    /// It fires so long before its move.
    pub fn lead(&self, pull: bool) -> i32 {
        if pull { 2 + self.hold } else { 0 }
    }
    /// How far past the glue that held the piston the glue is that it acts on, both taken back to tick 0: that of a segment z that held it at these
    /// ticks, and that of its victim. `start`: the tick at which it fires, not in the first cycle of `c` ticks, as it was brought before that.
    pub fn ahead(&self, start: i32, pull: bool, victim: &Track, (z, ticks): (&Track, &Bits), c: i32) -> i32 {
        let held = ticks.iter().last().unwrap_or(0);
        let rode = self.moves().iter().filter(|&t| t >= held).count() as i32;
        rode - self.stands(start, pull, victim) + z.made(start - c + self.lead(pull) + held as i32)
    }
    /// How far past the glue that it acts on the piston stands when it fires, if that is taken back to tick 0.
    pub fn stands(&self, start: i32, pull: bool, victim: &Track) -> i32 {
        if pull { victim.made(start + 2 + self.hold) + 2 } else { victim.made(start) - 1 }
    }
}

/// The search for that, tick by tick from when the piston starts to fire.
struct Ride<'a> {
    x: &'a Bits,
    y: &'a Bits,
    /// The ticks at which any segment moves.
    moving: &'a Bits,
    c: i32,
    m: i32,
    pull: bool,
    hold: i32,
    /// The tick at which it fires.
    start: i32,
    /// `cells` glue blocks of x in a row, the first so far past the piston. It is never behind that: from the last time that it takes the piston
    /// along to the end of the cycle it cannot fall behind.
    cells: i32,
    from: i32,
    beside: Option<i32>,
    /// Is the block that it pushes glue?
    glued: bool,
    /// How many times others may carry it.
    rests: RangeInclusive<i32>,
    /// May it shove y?
    shoves: bool,
}

/// How far a piston is in its cycle.
#[derive(Clone, Copy)]
struct Past {
    tau: i32,
    /// Moves of x, y and the piston, and the other rides.
    dx: i32,
    dy: i32,
    p: i32,
    rests: i32,
    last: i32,
    last_x: i32,
    last_rest: i32,
}

/// What a search found so far.
struct Trail {
    /// Who carried the piston.
    by_x: Bits,
    by_y: Bits,
    rest: Bits,
    shoves: Bits,
    /// Per how far it was the number of the last ride for which there was no way to go on.
    dead: Vec<usize>,
    number: usize,
    seen: HashSet<(i32, [Bits; 4])>,
    found: Vec<Course>,
}

impl Ride<'_> {
    /// All ways to go on from here to the end of the cycle. False if there are none.
    fn go(&self, at: Past, trail: &mut Trail) -> bool {
        if at.tau == self.c {
            let found = at.p == self.m && self.rests.contains(&at.rests) && at.last_x > at.last_rest;
            if found && trail.seen.insert((self.hold, [&trail.by_x, &trail.by_y, &trail.rest, &trail.shoves].map(Bits::clone))) {
                trail.found.push(Course { hold: self.hold, cells: self.cells, beside: self.beside, by_x: trail.by_x.clone(), by_y: trail.by_y.clone(), rest: trail.rest.clone(), shoves: trail.shoves.clone() });
            }
            return found;
        }
        let side = self.m + 1;
        let id = ((((at.tau * side + at.p) * side + at.rests) * 2 + i32::from(at.last_x > at.last_rest)) * 2 + i32::from(at.last == at.tau - 1)) as usize;
        if trail.dead[id] == trail.number {
            return false;
        }
        let found = self.on(at, trail);
        if !found {
            trail.dead[id] = trail.number;
        }
        found
    }

    fn on(&self, mut at: Past, trail: &mut Trail) -> bool {
        let (c, m, fire) = (self.c, self.m, 4 + self.hold);
        let (tau, tick) = (at.tau, ((self.start + at.tau) % c) as usize);
        let (go_x, go_y, gap) = (self.x.has(tick), self.y.has(tick), self.from - (at.dx - at.p));
        let (touch_x, touch_y, beside_y) = (gap >= 0 && gap < self.cells, at.dy - at.p == i32::from(self.pull), self.beside == Some(at.dy - at.p));
        let (on_x, on_y) = (go_x && touch_x, go_y && (beside_y || touch_y && (self.pull || self.glued)));
        at.tau += 1;
        at.dx += i32::from(go_x);
        at.dy += i32::from(go_y);
        // It stays behind what it pushes, and what it pulls comes to it.
        let apart = |at: &Past| if self.pull { at.dy - at.p > 1 } else { at.dy < at.p };
        if tau < fire {
            // While it fires it cannot be moved. At both ends the order decides, so nothing may try.
            let ends = tau == 0 || tau == fire - 1;
            let tried = ends && (on_x || go_y && beside_y && (tau != 0 || self.pull)) || tau == fire - 1 && go_y && touch_y && (self.pull || self.glued);
            return !tried && !apart(&at) && self.go(at, trail);
        }
        let carried = on_x || on_y;
        // Where a pusher touches its victim, others would shove it into that, and so would x if it goes first.
        let shove = self.shoves && !self.pull && touch_y && on_x && go_y;
        let shoves = !self.pull && touch_y && (on_x || !on_y) && !shove;
        let idle = !carried && (at.rests == *self.rests.end() || !self.moving.has(tick));
        let mut found = false;
        let mut with = Past { p: at.p + 1, last: tau, rests: at.rests + i32::from(!carried), ..at };
        if !shoves && !idle && tau - at.last >= 2 && tau <= c - 2 && at.p < m && !apart(&with) {
            let mut lists = [(on_x, &mut trail.by_x), (on_y, &mut trail.by_y), (!carried, &mut trail.rest)];
            lists.iter_mut().filter(|list| list.0).for_each(|list| list.1.add(tick));
            if on_x {
                with.last_x = tau;
            }
            if !carried {
                with.last_rest = tau;
            }
            if shove {
                trail.shoves.add(tick);
            }
            found = self.go(with, trail);
            trail.shoves.remove(tick);
            for list in [&mut trail.by_x, &mut trail.by_y, &mut trail.rest] { list.remove(tick); }
        }
        // There must be time left for the other moves.
        found |= !carried && !apart(&at) && (c - at.tau) / 2 >= m - at.p && self.go(at, trail);
        found
    }
}

/// All ways of a piston that x brings to make the move of y at tick 0, in which others carry it so many times.
pub fn courses(x: &Bits, y: &Bits, moving: &Bits, c: i32, pull: bool, unusual: Unusual, rests: RangeInclusive<i32>) -> Vec<Course> {
    let m = x.count() as i32;
    let dead = vec![0; (4 * c * (m + 1) * (m + 1)) as usize];
    let mut trail = Trail { by_x: Bits::default(), by_y: Bits::default(), rest: Bits::default(), shoves: Bits::default(), dead, number: 0, seen: HashSet::new(), found: vec![] };
    let more = unusual >= Unusual::Glue;
    for hold in 0..=if unusual >= Unusual::Hold { c - 2 * m - 4 } else { 0.min(c - 2 * m - 4) } {
        let start = if pull { c - 2 - hold } else { 0 };
        let dy = if pull { -((0..2 + hold).filter(|&tau| y.has(((start + tau) % c) as usize)).count() as i32) } else { 0 };
        for (cells, from) in (1..=1 + i32::from(more)).flat_map(|cells| (0..=m).map(move |from| (cells, from))) {
            for beside in std::iter::once(None).chain((0..=if more { m } else { -1 }).map(Some)) {
                for glued in if pull { &[true][..] } else { &[true, false] }.iter().copied() {
                    trail.number += 1;
                    let ride = Ride { x, y, moving, c, m, pull, hold, start, cells, from, beside, glued, rests: rests.clone(), shoves: unusual >= Unusual::Shoves };
                    ride.go(Past { tau: 0, dx: 0, dy, p: 0, rests: 0, last: -2, last_x: -1, last_rest: -1 }, &mut trail);
                }
            }
        }
    }
    trail.found
}

/// Who carries a piston at a tick: the segment that brings it (or any other, where neither that nor the victim does), or the one that it moves.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
enum By {
    Nobody,
    Source,
    Victim,
}

/// A way for the builder: who carries a piston at each tick, how long it holds, and when it shoves what it pushes.
type Found = (Vec<By>, i32, Bits);

/// All ways of a piston that x brings to make the move of y at tick 0, those in which others carry it the least first.
fn ways(x: &Bits, y: &Bits, moving: &Bits, c: i32, pull: bool) -> Vec<Found> {
    let found: BTreeSet<_> = courses(x, y, moving, c, pull, Unusual::Shoves, 0..=x.count() as i32 - 1).into_iter().map(|course| {
        let by = (0..c as usize).map(|t| match () {
            () if course.by_x.has(t) || course.rest.has(t) => By::Source,
            () if course.by_y.has(t) => By::Victim,
            () => By::Nobody,
        }).collect::<Vec<_>>();
        (course.shoves.count(), course.rest.count(), course.hold, by, course.shoves)
    }).collect();
    found.into_iter().map(|(_, _, hold, by, shoves)| (by, hold, shoves)).collect()
}

/// What pistons can do between segments with these words, worked out when first asked for.
pub struct Ways {
    c: i32,
    without: Without,
    /// Per two words and the ticks at which any segment moves, all from the tick of the move on, and the kind.
    known: HashMap<(Bits, Bits, Bits, bool), Vec<Found>>,
}

impl Ways {
    /// For words of `c` ticks, without some blocks.
    pub fn new(c: i32, without: Without) -> Self {
        Ways { c, without, known: HashMap::new() }
    }

    /// Whether to push, to pull or both.
    fn kinds(&self) -> Vec<bool> {
        [false, true].into_iter().filter(|&pull| !self.without.has(if pull { "sticky" } else { "piston" })).collect()
    }

    /// How a piston that x brings can make the move of y at this tick, from that tick on. `moving`: the ticks at which any segment moves.
    fn of(&mut self, x: &Bits, y: &Bits, tick: i32, pull: bool, moving: &Bits) -> &[Found] {
        let c = self.c;
        let [x, y, moving] = [x, y, moving].map(|word| Track::later(c, word, tick));
        self.known.entry((x, y, moving, pull)).or_insert_with_key(|(x, y, moving, _)| ways(x, y, moving, c, pull))
    }

    /// The moves of y that pistons that x brings can make, when they make one of `ticks` or shove y as they do so.
    fn made(&mut self, x: &Bits, y: &Bits, ticks: &Bits, moving: &Bits, kinds: &[bool]) -> Bits {
        let (mut made, c) = (Bits::default(), self.c as usize);
        for t in ticks.iter() {
            for &pull in kinds {
                for (_, _, shoves) in self.of(x, y, t as i32, pull, moving) {
                    made.add(t);
                    shoves.iter().for_each(|u| made.add((t + u) % c));
                }
            }
        }
        made
    }

    /// Can the others together make all moves of every segment?
    pub fn work(&mut self, words: &[Bits]) -> bool {
        let (moving, kinds) = (words.iter().fold(Bits::default(), Bits::or), self.kinds());
        (0..words.len()).all(|v| {
            let made = (0..words.len()).filter(|&s| s != v).fold(Bits::default(), |made, s| made.or(&self.made(&words[s], &words[v], &words[v], &moving, &kinds)));
            words[v].within(&made)
        })
    }

    /// Can pistons that x brings make the moves of y at these ticks? `words`: those of all segments.
    pub fn able(&mut self, x: &Bits, y: &Bits, ticks: &Bits, words: &[Bits]) -> bool {
        let (moving, kinds) = (words.iter().fold(Bits::default(), Bits::or), self.kinds());
        ticks.within(&self.made(x, y, ticks, &moving, &kinds))
    }

    /// Any segment may make the moves of any other, in every way, as far as `pairs` says so for the one that brings the pistons and the other.
    pub fn timing(&mut self, words: &[Bits], pairs: &dyn Fn(usize, usize) -> bool) -> Timing {
        let n = words.len();
        let arrows: Vec<_> = (0..n).flat_map(|victim| (0..n).filter(move |&source| source != victim).map(move |source| (victim, source)))
            .filter(|&(victim, source)| pairs(source, victim)).flat_map(|(victim, source)| self.kinds().into_iter().map(move |pull| (victim, source, pull))).collect();
        Timing {
            arrows: BTreeMap::new(),
            c: self.c,
            words: words.iter().map(|w| Track::new(self.c, w.clone())).collect(),
            moves: self.moves(words, &arrows),
            extra: BTreeMap::new(),
            without: self.without,
        }
    }

    /// The moves that these arrows could make, in every way. An arrow: its victim, the segment that brings the pistons, and whether it pulls.
    pub fn moves(&mut self, words: &[Bits], arrows: &[(usize, usize, bool)]) -> Vec<Move> {
        let (c, moving) = (self.c, words.iter().fold(Bits::default(), Bits::or));
        let mut moves = vec![];
        for &(victim, source, pull) in arrows {
            for tick in words[victim].iter().map(|t| t as i32) {
                let mut ways: Vec<Way> = vec![];
                let later = (self.c - tick) as usize;
                for (by, hold, shoves) in self.of(&words[source], &words[victim], tick, pull, &moving) {
                    let by = by.iter().cycle().skip(later).take(by.len()).map(|by| match by {
                        By::Nobody => None,
                        By::Source => Some(source),
                        By::Victim => Some(victim),
                    }).collect();
                    let way = Way { by, hold: *hold, shoves: shoves.iter().map(|t| (t + tick as usize) % c as usize).collect() };
                    if !ways.contains(&way) {
                        ways.push(way);
                    }
                }
                if !ways.is_empty() {
                    moves.push(Move { victim, tick, pull, source, ways, chance: false });
                }
            }
        }
        moves
    }
}
