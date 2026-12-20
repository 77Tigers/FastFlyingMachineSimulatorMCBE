//! What pistons can do between segments of which only the moves are known: the same as `freeText` in viewer/graph/plan.js, for when the
//! builder itself changes a graph. See `ways` in viewer/graph/timing.js for the rules.
use super::bits::Bits;
use super::physics::Track;
use super::timing::{Move, Timing, Way, Without};
use std::collections::{BTreeMap, HashMap, HashSet};

/// When there are more ways than this for one move, those with the fewest extra rides (see `Ride::rests`) are enough.
const MANY: usize = 100;

/// Who carries a piston at a tick in a way: the segment that brings it (or any other, where neither that nor the victim does), or the one that
/// it moves.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
enum By {
    Nobody,
    Source,
    Victim,
}

/// A way that a piston has: who carries it at each tick, and how long it holds.
struct Found {
    by: Vec<By>,
    hold: i32,
}

/// The cycle of a piston that x brings to make a move of y, tick by tick from when it starts to fire: where the glue is that holds it.
struct Ride<'a> {
    x: &'a Bits,
    y: &'a Bits,
    /// The ticks at which any segment moves.
    moving: &'a Bits,
    c: i32,
    m: i32,
    pull: bool,
    hold: i32,
    /// The tick of the flyer at which it fires.
    start: i32,
    /// `cells` glue blocks of x in a row, the first so far past the piston.
    cells: i32,
    from: i32,
    /// A glue block of y beside the piston, and whether the one that it pushes is glue.
    beside: Option<i32>,
    glued: bool,
    /// How many times others may carry it.
    rests: std::ops::RangeInclusive<i32>,
    number: usize,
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

impl Ride<'_> {
    /// All ways to go on from here to the end of the cycle. False if there are none. `dead`: per how far it was the number of the last ride for
    /// which that was so.
    fn go(&self, at: Past, by: &mut Vec<By>, dead: &mut Vec<usize>, out: &mut dyn FnMut(i32, &[By])) -> bool {
        if at.tau == self.c {
            let found = at.p == self.m && self.rests.contains(&at.rests) && at.last_x > at.last_rest;
            if found {
                out(at.rests, by);
            }
            return found;
        }
        let side = self.m + 1;
        let id = ((((at.tau * side + at.p) * side + at.rests) * 2 + (at.last_x > at.last_rest) as i32) * 2 + (at.last == at.tau - 1) as i32) as usize;
        if dead[id] == self.number {
            return false;
        }
        let found = self.on(at, by, dead, out);
        if !found {
            dead[id] = self.number;
        }
        found
    }

    fn on(&self, mut at: Past, by: &mut Vec<By>, dead: &mut Vec<usize>, out: &mut dyn FnMut(i32, &[By])) -> bool {
        let (c, m, fire) = (self.c, self.m, 4 + self.hold);
        let (tau, tick) = (at.tau, ((self.start + at.tau) % c) as usize);
        let (go_x, go_y, gap) = (self.x.has(tick), self.y.has(tick), self.from - (at.dx - at.p));
        let (touch_x, touch_y, beside_y) = (gap >= 0 && gap < self.cells, at.dy - at.p == self.pull as i32, self.beside == Some(at.dy - at.p));
        let (on_x, on_y) = (go_x && touch_x, go_y && (beside_y || touch_y && (self.pull || self.glued)));
        at.tau += 1;
        at.dx += go_x as i32;
        at.dy += go_y as i32;
        // It stays behind what it pushes, and what it pulls comes to it.
        let apart = |at: &Past| if self.pull { at.dy - at.p > 1 } else { at.dy < at.p };
        if tau < fire {
            // While it fires it cannot be moved. At both ends the order decides, so nothing may try.
            let ends = tau == 0 || tau == fire - 1;
            let tried = ends && (on_x || go_y && beside_y && !(tau == 0 && !self.pull)) || tau == fire - 1 && go_y && touch_y && (self.pull || self.glued);
            return !tried && !apart(&at) && self.go(at, by, dead, out);
        }
        let carried = on_x || on_y;
        let mut found = !carried && !apart(&at) && (c - at.tau) / 2 >= m - at.p && self.go(at, by, dead, out);
        // Where a pusher touches its victim, others would shove it into that, and so would x if it goes first.
        let shoves = !self.pull && touch_y && (on_x || !on_y);
        let rest = !carried;
        if shoves || tau - at.last < 2 || tau > c - 2 || at.p == m || rest && (at.rests == *self.rests.end() || !self.moving.has(tick)) {
            return found;
        }
        (at.p, at.last, at.rests) = (at.p + 1, tau, at.rests + rest as i32);
        if on_x {
            at.last_x = tau;
        }
        if rest {
            at.last_rest = tau;
        }
        if !apart(&at) {
            by[tick] = if on_y && !on_x { By::Victim } else { By::Source };
            found |= self.go(at, by, dead, out);
            by[tick] = By::Nobody;
        }
        found
    }
}

