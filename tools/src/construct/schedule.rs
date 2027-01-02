//! When can every move of a carry graph happen? Finds a word for every segment, so that each arrow can make its number of moves, no move is made
//! twice and every piston has a possible source of power. A word is the set of ticks at which a segment starts a move (each takes 2 ticks).
use super::bits::Bits;
use super::physics::{Shot, Track, World};
use super::behaviours::{reachable, Job};
use super::borders::Heading;
use super::team::Racers;
use super::ways::{pairs, ways, Way};
use std::cell::RefCell;
use std::collections::{HashMap, HashSet};
use std::rc::Rc;

/// How much work a search does: a number of steps and not a time, so that everyone gets the same answer.
pub const STEPS: usize = 150_000;
/// How often it starts again when there are too many words to try them all, and how many changes of one word it tries after that.
const AGAIN: usize = 20;
const CLIMB: usize = 4000;
/// After so many tries to share out the moves of a segment it first only looks at who makes each of them.
const TRIES: usize = 4000;
/// So many steps is it to look at what a piston can do that another segment carries.
const OTHERS: f64 = 100.0;
/// So many ways to share them out are compared at the end.
const SHARES: usize = 30;
/// With at most this many words it works out what is true for a segment whatever the others do.
const FEW: usize = 120;
/// The tables of so many cycles are kept.
const KEPT: usize = 8;

/// Segment `src` brings the pistons that make `moves` moves of `dst` per cycle. An arrow of the graph that comes from a dot is one of these for each
/// segment with a line to that, and they share out its moves.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Arrow {
    pub src: usize,
    pub dst: usize,
    pub pull: bool,
    pub moves: usize,
    /// The number of the arrow in the graph.
    pub of: usize,
    /// Is it the only one with that number?
    pub sure: bool,
}

/// A segment that can power a piston: with an observer, or else a redstone block. At the `races` it has power but rides its victim away instead,
/// because another piston pushed that first.
#[derive(Clone, Debug)]
pub struct Source {
    pub z: usize,
    pub observer: bool,
    /// The segment whose glue that faces, and the piston is beside it: not always the own glue of `z`, but then there is only power at the ticks when that is right there.
    pub through: usize,
    pub races: Vec<i32>,
}

/// The piston, or block of the source, that makes the move of a segment at tick `t`. The ticks of its `way` count from there on.
#[derive(Clone, Debug)]
pub struct Pick {
    /// The number of its arrow in the graph.
    pub arrow: usize,
    pub t: i32,
    pub pull: bool,
    pub way: Rc<Way>,
    /// The segments that the way speaks of: its victim, the one that brings it, and others that carry it.
    pub who: Vec<usize>,
    pub sources: Vec<Source>,
}

impl Pick {
    pub fn victim(&self) -> usize {
        self.who[0]
    }
    /// Is it a piston that pushes?
    pub fn pusher(&self) -> bool {
        !self.pull && !self.way.bump
    }
    /// Does it fire for the move at this tick?
    pub fn fires_for(&self, t: i32, c: i32) -> bool {
        self.way.fires_for(t - self.t, c)
    }
}

#[derive(Clone, Debug)]
pub struct Schedule {
    pub words: Vec<Track>,
    /// In a short cycle a piston fires only once in so many cycles.
    pub rounds: i32,
    pub picks: Vec<Pick>,
    /// Is no other timing better?
    pub complete: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reason {
    /// The numbers make no sense.
    Input,
    /// A segment gets too many moves.
    Moves,
    Timing,
    /// There are words, but not with power for all pistons.
    Power,
}

/// No timing. If `complete` there is none, with these pistons. `cut`: it is certain that there is none with these words, but there are more.
#[derive(Clone, Copy, Debug)]
pub struct Failed {
    pub reason: Reason,
    pub complete: bool,
    pub cut: bool,
}

/// What makes a timing a good one.
pub struct Weigh<'a> {
    /// What each segment weighs without pistons.
    pub blocks: Vec<f64>,
    /// Blocks for power to share out.
    pub power: f64,
    /// The push limit of a timing, and the weight of all its segments together.
    pub of: &'a dyn Fn(&Schedule) -> (f64, f64),
}

/// Which pistons there are.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Kinds {
    /// Those that need more than one block of glue.
    pub glue: bool,
    /// Those that stay out longer than they have to, and those that go in several ways.
    pub odd: bool,
    /// Those that fire for more than one move in a cycle.
    pub again: bool,
    /// Those that shove their victim along with their source, and sources that do so without a piston.
    pub shoves: bool,
    /// Those that other segments carry for a part of the cycle: so many in a timing at most.
    pub others: usize,
    /// Those of which nothing says where their power comes from. A block that goes along with different segments in turn can often do it, but nobody looked.
    pub dark: bool,
    /// Those of pairs, which count on the order of chunks: only for flyers that have borders to put between them.
    pub heading: Heading,
}

impl Kinds {
    fn has(self, way: &Way) -> bool {
        (self.glue || way.glue.len() == 1) && (self.odd || way.hold == 0 && way.courses.len() == 1)
    }
}

/// What a search may do.
#[derive(Clone, Copy)]
pub struct Limits {
    pub steps: usize,
    pub kinds: Kinds,
    /// So many words are tried.
    pub words: usize,
    /// Only a timing with a lower push limit will do.
    pub below: f64,
}

/// Puts words together from gaps between the moves.
struct Words {
    c: usize,
    moves: usize,
    limit: usize,
    seen: HashSet<Bits>,
    found: Vec<Bits>,
}

impl Words {
    /// Shares the spare ticks out over `parts` of the gaps that are still to come.
    fn go(&mut self, gaps: &mut Vec<usize>, left: usize, parts: usize) {
        if self.found.len() >= 4 * self.limit {
            return;
        }
        if gaps.len() == self.moves {
            if left + parts > 0 {
                return;
            }
            let mut next = 0;
            let word: Bits = gaps.iter().map(|gap| {
                let t = next;
                next += 2 + gap;
                t
            }).collect();
            for later in 0..self.c as i32 {
                let word = Track::later(self.c as i32, &word, -later);
                if self.seen.insert(word.clone()) {
                    self.found.push(word);
                }
            }
            return;
        }
        if left > 0 && parts > 0 {
            for gap in if parts == 1 { left } else { 1 }..left + 2 - parts {
                gaps.push(gap);
                self.go(gaps, left - gap, parts - 1);
                gaps.pop();
            }
        }
        if self.moves - gaps.len() > parts {
            gaps.push(0);
            self.go(gaps, left, parts);
            gaps.pop();
        }
    }
}

