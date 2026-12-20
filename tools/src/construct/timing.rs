//! The timing of a graph, and the kinds of pistons that can carry it out.
//!
//! A move of the timing (Y moves at tick t, by a piston that X brought) becomes one or more `Spot`s: a piston with
//! exact blocks around it. `physics` decides which spots work, so a timing that cannot be built gives no spots.
use super::bits::Bits;
use super::layout::{step, Kind, Lane, Layout};
use super::side_by_side;
use super::physics::{Atom, Carry, On, Piston, Role, Track, World};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock};

/// With more moves than this for one arrow, pistons only share moves that follow each other.
const ALL: usize = 8;
/// In a way, the letter of segment 0; a dot is nobody.
const FIRST: usize = '0' as usize;

/// Blocks that a new flyer is made without: bits, see `BLOCKS`. The arrows of a graph stay as they are, whatever pistons they need.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct Without(pub u8);

/// What can be left out, as the timing writes it.
pub const BLOCKS: [&str; 7] = ["slime", "honey", "piston", "sticky", "redstone", "observer", "rod"];

impl Without {
    pub fn read<'a>(names: impl IntoIterator<Item = &'a str>) -> Result<Self, String> {
        names.into_iter().try_fold(Without(0), |all, name| {
            Ok(Without(all.0 | 1 << BLOCKS.iter().position(|b| *b == name).ok_or(format!("no such block: {name}"))?))
        })
    }
    pub fn has(self, name: &str) -> bool {
        BLOCKS.iter().position(|b| *b == name).is_some_and(|i| self.0 >> i & 1 == 1)
    }
    /// Must this block stay out?
    pub fn bars(self, kind: Kind, slime: bool) -> bool {
        self.has(match kind {
            Kind::Glue => if slime { "slime" } else { "honey" },
            Kind::Redstone => "redstone",
            Kind::Observer(_) => "observer",
            Kind::Rod(_) => "rod",
        })
    }
    /// If only one kind of glue is left: whether that is slime.
    pub fn glue(self) -> Option<bool> {
        (self.has("slime") != self.has("honey")).then(|| self.has("honey"))
    }
}

/// What `tools/graph_build.mjs` prints: a word per segment, the arrows, and the moves that each arrow could make with
/// per move the ways that its piston can spend the cycle (tick by tick: the segment that carries it).
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Timing {
    /// How many moves the arrow (victim, source, pull) makes. None: any segment may make the moves of any other.
    pub arrows: BTreeMap<(usize, usize, bool), usize>,
    pub c: i32,
    pub words: Vec<Track>,
    pub moves: Vec<Move>,
    /// So much heavier does a segment count than it is. With this for all but some, those may become heavy to relieve the others.
    pub extra: BTreeMap<usize, usize>,
    pub without: Without,
}

#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Move {
    pub victim: usize,
    pub tick: i32,
    pub pull: bool,
    pub source: usize,
    pub ways: Vec<Way>,
}

/// How a piston can spend the cycle.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Way {
    /// For each tick: the segment that carries it, if any.
    pub by: Vec<Option<usize>>,
    /// See `Role::hold`.
    pub hold: i32,
}

