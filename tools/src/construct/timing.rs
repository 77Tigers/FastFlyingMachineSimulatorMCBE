//! The timing of a graph: when its segments move, and who moves whom. What `plan` starts from.
use super::bits::Bits;
use super::layout::{Kind, Layout};
use super::physics::Track;
use std::collections::{BTreeMap, BTreeSet};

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
    /// Must pistons of this kind stay out?
    pub fn piston(self, pull: bool) -> bool {
        self.has(if pull { "sticky" } else { "piston" })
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

/// Pistons that segment `source` brings push or pull segment `victim`: the victim, the source, and whether it pulls.
pub type Arrow = (usize, usize, bool);

/// As text a line per thing, as `tools/graph_build.mjs` prints it: "word 10100000" for every segment, with a 1 where it starts to move, and
/// "arrow VICTIM push|pull SOURCE MOVES". Without its moves an arrow makes as many as it can. Without any arrows all that are possible are there.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct Timing {
    pub c: i32,
    pub words: Vec<Track>,
    /// How many moves each arrow makes. None: any number. For one victim either all have a number or none.
    pub arrows: BTreeMap<Arrow, Option<usize>>,
    /// So much heavier does a segment count than it is. With this for all but some, those may become heavy to relieve the others.
    pub extra: BTreeMap<usize, usize>,
    pub without: Without,
}

impl Timing {
    /// Any segment may make the moves of any other, as far as `pairs` says so for the source and the victim.
    pub fn free(words: Vec<Track>, without: Without, pairs: impl Fn(usize, usize) -> bool) -> Self {
        let mut out = Timing { c: words.first().map_or(0, |w| w.c), words, arrows: BTreeMap::new(), extra: BTreeMap::new(), without };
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
        let mut out = Timing { c: 0, words: vec![], arrows: BTreeMap::new(), extra: BTreeMap::new(), without: Without::default() };
        for line in text.lines() {
            let (part, bad) = (line.split_ascii_whitespace().collect::<Vec<_>>(), || format!("bad line: {line}"));
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<usize>().ok()).ok_or_else(bad);
            match part[..] {
                [] => {}
                ["word", word] => {
                    out.c = word.len() as i32;
                    out.words.push(Track::new(out.c, self::word(word)));
                }
                ["arrow", _, kind @ ("push" | "pull"), _] => { out.arrows.insert((number(1)?, number(3)?, kind == "pull"), None); }
                ["arrow", _, kind @ ("push" | "pull"), _, _] => { out.arrows.insert((number(1)?, number(3)?, kind == "pull"), Some(number(4)?)); }
                ["extra", _, _] => { out.extra.insert(number(1)?, number(2)?); }
                ["without", ..] => out.without = Without::read(part[1..].iter().copied())?,
                _ => return Err(bad()),
            }
        }
        if out.arrows.keys().any(|a| a.0.max(a.1) >= out.words.len()) || out.words.iter().any(|w| w.c != out.c) {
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
        let mut out = String::new();
        for word in &self.words {
            out += &format!("word {}\n", (0..self.c).map(|t| if word.goes(t) { '1' } else { '0' }).collect::<String>());
        }
        for ((victim, source, pull), count) in &self.arrows {
            out += &format!("arrow {victim} {} {source}{}\n", if *pull { "pull" } else { "push" }, count.map_or(String::new(), |count| format!(" {count}")));
        }
        for (segment, blocks) in &self.extra {
            out += &format!("extra {segment} {blocks}\n");
        }
        if self.without != Without::default() {
            out += &format!("without {}\n", BLOCKS.into_iter().filter(|b| self.without.has(b)).collect::<Vec<_>>().join(" "));
        }
        out
    }

    /// One arrow alone: segment 1 brings the pistons for segment 0, and there is one more for every word. Also returns which segments each of those
    /// stands for.
    pub(super) fn alone(&self, arrow: Arrow) -> (Vec<Vec<usize>>, Timing) {
        let (victim, source, pull) = arrow;
        let mut names = vec![vec![victim], vec![source]];
        for s in (0..self.words.len()).filter(|&s| s != victim && s != source) {
            match names[2..].iter_mut().find(|n| self.words[n[0]] == self.words[s]) {
                Some(name) => name.push(s),
                None => names.push(vec![s]),
            }
        }
        let words = names.iter().map(|n| self.words[n[0]].clone()).collect();
        (names, Timing { c: self.c, words, arrows: [((0, 1, pull), self.arrows[&arrow])].into(), extra: BTreeMap::new(), without: self.without })
    }

    /// The timing that a real flyer has.
    pub fn of(layout: &Layout) -> Result<Self, String> {
        let world = &layout.world;
        // Per victim and tick the arrows that make that move. A piston that shoves makes several.
        let mut makers: BTreeMap<(usize, usize), BTreeSet<Arrow>> = BTreeMap::new();
        for q in &world.pistons {
            for role in &q.roles {
                let source = role.source(q.victim).ok_or("a piston that nobody brings")?;
                let tick = if q.sticky { role.back() } else { role.fire }.rem_euclid(world.c) as usize;
                for t in role.shoves.iter().chain([tick]) {
                    makers.entry((q.victim, t)).or_default().insert((q.victim, source, q.sticky));
                }
            }
        }
        // Where several segments bring the pistons that take turns, no arrow has moves of its own.
        let shared: BTreeSet<usize> = makers.iter().filter(|m| m.1.len() > 1).map(|m| m.0.0).collect();
        let mut arrows = BTreeMap::new();
        for &arrow in makers.values().flatten() {
            let count = arrows.entry(arrow).or_insert((!shared.contains(&arrow.0)).then_some(0));
            if let Some(count) = count { *count += 1; }
        }
        Ok(Timing { c: world.c, words: world.segments.clone(), arrows, extra: BTreeMap::new(), without: Without::default() })
    }
}

/// The ticks with a 1 in a text like 10100.
pub fn word(text: &str) -> Bits {
    text.bytes().enumerate().filter(|b| b.1 == b'1').map(|b| b.0).collect()
}
