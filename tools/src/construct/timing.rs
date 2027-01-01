//! The timing of a graph: when its segments move, and who moves whom. What `plan` starts from.
use super::bits::Bits;
use super::borders::Heading;
use super::layout::{Kind, Layout};
use super::physics::Track;
use std::collections::{BTreeMap, BTreeSet};

/// Blocks that a new flyer is made without: bits, see `BLOCKS`. The arrows of a graph stay as they are, whatever pistons they need.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct Without(pub u16);

/// What can be left out, as the timing writes it.
pub const BLOCKS: [&str; 9] = ["slime", "honey", "piston", "sticky", "redstone", "observer", "rod", "stone", "terracotta"];

impl Without {
    pub fn read<'a>(names: impl IntoIterator<Item = &'a str>) -> Result<Self, String> {
        names.into_iter().try_fold(Without(0), |all, name| {
            Ok(Without(all.0 | 1 << BLOCKS.iter().position(|b| *b == name).ok_or(format!("no such block: {name}"))?))
        })
    }
    pub fn has(self, name: &str) -> bool {
        BLOCKS.iter().position(|b| *b == name).is_some_and(|i| self.0 >> i & 1 == 1)
    }
    /// Must pistons of this kind stay out?
    pub fn piston(self, pull: bool) -> bool {
        self.has(if pull { "sticky" } else { "piston" })
    }
    /// Must this block stay out?
    pub fn bars(self, kind: Kind, slime: bool) -> bool {
        self.has(match kind {
            Kind::Glass => return false,
            Kind::Stone => "stone",
            Kind::Terracotta => "terracotta",
            Kind::Glue => if slime { "slime" } else { "honey" },
            Kind::Redstone => "redstone",
            Kind::Observer(_) => "observer",
            Kind::Rod(_) => "rod",
        })
    }
    /// Can this flyer be made without them?
    pub fn allows(self, layout: &Layout) -> bool {
        !layout.cells.iter().any(|c| self.bars(c.kind, layout.world.slime[c.segment])) && !layout.world.pistons.iter().any(|p| self.piston(p.sticky))
    }
    /// If only one kind of glue is left: whether that is slime.
    pub fn glue(self) -> Option<bool> {
        (self.has("slime") != self.has("honey")).then(|| self.has("honey"))
    }
}

/// Pistons that `source` brings push or pull segment `victim`: the victim, the source, and whether it pulls. The source is a segment or a dot. Dots
/// are nodes too, numbered on from the segments: any of the segments that have a line to one may bring its pistons.
pub type Arrow = (usize, usize, bool);

/// The segments that may bring the pistons of a node, in a graph with so many segments and these dots.
pub fn bringers(count: usize, dots: &[Bits], node: usize) -> Bits {
    if node < count { Bits::one(node) } else { dots[node - count].clone() }
}

/// The segments that these links connect with each other, in one list for each part.
pub fn connected(count: usize, links: impl Iterator<Item = (usize, usize)>) -> Vec<Vec<usize>> {
    let mut part: Vec<usize> = (0..count).collect();
    for (a, b) in links {
        let (one, other) = (part[a], part[b]);
        part.iter_mut().filter(|p| **p == other).for_each(|p| *p = one);
    }
    let names: BTreeSet<usize> = part.iter().copied().collect();
    names.into_iter().map(|one| (0..count).filter(|&s| part[s] == one).collect()).collect()
}

/// The segments with a line to a dot, as text: "0 2".
pub fn dot(text: &[&str]) -> Option<Bits> {
    text.iter().map(|s| s.parse().ok()).collect()
}

/// Do these arrows (victim and source) and dots fit a graph with so many segments?
pub fn fits(count: usize, dots: &[Bits], arrows: impl IntoIterator<Item = (usize, usize)>) -> bool {
    dots.iter().all(|dot| !dot.is_empty() && dot.within(&Bits::all(count)))
        && arrows.into_iter().all(|(victim, source)| victim < count && source < count + dots.len() && !bringers(count, dots, source).has(victim))
}