impl Timing {
    pub fn read(text: &str) -> Result<Self, String> {
        let (mut words, mut moves, mut c, mut arrows, mut extra) = (vec![], Vec::<Move>::new(), 0, BTreeMap::new(), BTreeMap::new());
        let mut without = Without::default();
        for line in text.lines() {
            let part: Vec<&str> = line.split_ascii_whitespace().collect();
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<usize>().ok()).ok_or(format!("bad line: {line}"));
            match part.first() {
                None => {}
                Some(&"arrow") => {
                    arrows.insert((number(1)?, number(3)?, part[2] == "pull"), number(4)?);
                }
                Some(&"word") => {
                    c = part[1].len() as i32;
                    words.push(Track::new(c, word(part[1])));
                }
                Some(&"move") => moves.push(Move { victim: number(1)?, tick: number(2)? as i32, pull: part[3] == "pull", source: number(4)?, ways: vec![] }),
                Some(&"way") => {
                    let m = moves.last_mut().ok_or("way before move")?;
                    let by = part[1].chars().map(|letter| (letter as usize).checked_sub(FIRST)).collect();
                    m.ways.push(Way { by, hold: number(2).unwrap_or(0) as i32 });
                }
                Some(&"extra") => {
                    extra.insert(number(1)?, number(2)?);
                }
                Some(&"without") => without = Without::read(part[1..].iter().copied())?,
                _ => return Err(format!("bad line: {line}")),
            }
        }
        Ok(Timing { arrows, c, words, moves, extra, without })
    }

    pub fn write(&self) -> String {
        let mut out = String::new();
        for word in &self.words {
            out += &format!("word {}\n", (0..self.c).map(|t| if word.goes(t) { '1' } else { '0' }).collect::<String>());
        }
        for ((victim, source, pull), count) in &self.arrows {
            out += &format!("arrow {victim} {} {source} {count}\n", if *pull { "pull" } else { "push" });
        }
        for (segment, blocks) in &self.extra {
            out += &format!("extra {segment} {blocks}\n");
        }
        if self.without != Without::default() {
            out += &format!("without {}\n", BLOCKS.into_iter().filter(|b| self.without.has(b)).collect::<Vec<_>>().join(" "));
        }
        for m in &self.moves {
            out += &format!("move {} {} {} {}\n", m.victim, m.tick, if m.pull { "pull" } else { "push" }, m.source);
            for way in &m.ways {
                out += &format!("way {} {}\n", way.by.iter().map(|by| by.map_or('.', |s| char::from_u32((FIRST + s) as u32).unwrap())).collect::<String>(), way.hold);
            }
        }
        out
    }

    /// These moves of one arrow alone, with only the segments that carry its pistons and one more per word. Also returns which
    /// segments each of those stands for.
    fn of_arrow(&self, moves: &[&Move]) -> (Vec<Vec<usize>>, Timing) {
        let mut own = vec![moves[0].victim, moves[0].source];
        for &s in moves.iter().flat_map(|m| m.ways.iter().flat_map(|w| w.by.iter().flatten())) {
            if !own.contains(&s) {
                own.push(s);
            }
        }
        let mut names: Vec<Vec<usize>> = own.iter().map(|&s| vec![s]).collect();
        for s in (0..self.words.len()).filter(|s| !own.contains(s)) {
            match names[own.len()..].iter_mut().find(|n| self.words[n[0]] == self.words[s]) {
                Some(name) => name.push(s),
                None => names.push(vec![s]),
            }
        }
        let new = |s: usize| own.iter().position(|&o| o == s).unwrap();
        let moves = moves.iter().map(|m| Move {
            victim: 0, source: 1, ways: m.ways.iter().map(|w| Way { by: w.by.iter().map(|by| by.map(new)).collect(), ..*w }).collect(), ..**m
        }).collect();
        (names.clone(), Timing { arrows: BTreeMap::new(), c: self.c, words: names.iter().map(|n| self.words[n[0]].clone()).collect(), moves, extra: BTreeMap::new(), without: self.without })
    }

    /// The timing that a real flyer has.
    pub fn of(layout: &Layout) -> Result<Self, String> {
        let world = &layout.world;
        let mut moves: Vec<Move> = vec![];
        for q in &world.pistons {
            for role in &q.roles {
                let tick = if q.sticky { role.back() } else { role.fire } % world.c;
                // The last to carry it before it fired, other than the victim, brought it.
                let by = |back: i32| role.carry[(role.fire - back).rem_euclid(world.c) as usize].iter().filter(|&s| s != q.victim).min();
                let source = (1..world.c).find_map(by).ok_or("a piston that nobody brings")?;
                let by = (0..world.c).map(|t| {
                    let carry = role.carry[t as usize];
                    if carry.has(source) && !(world.touches(q, role, t) && carry.has(q.victim)) { Some(source) } else { carry.iter().min() }
                }).collect();
                let way = Way { by, hold: role.hold };
                let at = moves.iter().position(|m| m.victim == q.victim && m.tick == tick).unwrap_or(moves.len());
                if at == moves.len() {
                    moves.push(Move { victim: q.victim, tick, pull: q.sticky, source, ways: vec![] });
                }
                if moves[at].source != source || moves[at].pull != q.sticky {
                    return Err("pistons of different segments share a move".into());
                }
                if !moves[at].ways.contains(&way) {
                    moves[at].ways.push(way);
                }
            }
        }
        let mut arrows = BTreeMap::new();
        moves.iter().for_each(|m| *arrows.entry((m.victim, m.source, m.pull)).or_default() += 1);
        Ok(Timing { arrows, c: world.c, words: world.segments.clone(), moves, extra: BTreeMap::new(), without: Without::default() })
    }
}

/// The ticks with a 1 in a text like 10100.
pub fn word(text: &str) -> Bits {
    text.bytes().enumerate().filter(|b| b.1 == b'1').map(|b| b.0).collect()
}

