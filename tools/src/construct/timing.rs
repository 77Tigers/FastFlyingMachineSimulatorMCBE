//! The timing of a graph: when its segments move, and which pistons can make those moves. What `plan` starts from.
use super::bits::Bits;
use super::layout::{Kind, Layout};
use super::physics::Track;
use super::ways::Ways;
use std::collections::{BTreeMap, BTreeSet};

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
            Kind::Stone | Kind::Glass | Kind::Terracotta => return false,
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

/// What `tools/graph_build.mjs` prints: a word per segment and the arrows. The moves that each arrow could make, with per move the ways that its
/// piston can spend the cycle (tick by tick: the segment that carries it), may follow; without any it is all that can be.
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
    /// Also with pistons that go along by chance, see `orders`: what those can do is only worked out for a plan.
    pub chance: bool,
}

/// How a piston can spend the cycle.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Way {
    /// For each tick: the segment that carries it, if any.
    pub by: Vec<Option<usize>>,
    /// See `Role::hold` and `Role::shoves`.
    pub hold: i32,
    pub shoves: Bits,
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
                Some(&"move") => moves.push(Move { victim: number(1)?, tick: number(2)? as i32, pull: part[3] == "pull", source: number(4)?, ways: vec![], chance: part.get(5) == Some(&"chance") }),
                Some(&"way") => {
                    let m = moves.last_mut().ok_or("way before move")?;
                    let by = part[1].chars().map(|letter| (letter as usize).checked_sub(FIRST)).collect();
                    let shoves = part.get(3).map_or(Ok(Bits::default()), |list| list.split(',').map(|t| t.parse::<usize>().map_err(|_| format!("bad line: {line}"))).collect())?;
                    m.ways.push(Way { by, hold: number(2).unwrap_or(0) as i32, shoves });
                }
                Some(&"extra") => {
                    extra.insert(number(1)?, number(2)?);
                }
                Some(&"without") => without = Without::read(part[1..].iter().copied())?,
                _ => return Err(format!("bad line: {line}")),
            }
        }
        let mut timing = Timing { arrows, c, words, moves, extra, without };
        if timing.arrows.keys().any(|a| a.0.max(a.1) >= timing.words.len()) || timing.words.iter().any(|w| w.c != c) {
            return Err("the arrows and words do not fit together".into());
        }
        if timing.moves.is_empty() {
            timing.fill();
        }
        Ok(timing)
    }

    /// Works out what the pistons of every arrow can do. Without arrows any segment may make the moves of any other.
    fn fill(&mut self) {
        let words: Vec<Bits> = self.words.iter().map(|w| w.moves.clone()).collect();
        let mut ways = Ways::new(self.c, self.without);
        if self.arrows.is_empty() {
            self.moves = ways.timing(&words, &|_, _| true).moves;
        } else {
            self.moves = ways.moves(&words, &self.arrows.keys().copied().collect::<Vec<_>>());
        }
    }

    /// The same, but the pistons of this segment may also go along by chance. None if they could already.
    pub(super) fn with_chance(&self, victim: usize) -> Option<Self> {
        let mut out = self.clone();
        let mut arrows: Vec<(usize, bool)> = self.arrows.keys().filter(|a| a.0 == victim).map(|a| (a.1, a.2)).collect();
        if self.arrows.is_empty() {
            arrows.extend((0..self.words.len()).filter(|&s| s != victim).flat_map(|s| [(s, false), (s, true)]));
        }
        for (source, pull) in arrows.into_iter().filter(|a| !self.without.has(if a.1 { "sticky" } else { "piston" })) {
            for tick in self.words[victim].moves.iter().map(|t| t as i32) {
                match out.moves.iter_mut().find(|m| (m.victim, m.source, m.pull, m.tick) == (victim, source, pull, tick)) {
                    Some(there) => there.chance = true,
                    None => out.moves.push(Move { victim, tick, pull, source, ways: vec![], chance: true }),
                }
            }
        }
        (out != *self).then_some(out)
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
            out += &format!("move {} {} {} {}{}\n", m.victim, m.tick, if m.pull { "pull" } else { "push" }, m.source, if m.chance { " chance" } else { "" });
            for way in &m.ways {
                let shoves = if way.shoves.is_empty() { String::new() } else { format!(" {}", way.shoves.iter().map(|t| t.to_string()).collect::<Vec<_>>().join(",")) };
                out += &format!("way {} {}{shoves}\n", way.by.iter().map(|by| by.map_or('.', |s| char::from_u32((FIRST + s) as u32).unwrap())).collect::<String>(), way.hold);
            }
        }
        out
    }

    /// These moves of one arrow alone, with only the segments that carry its pistons and one more per word. Also returns which
    /// segments each of those stands for.
    pub(super) fn of_arrow(&self, moves: &[&Move]) -> (Vec<Vec<usize>>, Timing) {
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
            victim: 0, source: 1, ways: m.ways.iter().map(|w| Way { by: w.by.iter().map(|by| by.map(new)).collect(), ..w.clone() }).collect(), ..**m
        }).collect();
        (names.clone(), Timing { arrows: BTreeMap::new(), c: self.c, words: names.iter().map(|n| self.words[n[0]].clone()).collect(), moves, extra: BTreeMap::new(), without: self.without })
    }

    /// The timing that a real flyer has.
    pub fn of(layout: &Layout) -> Result<Self, String> {
        let world = &layout.world;
        let mut moves: Vec<Move> = vec![];
        for q in &world.pistons {
            for (role, chance) in q.firings().flat_map(|roles| roles.iter().map(|role| (role, roles.len() > 1))) {
                let tick = if q.sticky { role.back() } else { role.fire } % world.c;
                let source = role.source(q.victim).ok_or("a piston that nobody brings")?;
                let by = (0..world.c).map(|t| {
                    let carry = role.carry[t as usize];
                    if carry.has(source) && (role.shoves.has(t as usize) || !(world.touches(q, role, t) && carry.has(q.victim))) { Some(source) } else { carry.iter().min() }
                }).collect();
                let way = Way { by, hold: role.hold, shoves: role.shoves.clone() };
                let new = Move { victim: q.victim, tick, pull: q.sticky, source, ways: vec![], chance: false };
                let at = moves.iter().position(|m| new == Move { ways: vec![], chance: false, ..m.clone() }).unwrap_or(moves.len());
                if at == moves.len() {
                    moves.push(new);
                }
                moves[at].chance |= chance;
                if !chance && !moves[at].ways.contains(&way) {
                    moves[at].ways.push(way);
                }
            }
        }
        // Where several segments bring the pistons that take turns, no arrow has moves of its own.
        let shared: BTreeSet<usize> = moves.iter().filter(|m| moves.iter().any(|o| (o.victim, o.tick) == (m.victim, m.tick) && o != *m)).map(|m| m.victim).collect();
        let mut arrows = BTreeMap::new();
        // A piston that shoves makes several moves of its arrow.
        let made = |m: &Move| 1 + m.ways.iter().map(|w| w.shoves.count()).max().unwrap_or(0);
        moves.iter().filter(|m| !shared.contains(&m.victim)).for_each(|m| *arrows.entry((m.victim, m.source, m.pull)).or_default() += made(m));
        Ok(Timing { arrows, c: world.c, words: world.segments.clone(), moves, extra: BTreeMap::new(), without: Without::default() })
    }
}

/// The ticks with a 1 in a text like 10100.
pub fn word(text: &str) -> Bits {
    text.bytes().enumerate().filter(|b| b.1 == b'1').map(|b| b.0).collect()
}