/// The words with `moves` moves in `c` ticks, those with the fewest rests first, at most `limit` of them.
pub fn words(c: usize, moves: usize, limit: usize) -> Vec<Bits> {
    let Some(spare) = c.checked_sub(2 * moves) else { return vec![] };
    let mut all = Words { c, moves, limit, seen: HashSet::new(), found: vec![] };
    if spare == 0 {
        all.go(&mut vec![], 0, 0);
    }
    for parts in 1..=spare.min(moves) {
        if all.found.len() < limit {
            all.go(&mut vec![], spare, parts);
        }
    }
    all.found.sort_by_key(|word| word.iter().filter(|t| !word.has((t + 2) % c)).count());
    all.found.truncate(limit);
    all.found
}

/// The fewest pistons that ride along at each tick when an arrow makes its moves, and the moves that it can make.
struct Rides {
    can: Bits,
    /// Those of them for which others have to carry the piston.
    others: Bits,
    /// With the source, then with the victim.
    with: [Vec<u16>; 2],
}

/// The least that a piston between two segments does whatever its way is.
struct Least {
    /// How many times it rides with the source and with the victim, at each tick from the move on.
    with: [Vec<u8>; 2],
    /// The moves that it can make besides, by shoving or as it fires again.
    besides: Bits,
    /// The most that one makes.
    most: usize,
    /// Do others have to carry it?
    others: bool,
}

/// The number of a segment's word in each of these, or of two of them, and whether the piston between them pulls.
type Pair = (usize, usize, bool);

/// All words of a cycle and what the pistons between two segments with given words can do. Kept between calls: it depends on the cycle only.
struct Tables {
    c: i32,
    kinds: Kinds,
    rounds: i32,
    tracks: Vec<Track>,
    ids: HashMap<Bits, usize>,
    /// Per word whether it is the first of those that are the same at another time.
    first: Vec<bool>,
    /// Per word and tick: which word it is from that tick on, as a number in `turned`, for as many cycles as a piston needs.
    turns: Vec<Vec<usize>>,
    turned: Vec<Track>,
    /// Are there no other words?
    all: bool,
    known: RefCell<Known>,
    racers: Racers,
}

/// What was worked out so far.
#[derive(Default)]
struct Known {
    /// Per kind of piston and words: of its victim, its source and others.
    ways: HashMap<(bool, Vec<usize>), Rc<Vec<Rc<Way>>>>,
    least: HashMap<Pair, Option<Rc<Least>>>,
    /// Also per number of moves.
    rides: HashMap<(Pair, usize), Option<Rc<Rides>>>,
    /// Per kind, number of moves and end of the arrow: for every word of that end.
    anyway: HashMap<(bool, usize, usize), Rc<Vec<Option<Vec<u16>>>>>,
}

impl Tables {
    fn new(c: i32, moves: usize, limits: Limits) -> Self {
        // A piston needs 4 ticks to fire and 2 for each move.
        let spare = c - 2 * moves as i32;
        let rounds = (4 + spare - 1) / spare;
        let words = words(c as usize, moves, limits.words);
        let (mut names, mut turned) = (HashMap::new(), vec![]);
        let turns = words.iter().map(|word| (0..c).map(|t| {
            let turn = Track::later(c, word, t);
            *names.entry(turn.clone()).or_insert_with(|| {
                turned.push(Track::new(rounds * c, (0..rounds).flat_map(|k| turn.iter().map(move |t| t + (k * c) as usize)).collect()));
                turned.len() - 1
            })
        }).collect()).collect();
        let rank = |word: &Bits| (0..c as usize).map(|t| !word.has(t)).collect::<Vec<_>>();
        let first = words.iter().map(|word| (1..c).all(|t| rank(word) <= rank(&Track::later(c, word, t)))).collect();
        Tables {
            c,
            kinds: limits.kinds,
            rounds,
            ids: words.iter().cloned().enumerate().map(|(i, word)| (word, i)).collect(),
            all: words.len() < limits.words,
            tracks: words.into_iter().map(|word| Track::new(c, word)).collect(),
            first,
            turns,
            turned,
            known: RefCell::default(),
            racers: Racers::default(),
        }
    }

    /// Those for a cycle, from before if they are still there.
    fn of(c: i32, moves: usize, limits: Limits) -> Rc<Self> {
        type Kept = Vec<((i32, usize, Kinds, usize), Rc<Tables>)>;
        thread_local!(static TABLES: RefCell<Kept> = const { RefCell::new(vec![]) });
        let key = (c, moves, limits.kinds, limits.words);
        if let Some(tables) = TABLES.with_borrow(|all| all.iter().find(|one| one.0 == key).map(|one| Rc::clone(&one.1))) {
            return tables;
        }
        let tables = Rc::new(Self::new(c, moves, limits));
        TABLES.with_borrow_mut(|all| {
            if all.len() == KEPT {
                all.remove(0);
            }
            all.push((key, Rc::clone(&tables)));
        });
        tables
    }

    /// The ways of a piston to make the move at tick t of a segment with the first of these words, if the one with the second brings it.
    fn ways(&self, words: &[usize], pull: bool, t: usize) -> Rc<Vec<Rc<Way>>> {
        let key = (pull, words.iter().map(|&w| self.turns[w][t]).collect::<Vec<_>>());
        if let Some(ways) = self.known.borrow().ways.get(&key) {
            return Rc::clone(ways);
        }
        let turned: Vec<Track> = key.1.iter().map(|&w| self.turned[w].clone()).collect();
        let mut found: Vec<Way> = ways(&turned, pull, self.kinds.shoves, self.kinds.again).into_iter().filter(|way| self.kinds.has(way)).collect();
        if let ([victim, carrier], 1) = (&turned[..], self.rounds) {
            found.extend(pairs(victim, carrier, pull, &self.racers.get(self.kinds.heading, victim, carrier, pull)));
        }
        let found = Rc::new(found.into_iter().map(Rc::new).collect::<Vec<_>>());
        self.known.borrow_mut().ways.insert(key, Rc::clone(&found));
        found
    }

    /// What every piston from a to b for the move at tick t does. None if there is none.
    fn least(&self, a: usize, b: usize, pull: bool, t: usize) -> Option<Rc<Least>> {
        let key = (self.turns[a][t], self.turns[b][t], pull);
        if let Some(least) = self.known.borrow().least.get(&key) {
            return least.clone();
        }
        let c = self.c as usize;
        let least = {
            let per = |ticks: &Bits| (0..c).map(|t| (0..self.rounds as usize).filter(|k| ticks.has(t + k * c)).count() as u8).collect::<Vec<u8>>();
            let each = self.ways(&[b, a], pull, t).iter().map(|way| {
                let with = |end: usize| way.rides.iter().map(|rides| per(&rides[end])).reduce(lower).expect("it goes in some way");
                Least { with: [with(1), with(0)], besides: way.besides(), most: 1 + way.besides().count(), others: false }
            }).reduce(|x, y| {
                let ([a, b], [c, d]) = (x.with, y.with);
                Least { with: [lower(a, c), lower(b, d)], besides: x.besides.or(&y.besides), most: x.most.max(y.most), others: false }
            });
            each.or_else(|| self.loose(&key))
        }.map(Rc::new);
        self.known.borrow_mut().least.insert(key, least.clone());
        least
    }