/// A block of a segment, seen from the piston: in a lane beside it or in its own, `dx` further (at tick 0).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Near {
    pub segment: usize,
    pub side: bool,
    pub dx: i32,
}

/// Power for a piston from beside it: from a redstone block, through glue that a lightning rod or an observer faces, or
/// from an observer that faces the piston.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Feed {
    pub on: On,
    pub direct: bool,
    pub glue: bool,
    pub near: Near,
}

impl Feed {
    pub fn atom(&self) -> Atom {
        if self.direct { Atom::Point(self.near.segment, self.on) } else { Atom::Power(self.near.segment, self.on) }
    }
}

/// A piston with everything it needs. `World::pistons` has the piston of every spot, with the same number.
#[derive(Clone, Debug)]
pub struct Spot {
    /// The segment that brings the piston.
    pub source: usize,
    /// The block of the victim that it pushes or pulls, in its own lane.
    pub contact: i32,
    /// Redstone blocks from there on, before the glue that they push: the piston does not stick to its victim then.
    pub plate: i32,
    /// Sets of glue that carry it; one set is enough.
    pub covers: Vec<Vec<Near>>,
    pub feeds: Vec<Feed>,
    /// Also works if both segments are of the same material.
    pub same: bool,
    /// The same for spots that only differ in the numbers of their segments.
    pub kind: usize,
}


impl Spot {
    /// The same with new numbers for the segments. Power and glue that can come from several segments now do.
    fn renamed(&self, names: &[Vec<usize>], kind: usize) -> Self {
        let all = |n: &Near| names[n.segment].iter().map(|&segment| Near { segment, ..*n }).collect::<Vec<_>>();
        let sets = |cover: &Vec<Near>| cover.iter().fold(vec![vec![]], |sets: Vec<Vec<Near>>, n| {
            sets.iter().flat_map(|set| all(n).into_iter().map(move |n| [&set[..], &[n]].concat())).collect()
        });
        Spot {
            source: names[self.source][0],
            covers: self.covers.iter().flat_map(sets).collect(),
            feeds: self.feeds.iter().flat_map(|f| all(&f.near).into_iter().map(|near| Feed { near, ..*f })).collect(),
            kind,
            ..*self
        }
    }
}

/// Some moves of a segment for one piston, or for a column of pistons that fire in random order.
pub struct Share {
    /// The arrow that they belong to: its number in the group.
    pub arrow: usize,
    pub moves: Bits,
    /// The spots for its pistons. All of a column must be of the same `Piston::column`.
    pub spots: Vec<usize>,
}

/// The moves of one segment, to be shared out over the arrows.
pub struct Group {
    pub victim: usize,
    pub moves: Bits,
    /// How many moves each arrow makes. If the arrows are free, one for all.
    pub counts: Vec<usize>,
    /// The source of each arrow, and whether it pulls. Empty if they are free.
    pub arrows: Vec<(usize, bool)>,
    /// Every possible share, in the order of the arrows.
    pub shares: Vec<Share>,
}

impl Group {
    pub fn find(&self, arrow: usize, moves: &Bits) -> Option<usize> {
        self.shares.binary_search_by(|share| (share.arrow, &share.moves).cmp(&(arrow, moves))).ok()
    }
}

pub struct Plan {
    pub world: World,
    pub spots: Vec<Spot>,
    pub groups: Vec<Group>,
    /// Per segment: its knot, the segments whose materials follow from each other, and which of both it has in there.
    pub knots: Vec<(usize, bool)>,
    /// Per segment: so much heavier does it count than it is.
    pub extra: Vec<usize>,
    pub without: Without,
    /// Which pairs clash at an offset, of those that were asked for: of blocks, and of the piston at hand with blocks.
    known: [HashMap<(Atom, Atom, bool, i32), bool>; 2],
    /// What the builders share, when there are any.
    pub(super) tables: OnceLock<super::build::Tables>,
}

/// What plans have in common with the ones before: the pistons of every kind of arrow, and which blocks and pistons clash. With it the next
/// plan for almost the same graph takes little time.
#[derive(Default)]
pub struct Memory {
    /// Per kind of arrow its plan and the number of its first spot, counted over all of them.
    parts: HashMap<(Timing, usize), (usize, Arc<Plan>)>,
    spots: usize,
    /// For the tables of the builder: numbers for the kinds of blocks, and the offsets that clash per two kinds.
    pub(super) blocks: HashMap<(usize, Bits), usize>,
    pub(super) clashes: Arc<Mutex<super::build::Clashing>>,
}

