//! When can every move of a carry graph happen? Finds a word for every segment, so that each arrow can make its number of moves, no move is made
//! twice and every piston has a possible source of power. A word is the set of ticks at which a segment starts a move (each takes 2 ticks).
use super::bits::Bits;
use super::physics::Track;
use super::ways::{courses, Course, Unusual};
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
/// So many ways to share them out are compared at the end.
const SHARES: usize = 30;
/// With at most this many words it works out what is true for a segment whatever the others do.
const FEW: usize = 120;
/// The tables of so many cycles are kept.
const KEPT: usize = 8;

/// Segment `src` brings the pistons that make `moves` moves of `dst` per cycle.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Arrow {
    pub src: usize,
    pub dst: usize,
    pub pull: bool,
    pub moves: usize,
}

/// A segment that can power a piston: an observer, or else a redstone block. At the `races` it has power but rides its victim away instead,
/// because another piston pushed that first.
#[derive(Clone, Debug)]
pub struct Source {
    pub z: usize,
    pub observer: bool,
    pub races: Vec<i32>,
}

/// The other segments that carry a piston, and when.
pub type Others = Vec<(usize, Bits)>;

/// The piston that makes the move of segment `y` at tick `t`. The ticks of its `way` and of the others count from there on.
#[derive(Clone, Debug)]
pub struct Pick {
    pub arrow: usize,
    pub y: usize,
    pub t: i32,
    pub pull: bool,
    pub way: Rc<Course>,
    pub by: Others,
    pub sources: Vec<Source>,
}