/// As text a line per thing, as `tools/graph_build.mjs` prints it: "word 10100000" for every segment, with a 1 where it starts to move, and
/// "arrow VICTIM push|pull SOURCE MOVES". Without its moves an arrow makes as many as it can. Without any arrows all that are possible are there.
/// "dot 0 2" is a dot with lines from segments 0 and 2. "given 3": something outside moves segment 3, which has no arrows. So a flyer can be a piece of a larger one.
/// "up": the flyer goes up, so pairs of pistons can count on a chunk border between them, see `borders`. Otherwise it goes sideways.
/// "fixed 3": segment 3 stays as it is in the flyer that the builder starts from.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Timing {
    pub c: i32,
    pub heading: Heading,
    pub words: Vec<Track>,
    /// Per dot the segments that may bring its pistons.
    pub dots: Vec<Bits>,
    /// How many moves each arrow makes. None: any number. For one victim either all have a number or none.
    pub arrows: BTreeMap<Arrow, Option<usize>>,
    /// So much heavier does a segment count than it is. With this for all but some, those may become heavy to relieve the others.
    pub extra: BTreeMap<usize, usize>,
    /// Segments that something outside moves.
    pub given: BTreeSet<usize>,
    /// Segments that keep the blocks that they have in the flyer that the builder starts from, and the pistons that move them.
    pub fixed: BTreeSet<usize>,
    pub without: Without,
}

impl Timing {
    /// Any segment may make the moves of any other, as far as `pairs` says so for the source and the victim.
    pub fn free(words: Vec<Track>, without: Without, pairs: impl Fn(usize, usize) -> bool) -> Self {
        let mut out = Timing { c: words.first().map_or(0, |w| w.c), heading: Heading::Sideways, words, dots: vec![], arrows: BTreeMap::new(), extra: BTreeMap::new(), given: BTreeSet::new(), fixed: BTreeSet::new(), without };
        out.open(pairs);
        out
    }

    fn open(&mut self, pairs: impl Fn(usize, usize) -> bool) {
        let n = self.words.len();
        for (victim, source) in (0..n).flat_map(|v| (0..n).map(move |s| (v, s))).filter(|&(v, s)| v != s && pairs(s, v)) {
            self.arrows.extend([false, true].iter().filter(|&&pull| !self.without.piston(pull)).map(|&pull| ((victim, source, pull), None)));
        }
    }