impl Memory {
    /// Time to start over: it takes about 100 MB.
    pub fn full(&self) -> bool {
        self.clashes.lock().unwrap().count() > 500_000
    }
}

/// A block near a piston: its lane and x, from the piston at tick 0.
type Block = (Atom, Lane, i32);

/// The most ways to keep for one piston or column.
const WAYS: usize = 6;

impl Plan {
    pub fn new(timing: &Timing) -> Result<Self, String> {
        Self::with(timing, &mut Memory::default())
    }

    pub fn with(timing: &Timing, memory: &mut Memory) -> Result<Self, String> {
        if timing.words.is_empty() {
            return Err("there are no segments".into());
        }
        let mut arrows: BTreeMap<_, Vec<&Move>> = BTreeMap::new();
        timing.moves.iter().for_each(|m| arrows.entry((m.victim, m.source, m.pull)).or_default().push(m));
        if let Some(s) = (0..timing.words.len()).find(|&s| arrows.keys().all(|a| a.0 != s)) {
            return Err(format!("nothing can move segment {s}"));
        }
        // Arrows between segments that move alike have the same pistons, so every kind of arrow is planned once, by any of some
        // threads. Then they are put together.
        let arrows: Vec<_> = arrows.into_iter().map(|(arrow, moves)| {
            let (names, small) = timing.of_arrow(&moves);
            (arrow, names, (small, timing.arrows.get(&arrow).copied().unwrap_or(usize::MAX)))
        }).collect();
        let mut seen = HashSet::new();
        let kinds: Vec<_> = arrows.iter().map(|a| &a.2).filter(|&kind| !memory.parts.contains_key(kind) && seen.insert(kind)).collect();
        let next = AtomicUsize::new(0);
        let work = || std::iter::from_fn(|| {
            let i = next.fetch_add(1, Ordering::Relaxed);
            let (small, count) = kinds.get(i)?;
            let mut part = Plan::empty(small);
            part.arrow(&small.moves.iter().collect::<Vec<_>>(), *count);
            Some((i, part))
        }).collect::<Vec<_>>();
        let mut parts: Vec<(usize, Plan)> = side_by_side(vec![&work; 8.min(kinds.len())]).into_iter().flatten().collect();
        parts.sort_by_key(|p| p.0);
        for (i, part) in parts {
            let count = part.spots.len();
            memory.parts.insert(kinds[i].clone(), (memory.spots, Arc::new(part)));
            memory.spots += count;
        }
        let mut plan = Plan::empty(timing);
        for (arrow, names, kind) in arrows {
            let ((first, part), from) = (&memory.parts[&kind], plan.spots.len());
            let group = &part.groups[0];
            plan.spots.extend(part.spots.iter().enumerate().map(|(i, spot)| spot.renamed(&names, first + i)));
            plan.world.pistons.extend(part.world.pistons.iter().map(|p| Piston {
                column: p.column + from,
                victim: names[p.victim][0],
                roles: p.roles.iter().map(|r| Role { carry: r.carry.iter().map(|c| c.renamed(|s| names[s][0])).collect(), ..r.clone() }).collect(),
                ..*p
            }));
            let g = match plan.groups.iter().position(|g| g.victim == arrow.0) {
                Some(g) => g,
                None => {
                    plan.groups.push(Group { victim: arrow.0, moves: timing.words[arrow.0].moves.clone(), counts: vec![], arrows: vec![], shares: vec![] });
                    plan.groups.len() - 1
                }
            };
            let to = &mut plan.groups[g];
            match timing.arrows.get(&arrow) {
                Some(&count) => {
                    to.counts.push(count);
                    to.arrows.push((arrow.1, arrow.2));
                }
                None => to.counts = vec![to.moves.count()],
            }
            for share in &group.shares {
                to.shares.push(Share { arrow: to.counts.len() - 1, moves: share.moves.clone(), spots: share.spots.iter().map(|s| s + from).collect() });
            }
        }
        // Where the arrows are free, several of them may have the same share.
        for group in &mut plan.groups {
            group.shares.sort_by(|a, b| (a.arrow, &a.moves).cmp(&(b.arrow, &b.moves)));
            group.shares.dedup_by(|b, a| (a.arrow, &a.moves) == (b.arrow, &b.moves) && { a.spots.append(&mut b.spots); true });
        }
        if let Some(g) = plan.groups.iter().find(|g| !plan.covers(g, &g.moves, &g.counts, None)) {
            return Err(format!("these pistons cannot make all moves of segment {}", g.victim));
        }
        plan.knots = plan.tie()?;
        // Numbers the spots so that those which are looked at together are stored together.
        let order: Vec<usize> = plan.groups.iter().flat_map(|g| g.shares.iter().flat_map(|s| &s.spots).copied()).collect();
        plan.spots = order.iter().map(|&s| plan.spots[s].clone()).collect();
        plan.world.pistons = order.iter().map(|&s| plan.world.pistons[s].clone()).collect();
        let mut next = 0;
        for spot in plan.groups.iter_mut().flat_map(|g| g.shares.iter_mut().flat_map(|s| &mut s.spots)) {
            *spot = next;
            next += 1;
        }
        Ok(plan)
    }