#[derive(Clone, Debug)]
pub struct Schedule {
    pub words: Vec<Track>,
    /// In a short cycle a piston fires only once in so many cycles.
    pub rounds: i32,
    /// The segment that brings the pistons of each arrow.
    pub sources: Vec<usize>,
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

/// What a search may do.
#[derive(Clone, Copy)]
pub struct Limits {
    pub steps: usize,
    pub unusual: Unusual,
    /// So many words are tried.
    pub words: usize,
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
    /// With the source, then with the victim.
    with: [Vec<u16>; 2],
}

/// The number of a segment's word in each of these, or of two of them, and whether the piston between them pulls.
type Pair = (usize, usize, bool);

/// All words of a cycle and what the pistons between two segments with given words can do. Kept between calls: it depends on the cycle only.
struct Tables {
    c: i32,
    moves: usize,
    unusual: Unusual,
    rounds: i32,
    tracks: Vec<Track>,
    ids: HashMap<Bits, usize>,
    /// Per word whether it is the first of those that are the same at another time.
    first: Vec<bool>,
    /// Per word and tick: which word it is from that tick on, as a number in `turned`, for as many cycles as a piston needs.
    turns: Vec<Vec<usize>>,
    turned: Vec<Bits>,
    /// Are there no other words?
    all: bool,
    known: RefCell<Known>,
}

/// What was worked out so far.
#[derive(Default)]
struct Known {
    ways: HashMap<Pair, Rc<Vec<Rc<Course>>>>,
    least: HashMap<Pair, Option<Rc<[Vec<u8>; 2]>>>,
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
                turned.push((0..rounds).flat_map(|k| turn.iter().map(move |t| t + (k * c) as usize)).collect::<Bits>());
                turned.len() - 1
            })
        }).collect()).collect();
        let rank = |word: &Bits| (0..c as usize).map(|t| !word.has(t)).collect::<Vec<_>>();
        let first = words.iter().map(|word| (1..c).all(|t| rank(word) <= rank(&Track::later(c, word, t)))).collect();
        Tables {
            c,
            moves,
            unusual: limits.unusual,
            rounds,
            ids: words.iter().cloned().enumerate().map(|(i, word)| (word, i)).collect(),
            all: words.len() < limits.words,
            tracks: words.into_iter().map(|word| Track::new(c, word)).collect(),
            first,
            turns,
            turned,
            known: RefCell::default(),
        }
    }

    /// Those for a cycle, from before if they are still there.
    fn of(c: i32, moves: usize, limits: Limits) -> Rc<Self> {
        type Kept = Vec<((i32, usize, Unusual, usize), Rc<Tables>)>;
        thread_local!(static TABLES: RefCell<Kept> = const { RefCell::new(vec![]) });
        let key = (c, moves, limits.unusual, limits.words);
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

    /// The ways of a piston that a segment with word a brings to make the move at tick t of one with word b.
    fn ways(&self, a: usize, b: usize, pull: bool, t: usize) -> Rc<Vec<Rc<Course>>> {
        let key = (self.turns[a][t], self.turns[b][t], pull);
        if let Some(ways) = self.known.borrow().ways.get(&key) {
            return Rc::clone(ways);
        }
        let (c, m) = (self.c * self.rounds, self.moves as i32 * self.rounds);
        let (x, y, any) = (&self.turned[key.0], &self.turned[key.1], Bits::all(c as usize));
        // A piston that fires once in several cycles has no time for more.
        let unusual = if self.rounds > 1 { self.unusual.min(Unusual::Glue) } else { self.unusual };
        let mut found = courses(x, y, &any, c, pull, unusual, 0..=0);
        if unusual == Unusual::Carried && m > 1 {
            found.extend(courses(x, y, &any, c, pull, unusual, 1..=m - 1));
        }
        let found = Rc::new(found.into_iter().map(Rc::new).collect::<Vec<_>>());
        self.known.borrow_mut().ways.insert(key, Rc::clone(&found));
        found
    }

    /// How many pistons ride along with both at least, at each tick from the move on. None if no piston can make it.
    fn least(&self, a: usize, b: usize, pull: bool, t: usize) -> Option<Rc<[Vec<u8>; 2]>> {
        let key = (self.turns[a][t], self.turns[b][t], pull);
        if let Some(least) = self.known.borrow().least.get(&key) {
            return least.clone();
        }
        let c = self.c as usize;
        let per = |ticks: &Bits| (0..c).map(|t| (0..self.rounds as usize).filter(|k| ticks.has(t + k * c)).count() as u8).collect::<Vec<u8>>();
        let least = self.ways(a, b, pull, t).iter().map(|way| [per(&way.by_x), per(&way.by_y)]).reduce(|mut least, one| {
            least.iter_mut().flatten().zip(one.iter().flatten()).for_each(|(low, new)| *low = (*low).min(*new));
            least
        }).map(Rc::new);
        self.known.borrow_mut().least.insert(key, least.clone());
        least
    }

    /// When an arrow from a segment with word a makes k moves of one with word b. None if it cannot.
    fn rides(&self, a: usize, b: usize, pull: bool, k: usize) -> Option<Rc<Rides>> {
        let key = ((a, b, pull), k);
        if let Some(rides) = self.known.borrow().rides.get(&key) {
            return rides.clone();
        }
        let c = self.c as usize;
        let able: Vec<_> = self.tracks[b].moves.iter().filter_map(|t| Some((t, self.least(a, b, pull, t)?))).collect();
        let rides = (able.len() >= k).then(|| {
            let with = [0, 1].map(|end| (0..c).map(|u| {
                let mut each: Vec<u8> = able.iter().map(|(t, least)| least[end][(u + c - t) % c]).collect();
                each.sort_unstable();
                each[..k].iter().map(|&n| u16::from(n)).sum()
            }).collect());
            Rc::new(Rides { can: able.iter().map(|one| one.0).collect(), with })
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

/// Where the power of a piston can come from, that makes a move at tick t in this way.
fn sources(way: &Course, (t, pull): (i32, bool), words: &[&Track], rounds: i32) -> Vec<Source> {
    let (n, lead, off, moves) = (rounds * words[0].c, way.lead(pull), 2 + way.hold, way.moves());
    let e = t - lead;
    let mine = |tau: i32| moves.has((tau - lead).rem_euclid(n) as usize);
    let last = way.by_x.iter().last();
    // A pusher may ride its victim away for these, after the last ride with the segment that brings it.
    let race = |tau: i32| !pull && way.by_y.has(tau as usize) && last.is_none_or(|last| tau as usize > last);
    let mut found = vec![];
    for (z, word) in words.iter().enumerate() {
        for observer in [false, true] {
            let on = |tau: i32| if observer { word.goes(e + tau - 2) } else { !word.goes(e + tau - 1) };
            let (mut dz, mut p, mut races) = (0, 0, vec![]);
            let good = on(0) && (0..n).all(|tau| {
                // It stays out as long as it has power.
                let mut ok = !(tau > 1 && tau < off && (dz != p || !on(tau)));
                if (tau == off || tau > off + 1) && dz == p && on(tau) && !mine(tau - 1) {
                    if tau > off && race(tau) {
                        races.push((e + tau).rem_euclid(word.c));
                    } else {
                        ok = false;
                    }
                }
                dz += i32::from(word.goes(e + tau));
                p += i32::from(mine(tau));
                ok
            });
            if good {
                found.push(Source { z, observer, races });
            }
        }
    }
    found
}

/// All arrows that can exist between segments with words of `moves` moves in `c` ticks and at most `rests` rests, if `even` only words that move
/// on even ticks: what `tools/graph_search.py` starts from, as JSON. Per move of y that a piston of x can make, in each way: how far `ahead` of x y
/// is, when both carry the piston, whether y powers it itself (`own`: then when another piston has to have pushed first), and what else can.
pub fn options(moves: usize, c: i32, rests: usize, even: bool) -> String {
    let long = c as usize;
    let words: Vec<Track> = words(long, moves, usize::MAX / 4).into_iter()
        .filter(|word| word.iter().filter(|t| !word.has((t + 2) % long)).count() <= rests && !(even && word.iter().any(|t| t % 2 == 1)))
        .map(|word| Track::new(c, word)).collect();
    let mut out = vec![];
    for ((y, victim), t) in words.iter().enumerate().flat_map(|word| word.1.moves.iter().map(move |t| (word, t as i32))) {
        for (pull, (x, source)) in [false, true].into_iter().flat_map(|pull| words.iter().enumerate().map(move |word| (pull, word))) {
            let from = |word: &Track| Track::later(c, &word.moves, t);
            for way in courses(&from(source), &from(victim), &Bits::all(long), c, pull, Unusual::No, 0..=0) {
                let start = (t - way.lead(pull)).rem_euclid(c) + c;
                let ticks = |ticks: &Bits| format!("{:?}", ticks.iter().map(|u| (u as i32 + t) % c).collect::<Vec<_>>());
                let all = sources(&way, (t, pull), &words.iter().collect::<Vec<_>>(), 1);
                let own = all.iter().find(|s| s.z == y && !s.observer).map_or("null".into(), |s| format!("{:?}", s.races));
                let mut power: Vec<String> = all.iter().filter(|s| s.races.is_empty())
                    .map(|s| format!(r#"{{"z":{},"ahead":{}}}"#, s.z, way.stands(start, pull, victim) - words[s.z].made(start))).collect();
                power.dedup();
                out.push(format!(
                    r#"{{"x":{x},"y":{y},"t":{t},"kind":"{}","ahead":{},"byX":{},"byY":{},"own":{own},"power":[{}]}}"#,
                    if pull { "pull" } else { "push" }, way.ahead(start, pull, victim, (source, &way.by_x), c), ticks(&way.by_x), ticks(&way.by_y), power.join(","),
                ));
            }
        }
    }
    let words: Vec<String> = words.iter().map(|word| (0..c).map(|t| if word.goes(t) { 'm' } else { '.' }).collect()).collect();
    format!(r#"{{"m":{moves},"C":{c},"words":{words:?},"options":[{}]}}"#, out.join(","))
}

/// Who can carry a piston while neither end of its arrow does: each time the fewest segments that do it. One glue block holds it as long as both
/// move at the same ticks; whenever the segment moves while that touches the piston, that goes along.
fn carriers(way: &Course, (t, pull): (i32, bool), words: &[&Track]) -> Vec<Others> {
    let (c, lead, moves) = (words[0].c, way.lead(pull), way.moves());
    let after = |u: usize| u as i32 + lead;
    // Per segment and tick after the piston fired at which that moves: how far it is past the piston.
    let past: Vec<Vec<Option<i32>>> = if way.rest.is_empty() { vec![] } else {
        let ridden = |tau: i32| moves.iter().filter(|&u| after(u) < tau).count() as i32;
        words.iter().map(|word| (0..c).map(|tau| word.goes(t - lead + tau).then(|| word.made(t - lead + tau) - ridden(tau))).collect()).collect()
    };
    // The moves that a block of segment z makes with the piston, if it is beside that at tick u.
    let held = |z: usize, u: usize| -> Bits {
        let there = past[z][after(u) as usize];
        let together = |tau: i32| there.is_some() && past[z][tau as usize] == there;
        let good = (0..c).filter(|&tau| together(tau)).all(|tau| tau > 0 && tau < 3 + way.hold || moves.iter().any(|u| after(u) == tau));
        way.rest.iter().filter(|&u| good && together(after(u))).collect()
    };
    let mut lists: Vec<(Bits, Others)> = vec![(way.rest.clone(), vec![])];
    while !lists.is_empty() && !lists[0].0.is_empty() {
        let mut next: Vec<(Bits, Others)> = vec![];
        for (left, by) in &lists {
            for (z, ticks) in left.first().into_iter().flat_map(|u| (0..words.len()).map(move |z| (z, u))).map(|(z, u)| (z, held(z, u))) {
                if !ticks.is_empty() {
                    next.push((left.clone().minus(&ticks), by.iter().cloned().chain([(z, ticks)]).collect()));
                }
            }
        }
        let least = next.iter().map(|one| one.0.count()).min();
        next.retain(|one| Some(one.0.count()) == least);
        next.truncate(SHARES);
        lists = next;
    }
    lists.into_iter().map(|one| one.1).collect()
}

/// What an arrow can do for a move: a way with the power for it, and each choice of others that carry the piston.
struct Can {
    way: Rc<Course>,
    sources: Vec<Source>,
    by: Vec<Others>,
}

/// Shares out the moves of segment y, with every word known.
struct Sharing<'s, 'a> {
    search: &'s Search<'a>,
    words: &'s [&'s Track],
    y: usize,
    /// In an unfinished graph the power may come from a segment that is not there yet.
    dark: bool,
    /// Per move its tick, and what each arrow can do for it, worked out when it is needed.
    moves: Vec<(i32, Vec<Option<Vec<Can>>>)>,
    /// Moves that each arrow still makes, and those that none has to make.
    left: Vec<usize>,
    other: usize,
    /// The move, the number of the arrow, what that does and who else carries it.
    chosen: Vec<[usize; 4]>,
    tries: usize,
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
            let ways = search.tables.ways(search.word(src), search.word(y), pull, *t as usize);
            ways.iter().filter_map(|way| {
                let sources = sources(way, (*t, pull), words, search.tables.rounds);
                (!sources.is_empty() || dark).then(|| Can { way: Rc::clone(way), sources, by: carriers(way, (*t, pull), words) })
            }).collect()
        })
    }

    /// The piston for a choice, with the sources that work. `pushes`: does this arrow push at this tick?
    fn pick(&self, [k, j, i, n]: [usize; 4], pushes: impl Fn(i32, usize) -> bool) -> Option<Pick> {
        let ((t, can), arrow) = (&self.moves[k], self.search.into[self.y][j]);
        let Can { way, sources, by } = &can[j].as_ref()?[i];
        // Pistons that have power at the same time fire in any order, so they must do the same: pushers of one arrow.
        let sources: Vec<Source> = sources.iter().filter(|s| s.races.iter().all(|&t| pushes(t, j))).cloned().collect();
        let pull = self.search.arrows[arrow].pull;
        (!sources.is_empty() || self.dark).then(|| Some(Pick { arrow, y: self.y, t: *t, pull, way: Rc::clone(way), by: by.get(n)?.clone(), sources }))?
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
            let pushes = |t: i32, j: usize| !self.pulls(j) && self.chosen.iter().any(|one| one[1] == j && self.moves[one[0]].0 == t);
            let found: Vec<Pick> = self.chosen.iter().map(|&one| self.pick(one, pushes)).collect::<Option<_>>()?;
            let Some(every) = &mut self.every else { return Some(found) };
            every.push(found.clone());
            return (every.len() >= SHARES).then_some(found);
        }
        for j in 0..self.left.len() {
            if self.left[j] == 0 {
                continue;
            }
            for i in 0..self.can(k, j).len() {
                // Who carries a piston does not matter for the others.
                let others = self.can(k, j)[i].by.len();
                for n in 0..if self.every.is_some() { others } else { others.min(1) } {
                    self.chosen.push([k, j, i, n]);
                    self.left[j] -= 1;
                    let found = self.go(k + 1);
                    self.left[j] += 1;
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
            return made.map(|(k, j)| (0..self.moves[k].1[j].as_ref()?.len()).find_map(|i| self.pick([k, j, i, 0], pushes))).collect();
        }
        for j in 0..self.left.len() {
            if self.left[j] > 0 && !self.can(k, j).is_empty() {
                self.left[j] -= 1;
                who.push(Some(j));
                let found = self.simply(who);
                who.pop();
                self.left[j] += 1;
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
}

impl Search<'_> {
    /// The word of a segment that has one.
    fn word(&self, i: usize) -> usize {
        self.pick[i].expect("a segment with a word")
    }

    /// Can the arrows into y share out its moves? Arrows from segments without a word can do anything.
    fn shared(&self, y: usize) -> bool {
        fn go(able: &[Vec<bool>], left: &mut Vec<usize>, other: usize, dead: &mut HashSet<(usize, Vec<usize>)>) -> bool {
            let Some((first, rest)) = able.split_first() else { return true };
            if dead.contains(&(able.len(), left.clone())) {
                return false;
            }
            for j in 0..left.len() {
                if left[j] > 0 && first[j] {
                    left[j] -= 1;
                    let ok = go(rest, left, other, dead);
                    left[j] += 1;
                    if ok {
                        return true;
                    }
                }
            }
            if other > 0 && go(rest, left, other - 1, dead) {
                return true;
            }
            dead.insert((able.len(), left.clone()));
            false
        }
        let word = self.word(y);
        let can: Vec<Option<Rc<Rides>>> = self.into[y].iter().map(|&a| {
            let Arrow { src, pull, moves, .. } = self.arrows[a];
            self.tables.rides(self.pick[src]?, word, pull, moves)
        }).collect();
        let able: Vec<Vec<bool>> = self.tables.tracks[word].moves.iter().map(|t| can.iter().map(|can| can.as_ref().is_none_or(|can| can.can.has(t))).collect()).collect();
        go(&able, &mut self.into[y].iter().map(|&a| self.arrows[a].moves).collect(), self.free[y], &mut HashSet::new())
    }

    /// The words of all segments.
    fn words(&self) -> Vec<&Track> {
        (0..self.pick.len()).map(|i| &self.tables.tracks[self.word(i)]).collect()
    }

    /// With every word known: the arrow, way and power for each move of y. With `all` every choice goes in there.
    fn settle(&mut self, y: usize, mut all: Option<&mut Vec<Vec<Pick>>>) -> Option<Vec<Pick>> {
        let unfinished = self.free.iter().any(|&n| n > 0);
        for dark in [false, true] {
            if dark && !unfinished {
                break;
            }
            let words = self.words();
            let into = &self.into[y];
            let mut sharing = Sharing {
                search: self,
                words: &words,
                y,
                dark,
                moves: words[y].moves.iter().map(|t| (t as i32, into.iter().map(|_| None).collect())).collect(),
                left: into.iter().map(|&a| self.arrows[a].moves).collect(),
                other: self.free[y],
                chosen: vec![],
                tries: 0,
                every: all.as_ref().filter(|_| !dark).map(|_| vec![]),
            };
            let mut found = sharing.go(0);
            let tries = sharing.tries;
            match (&mut all, sharing.every.take()) {
                (Some(all), Some(mut every)) => all.append(&mut every),
                _ if found.is_none() && tries > TRIES => found = sharing.simply(&mut vec![]),
                _ => {}
            }
            self.work += tries as f64 / 8.0;
            if found.is_some() {
                return found;
            }
        }
        None
    }

    /// The least that segment i can weigh with word w, given the words chosen so far.
    fn lightest(&self, i: usize, w: usize) -> f64 {
        let mut total = vec![0; self.tables.c as usize];
        for &a in &self.near[i] {
            let Arrow { src, dst, pull, moves } = self.arrows[a];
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
        Schedule { words: self.words().into_iter().cloned().collect(), rounds: self.tables.rounds, sources: self.arrows.iter().map(|a| a.src).collect(), picks, complete: false }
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
            let timing = self.schedule(picks);
            let limit = (self.weigh.of)(&timing).0;
            if self.answer.is_none() || limit < self.best {
                (self.answer, self.best) = (Some(timing), limit);
            }
            return self.best <= self.floor;
        }
        let i = self.order[depth];
        let (touched, next): (Vec<usize>, Vec<usize>) = self.around(i, |a| vec![a.src, a.dst]).into_iter().partition(|&j| j == i || self.pick[j].is_some());
        let before: Vec<f64> = touched.iter().map(|&j| self.low[j]).collect();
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
            if touched.iter().all(|&j| self.low[j] < f64::INFINITY) && (self.best == f64::INFINITY || self.fits(self.best - 1.0))
                && touched.iter().all(|&j| self.shared(j)) && next.iter().all(|&j| self.open(j)) && self.go(depth + 1) {
                stop = true;
                break;
            }
        }
        self.pick[i] = None;
        touched.iter().zip(before).for_each(|(&j, low)| self.low[j] = low);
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
                    let next = if around.iter().all(|&j| self.weight(j) <= self.best) && moved.iter().all(|&y| self.shared(y)) { self.change(&answer, &moved) } else { None };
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
        let mut picks: Vec<Pick> = from.picks.iter().filter(|p| !moved.contains(&p.y)).cloned().collect();
        for &y in moved {
            picks.append(&mut self.settle(y, None)?);
        }
        (!self.refused()).then(|| self.schedule(picks))
    }

    /// The arrows can share out the moves of a segment in several ways: takes lighter ones, segment by segment, while there are any.
    fn reshare(&mut self, mut answer: Schedule) -> Schedule {
        self.pick = answer.words.iter().map(|word| Some(self.tables.ids[&word.moves])).collect();
        let choices: Vec<_> = (0..self.pick.len()).map(|y| {
            let mut all = vec![];
            self.settle(y, Some(&mut all));
            all
        }).collect();
        let mut before = f64::INFINITY;
        while self.best < before {
            before = self.best;
            for (y, mine) in choices.iter().enumerate().flat_map(|(y, list)| list.iter().map(move |mine| (y, mine))) {
                let timing = Schedule { picks: answer.picks.iter().filter(|p| p.y != y).chain(mine).cloned().collect(), ..answer.clone() };
                let limit = (self.weigh.of)(&timing).0;
                if limit < self.best {
                    (answer, self.best) = (timing, limit);
                }
            }
        }
        answer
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
    /// Per segment a word to try first, if any.
    pub prefer: &'a [Option<Bits>],
}

/// The lightest timing.
pub fn schedule(task: Task, limits: Limits, weigh: &Weigh) -> Result<Schedule, Failed> {
    let Task { count, arrows, moves, c, avoid, prefer } = task;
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
    let free = into.iter().map(|list| moves.checked_sub(list.iter().map(|&a: &usize| arrows[a].moves).sum())).collect::<Option<Vec<usize>>>().ok_or(failed(Reason::Moves, true))?;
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
        tables: &tables, arrows, weigh, avoid, into, near, free, pick: vec![None; count], low: vec![0.0; count], order, options: vec![], liked, roots,
        work: 0.0, end: limits.steps as f64, floor: 0.0, best: f64::INFINITY, answer: None, timed: false,
    };
    for depth in 0..count {
        let i = search.order[depth];
        // The words that could make it lightest first. One that is liked goes first: of timings that are equally good, the first one counts.
        let mut words: Vec<(bool, f64, usize)> = (0..tables.tracks.len()).map(|w| (search.liked[depth] != Some(w), search.lightest(i, w), w)).filter(|one| one.1 < f64::INFINITY).collect();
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
    if search.best > search.floor {
        answer = answer.map(|answer| search.reshare(answer));
    }
    let complete = search.best <= search.floor || !tired && tables.all;
    let reason = if search.timed { Reason::Power } else { Reason::Timing };
    answer.map(|answer| Schedule { complete, ..answer }).ok_or(Failed { reason, complete, cut: !tired && !tables.all })
}