/// The ways of a piston that x brings to make the move of y at tick t, those in which others carry it the least first.
fn ways(x: &Bits, y: &Bits, moving: &Bits, c: i32, t: i32, pull: bool) -> Vec<Found> {
    let (m, mut number) = (x.count() as i32, 0);
    let mut dead = vec![0; (4 * c * (m + 1) * (m + 1)) as usize];
    let mut all = |rests: std::ops::RangeInclusive<i32>| {
        let mut found = HashSet::new();
        for hold in 0..=c - 2 * m - 4 {
            let start = (if pull { t - 2 - hold } else { t }).rem_euclid(c);
            let first = if pull { -((0..2 + hold).filter(|&tau| y.has(((start + tau) % c) as usize)).count() as i32) } else { 0 };
            for (cells, from) in [1, 2].into_iter().flat_map(|cells| (-m..=m).map(move |from| (cells, from))) {
                for beside in std::iter::once(None).chain((0..=m).map(Some)) {
                    for glued in if pull { &[true][..] } else { &[true, false] }.iter().copied() {
                        number += 1;
                        let ride = Ride { x, y, moving, c, m, pull, hold, start, cells, from, beside, glued, rests: rests.clone(), number };
                        let at = Past { tau: 0, dx: 0, dy: first, p: 0, rests: 0, last: -2, last_x: -1, last_rest: -1 };
                        ride.go(at, &mut vec![By::Nobody; c as usize], &mut dead, &mut |rests, by| { found.insert((rests, hold, by.to_vec())); });
                    }
                }
            }
        }
        let mut found: Vec<_> = found.into_iter().collect();
        found.sort();
        found
    };
    // So many choices of the ticks at which a piston moves are there. Either all of them, or more and more rides by others.
    let slots = c - m - 4;
    let few = (0..m).fold(1.0, |count, i| count * (slots - i) as f64 / (i + 1) as f64) <= 10.0 * MANY as f64;
    let mut out = vec![];
    for rests in if few { vec![0..=m - 1] } else { (0..m).map(|r| r..=r).collect() } {
        let (found, room) = (all(rests), MANY - out.len());
        // Of too many: some, from everywhere.
        let count = found.len().max(room);
        out.extend(found.into_iter().enumerate().filter(|(i, _)| i * room / count != (i + 1) * room / count).map(|(_, (_, hold, by))| Found { by, hold }));
        if out.len() == MANY {
            break;
        }
    }
    out
}

/// What pistons can do between segments with these words, worked out when first asked for.
pub struct Ways {
    c: i32,
    without: Without,
    /// Per two words, tick and kind, and the ticks at which any segment moves.
    known: HashMap<(Bits, Bits, i32, bool, Bits), Vec<Found>>,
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

    /// How a piston that x brings can make the move of y at this tick. `moving`: the ticks at which any segment moves.
    fn of(&mut self, x: &Bits, y: &Bits, tick: i32, pull: bool, moving: &Bits) -> &[Found] {
        let c = self.c;
        self.known.entry((x.clone(), y.clone(), tick, pull, moving.clone())).or_insert_with(|| ways(x, y, moving, c, tick, pull))
    }

    /// Can the others together make all moves of every segment?
    pub fn work(&mut self, words: &[Bits]) -> bool {
        let (moving, kinds) = (words.iter().fold(Bits::default(), Bits::or), self.kinds());
        (0..words.len()).all(|v| words[v].iter().all(|t| {
            (0..words.len()).any(|s| s != v && kinds.iter().any(|&pull| !self.of(&words[s], &words[v], t as i32, pull, &moving).is_empty()))
        }))
    }

    /// Any segment may make the moves of any other, in every way, as far as `pairs` says so for the one that brings the pistons and the other.
    pub fn timing(&mut self, words: &[Bits], pairs: &dyn Fn(usize, usize) -> bool) -> Timing {
        let (moving, kinds) = (words.iter().fold(Bits::default(), Bits::or), self.kinds());
        let mut moves = vec![];
        for victim in 0..words.len() {
            for source in (0..words.len()).filter(|&s| s != victim && pairs(s, victim)) {
                for &pull in &kinds {
                    for tick in words[victim].iter().map(|t| t as i32) {
                        let mut ways: Vec<Way> = vec![];
                        for found in self.of(&words[source], &words[victim], tick, pull, &moving) {
                            let by = found.by.iter().map(|by| match by {
                                By::Nobody => None,
                                By::Source => Some(source),
                                By::Victim => Some(victim),
                            }).collect();
                            let way = Way { by, hold: found.hold };
                            if !ways.contains(&way) {
                                ways.push(way);
                            }
                        }
                        if !ways.is_empty() {
                            moves.push(Move { victim, tick, pull, source, ways });
                        }
                    }
                }
            }
        }
        Timing { arrows: BTreeMap::new(), c: self.c, words: words.iter().map(|w| Track::new(self.c, w.clone())).collect(), moves, extra: BTreeMap::new(), without: self.without }
    }
}