    fn empty(timing: &Timing) -> Self {
        let world = World { c: timing.c, segments: timing.words.clone(), slime: vec![true; timing.words.len()], pistons: vec![] };
        let extra = (0..timing.words.len()).map(|s| timing.extra.get(&s).copied().unwrap_or(0)).collect();
        Plan { world, spots: vec![], groups: vec![], knots: vec![], extra, without: timing.without, known: [HashMap::new(), HashMap::new()], tables: OnceLock::new() }
    }

    /// Adds a group for one arrow: pistons of one segment, that make at most `count` of these moves.
    fn arrow(&mut self, moves: &[&Move], count: usize) {
        let mut shares = vec![];
        let many = moves.len();
        // Of a long list of moves only those that follow each other: any of them would be far too many.
        let parts: Vec<Vec<usize>> = if many <= ALL { (1..1 << many).map(|part: usize| (0..many).filter(|i| part >> i & 1 == 1).collect()).collect() } else {
            let runs = (1..many).flat_map(|length| (0..many).map(move |from| (0..length).map(|k| (from + k) % many).collect()));
            runs.chain([(0..many).collect()]).collect()
        };
        for part in parts {
            if part.len() > if moves[0].pull { 1 } else { count } {
                continue; // sticky pistons cannot wait for each other
            }
            let mut some: Vec<&Move> = part.into_iter().map(|i| moves[i]).collect();
            some.sort_by_key(|m| m.tick);
            let spots = self.column(&some);
            if !spots.is_empty() {
                shares.push(Share { arrow: 0, moves: some.iter().map(|m| m.tick as usize).collect(), spots });
            }
        }
        self.groups.push(Group { victim: moves[0].victim, moves: moves.iter().map(|m| m.tick as usize).collect(), counts: vec![], arrows: vec![], shares });
    }

    /// Does this spot work? `same`: per segment a number, those with the same number have the same material.
    pub fn suits(&self, spot: usize, same: &[u32]) -> bool {
        let (a, b) = (self.spots[spot].source, self.world.pistons[spot].victim);
        self.spots[spot].same || same[a] != same[b]
    }

    /// Can a group make these moves, so many per arrow? `same`: see `suits`.
    pub fn covers(&self, group: &Group, moves: &Bits, counts: &[usize], same: Option<&[u32]>) -> bool {
        moves.is_empty() || self.next(group, moves, counts, same).any(|(_, moves, counts)| self.covers(group, &moves, &counts, same))
    }