    pub fn read(text: &str) -> Result<Self, String> {
        let mut out = Timing { c: 0, heading: Heading::Sideways, words: vec![], dots: vec![], arrows: BTreeMap::new(), extra: BTreeMap::new(), given: BTreeSet::new(), fixed: BTreeSet::new(), without: Without::default() };
        for line in text.lines() {
            let (part, bad) = (line.split_ascii_whitespace().collect::<Vec<_>>(), || format!("bad line: {line}"));
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<usize>().ok()).ok_or_else(bad);
            match part[..] {
                [] => {}
                ["up"] => out.heading = Heading::Up,
                ["word", word] => {
                    out.c = word.len() as i32;
                    out.words.push(Track::new(out.c, self::word(word)));
                }
                ["dot", ..] => out.dots.push(dot(&part[1..]).ok_or_else(bad)?),
                ["arrow", _, kind @ ("push" | "pull"), _] => { out.arrows.insert((number(1)?, number(3)?, kind == "pull"), None); }
                ["arrow", _, kind @ ("push" | "pull"), _, _] => { out.arrows.insert((number(1)?, number(3)?, kind == "pull"), Some(number(4)?)); }
                ["given", _] => { out.given.insert(number(1)?); }
                ["fixed", _] => { out.fixed.insert(number(1)?); }
                ["extra", _, _] => { out.extra.insert(number(1)?, number(2)?); }
                ["without", ..] => out.without = Without::read(part[1..].iter().copied())?,
                _ => return Err(bad()),
            }
        }
        if !fits(out.words.len(), &out.dots, out.arrows.keys().map(|a| (a.0, a.1))) || out.arrows.keys().any(|a| out.given.contains(&a.0)) || out.given.iter().chain(&out.fixed).any(|&s| s >= out.words.len()) || out.words.iter().any(|w| w.c != out.c) {
            return Err("the arrows and words do not fit together".into());
        }
        if out.arrows.iter().any(|(a, count)| out.arrows.iter().any(|(b, other)| a.0 == b.0 && count.is_some() != other.is_some())) {
            return Err("of the arrows to one segment some say how many moves they make and others do not".into());
        }
        if out.arrows.is_empty() {
            out.open(|_, _| true);
        }
        Ok(out)
    }

    pub fn write(&self) -> String {
        let mut out = String::from(if self.heading == Heading::Up { "up\n" } else { "" });
        for word in &self.words {
            out += &format!("word {}\n", (0..self.c).map(|t| if word.goes(t) { '1' } else { '0' }).collect::<String>());
        }
        for dot in &self.dots {
            out += &format!("dot {}\n", dot.iter().map(|s| s.to_string()).collect::<Vec<_>>().join(" "));
        }
        for ((victim, source, pull), count) in &self.arrows {
            out += &format!("arrow {victim} {} {source}{}\n", if *pull { "pull" } else { "push" }, count.map_or(String::new(), |count| format!(" {count}")));
        }
        for segment in &self.given {
            out += &format!("given {segment}\n");
        }
        for segment in &self.fixed {
            out += &format!("fixed {segment}\n");
        }
        for (segment, blocks) in &self.extra {
            out += &format!("extra {segment} {blocks}\n");
        }
        if self.without != Without::default() {
            out += &format!("without {}\n", BLOCKS.into_iter().filter(|b| self.without.has(b)).collect::<Vec<_>>().join(" "));
        }
        out
    }

    /// The parts that no arrow connects, if there are several: their segments, and the timing of those alone. Empty if segments are moved from outside or stay as they are.
    pub fn parts(&self) -> Vec<(Vec<usize>, Timing)> {
        let parts = connected(self.words.len(), self.arrows.keys().flat_map(|&arrow| self.bringers(arrow).iter().map(|s| (arrow.0, s)).collect::<Vec<_>>()));
        if parts.len() < 2 || !self.given.is_empty() || !self.fixed.is_empty() {
            return vec![];
        }
        let count = self.words.len();
        parts.into_iter().map(|segments| {
            let to = |s: usize| segments.iter().position(|&own| own == s);
            let (own, dots): (Vec<usize>, Vec<Bits>) = self.dots.iter().enumerate().filter_map(|(k, dot)| Some((k, dot.iter().map(to).collect::<Option<Bits>>()?))).unzip();
            let source = |s: usize| if s < count { to(s) } else { own.iter().position(|&k| k + count == s).map(|k| segments.len() + k) };
            let arrows = self.arrows.iter().filter_map(|(&(victim, from, pull), &count)| Some(((to(victim)?, source(from)?, pull), count))).collect();
            let extra = self.extra.iter().filter_map(|(&s, &blocks)| Some((to(s)?, blocks))).collect();
            let words = segments.iter().map(|&s| self.words[s].clone()).collect();
            let timing = Timing { words, dots, arrows, extra, ..self.clone() };
            (segments, timing)
        }).collect()
    }

    /// The segments that may bring the pistons of an arrow.
    pub fn bringers(&self, arrow: Arrow) -> Bits {
        bringers(self.words.len(), &self.dots, arrow.1)
    }

    /// One arrow alone, with one of its bringers: segment 1 brings the pistons for segment 0, and there is one more for every word. Also returns which
    /// segments each of those stands for. Pistons of several arrows can take turns, so it makes up to as many moves as all those of its victim that are like it.
    /// Only the differences between the start times matter, so its clock starts where that gives the same timing for all arrows that are alike. The last number: so many ticks after that clock the one
    /// of this timing starts.
    pub(super) fn alone(&self, arrow: Arrow, source: usize) -> (Vec<Vec<usize>>, Timing, i32) {
        let (victim, _, pull) = arrow;
        let mut names = vec![vec![victim], vec![source]];
        for s in (0..self.words.len()).filter(|&s| s != victim && s != source) {
            match names[2..].iter_mut().find(|n| self.words[n[0]] == self.words[s]) {
                Some(name) => name.push(s),
                None => names.push(vec![s]),
            }
        }
        let later = |n: &[usize], t: i32| Track::later(self.c, &self.words[n[0]].moves, t);
        let all = |t: i32| {
            let mut others: Vec<Bits> = names[2..].iter().map(|n| later(n, t)).collect();
            others.sort_unstable();
            (later(&names[0], t), later(&names[1], t), others)
        };
        let start = (0..self.c).min_by_key(|&t| all(t)).unwrap_or(0);
        names[2..].sort_by_cached_key(|n| later(n, start));
        let words = names.iter().map(|n| Track::new(self.c, later(n, start))).collect();
        let count = self.arrows[&arrow].map(|_| self.arrows.iter().filter(|one| (one.0.0, one.0.2) == (victim, pull)).filter_map(|one| *one.1).sum());
        (names, Timing { c: self.c, heading: self.heading, words, dots: vec![], arrows: [((0, 1, pull), count)].into(), extra: BTreeMap::new(), given: BTreeSet::new(), fixed: BTreeSet::new(), without: self.without }, (-start).rem_euclid(self.c))
    }

    /// The timing that a real flyer has.
    pub fn of(layout: &Layout) -> Result<Self, String> {
        let world = &layout.world;
        // Per victim and tick who brings the pistons that push there, and those that pull. A piston that shoves makes several moves.
        let mut makers: BTreeMap<(usize, usize), [Bits; 2]> = BTreeMap::new();
        for q in &world.pistons {
            for role in &q.roles {
                for &shot in &role.shots {
                    let sources = role.sources(q.victim, shot).ok_or("a piston that nobody brings")?;
                    let tick = shot.hits(q.sticky).rem_euclid(world.c) as usize;
                    for t in role.shoves.iter().filter(|&t| role.next(t as i32) == shot).chain([tick]) {
                        let own = &mut makers.entry((q.victim, t)).or_default()[usize::from(q.sticky)];
                        *own = std::mem::take(own).or(&sources);
                    }
                }
            }
        }
        // What no piston does other segments do that push it along. If there are more of them it is the one that does it most often.
        let mut pushed = layout.pushed().0;
        pushed.sort_unstable();
        pushed.dedup();
        let often = |from: usize, victim: usize| pushed.iter().filter(|p| (p.0, p.1) == (from, victim)).count();
        let mut most = pushed.clone();
        most.sort_by_key(|&(from, victim, _)| std::cmp::Reverse(often(from, victim)));
        for (from, victim, tick) in most {
            makers.entry((victim, tick)).or_insert_with(|| [Bits::one(from), Bits::default()]);
        }
        // Where the same move is a push at one time and a pull at another, no arrow has moves of its own.
        let mixed: BTreeSet<usize> = makers.iter().filter(|m| m.1.iter().all(|s| !s.is_empty())).map(|m| m.0.0).collect();
        let (n, mut dots, mut arrows) = (world.segments.len(), vec![], BTreeMap::new());
        for ((victim, _), both) in makers {
            for (sources, pull) in both.into_iter().zip([false, true]).filter(|one| !one.0.is_empty()) {
                let source = sources.first().filter(|_| sources.count() == 1).unwrap_or_else(|| n + dots.iter().position(|dot| *dot == sources).unwrap_or_else(|| {
                    dots.push(sources);
                    dots.len() - 1
                }));
                let count = arrows.entry((victim, source, pull)).or_insert((!mixed.contains(&victim)).then_some(0));
                if let Some(count) = count { *count += 1; }
            }
        }
        Ok(Timing { c: world.c, heading: world.heading, words: world.segments.clone(), dots, arrows, extra: BTreeMap::new(), given: BTreeSet::new(), fixed: BTreeSet::new(), without: Without::default() })
    }
}

/// The ticks with a 1 in a text like 10100.
pub fn word(text: &str) -> Bits {
    text.bytes().enumerate().filter(|b| b.1 == b'1').map(|b| b.0).collect()
}