    /// The same if any others may carry it at any tick.
    fn loose(&self, &(a, b, pull): &Pair) -> Option<Least> {
        let able = self.kinds.others > 0 && reachable(&self.turned[b], &self.turned[a], Job { victim: 0, tick: 0, pull });
        able.then(|| Least { with: [0, 1].map(|_| vec![0; self.c as usize]), besides: Bits::default(), most: 1, others: true })
    }

    /// When an arrow from a segment with word a makes k moves of one with word b. None if it cannot.
    fn rides(&self, a: usize, b: usize, pull: bool, k: usize) -> Option<Rc<Rides>> {
        let key = ((a, b, pull), k);
        if let Some(rides) = self.known.borrow().rides.get(&key) {
            return rides.clone();
        }
        let c = self.c as usize;
        let able: Vec<_> = self.tracks[b].moves.iter().filter_map(|t| Some((t, self.least(a, b, pull, t)?))).collect();
        let can: Bits = able.iter().flat_map(|(t, least)| least.besides.iter().chain([0]).map(move |u| (t + u) % c)).collect();
        let rides = (can.count() >= k).then(|| {
            // One that shoves or fires again makes several moves.
            let pistons = k.div_ceil(able.iter().map(|one| one.1.most).max().unwrap_or(1));
            let with = [0, 1].map(|end| (0..c).map(|u| {
                let mut each: Vec<u8> = able.iter().map(|(t, least)| least.with[end][(u + c - t) % c]).collect();
                each.sort_unstable();
                each.iter().take(pistons).map(|&n| u16::from(n)).sum()
            }).collect());
            let others = able.iter().filter(|one| one.1.others).map(|one| one.0).collect();
            Rc::new(Rides { can, others, with })
        });
        self.known.borrow_mut().rides.insert(key, rides.clone());
        rides
    }

    /// The same whatever word the other end has, per word of the segment at `end` (0: the source, 1: the victim). With many words that takes too
    /// long: then nothing is known.
    fn anyway(&self, pull: bool, k: usize, end: usize) -> Rc<Vec<Option<Vec<u16>>>> {
        let key = (pull, k, end);
        if let Some(anyway) = self.known.borrow().anyway.get(&key) {
            return Rc::clone(anyway);
        }
        let all = 0..self.tracks.len();
        let anyway = Rc::new(all.clone().map(|w| {
            if all.len() > FEW {
                return Some(vec![0; self.c as usize]);
            }
            let rides = all.clone().filter_map(|o| if end == 1 { self.rides(o, w, pull, k) } else { self.rides(w, o, pull, k) });
            rides.map(|rides| rides.with[end].clone()).reduce(|mut least, one| {
                least.iter_mut().zip(one).for_each(|(low, new)| *low = new.min(*low));
                least
            })
        }).collect::<Vec<_>>());
        self.known.borrow_mut().anyway.insert(key, Rc::clone(&anyway));
        anyway
    }
}

fn lower(mut a: Vec<u8>, b: Vec<u8>) -> Vec<u8> {
    a.iter_mut().zip(b).for_each(|(low, new)| *low = new.min(*low));
    a
}

/// Where the power of a piston can come from (nowhere if there is no piston), that makes a move at tick t in this way.
fn sources(way: &Way, t: i32, victim: &Track, words: &[&Track], rounds: i32) -> Vec<Source> {
    let n = rounds * victim.c;
    let e = t - way.lead;
    let mut found = vec![];
    if way.bump {
        return found;
    }
    // Power through the glue of other segments is only looked at if there is no other.
    let own = (0..words.len()).flat_map(|z| [(z, false, z), (z, true, z)]);
    let others = (0..words.len()).flat_map(|z| (0..words.len()).filter(move |&through| through != z).flat_map(move |through| [(z, false, through), (z, true, through)]));
    for (direct, (z, observer, through)) in own.map(|one| (true, one)).chain(others.map(|one| (false, one))) {
        if !direct && found.iter().any(|one: &Source| one.through == one.z && one.races.is_empty()) {
            break;
        }
        let (giver, word) = (words[z], words[through]);
        let powers = |tick: i32| if observer { giver.goes(tick - 2) } else { !giver.goes(tick - 1) };
        let near = |tick: i32| giver.made(tick) - word.made(tick);
        let on = |tick: i32| powers(tick) && (direct || !word.goes(tick - 1) && near(tick) == near(e));
        let mut races = vec![];
        // In this course, if it fires at tick e and stays out for so long. `toss`: the tick at which the other one of its pair may have fired.
        let mut works = |course: &Bits, e: i32, hold: i32, toss: Option<i32>| {
            // How long ago it fired, and for how long it is out then.
            let fired = |tick: i32| way.later.iter().map(|shot| (t + shot.fire, shot.hold)).filter(|shot| shot.0 <= tick).max().map_or((tick - e, 2 + hold), |(e, hold)| (tick - e, 2 + hold));
            let mine = |tick: i32| course.has((tick - t).rem_euclid(n) as usize);
            // How far they are then: the power, its victim and itself.
            let (mut dz, mut dy, mut p) = (0, 0, 0);
            on(e) && (e..e + n).all(|tick| {
                let (tau, off) = fired(tick);
                // It fires and stays out as long as it has power.
                let mut ok = !((tau == 0 || tau > 1 && tau < off) && (dz != p || !on(tick)));
                let taken = toss.is_some_and(|toss| (tick - toss).rem_euclid(n) == 0 && mine(tick));
                if (tau == off || tau > off + 1) && dz == p && on(tick) && !mine(tick - 1) && !taken {
                    // A pusher may ride its victim away then.
                    let race = way.lead == 0 && mine(tick) && way.contact + dy - p == 1 && !way.besides().has((tick - t).rem_euclid(n) as usize);
                    if tau > off && race { races.push(tick.rem_euclid(word.c)); } else { ok = false; }
                }
                dz += i32::from(word.goes(tick));
                dy += i32::from(victim.goes(tick));
                p += i32::from(mine(tick));
                ok
            })
        };
        let good = if let Some(toss) = way.pair {
            // Both are at the same place when the carriers go, and have their power from the same block.
            let (tick, mut all) = (t + toss.tick, way.courses.iter().zip([Shot { fire: -way.lead, hold: way.hold }, toss.other]));
            all.all(|(course, shot)| {
                let e = tick + (t + shot.fire - tick).rem_euclid(n);
                let rode = (tick..e).filter(|u| course.has((u - t).rem_euclid(n) as usize)).count() as i32;
                word.made(e) - word.made(tick) == rode && works(course, e, shot.hold, Some(tick))
            })
        } else {
            way.courses.iter().all(|course| works(course, e, way.hold, None))
        };
        if good {
            races.sort_unstable();
            races.dedup();
            found.push(Source { z, observer, through, races });
        }
    }
    found
}