    /// The shares that make the first of these moves, with what is left to do after each.
    pub fn next<'a>(&'a self, group: &'a Group, moves: &'a Bits, counts: &'a [usize], same: Option<&'a [u32]>) -> impl Iterator<Item = (usize, Bits, Vec<usize>)> + 'a {
        let first = moves.first().unwrap_or(0);
        group.shares.iter().enumerate().filter(move |(_, share)| share.moves.has(first) && share.moves.within(moves)
            && share.moves.count() <= counts[share.arrow] && same.is_none_or(|same| share.spots.iter().any(|&s| self.suits(s, same)))
        ).map(move |(i, share)| {
            let mut counts = counts.to_vec();
            counts[share.arrow] -= share.moves.count();
            (i, moves.clone().minus(&share.moves), counts)
        })
    }

    /// The segments that bring pistons to a group.
    fn bringers(&self, group: &Group) -> Vec<usize> {
        let mut all: Vec<usize> = group.shares.iter().flat_map(|s| &s.spots).map(|&s| self.spots[s].source).collect();
        all.sort();
        all.dedup();
        all
    }

    /// Pairs of segments that share pistons.
    pub fn pairs(&self) -> Vec<(usize, usize)> {
        self.groups.iter().flat_map(|g| self.bringers(g).into_iter().map(|s| (s, g.victim))).collect()
    }

    fn tie(&self) -> Result<Vec<(usize, bool)>, String> {
        let n = self.world.segments.len();
        // Pairs that cannot be of the same material, even if all others differ from them.
        let apart: Vec<(usize, usize)> = self.groups.iter().flat_map(|g| {
            let differ = move |&s: &usize| {
                let mut same: Vec<u32> = (0..n as u32).collect();
                same[s] = same[g.victim];
                !self.covers(g, &g.moves, &g.counts, Some(&same))
            };
            self.bringers(g).into_iter().filter(differ).map(|s| (s, g.victim))
        }).collect();
        parity(n, &apart.into_iter().map(|(s, v)| (s, v, true)).collect::<Vec<_>>()).ok_or("it needs a third material".into())
    }

    /// Spots for pistons that share these moves at random (one move: a piston of its own).
    fn column(&mut self, moves: &[&Move]) -> Vec<usize> {
        let mut choices: Vec<Vec<&Way>> = vec![vec![]];
        for m in moves {
            choices = choices.iter().flat_map(|c| m.ways.iter().map(move |w| [c.clone(), vec![w]].concat())).collect();
            choices.truncate(400);
        }
        let (mut out, mut count) = (vec![], 0);
        for ways in choices {
            if count == WAYS {
                break;
            }
            let (first, column) = (moves[0], self.world.pistons.len());
            let face = if first.pull { -1 } else { 1 };
            let mut roles: Vec<Role> = moves.iter().zip(&ways).map(|(m, way)| {
                let track = Track::new(self.world.c, way.by.iter().enumerate().filter(|b| b.1.is_some()).map(|b| b.0).collect());
                let fire = (m.tick - if m.pull { 2 + way.hold } else { 0 }).rem_euclid(self.world.c);
                let ago = (1..self.world.c).find(|ago| way.by[(fire - ago).rem_euclid(self.world.c) as usize] == Some(m.source)).unwrap_or(0);
                Role { track, fire, hold: way.hold, x: 0, carry: vec![Carry::default(); self.world.c as usize], wait: Bits::default(), ago }
            }).collect();
            let mut piston = Piston { sticky: first.pull, face, victim: first.victim, column, roles: vec![] };
            // Every role must act on the same block: shift the others to the contact of the first.
            let contacts: Vec<i32> = roles.iter().map(|r| self.world.contact(&piston, r)).collect();
            for (role, contact) in roles.iter_mut().zip(&contacts) {
                role.x = contacts[0] - contact;
            }
            for role in &mut roles {
                // Any segments that move may carry it, in any order, until its source brings it; from then on only both of its
                // arrow. But a pusher that touches its victim goes with that only: others would push it into the victim.
                for t in (0..self.world.c).filter(|&t| role.track.goes(t)) {
                    let touches = !first.pull && self.world.touches(&piston, role, t);
                    let brought = (role.fire - t).rem_euclid(self.world.c) <= role.ago;
                    let carry = &mut role.carry[t as usize];
                    carry.add(first.victim);
                    if !touches {
                        carry.add(first.source);
                        carry.any = !brought;
                    }
                    if touches && role.fire != t && moves.iter().any(|m| m.tick == t) {
                        role.wait.add(t as usize);
                    }
                }
            }
            piston.roles = roles;
            // Longer rows of redstone only if nothing else works.
            let mut spots: Vec<usize> = vec![];
            for plate in 0..=if first.pull || self.without.has("redstone") { 0 } else { 3 } {
                if plate < 2 || spots.is_empty() {
                    spots.extend(self.spot(piston.clone(), contacts[0], plate, first.source));
                }
            }
            count += !spots.is_empty() as usize;
            out.extend(spots);
        }
        out
    }

    fn spot(&mut self, piston: Piston, contact: i32, plate: i32, source: usize) -> Option<usize> {
        let id = self.world.pistons.len();
        self.world.pistons.push(piston);
        self.known[1].clear();
        let spot = self.surroundings(id, contact, plate, source);
        if spot.is_none() {
            self.world.pistons.pop();
        }
        self.spots.push(spot?);
        Some(id)
    }

    fn surroundings(&mut self, id: usize, contact: i32, plate: i32, source: usize) -> Option<Spot> {
        let (world, q) = (&self.world, &self.world.pistons[id]);
        let reach = world.reach();
        let fits = |atom: Atom, side: bool, dx: i32| dx.abs() <= reach && !world.clashes(Atom::Piston(id), atom, side, dx);
        let blocks = [Atom::Glue(q.victim), Atom::Solid(q.victim), Atom::Power(q.victim, On::Still)];
        if !fits(blocks[0], false, contact + plate) || !(0..plate).all(|k| blocks[1..].iter().all(|&a| fits(a, false, contact + k))) {
            return None;
        }
        // The ticks of each role at which nobody carries the piston yet, and the one at which its source brings it.
        let brings: Vec<usize> = q.roles.iter().map(|r| (r.fire - r.ago).rem_euclid(world.c) as usize).collect();
        let open: Vec<Bits> = q.roles.iter().zip(&brings).map(|(r, &b)| {
            r.track.moves.clone().minus(&world.carried(blocks[(plate > 0) as usize], r, false, contact)).or(&Bits::one(b))
        }).collect();
        let mut cells = vec![];
        // The source first: it has to be in every set.
        for segment in [source].into_iter().chain((0..world.segments.len()).filter(|&s| s != source)) {
            for side in [true, false] {
                let carriers: Vec<_> = q.roles.iter().map(|r| world.carriers(segment, r, side)).collect();
                for dx in -reach..=reach {
                    let carried = || carriers.iter().zip(&open).map(|(ticks, o)| ticks[(dx + reach) as usize].clone().and(o));
                    if carriers.iter().zip(&open).any(|(ticks, o)| ticks[(dx + reach) as usize].meets(o)) && (side || dx != contact) && fits(Atom::Glue(segment), side, dx) {
                        cells.push((Near { segment, side, dx }, carried().collect()));
                    }
                }
            }
        }
        // The smallest sets that carry it all the time. Two segments that share the work may be better than one.
        let mut covers: Vec<Vec<Near>> = vec![];
        for size in 1..=3 {
            let mut more = vec![];
            choose(&cells, size, 0, &open, &mut vec![], &mut more);
            more.retain(|set| !covers.iter().any(|less: &Vec<Near>| less.iter().all(|n| set.contains(n)))
                && (0..open.len()).all(|r| set.iter().any(|n| n.segment == source && cells.iter().any(|c| c.0 == *n && c.1[r].has(brings[r])))));
            covers.extend(more);
            if size > 1 && !covers.is_empty() {
                break;
            }
        }
        let mut feeds = vec![];
        for segment in 0..world.segments.len() {
            for (on, glue, direct, block) in [(On::Still, false, false, "redstone"), (On::Still, true, false, "rod"), (On::Pulse, true, false, "observer"), (On::Pulse, false, true, "observer")] {
                if self.without.has(block) {
                    continue;
                }
                for side in if direct { &[false][..] } else { &[true, false] }.iter().copied() {
                    let atom = if direct { Atom::Point(segment, on) } else { Atom::Power(segment, on) };
                    // Power through glue: that glue must not disturb the piston.
                    let fits = |dx: i32| fits(atom, side, dx) && (!glue || fits(Atom::Glue(segment), side, dx));
                    // It is beside the piston, behind it or (an observer) faces it when that fires: only one place is.
                    let dx = world.beside(segment, &q.roles[0], if side || direct { 0 } else { -q.face });
                    if q.roles.iter().all(|r| world.fires(atom, q, r, side, dx)) && fits(dx) {
                        feeds.push(Feed { on, direct, glue, near: Near { segment, side, dx } });
                    }
                }
            }
        }
        let mut spot = Spot { source, contact, plate, covers, feeds, same: false, kind: 0 };
        let pairs: Vec<Vec<bool>> = spot.covers.iter().map(|c| spot.feeds.iter().map(|f| self.fit(id, &spot, c, f, false)).collect()).collect();
        let covers: Vec<_> = spot.covers.iter().zip(&pairs).filter(|p| p.1.contains(&true)).map(|p| p.0.clone()).collect();
        let feeds: Vec<_> = spot.feeds.iter().enumerate().filter(|f| pairs.iter().any(|p| p[f.0])).map(|f| *f.1).collect();
        (spot.covers, spot.feeds) = (covers, feeds);
        spot.same = spot.covers.iter().any(|c| spot.feeds.iter().any(|f| self.fit(id, &spot, c, f, true)));
        (!spot.covers.is_empty() && (spot.same || self.without.glue().is_none())).then_some(spot)
    }

    /// Do this glue and this power fit around the piston at the same time, on some side of it?
    fn fit(&mut self, id: usize, spot: &Spot, cover: &[Near], feed: &Feed, same: bool) -> bool {
        let q = &self.world.pistons[id];
        let (v, face) = (q.victim, q.face);
        let lanes = |n: &Near| if n.side { vec![(1, 0), (-1, 0), (0, 1), (0, -1)] } else { vec![(0, 0)] };
        // For every block that it needs: its options.
        let mut needs: Vec<Vec<Vec<Block>>> = vec![vec![(0..spot.plate).flat_map(|k| [Atom::Solid(v), Atom::Power(v, On::Still)].map(|a| (a, (0, 0), spot.contact + k)))
            .chain([(Atom::Glue(v), (0, 0), spot.contact + spot.plate)]).collect()]];
        needs.extend(cover.iter().map(|n| lanes(n).into_iter().map(|l| vec![(Atom::Glue(n.segment), l, n.dx)]).collect()));
        let (s, dx) = (feed.near.segment, feed.near.dx);
        needs.push(if feed.direct {
            (0..6).filter(|&d| d != if face == 1 { 0 } else { 1 }).map(|d| {
                let (l, x) = step((0, 0), dx, d);
                vec![(feed.atom(), (0, 0), dx), (Atom::Solid(s), l, x)]
            }).collect()
        } else {
            let block = if feed.glue { Atom::Glue(s) } else { Atom::Solid(s) };
            lanes(&feed.near).into_iter().map(|l| vec![(feed.atom(), l, dx), (block, l, dx)]).collect()
        });
        self.fit_rest(&needs, &mut vec![(Atom::Piston(id), (0, 0), 0)], same)
    }

    fn fit_rest(&mut self, needs: &[Vec<Vec<Block>>], have: &mut Vec<Block>, same: bool) -> bool {
        let Some((first, rest)) = needs.split_first() else { return true };
        let count = have.len();
        for option in first {
            if option.iter().all(|&new| (0..count).all(|i| !self.clash(have[i], new, same))) {
                have.extend(option);
                if self.fit_rest(rest, have, same) {
                    return true;
                }
                have.truncate(count);
            }
        }
        false
    }

    /// Do these two get in each other's way? `same`: all segments are of the same material.
    fn clash(&mut self, a: Block, b: Block, same: bool) -> bool {
        let apart = (a.1.0 - b.1.0).abs() + (a.1.1 - b.1.1).abs();
        if a == b || apart > 1 {
            return false;
        }
        let (one, two) = match (a.0, b.0) {
            (Atom::Glue(s), Atom::Glue(f)) if s != f && !same => (Atom::Solid(s), Atom::Solid(f)),
            pair => pair,
        };
        let (world, known) = (&self.world, &mut self.known[matches!(one, Atom::Piston(_)) as usize]);
        *known.entry((one, two, apart == 1, b.2 - a.2)).or_insert_with(|| world.clashes(one, two, apart == 1, b.2 - a.2))
    }
}

