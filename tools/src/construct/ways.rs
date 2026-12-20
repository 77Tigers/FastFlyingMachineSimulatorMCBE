//! What pistons can do between segments of which only the moves are known: the same as `freeText` in viewer/graph/plan.js, for when the
//! builder itself changes a graph. See `ways` in viewer/graph/timing.js for the rules.
use super::bits::Bits;
use super::physics::Track;
use super::timing::{Move, Timing, Way, Without};
use std::collections::{BTreeMap, HashMap};

/// More tracks than this: pistons are only carried by the segments of their arrow.
const TRACKS: usize = 12;
/// The most extra ticks that a piston stays out.
const HOLD: i32 = 3;

/// What else a piston can do in a cycle: how long it stays out, and the ticks after it starts to fire at which it moves if others carry it.
fn choices(c: i32, m: i32) -> Vec<(Option<Vec<i32>>, i32)> {
    fn go(from: i32, c: i32, m: i32, track: &mut Vec<i32>, found: &mut Vec<Vec<i32>>) {
        if track.len() as i32 == m {
            found.push(track.clone());
            return;
        }
        let mut tau = from;
        while tau <= c - 2 * (m - track.len() as i32) && found.len() <= TRACKS {
            track.push(tau);
            go(tau + 2, c, m, track, found);
            track.pop();
            tau += 1;
        }
    }
    (0..=HOLD.min(c - 2 * m - 4).max(0)).flat_map(|hold| {
        let mut found = vec![];
        go(4 + hold, c, m, &mut vec![], &mut found);
        if found.len() > TRACKS {
            found.clear();
        }
        std::iter::once((None, hold)).chain(found.into_iter().map(move |track| (Some(track), hold)))
    }).collect()
}

/// Who carries a piston in a way: the segment that brings it, the one that it moves, or any other.
#[derive(Clone, Copy, PartialEq, Eq)]
enum By {
    Nobody,
    Source,
    Victim,
}

/// The ways of a piston that x brings to make the move of y at tick t.
#[allow(clippy::too_many_arguments)]
fn ways(x: &Bits, y: &Bits, c: i32, t: i32, pull: bool, track: Option<&[i32]>, hold: i32, out: &mut Vec<(Vec<By>, i32)>) {
    let (m, fire) = (x.count() as i32, 4 + hold);
    let e = (if pull { t - 2 - hold } else { t }).rem_euclid(c);
    if c < 2 * m + fire {
        return;
    }
    let goes = |word: &Bits, tau: i32| word.has(((e + tau) % c) as usize);
    let front = pull as i32;
    let first = if pull { -((0..fire - 2).filter(|&tau| goes(y, tau)).count() as i32) } else { 0 };
    for cells in [1, 2] {
        for from in if track.is_some() { -m } else { 0 }..=m {
            for beside in std::iter::once(None).chain((0..=m).map(Some)) {
                for glued in if pull { &[true][..] } else { &[true, false] }.iter().copied() {
                    let (mut dx, mut dy, mut p, mut ok) = (0, first, 0, true);
                    let (mut last, mut last_x, mut last_rest) = (-2, -1, -1);
                    let mut by = vec![By::Nobody; c as usize];
                    for tau in 0..c {
                        let (go_x, go_y, gap) = (goes(x, tau), goes(y, tau), from - (dx - p));
                        let (touch_x, touch_y, beside_y) = (gap >= 0 && gap < cells, dy - p == front, beside == Some(dy - p));
                        let (on_x, on_y) = (go_x && touch_x, go_y && (beside_y || touch_y && (pull || glued)));
                        if tau < fire {
                            let ends = tau == 0 || tau == fire - 1;
                            ok &= !(ends && (on_x || go_y && beside_y && !(tau == 0 && !pull)));
                            ok &= !(tau == fire - 1 && go_y && touch_y && (pull || glued));
                        } else if track.is_some_and(|track| !track.contains(&tau)) {
                            ok &= !(on_x || on_y);
                        } else if on_x || on_y || track.is_some() {
                            ok &= pull || !touch_y || !(on_x || !on_y); // it would shove y, or x would if it goes first
                            ok &= tau - last >= 2 && tau <= c - 2;
                            let at = ((e + tau) % c) as usize;
                            last = tau;
                            if on_x {
                                last_x = tau;
                            }
                            if !on_x && !on_y {
                                last_rest = tau;
                            }
                            by[at] = if on_y && !on_x { By::Victim } else { By::Source };
                            p += 1;
                        }
                        dx += go_x as i32;
                        dy += go_y as i32;
                        ok &= if pull { dy - p <= 1 } else { dy - p >= 0 };
                        if !ok {
                            break;
                        }
                    }
                    if ok && p == m && last_x > last_rest && (track.is_none() || last_rest >= 0) && !out.contains(&(by.clone(), hold)) {
                        out.push((by, hold));
                    }
                }
            }
        }
    }
}

/// A way that a piston has, the ticks at which somebody has to move for it (from the one at which it starts to fire), and how long it holds.
struct Found {
    by: Vec<By>,
    needs: Vec<i32>,
    hold: i32,
}

/// What pistons can do between segments with these words, worked out when first asked for.
pub struct Ways {
    c: i32,
    choices: Vec<(Option<Vec<i32>>, i32)>,
    without: Without,
    known: HashMap<(Bits, Bits, i32, bool), Vec<Found>>,
}

impl Ways {
    /// For words of `m` moves in `c` ticks, without some blocks.
    pub fn new(c: i32, m: i32, without: Without) -> Self {
        Ways { c, choices: choices(c, m), without, known: HashMap::new() }
    }

    /// Whether to push, to pull or both.
    fn kinds(&self) -> Vec<bool> {
        [false, true].into_iter().filter(|&pull| !self.without.has(if pull { "sticky" } else { "piston" })).collect()
    }

    /// How a piston that x brings can make the move of y at this tick. `moving`: the ticks at which any segment moves.
    fn of<'a>(&'a mut self, x: &Bits, y: &Bits, tick: i32, pull: bool, moving: &'a Bits) -> impl Iterator<Item = &'a Found> {
        let (c, choices) = (self.c, &self.choices);
        let found = self.known.entry((x.clone(), y.clone(), tick, pull)).or_insert_with(|| choices.iter().flat_map(|(track, hold)| {
            let mut out = vec![];
            ways(x, y, c, tick, pull, track.as_deref(), *hold, &mut out);
            out.into_iter().map(|(by, hold)| Found { by, needs: track.clone().unwrap_or_default(), hold })
        }).collect());
        found.iter().filter(move |found| {
            let start = if pull { tick - 2 - found.hold } else { tick };
            found.needs.iter().all(|tau| moving.has((start + tau).rem_euclid(c) as usize))
        })
    }

    /// Can the others together make all moves of every segment?
    pub fn work(&mut self, words: &[Bits]) -> bool {
        let (moving, kinds) = (words.iter().fold(Bits::default(), Bits::or), self.kinds());
        (0..words.len()).all(|v| words[v].iter().all(|t| {
            (0..words.len()).any(|s| s != v && kinds.iter().any(|&pull| self.of(&words[s], &words[v], t as i32, pull, &moving).next().is_some()))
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