/// How a piston of `source` can make the move of `victim` at tick t with one block of each: that is enough for segments that make their moves in a row.
pub fn plain_ways(victim: &Track, source: &Track, t: i32, pull: bool) -> Vec<Way> {
    let from = |word: &Track| Track::new(word.c, Track::later(word.c, &word.moves, t));
    ways(&[from(victim), from(source)], pull, false, false).iter()
        .filter(|way| way.hold == 0 && way.courses.len() == 1 && way.blocks(1) == 1 && way.blocks(0) == 0).cloned().collect()
}

/// All arrows that can exist between segments with words of `moves` moves in `c` ticks and at most `rests` rests, if `even` only words that move
/// on even ticks: what `tools/graph_search.py` starts from, as JSON. Per move of y that a piston of x can make, in each way: how far `ahead` of x y
/// is, when both carry the piston, whether y powers it itself (`own`: then when another piston has to have pushed first), and what else can. The `bumps` are the
/// moves of y that a block of x makes, which is right behind it then: all of `ticks`, or none. The `pairs`, if the flyer goes up: the two moves of y that two pistons make, each on a segment
/// with word x, and the tick at which those go and one of both fires.
pub fn options(moves: usize, c: i32, rests: usize, even: bool, rhythms: &[Bits], heading: Heading) -> String {
    let long = c as usize;
    let of = |word: &Bits| rhythms.is_empty() || (0..c).any(|t| rhythms.contains(&Track::later(c, word, t)));
    let words: Vec<Track> = words(long, moves, usize::MAX / 4).into_iter()
        .filter(|word| of(word) && word.iter().filter(|t| !word.has((t + 2) % long)).count() <= rests && !(even && word.iter().any(|t| t % 2 == 1)))
        .map(|word| Track::new(c, word)).collect();
    let mut out = vec![];
    for ((y, victim), t) in words.iter().enumerate().flat_map(|word| word.1.moves.iter().map(move |t| (word, t as i32))) {
        for (pull, (x, source)) in [false, true].into_iter().flat_map(|pull| words.iter().enumerate().map(move |word| (pull, word))) {
            for way in &plain_ways(victim, source, t, pull) {
                let start = (t - way.lead).rem_euclid(c) + c;
                let ticks = |ticks: &Bits| format!("{:?}", ticks.iter().map(|u| (u as i32 + t) % c).collect::<Vec<_>>());
                let all = sources(way, t, victim, &words.iter().collect::<Vec<_>>(), 1);
                let own = all.iter().find(|s| s.z == y && s.through == y && !s.observer).map_or("null".into(), |s| format!("{:?}", s.races));
                let mut power: Vec<String> = all.iter().filter(|s| s.races.is_empty() && s.through == s.z)
                    .map(|s| format!(r#"{{"z":{},"ahead":{}}}"#, s.z, victim.made(start) - way.contact - words[s.z].made(start))).collect();
                power.dedup();
                out.push(format!(
                    r#"{{"x":{x},"y":{y},"t":{t},"kind":"{}","ahead":{},"byX":{},"byY":{},"own":{own},"power":[{}]}}"#,
                    if pull { "pull" } else { "push" }, way.ahead(way.glue[0], start, victim, source), ticks(&way.rides[0][1]), ticks(&way.rides[0][0]), power.join(","),
                ));
            }
        }
    }
    let mut bumps = vec![];
    for ((x, source), (y, victim)) in words.iter().enumerate().flat_map(|x| words.iter().enumerate().map(move |y| (x, y))) {
        let both = World::new(c, vec![source.clone(), victim.clone()]);
        let all: HashSet<Bits> = (-both.reach()..=both.reach()).filter_map(|d| both.bumps(0, 1, d)).collect();
        bumps.extend(super::bits::sorted(all.into_iter().collect()).iter().map(|ticks| format!(r#"{{"x":{x},"y":{y},"ticks":{:?}}}"#, ticks.iter().collect::<Vec<_>>())));
    }
    let (racers, all) = (Racers::default(), &words);
    let of = |y: usize| -> Vec<String> {
        [true, false].into_iter().flat_map(|pull| (0..all.len()).map(move |x| (x, pull))).flat_map(|(x, pull)| {
            let kind = if pull { "pull" } else { "push" };
            racers.get(heading, &all[y], &all[x], pull).into_iter().map(move |one| format!(r#"{{"x":{x},"y":{y},"kind":"{kind}","ticks":{:?},"toss":{}}}"#, one.hits(c, pull), one.tick))
        }).collect()
    };
    let (of, threads) = (&of, crate::default_jobs());
    let pairs = super::side_by_side((0..threads).map(|i| move || (i..all.len()).step_by(threads).flat_map(of).collect::<Vec<_>>()).collect()).concat();
    let words: Vec<String> = words.iter().map(|word| (0..c).map(|t| if word.goes(t) { 'm' } else { '.' }).collect()).collect();
    format!(r#"{{"m":{moves},"C":{c},"words":{words:?},"options":[{}],"bumps":[{}],"pairs":[{}]}}"#, out.join(","), bumps.join(","), pairs.join(","))
}

/// What an arrow can do for a move: a way with the power for it, and who the segments of that can be.
struct Can {
    way: Rc<Way>,
    sources: Vec<Source>,
    who: Vec<Vec<usize>>,
}

/// Shares out the moves of segment y, with every word known.
struct Sharing<'s, 'a> {
    search: &'s Search<'a>,
    words: &'s [&'s Track],
    y: usize,
    /// The power may come from something else: in an unfinished graph from a segment that is not there yet.
    dark: bool,
    /// Per move its tick, and what each arrow can do for it, worked out when it is needed.
    moves: Vec<(i32, Vec<Option<Vec<Can>>>)>,
    /// Per arrow which of `left` it takes its moves from: those with the same number in the graph share them.
    pool: Vec<usize>,
    /// Moves that the arrows still make, and those that none has to make.
    left: Vec<usize>,
    other: usize,
    /// The move for which it fires, the number of the arrow, what that does and who carries it.
    chosen: Vec<[usize; 4]>,
    /// The moves that are made by now.
    made: Bits,
    tries: usize,
    /// How often it looked at what a piston can do that another segment carries.
    looked: usize,
    /// All choices that it found, if it goes on after the first.
    every: Option<Vec<Vec<Pick>>>,
}

impl Sharing<'_, '_> {
    /// What the arrow with number j can do for move k.
    fn can(&mut self, k: usize, j: usize) -> &[Can] {
        let (search, words, y, dark) = (self.search, self.words, self.y, self.dark);
        let (t, can) = &mut self.moves[k];
        can[j].get_or_insert_with(|| {
            let Arrow { src, pull, .. } = search.arrows[search.into[y][j]];
            let (t, tables) = (*t, search.tables);
            // Another segment may have to carry it: one of each word.
            let own = [search.word(y), search.word(src)];
            let mut with = vec![None];
            if tables.kinds.others > 0 && tables.ways(&own, pull, t as usize).is_empty() {
                let mut names = HashMap::new();
                (0..words.len()).filter(|&z| z != y && z != src).for_each(|z| names.entry(search.word(z)).or_insert_with(Vec::new).push(z));
                with = names.into_iter().map(Some).collect();
                with.sort();
                self.looked += with.len();
            }
            with.iter().flat_map(|with| {
                let kinds: Vec<usize> = own.into_iter().chain(with.iter().map(|one| one.0)).collect();
                tables.ways(&kinds, pull, t as usize).iter().filter_map(|way| {
                    let sources = sources(way, t, words[y], words, tables.rounds);
                    let who = with.as_ref().map_or_else(|| vec![vec![y, src]], |(_, names)| names.iter().map(|&z| vec![y, src, z]).collect());
                    (way.bump || !sources.is_empty() || dark).then(|| Can { way: Rc::clone(way), sources, who })
                }).collect::<Vec<_>>()
            }).collect()
        })
    }

    /// The piston for a choice, with the sources that work. `pushes`: does this arrow push at this tick?
    fn pick(&self, [k, j, i, n]: [usize; 4], pushes: impl Fn(i32, usize) -> bool) -> Option<Pick> {
        let ((t, can), arrow) = (&self.moves[k], self.search.into[self.y][j]);
        let Can { way, sources, who } = &can[j].as_ref()?[i];
        // Pistons that have power at the same time fire in any order, so they must do the same: pushers of one arrow.
        let sources: Vec<Source> = sources.iter().filter(|s| s.races.iter().all(|&t| pushes(t, j))).cloned().collect();
        let pull = self.search.arrows[arrow].pull;
        (way.bump || !sources.is_empty() || self.dark).then(|| Some(Pick { arrow: self.search.arrows[arrow].of, t: *t, pull, way: Rc::clone(way), who: who.get(n)?.clone(), sources }))?
    }

    /// The moves that a piston makes which fires for move f. None if it also does so when there is none.
    fn makes(&self, f: usize, j: usize, i: usize) -> Option<Bits> {
        let ((t, can), c) = (&self.moves[f], self.search.tables.c as usize);
        let made: Bits = can[j].as_ref()?[i].way.besides().iter().map(|u| self.moves.iter().position(|one| one.0 as usize == (*t as usize + u) % c)).collect::<Option<_>>()?;
        Some(made.or(&Bits::one(f)))
    }

    /// The way of a choice.
    fn way(&self, &[k, j, i, _]: &[usize; 4]) -> &Way {
        &self.moves[k].1[j].as_ref().expect("it was chosen")[i].way
    }

    fn pulls(&self, j: usize) -> bool {
        self.search.arrows[self.search.into[self.y][j]].pull
    }

    /// Chooses arrow, way and power for each move from the k-th on.
    fn go(&mut self, k: usize) -> Option<Vec<Pick>> {
        self.tries += 1;
        if self.tries > TRIES {
            return None;
        }
        if k == self.moves.len() {
            let pushes = |t: i32, j: usize| !self.pulls(j) && self.chosen.iter().any(|one| one[1] == j && self.way(one).fires_for(t - self.moves[one[0]].0, self.search.tables.c));
            let found: Vec<Pick> = self.chosen.iter().map(|&one| self.pick(one, pushes)).collect::<Option<_>>()?;
            if !found.iter().all(|pick| pick.way.pair.is_none() || found.iter().any(|other| self.search.mates(pick, other))) {
                return None;
            }
            let Some(every) = &mut self.every else { return Some(found) };
            every.push(found.clone());
            return (every.len() >= SHARES).then_some(found);
        }
        if self.made.has(k) {
            return self.go(k + 1);
        }
        // The piston that makes it fires for it, or for a later move and shoves here.
        let last = if self.search.tables.kinds.shoves { self.moves.len() } else { k + 1 };
        for (j, f) in (0..self.pool.len()).flat_map(|j| (k..last).map(move |f| (j, f))) {
            let own = self.pool[j];
            if self.left[own] == 0 || self.made.has(f) {
                continue;
            }
            for i in 0..self.can(f, j).len() {
                let Some(makes) = self.makes(f, j, i).filter(|makes| makes.has(k) && makes.count() <= self.left[own] && !makes.meets(&self.made)) else { continue };
                // Who carries a piston does not matter for the others.
                let who = self.can(f, j)[i].who.len();
                for n in 0..if self.every.is_some() { who } else { who.min(1) } {
                    self.chosen.push([f, j, i, n]);
                    self.left[own] -= makes.count();
                    let before = self.made.clone();
                    self.made = before.clone().or(&makes);
                    let found = self.go(k + 1);
                    self.made = before;
                    self.left[own] += makes.count();
                    self.chosen.pop();
                    if found.is_some() {
                        return found;
                    }
                }
            }
        }
        if self.other == 0 {
            return None;
        }
        self.other -= 1;
        let found = self.go(k + 1);
        self.other += 1;
        found
    }

    /// The same for when that takes too long: first only who makes each move. The ways of a move matter to others just by who pushes when.
    fn simply(&mut self, who: &mut Vec<Option<usize>>) -> Option<Vec<Pick>> {
        let k = who.len();
        if k == self.moves.len() {
            let pushes = |t: i32, j: usize| !self.pulls(j) && who.iter().zip(&self.moves).any(|(who, one)| *who == Some(j) && one.0 == t);
            let made = who.iter().enumerate().filter_map(|(k, j)| Some((k, (*j)?)));
            return made.map(|(k, j)| (0..self.moves[k].1[j].as_ref()?.len()).filter(|&i| self.moves[k].1[j].as_ref().is_some_and(|can| can[i].way.besides().is_empty() && !can[i].way.bump && can[i].way.pair.is_none())).find_map(|i| self.pick([k, j, i, 0], pushes))).collect();
        }
        for j in 0..self.pool.len() {
            let own = self.pool[j];
            if self.left[own] > 0 && !self.can(k, j).is_empty() {
                self.left[own] -= 1;
                who.push(Some(j));
                let found = self.simply(who);
                who.pop();
                self.left[own] += 1;
                if found.is_some() {
                    return found;
                }
            }
        }
        if self.other == 0 {
            return None;
        }
        self.other -= 1;
        who.push(None);
        let found = self.simply(who);
        who.pop();
        self.other += 1;
        found
    }
}

/// The same ticks on a clock that starts so many ticks earlier.
fn turned(ticks: &Bits, earlier: i32, c: i32) -> Bits {
    Track::later(c, ticks, -earlier)
}

/// The search. Its work is counted in steps.
struct Search<'a> {
    tables: &'a Tables,
    arrows: &'a [Arrow],
    weigh: &'a Weigh<'a>,
    avoid: &'a [Vec<Bits>],
    /// Per segment the arrows that end there, and all of its arrows.
    into: Vec<Vec<usize>>,
    near: Vec<Vec<usize>>,
    /// Moves that no arrow makes: something that is not in the graph does.
    free: Vec<usize>,
    /// The word of each segment, for those that have one by now, and how heavy that makes it at least.
    pick: Vec<Option<usize>>,
    low: Vec<f64>,
    /// The pistons that make its moves and that others have to carry, at least.
    odd: Vec<usize>,
    /// The order in which the segments get their words, and in that order the words that each can have, the best ones first.
    order: Vec<usize>,
    options: Vec<Vec<usize>>,
    /// The word that is tried first, if there is any.
    liked: Vec<Option<usize>>,
    /// Per segment: is it the first one of those that hang together? Then it may have any time.
    roots: Vec<bool>,
    work: f64,
    end: f64,
    /// No timing can be lighter than this.
    floor: f64,
    best: f64,
    answer: Option<Schedule>,
    timed: bool,
    /// Was there a timing in which one pair moves the carriers of another? With other pistons it may still do.
    unsure: bool,
}

impl Search<'_> {
    /// The word of a segment that has one.
    fn word(&self, i: usize) -> usize {
        self.pick[i].expect("a segment with a word")
    }

    /// Which arrows into y share their moves: per arrow the number of its pool, and the moves of each pool.
    fn pools(&self, y: usize) -> (Vec<usize>, Vec<usize>) {
        let (mut names, mut left) = (vec![], vec![]);
        let pool = self.into[y].iter().map(|&a| {
            let Arrow { of, moves, .. } = self.arrows[a];
            names.iter().position(|&name| name == of).unwrap_or_else(|| {
                names.push(of);
                left.push(moves);
                left.len() - 1
            })
        }).collect();
        (pool, left)
    }

    /// Can the arrows into y share out its moves? Arrows from segments without a word can do anything. Then: the fewest pistons for that which others
    /// have to carry.
    fn shared(&self, y: usize) -> Option<usize> {
        type Known = HashMap<(usize, Vec<usize>), Option<usize>>;
        fn go(able: &[Vec<Option<usize>>], pool: &[usize], left: &mut Vec<usize>, other: usize, known: &mut Known) -> Option<usize> {
            let Some((first, rest)) = able.split_first() else { return Some(0) };
            if let Some(cost) = known.get(&(able.len(), left.clone())) {
                return *cost;
            }
            let mut best = if other > 0 { go(rest, pool, left, other - 1, known) } else { None };
            for (j, &own) in pool.iter().enumerate() {
                if let Some(cost) = first[j].filter(|_| left[own] > 0 && best != Some(0)) {
                    left[own] -= 1;
                    let all = go(rest, pool, left, other, known).map(|rest| rest + cost);
                    left[own] += 1;
                    best = best.into_iter().chain(all).min();
                }
            }
            known.insert((able.len(), left.clone()), best);
            best
        }
        let word = self.word(y);
        let can: Vec<Option<Rc<Rides>>> = self.into[y].iter().map(|&a| {
            let Arrow { src, pull, moves, sure, .. } = self.arrows[a];
            Some(self.pick[src]).flatten().and_then(|src| self.tables.rides(src, word, pull, if sure { moves } else { 1 }))
        }).collect();
        let known = |j: usize| self.pick[self.arrows[self.into[y][j]].src].is_some();
        let able: Vec<Vec<Option<usize>>> = self.tables.tracks[word].moves.iter().map(|t| can.iter().enumerate().map(|(j, can)| match can {
            Some(can) => can.can.has(t).then(|| usize::from(can.others.has(t))),
            None => (!known(j)).then_some(0),
        }).collect()).collect();
        let (pool, mut left) = self.pools(y);
        go(&able, &pool, &mut left, self.free[y], &mut HashMap::new())
    }

    /// Can they do that for all of these, with as many pistons that others carry as there may be?
    fn share(&mut self, touched: &[usize]) -> bool {
        touched.iter().all(|&y| self.shared(y).map(|n| self.odd[y] = n).is_some()) && self.odd.iter().sum::<usize>() <= self.tables.kinds.others
    }

    /// Are these the two pistons of a pair? They hang on two segments that move alike, and each does what the other one does not.
    fn mates(&self, one: &Pick, two: &Pick) -> bool {
        let c = self.tables.c;
        let (Some(a), Some(b)) = (one.way.pair, two.way.pair) else { return false };
        one.who[0] == two.who[0] && one.pull == two.pull && one.who[1] != two.who[1] && self.word(one.who[1]) == self.word(two.who[1])
            && (one.t + a.tick - two.t - b.tick).rem_euclid(c) == 0 && (one.t + a.other.hits(one.pull) - two.t).rem_euclid(c) == 0 && one.way.courses[0] == turned(&two.way.courses[1], two.t - one.t, c)
    }

    /// When the carriers of a pair go, it has to be known in which chunk that is done: another pair cannot do it.
    fn known(&self, picks: &[Pick]) -> bool {
        let c = self.tables.c;
        picks.iter().filter_map(|pick| Some((pick, pick.way.pair?))).all(|(pick, toss)| {
            picks.iter().all(|other| other.victim() != pick.who[1] || other.way.pair.is_none() || (other.t - pick.t - toss.tick).rem_euclid(c) != 0)
        })
    }

    /// The words of all segments.
    fn words(&self) -> Vec<&Track> {
        (0..self.pick.len()).map(|i| &self.tables.tracks[self.word(i)]).collect()
    }

    /// With every word known: the arrow, way and power for each move of y. With `all` every choice goes in there.
    fn settle(&mut self, y: usize, mut all: Option<&mut Vec<Vec<Pick>>>) -> Option<Vec<Pick>> {
        let unfinished = self.tables.kinds.dark || self.free.iter().any(|&n| n > 0);
        for dark in [false, true] {
            if dark && !unfinished {
                break;
            }
            let words = self.words();
            let (into, (pool, left)) = (&self.into[y], self.pools(y));
            let mut sharing = Sharing {
                search: self,
                words: &words,
                y,
                dark,
                moves: words[y].moves.iter().map(|t| (t as i32, into.iter().map(|_| None).collect())).collect(),
                pool,
                left,
                other: self.free[y],
                chosen: vec![],
                made: Bits::default(),
                tries: 0,
                looked: 0,
                every: all.as_ref().filter(|_| !dark).map(|_| vec![]),
            };
            let mut found = sharing.go(0);
            let (tries, looked) = (sharing.tries, sharing.looked);
            match (&mut all, sharing.every.take()) {
                (Some(all), Some(mut every)) => all.append(&mut every),
                _ if found.is_none() && tries > TRIES => found = sharing.simply(&mut vec![]),
                _ => {}
            }
            self.work += tries as f64 / 8.0 + OTHERS * looked as f64;
            if found.is_some() {
                return found;
            }
        }
        None
    }

    /// The least that segment i can weigh with word w, given the words chosen so far.
    fn lightest(&self, i: usize, w: usize) -> f64 {
        let mut total = vec![0; self.tables.c as usize];
        // Of arrows that share their moves any one may make none.
        for &a in self.near[i].iter().filter(|&&a| self.arrows[a].sure) {
            let Arrow { src, dst, pull, moves, .. } = self.arrows[a];
            let end = usize::from(dst == i);
            let mut add = |with: &[u16]| total.iter_mut().zip(with).for_each(|(all, n)| *all += n);
            match self.pick[if end == 1 { src } else { dst }] {
                None => match &self.tables.anyway(pull, moves, end)[w] {
                    Some(with) => add(with),
                    None => return f64::INFINITY,
                },
                Some(other) => match if end == 1 { self.tables.rides(other, w, pull, moves) } else { self.tables.rides(w, other, pull, moves) } {
                    Some(rides) => add(&rides.with[end]),
                    None => return f64::INFINITY,
                },
            }
        }
        self.weigh.blocks[i] + f64::from(total.into_iter().max().unwrap_or(0))
    }

    /// The same with the words that both have.
    fn weight(&self, i: usize) -> f64 {
        self.lightest(i, self.word(i))
    }

    /// Can all of them stay below this?
    fn fits(&self, limit: f64) -> bool {
        self.low.iter().all(|&load| load <= limit) && self.low.iter().map(|load| limit - load).sum::<f64>() >= self.weigh.power
    }

    /// Segment i and these ends of its arrows.
    fn around(&self, i: usize, ends: impl Fn(&Arrow) -> Vec<usize>) -> Vec<usize> {
        let mut out = vec![i];
        for z in self.near[i].iter().flat_map(|&a| ends(&self.arrows[a])) {
            if !out.contains(&z) {
                out.push(z);
            }
        }
        out
    }

    fn refused(&self) -> bool {
        self.avoid.iter().any(|list| list.iter().zip(self.words()).all(|(word, own)| *word == own.moves))
    }

    /// The words as they are, with these pistons.
    fn schedule(&self, picks: Vec<Pick>) -> Schedule {
        Schedule { words: self.words().into_iter().cloned().collect(), rounds: self.tables.rounds, picks, complete: false }
    }

    /// Tries every word for the segments from `depth` on. True: stop.
    fn go(&mut self, depth: usize) -> bool {
        self.work += 1.0;
        if self.work > self.end {
            return true;
        }
        let count = self.pick.len();
        if depth == count {
            self.timed = true;
            self.work += 30.0 * count as f64; // weighing a timing takes long
            if self.refused() {
                return false;
            }
            let mut picks = vec![];
            for y in 0..count {
                let Some(mut own) = self.settle(y, None) else { return false };
                picks.append(&mut own);
            }
            if !self.known(&picks) {
                self.unsure = true;
                return false;
            }
            let timing = self.schedule(picks);
            // With dots there are many ways to share out the moves, and the first one is seldom the best.
            let (timing, limit) = if self.arrows.iter().all(|a| a.sure) { let limit = (self.weigh.of)(&timing).0; (timing, limit) } else { self.reshare(timing) };
            if limit < self.best {
                (self.answer, self.best) = (Some(timing), limit);
            }
            return self.best <= self.floor;
        }
        let i = self.order[depth];
        let (touched, next): (Vec<usize>, Vec<usize>) = self.around(i, |a| vec![a.src, a.dst]).into_iter().partition(|&j| j == i || self.pick[j].is_some());
        let before: Vec<(f64, usize)> = touched.iter().map(|&j| (self.low[j], self.odd[j])).collect();
        let mut stop = false;
        for n in 0..self.options[depth].len() {
            let w = self.options[depth][n];
            if self.roots[i] && !self.tables.first[w] && self.liked[depth] != Some(w) {
                continue;
            }
            self.work += touched.len() as f64;
            self.pick[i] = Some(w);
            for &j in &touched {
                self.low[j] = self.weight(j);
            }
            touched.iter().zip(&before).for_each(|(&j, was)| self.odd[j] = was.1);
            if touched.iter().all(|&j| self.low[j] < f64::INFINITY) && (self.best == f64::INFINITY || self.fits(self.best - 1.0))
                && self.share(&touched) && next.iter().all(|&j| self.open(j)) && self.go(depth + 1) {
                stop = true;
                break;
            }
        }
        self.pick[i] = None;
        touched.iter().zip(before).for_each(|(&j, was)| (self.low[j], self.odd[j]) = was);
        stop
    }

    /// Is there still a word that fits for a segment without one?
    fn open(&mut self, j: usize) -> bool {
        let depth = self.order.iter().position(|&i| i == j).expect("every segment has a place in the order");
        for n in 0..self.options[depth].len() {
            self.work += 1.0;
            if self.lightest(j, self.options[depth][n]) < self.best {
                return true;
            }
        }
        false
    }

    /// Goes on from a timing: changes the word of one segment at a time, while that makes it lighter.
    fn climb(&mut self, mut answer: Schedule, options: &[Vec<usize>]) -> Schedule {
        self.pick = answer.words.iter().map(|word| Some(self.tables.ids[&word.moves])).collect();
        let (mut sum, mut left, mut before) = ((self.weigh.of)(&answer).1, CLIMB, f64::INFINITY);
        while sum < before {
            before = sum;
            for (depth, words) in options.iter().enumerate() {
                let i = self.order[depth];
                let (around, moved) = (self.around(i, |a| vec![a.src, a.dst]), self.around(i, |a| vec![a.dst]));
                for &w in words {
                    let was = self.pick[i];
                    if was == Some(w) || left == 0 {
                        continue;
                    }
                    left -= 1;
                    self.pick[i] = Some(w);
                    let next = if around.iter().all(|&j| self.weight(j) <= self.best) && moved.iter().all(|&y| self.shared(y).is_some()) { self.change(&answer, &moved) } else { None };
                    match next.map(|timing| ((self.weigh.of)(&timing), timing)) {
                        Some((new, timing)) if new.1 < sum && new.0 <= self.best => ((self.best, sum), answer) = (new, timing),
                        _ => self.pick[i] = was,
                    }
                }
            }
        }
        answer
    }

    /// A timing with other words for some segments, and new pistons for those that they move.
    fn change(&mut self, from: &Schedule, moved: &[usize]) -> Option<Schedule> {
        let mut picks: Vec<Pick> = from.picks.iter().filter(|p| !moved.contains(&p.victim())).cloned().collect();
        for &y in moved {
            picks.append(&mut self.settle(y, None)?);
        }
        (!self.refused() && self.known(&picks)).then(|| self.schedule(picks))
    }

    /// The arrows can share out the moves of a segment in several ways: takes lighter ones, segment by segment, while there are any. Also returns its
    /// push limit.
    fn reshare(&mut self, mut answer: Schedule) -> (Schedule, f64) {
        self.pick = answer.words.iter().map(|word| Some(self.tables.ids[&word.moves])).collect();
        let choices: Vec<_> = (0..self.pick.len()).map(|y| {
            let mut all = vec![];
            self.settle(y, Some(&mut all));
            all
        }).collect();
        let (mut best, mut before) = ((self.weigh.of)(&answer), (f64::INFINITY, f64::INFINITY));
        while best < before {
            before = best;
            for (y, mine) in choices.iter().enumerate().flat_map(|(y, list)| list.iter().map(move |mine| (y, mine))) {
                let timing = Schedule { picks: answer.picks.iter().filter(|p| p.victim() != y).chain(mine).cloned().collect(), ..answer.clone() };
                if !self.known(&timing.picks) { continue; }
                let now = (self.weigh.of)(&timing);
                self.work += 30.0 * self.pick.len() as f64;
                if now < best {
                    (answer, best) = (timing, now);
                }
            }
        }
        (answer, best.0)
    }
}

/// A graph in which every segment has `moves` moves in a cycle of `c` ticks. One whose arrows make fewer is unfinished.
#[derive(Clone, Copy)]
pub struct Task<'a> {
    pub count: usize,
    pub arrows: &'a [Arrow],
    pub moves: usize,
    pub c: i32,
    /// Timings to leave out.
    pub avoid: &'a [Vec<Bits>],
    /// Per segment a word to try first, if any, and whether that is the only one it may have.
    pub prefer: &'a [Option<Bits>],
    pub only: bool,
}

/// The lightest timing.
pub fn schedule(task: Task, limits: Limits, weigh: &Weigh) -> Result<Schedule, Failed> {
    let Task { count, arrows, moves, c, avoid, prefer, only } = task;
    let failed = |reason, complete| Failed { reason, complete, cut: false };
    if c <= 2 * moves as i32 {
        return Err(failed(Reason::Input, false));
    }
    let (mut into, mut near) = (vec![vec![]; count], vec![vec![]; count]);
    for (a, arrow) in arrows.iter().enumerate() {
        into[arrow.dst].push(a);
        near[arrow.src].push(a);
        near[arrow.dst].push(a);
    }
    let made = |list: &Vec<usize>| list.iter().map(|&a| (arrows[a].of, arrows[a].moves)).collect::<HashMap<_, _>>().values().sum();
    let free = into.iter().map(|list| moves.checked_sub(made(list))).collect::<Option<Vec<usize>>>().ok_or(failed(Reason::Moves, true))?;
    let tables = Tables::of(c, moves, limits);
    // Segments in the order they hang together, the busiest first.
    let (mut order, mut roots) = (vec![], vec![false; count]);
    while order.len() < count {
        let there = |i: usize| near[i].iter().filter(|&&a| order.contains(&arrows[a].src) || order.contains(&arrows[a].dst)).count();
        let next = (0..count).rev().filter(|i| !order.contains(i)).max_by_key(|&i| (there(i), near[i].len())).expect("one is left");
        roots[next] = there(next) == 0;
        order.push(next);
    }
    let liked = order.iter().map(|&i| tables.ids.get(prefer.get(i)?.as_ref()?).copied()).collect();
    let mut search = Search {
        tables: &tables, arrows, weigh, avoid, into, near, free, pick: vec![None; count], low: vec![0.0; count], odd: vec![0; count], order, options: vec![], liked, roots,
        work: 0.0, end: limits.steps as f64, floor: 0.0, best: limits.below, answer: None, timed: false, unsure: false,
    };
    for depth in 0..count {
        let i = search.order[depth];
        // The words that could make it lightest first. One that is liked goes first: of timings that are equally good, the first one counts.
        let may = |w: &usize| !only || prefer.get(i).is_none_or(|word| word.as_ref().is_none_or(|word| *word == tables.tracks[*w].moves));
        let mut words: Vec<(bool, f64, usize)> = (0..tables.tracks.len()).filter(may).map(|w| (search.liked[depth] != Some(w), search.lightest(i, w), w)).filter(|one| one.1 < f64::INFINITY).collect();
        words.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)).then(a.2.cmp(&b.2)));
        search.low[i] = words.iter().map(|one| one.1).min_by(f64::total_cmp).ok_or(Failed { reason: Reason::Timing, complete: tables.all, cut: !tables.all })?;
        search.options.push(words.into_iter().map(|one| one.2).collect());
    }
    search.floor = search.low.iter().copied().fold(0.0, f64::max);
    while !search.fits(search.floor) {
        search.floor += 1.0;
    }
    search.go(0);
    // Too many words to try them all: start again a few times with the words in a slightly other order, as the first segments kept theirs all
    // the time.
    let (tired, options, mut random) = (search.work > limits.steps as f64, search.options.clone(), 1_u64);
    for _ in 0..if tired { AGAIN } else { 0 } {
        if search.best <= search.floor {
            break;
        }
        search.options = options.iter().map(|words| {
            let mut mixed: Vec<(f64, usize)> = words.iter().enumerate().map(|(i, &w)| {
                random = random * 48271 % 0x7fff_ffff;
                ((10 * i) as f64 / words.len() as f64 + random as f64 / f64::from(0x7fff_ffff), w)
            }).collect();
            mixed.sort_by(|a, b| a.0.total_cmp(&b.0));
            mixed.into_iter().map(|one| one.1).collect()
        }).collect();
        search.end = search.work + limits.steps as f64 / 2.0 / AGAIN as f64;
        search.go(0);
    }
    let mut answer = search.answer.take();
    if search.best > search.floor && tired {
        answer = answer.map(|answer| search.climb(answer, &options));
    }
    if let Some(old) = answer.take() {
        let (new, best) = search.reshare(old);
        (answer, search.best) = (Some(new), best);
    }
    let complete = search.best <= search.floor || !tired && tables.all && !search.unsure;
    let reason = if search.timed { Reason::Power } else { Reason::Timing };
    answer.map(|answer| Schedule { complete, ..answer }).ok_or(Failed { reason, complete, cut: !tired && !tables.all })
}