/// Splits things into knots: per thing the first of its knot, and whether it differs from that. `ties`: two things, and
/// whether they differ. None if they contradict each other.
pub fn parity(n: usize, ties: &[(usize, usize, bool)]) -> Option<Vec<(usize, bool)>> {
    let mut knots: Vec<(usize, bool)> = (0..n).map(|i| (i, false)).collect();
    for &(a, b, differ) in ties {
        let ((first, one), (second, two)) = (knots[a], knots[b]);
        if first == second {
            if one ^ two != differ {
                return None;
            }
            continue;
        }
        let (to, from) = (first.min(second), first.max(second));
        knots.iter_mut().filter(|k| k.0 == from).for_each(|k| *k = (to, k.1 ^ one ^ two ^ differ));
    }
    Some(knots)
}

/// Sets of `left` more cells that carry all `open` ticks.
fn choose(cells: &[(Near, Vec<Bits>)], left: usize, from: usize, open: &[Bits], set: &mut Vec<Near>, out: &mut Vec<Vec<Near>>) {
    if open.iter().all(Bits::is_empty) {
        if left == 0 {
            out.push(set.clone());
        }
        return;
    }
    if left == 0 {
        return;
    }
    for (i, (near, carried)) in cells.iter().enumerate().skip(from) {
        if open.iter().zip(carried).any(|(o, c)| o.meets(c)) {
            set.push(*near);
            let rest: Vec<Bits> = open.iter().zip(carried).map(|(o, c)| o.clone().minus(c)).collect();
            choose(cells, left - 1, i + 1, &rest, set, out);
            set.pop();
        }
    }
}
