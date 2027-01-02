//! Estimates the push limit that a carry graph needs, from the graph alone: no block positions. How the rules were found and how well they fit the
//! bank: `flyers/WIP/experiments/pl_from_graph_20261214/NOTES.md`.
use super::bits::Bits;
use super::borders::Heading;
use super::physics::Track;
use super::schedule::{schedule, Arrow, Failed, Kinds, Limits, Pick, Reason, Schedule, Source, Task, Weigh, STEPS};
use super::timing::{self, word, Timing, Without};
use std::collections::{BTreeMap, BTreeSet};

/// So many words are tried at first.
const WORDS: usize = 400;
/// A segment meets so many partners for free.
const FREE: usize = 3;
/// Pistons per power block, at best (the lightest builds of 21 of 22 graphs).
const SHARE: usize = 2;
/// The way to a power block takes at most so much glue.
const BRIDGE: f64 = 2.0;

/// Node `src`, a segment or a dot (see `timing::Arrow`), pushes or pulls segment `dst` so many times in `Graph::over` cycles.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Edge {
    pub src: usize,
    pub dst: usize,
    pub pull: bool,
    pub moves: u32,
}

/// A graph in which every segment moves so many times in a cycle of so many rt. Segments that get fewer moves are unfinished.
#[derive(Clone, Debug, Default)]
pub struct Graph {
    pub count: usize,
    pub arrows: Vec<Edge>,
    /// Per dot the segments that may bring its pistons.
    pub dots: Vec<Bits>,
    pub moves: u32,
    pub cycle: u32,
    /// The arrows are counted over so many cycles: 1, or more if some of them do not act in every cycle.
    pub over: u32,
    /// Where its flyer goes: one that goes up can have pairs, see `team::Racer`.
    pub heading: Heading,
}

/// What an estimate should do besides.
#[derive(Clone, Debug, Default)]
pub struct Wish {
    /// How much work each search for a timing does, if not the usual (see `STEPS`).
    pub steps: Option<usize>,
    /// Timings that turned out impossible to build.
    pub avoid: Vec<Vec<Bits>>,
    /// Per segment a word to try first, such as that of the flyer in view.
    pub prefer: Vec<Option<Bits>>,
    /// May it have no other word than that?
    pub only: bool,
    /// Is there a timing already? Then nothing unusual is tried to get one.
    pub have: bool,
    /// Also look for `Estimate::other`, which takes as long again.
    pub both: bool,
}

/// What a segment weighs. `power` is for pistons that act elsewhere.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Parts {
    pub glue: f64,
    pub redstone: f64,
    pub pistons: f64,
    pub power: f64,
}

/// The sizes of all segments when they reach each other.
#[derive(Clone, Debug, Default)]
pub struct Sizes {
    pub loads: Vec<f64>,
    /// Lengths past 1.
    pub extra: Vec<usize>,
    /// Per segment the arrows that make it that long.
    pub stretch: Vec<Vec<usize>>,
    /// Per segment [arrow, blocks]: so much shorter could it be without that arrow, if the others stay as long as they are.
    pub longer: Vec<Vec<(usize, usize)>>,
    /// Where their ends are.
    back: Vec<f64>,
    front: Vec<f64>,
}

impl Sizes {
    pub fn pl(&self) -> f64 {
        self.loads.iter().copied().fold(0.0, f64::max)
    }
}

/// `timing` is the one with the lowest push limit. With one, `complete` says that no other is better, and without that there is none at all.
#[derive(Clone, Debug)]
pub struct Estimate {
    pub sizes: Sizes,
    pub parts: Vec<Parts>,
    /// Per arrow how much it pulls the flyer apart, see `strain`.
    pub strain: Vec<f64>,
    /// Arrows on loops that do not add up to whole blocks.
    pub open: Vec<usize>,
    pub timing: Result<Schedule, Failed>,
    /// A timing with other kinds of pistons that seems lighter. Built it is the lighter one only half of the time, so it takes a build of both to know.
    pub other: Option<Schedule>,
}

/// An arrow with the places of its ends: the glue of the victim that a piston acts on is `ahead` of the glue of the source that held it, both taken
/// back to tick 0, give or take the `slack`. `count`: so many pistons do this; none for another segment that only carries one.
struct Reach {
    arrow: usize,
    src: usize,
    dst: usize,
    pull: bool,
    ahead: f64,
    slack: f64,
    count: usize,
}

/// Node b is at most w past node a.
#[derive(Clone, Copy)]
struct Limit {
    a: usize,
    b: usize,
    w: f64,
    arrow: Option<usize>,
}

/// Positions that keep every limit, if there are any. From node `source` if given: then how far past it each node can be, and per node the limit
/// that decides that.
fn settle(size: usize, limits: &[Limit], source: Option<usize>) -> Option<(Vec<f64>, Vec<Option<usize>>)> {
    let (mut at, mut by) = (vec![if source.is_some() { f64::INFINITY } else { 0.0 }; size], vec![None; size]);
    if let Some(source) = source {
        at[source] = 0.0;
    }
    for _ in 0..=size {
        let mut changed = false;
        for (i, limit) in limits.iter().enumerate() {
            if at[limit.a] + limit.w < at[limit.b] {
                at[limit.b] = at[limit.a] + limit.w;
                by[limit.b] = Some(i);
                changed = true;
            }
        }
        if !changed {
            return Some((at, by));
        }
    }
    None
}

/// Every piston wants its two segments at a certain distance. A flyer cannot give all of them what they want: this is what is left over, squared, at the
/// places where that is least in all. Per arrow, for all its pistons together. Segments are as long as they like here, so what `solve` makes long
/// to reach is counted too, and also what no segment has to grow for.
fn strain(links: &[Reach], count: usize, arrows: usize) -> Vec<f64> {
    let gap = |at: &[f64], l: &Reach| at[l.dst] - at[l.src];
    let slope = |of: &dyn Fn(&Reach) -> f64| links.iter().fold(vec![0.0; count], |mut sum, l| {
        let pull = l.count as f64 * of(l);
        sum[l.dst] += pull;
        sum[l.src] -= pull;
        sum
    });
    let times = |a: &[f64], b: &[f64]| a.iter().zip(b).map(|(a, b)| a * b).sum::<f64>();
    // Conjugate gradients: at the best places after as many steps as there are segments, if not before.
    let (mut at, mut left) = (vec![0.0; count], slope(&|l| l.ahead));
    let (mut way, mut size) = (left.clone(), times(&left, &left));
    for _ in 0..2 * count {
        if size < 1e-12 {
            break;
        }
        let bent = slope(&|l| gap(&way, l));
        let far = size / times(&way, &bent);
        at.iter_mut().zip(&way).for_each(|(x, w)| *x += far * w);
        left.iter_mut().zip(&bent).for_each(|(x, b)| *x -= far * b);
        let now = times(&left, &left);
        way.iter_mut().zip(&left).for_each(|(w, x)| *w = x + now / size * *w);
        size = now;
    }
    links.iter().fold(vec![0.0; arrows], |mut sum, l| {
        sum[l.arrow] += l.count as f64 * (gap(&at, l) - l.ahead).powi(2);
        sum
    })
}

/// What the arrows ask of the ends: segment i has its back end at node i and its front end at node `count` + i.
fn limits(links: &[Reach], count: usize) -> Vec<Limit> {
    let limit = |a, b, w, arrow| Limit { a, b, w, arrow: Some(arrow) };
    links.iter().flat_map(|l| [
        limit(count + l.src, l.dst, (l.ahead + l.slack).floor(), l.arrow),
        limit(count + l.dst, l.src, (l.slack - l.ahead).floor(), l.arrow),
    ]).collect()
}

/// The limits that make the segments as long as they are.
fn lengths(links: &[Reach], sizes: &Sizes) -> Vec<Limit> {
    let count = sizes.extra.len();
    let own = sizes.extra.iter().enumerate().flat_map(|(i, &n)| [(i, count + i, n as f64), (count + i, i, 0.0)]).map(|(a, b, w)| Limit { a, b, w, arrow: None });
    limits(links, count).into_iter().chain(own).collect()
}

/// `Sizes::stretch`: the arrows on the chain of limits that holds the back end of a segment that far behind its front end.
fn stretch(links: &[Reach], sizes: &Sizes) -> Vec<Vec<usize>> {
    let (count, limits) = (sizes.extra.len(), lengths(links, sizes));
    (0..count).map(|i| {
        let mut arrows: Vec<usize> = vec![];
        if sizes.extra[i] > 0 {
            let by = settle(2 * count, &limits, Some(count + i)).expect("it fits").1;
            let mut node = i;
            for _ in 0..=2 * count {
                let Some(limit) = by[node].map(|l| &limits[l]).filter(|_| node != count + i) else { break };
                if let Some(arrow) = limit.arrow.filter(|arrow| !arrows.contains(arrow)) {
                    arrows.push(arrow);
                }
                node = limit.a;
            }
        }
        arrows
    }).collect()
}

/// `Sizes::longer`. Only the arrows of `Sizes::stretch` can count.
fn longer(links: &[Reach], sizes: &Sizes) -> Vec<Vec<(usize, usize)>> {
    let (count, all) = (sizes.extra.len(), lengths(links, sizes));
    sizes.stretch.iter().enumerate().map(|(i, arrows)| arrows.iter().filter_map(|&arrow| {
        let rest: Vec<Limit> = all.iter().filter(|l| l.arrow != Some(arrow)).copied().collect();
        let needs = (-settle(2 * count, &rest, Some(count + i))?.0[i]).max(0.0) as usize;
        (needs < sizes.extra[i]).then(|| (arrow, sizes.extra[i] - needs))
    }).collect()).collect()
}

/// The lightest segments whose ends are far enough apart. Segment i weighs `base[i]`, and `bridge(i, n)` more if it is n blocks longer.
fn solve(links: &[Reach], base: &[f64], bridge: impl Fn(usize, usize) -> f64) -> Sizes {
    let count = base.len();
    let mut limits = limits(links, count);
    let ends = limits.len();
    limits.extend((0..count).flat_map(|i| [(i, count + i), (count + i, i)]).map(|(a, b)| Limit { a, b, w: 0.0, arrow: None }));
    // The longest that every segment can be with this load.
    let fits = |limits: &mut Vec<Limit>, load: f64, most: usize| {
        (0..count).all(|i| {
            let long = (0..=most).rev().find(|&n| base[i] + bridge(i, n) <= load + 1e-9);
            limits[ends + 2 * i].w = long.unwrap_or(0) as f64;
            long.is_some()
        }) && settle(2 * count, limits, None).is_some()
    };
    // Long enough segments always reach each other.
    let (mut most, mut load) = (20, base.iter().copied().fold(0.0, f64::max));
    while !fits(&mut limits, load, most) {
        let next = (0..count).flat_map(|i| (0..=most).map(move |n| (i, n))).map(|(i, n)| base[i] + bridge(i, n)).filter(|&one| one > load).min_by(f64::total_cmp);
        if let Some(next) = next { load = next } else { most *= 4 }
    }
    // Then make every segment as short as the others allow, the heaviest first.
    let mut extra = vec![0; count];
    let mut order: Vec<usize> = (0..count).collect();
    order.sort_by(|&a, &b| base[b].total_cmp(&base[a]));
    let reach = |limits: &[Limit], source| settle(2 * count, limits, source).expect("it fits");
    for i in order {
        let end = ends + 2 * i;
        if limits[end].w > 0.0 {
            limits[end].w = (-reach(&limits, Some(count + i)).0[i]).max(0.0);
        }
        extra[i] = limits[end].w as usize;
    }
    let at = reach(&limits, None).0;
    let loads = (0..count).map(|i| base[i] + bridge(i, extra[i])).collect();
    Sizes { loads, extra, stretch: vec![], longer: vec![], back: at[..count].to_vec(), front: at[count..].to_vec() }
}

/// An order of the segments that depends on the shape of the graph only, not on how it was numbered: the same graph gets the same estimate however
/// it was drawn. Nodes that still look the same when their neighbours, and theirs, are compared are told apart one by one. Returns the new
/// number of every segment and then of every dot.
fn shape(graph: &Graph) -> Vec<usize> {
    type Looks = Vec<(usize, Vec<(bool, bool, u32, usize)>)>;
    let size = graph.count + graph.dots.len();
    let mut near = vec![vec![]; size];
    let lines = graph.dots.iter().enumerate().flat_map(|(k, dot)| dot.iter().map(move |src| Edge { src, dst: graph.count + k, pull: false, moves: 0 }));
    for e in graph.arrows.iter().copied().chain(lines) {
        near[e.src].push((true, e.pull, e.moves, e.dst));
        near[e.dst].push((false, e.pull, e.moves, e.src));
    }
    let refine = |mut color: Vec<usize>| -> (Vec<usize>, Looks) {
        let mut kinds = color.iter().collect::<BTreeSet<_>>().len();
        loop {
            let mut looks: Looks = (0..size).map(|i| {
                let mut own: Vec<_> = near[i].iter().map(|&(out, pull, moves, j)| (out, pull, moves, color[j])).collect();
                own.sort_unstable();
                (color[i], own)
            }).collect();
            let ranks: BTreeMap<_, usize> = looks.iter().collect::<BTreeSet<_>>().into_iter().cloned().zip(0..).collect();
            color = looks.iter().map(|look| ranks[look]).collect();
            if ranks.len() == kinds || ranks.len() == size {
                looks.sort_unstable();
                return (color, looks);
            }
            kinds = ranks.len();
        }
    };
    let mut now = refine((0..size).map(|i| usize::from(i >= graph.count)).collect()).0;
    while let Some(color) = (0..size).find(|c| now.iter().filter(|own| *own == c).count() > 1) {
        let alone = |i: usize| refine(now.iter().enumerate().map(|(j, &c)| 2 * c + usize::from(c == color && j != i)).collect());
        now = (0..size).filter(|&i| now[i] == color).map(alone).min_by(|a, b| a.1.cmp(&b.1)).expect("two look the same").0;
    }
    now
}

/// Power or glue that some segment has to have, on segment z, with the glue to get there.
#[derive(Clone, Copy)]
struct Block {
    z: usize,
    power: f64,
    glue: f64,
}

impl Block {
    fn weight(&self) -> f64 {
        self.power + self.glue
    }
}

/// The segments that could have it.
type Extra = Vec<Block>;

/// What a graph needs, whatever its timing is.
struct Measure<'a> {
    graph: &'a Graph,
    /// In a short cycle a piston fires only once every few cycles, so it takes that many pistons.
    rounds: f64,
    /// Glue and redstone per segment.
    blocks: Vec<(f64, f64)>,
    brought: Vec<f64>,
    pushed: Vec<f64>,
    pulled: Vec<f64>,
}

impl<'a> Measure<'a> {
    fn new(graph: &'a Graph) -> Self {
        let (mut brought, mut pushed, mut pulled) = (vec![0.0; graph.count], vec![0.0; graph.count], vec![0.0; graph.count]);
        for e in &graph.arrows {
            let from = graph.bringers(e);
            from.iter().for_each(|src| brought[src] += graph.often(e) / from.count() as f64);
            (if e.pull { &mut pulled } else { &mut pushed })[e.dst] += f64::from(e.moves);
        }
        pushed.iter_mut().chain(&mut pulled).for_each(|n| *n /= f64::from(graph.over));
        let spare = f64::from(graph.cycle) - 2.0 * f64::from(graph.moves);
        let rounds = if spare >= 1.0 { (4.0 / spare).max(1.0).ceil() } else { 1.0 };
        let blocks = (0..graph.count).map(|i| {
            let from = graph.arrows.iter().filter(|e| e.dst == i && e.pull).count();
            Self::blocks(pushed[i] * rounds, pulled[i] * rounds, from as f64)
        }).collect();
        Measure { graph, rounds, blocks, brought, pushed, pulled }
    }

    /// Per segment those that it shares pistons with.
    fn partners(&self, timing: Option<&Schedule>) -> Vec<BTreeSet<usize>> {
        let mut partners = vec![BTreeSet::new(); self.graph.count];
        let pairs: Vec<(usize, usize)> = timing.map_or_else(
            || self.graph.arrows.iter().flat_map(|e| self.graph.bringers(e).iter().map(|src| (src, e.dst)).collect::<Vec<_>>()).collect(),
            |timing| timing.picks.iter().map(|pick| (pick.who[1], pick.victim())).collect(),
        );
        for (src, dst) in pairs {
            partners[src].insert(dst);
            partners[dst].insert(src);
        }
        partners
    }

    /// Glue and redstone of a segment that so many pistons push and pull, the latter from so many segments.
    fn blocks(p: f64, q: f64, from: f64) -> (f64, f64) {
        // The pushers stand in a row with redstone of the segment between them, so one block serves two. A sticky piston takes the other side of
        // the same glue. (Above 6 pushes a grid is lighter.) A single pusher and sticky pistons can get their power from any segment.
        let (redstone, mut glue) = (if p > 1.0 { (p / 2.0).ceil() } else { 0.0 }, (2.0 * p - 1.0).max(q).max(1.0));
        // Pulls cost more glue than their own block where they meet other work: beside a row of pushers the row needs a side arm, each further
        // segment that pulls does it from another place, and with more than two pulls the sticky pistons are in each other's way.
        if from > 0.0 {
            glue += f64::from(u8::from(p > 1.0) + u8::from(q > 2.0)) + from - 1.0;
        }
        (glue, redstone)
    }

    /// Does each piston of this arrow need a power block somewhere else?
    fn alone(&self, e: &Edge) -> bool {
        e.pull || self.pushed[e.dst] * self.rounds == 1.0
    }

    /// Without a timing: a pushed segment sits a step ahead of the one that brought the piston, a pulled one as far behind. Arrows from
    /// dots say nothing then. Also the arrows on loops whose steps do not add up to whole blocks.
    fn places(&self) -> (Vec<Reach>, Vec<usize>) {
        let (count, step) = (self.graph.count, 1.0 + 4.0 * f64::from(self.graph.moves) / f64::from(self.graph.cycle));
        let arrows: Vec<(usize, &Edge)> = self.graph.arrows.iter().enumerate().filter(|one| one.1.src < count).collect();
        let wrap = |value: f64| value.rem_euclid(1.0);
        let signed = |e: &Edge| if e.pull { -step } else { step };
        // Where each segment is within a block, and the arrow that says so.
        let (mut part, mut up, mut depth) = (vec![None; count], vec![None; count], vec![0; count]);
        for root in 0..count {
            if part[root].is_some() {
                continue;
            }
            part[root] = Some(0.0);
            let mut queue = vec![root];
            let mut next = 0;
            while let Some(&from) = queue.get(next) {
                next += 1;
                for (i, &(_, e)) in arrows.iter().enumerate() {
                    for (a, to, ahead) in [(e.src, e.dst, signed(e)), (e.dst, e.src, -signed(e))] {
                        if a == from && part[to].is_none() {
                            part[to] = Some(wrap(part[from].unwrap_or(0.0) + ahead));
                            (up[to], depth[to]) = (Some((from, i)), depth[from] + 1);
                            queue.push(to);
                        }
                    }
                }
            }
        }
        let part: Vec<f64> = part.into_iter().map(|p| p.unwrap_or(0.0)).collect();
        let loose: Vec<bool> = arrows.iter().map(|&(_, e)| {
            let gap = wrap(part[e.src] + signed(e) - part[e.dst]);
            gap.min(1.0 - gap) > 1e-6
        }).collect();
        let mut open = BTreeSet::new();
        for &(arrow, e) in arrows.iter().zip(&loose).filter(|one| *one.1).map(|one| one.0) {
            open.insert(arrow);
            let (mut a, mut b) = (e.src, e.dst);
            while a != b {
                if depth[a] < depth[b] {
                    std::mem::swap(&mut a, &mut b);
                }
                let Some((next, arrow)) = up[a] else { break };
                open.insert(arrows[arrow].0);
                a = next;
            }
        }
        let links = arrows.iter().zip(&loose).map(|(&(arrow, e), &loose)| Reach {
            arrow, src: e.src, dst: e.dst, pull: e.pull, ahead: signed(e) - part[e.dst] + part[e.src], slack: if loose { 0.5 } else { 1e-6 }, count: 1,
        }).collect();
        (links, open.into_iter().collect())
    }

    /// The same from a timing, exactly.
    fn reaches(timing: &Schedule) -> Vec<Reach> {
        let mut links: Vec<Reach> = vec![];
        for pick in &timing.picks {
            let (dst, mut count) = (pick.victim(), 1);
            for near in &pick.way.glue {
                let src = pick.who[near.segment];
                // More glue of the victim is right beside the piston: that is close enough anyway.
                if src == dst {
                    continue;
                }
                let ahead = f64::from(pick.way.ahead(*near, timing.fired(pick), &timing.words[dst], &timing.words[src]));
                match links.iter_mut().find(|l| (l.arrow, l.src, l.ahead) == (pick.arrow, src, ahead)) {
                    Some(link) => link.count += count,
                    None => links.push(Reach { arrow: pick.arrow, src, dst, pull: pick.pull, ahead, slack: 0.0, count }),
                }
                count = 0;
            }
        }
        links
    }

    /// How heavy the segments are, for a timing if there is one.
    fn weigh(&self, timing: Option<&Schedule>) -> (Sizes, Vec<Parts>, Vec<usize>) {
        let count = self.graph.count;
        let (links, open) = timing.map_or_else(|| self.places(), |timing| (Self::reaches(timing), vec![]));
        let carried = timing.map_or_else(|| self.brought.iter().map(|n| n.max(f64::from(self.graph.moves) - 1.0)).collect(), super::schedule::Schedule::carried);
        let turns = timing.map_or(vec![], Schedule::turns);
        let hold = timing.map_or(vec![0.0; count], |timing| Self::beside(timing, &turns, &links));
        // One that shoves makes several moves, and some are made without one, so then there are fewer pistons than moves.
        let blocks = timing.map_or_else(|| self.blocks.clone(), |timing| (0..count).map(|i| {
            let mine = |pull| timing.picks.iter().filter(move |pick| pick.victim() == i && pick.pull == pull && !pick.way.bump);
            let from: BTreeSet<usize> = mine(true).map(|pick| pick.who[1]).collect();
            let pistons = |pull| mine(pull).count() as f64 * self.rounds;
            Self::blocks(pistons(false), pistons(true), from.len() as f64)
        }).collect());
        let mut parts: Vec<Parts> = (0..count).map(|i| Parts { glue: blocks[i].0 + hold[i], redstone: blocks[i].1, pistons: carried[i], power: 0.0 }).collect();
        let base: Vec<f64> = parts.iter().map(|part| part.glue + part.redstone + part.pistons).collect();
        // One block further is one block, with room around it. More takes a bridge with places to hold the pistons at the far end, or just the
        // length if that is more. Glue that holds a pusher is part of the bridge.
        let held: Vec<f64> = (0..count).map(|i| self.graph.arrows.iter().filter(|e| self.graph.bringers(e).has(i)).map(|e| self.graph.often(e)).min_by(f64::total_cmp).unwrap_or(0.0) * self.rounds).collect();
        let mut sizes = solve(&links, &base, |i, n| if n < 2 { n as f64 } else { ((held[i] / 2.0).ceil() + 2.0).max(n as f64) - f64::from(u8::from(hold[i] > 0.0)) });
        if let Some(timing) = timing {
            self.apart(&links, &mut sizes, &mut parts);
            // Pushers stand around power of the segment that they push, if that can fire them.
            for (i, part) in parts.iter_mut().enumerate().filter(|(_, part)| part.redstone > 0.0) {
                let now = (timing.picks.iter().filter(|pick| pick.victim() == i && timing.own(pick)).count() as f64 * self.rounds / 2.0).ceil();
                sizes.loads[i] += now - part.redstone;
                part.redstone = now;
            }
        }
        let trains = timing.map_or(vec![], Schedule::trains);
        self.extras(timing, &turns, &trains, &mut sizes, &mut parts);
        let alone = sizes.loads.clone();
        for train in &trains {
            let first = &mut sizes.loads[train.all[0]];
            *first = first.max(train.load(&alone).ceil());
        }
        (sizes, parts, open)
    }

    /// Glue that pistons need beside the row, per segment.
    fn beside(timing: &Schedule, same: &[usize], links: &[Reach]) -> Vec<f64> {
        let mut hold = vec![0.0; timing.words.len()];
        // Each pusher needs what all ways of those that it takes turns with need together.
        let mut most = vec![[0; 2]; same.len()];
        for (pick, &group) in timing.picks.iter().zip(same) {
            most[group] = [0, 1].map(|k| most[group][k].max(pick.way.blocks(k)));
        }
        for (pick, &group) in timing.picks.iter().zip(same) {
            let powers = |z: usize| pick.sources.iter().any(|s| s.z == z);
            let (dst, src) = (pick.victim(), pick.who[1]);
            // More cells of the source in a row (two pistons can share those), or cells of the victim beside it.
            hold[src] += 0.5 * (most[group][1] as f64 - 1.0).max(0.0);
            hold[dst] += most[group][0] as f64;
            // A pusher that its victim cannot power stands apart from the row around the redstone of that: glue on both sides, and more if the
            // power comes from the source too.
            if pick.pusher() && !powers(dst) {
                hold[src] += 1.0;
                hold[dst] += if powers(src) { 2.0 } else { 1.0 };
            }
            // Another segment that carries a piston for a while needs glue beside it, and a block to get there.
            for (k, &z) in pick.who.iter().enumerate().skip(2) {
                if pick.way.blocks(k) > 0 {
                    hold[z] += 1.0 + pick.way.blocks(k) as f64;
                }
            }
        }
        // Pistons of one arrow that act at different distances cannot stand at the same block of the victim.
        let own: Vec<&Reach> = links.iter().filter(|l| l.count > 0).collect();
        for (i, l) in own.iter().enumerate() {
            if own[..i].iter().any(|o| (o.src, o.dst, o.pull) == (l.src, l.dst, l.pull)) {
                hold[l.dst] += 1.0;
            }
        }
        hold.into_iter().map(f64::ceil).collect()
    }

    /// A pusher stands right behind the glue it pushes, a puller right in front of the glue it pulls. So a pull that is behind every push cannot be
    /// on the same block, nor in the same row: it needs a block of its own. One for all pulls of a link, whose pistons stand side by side.
    fn apart(&self, links: &[Reach], sizes: &mut Sizes, parts: &mut [Parts]) {
        let mut push = vec![f64::INFINITY; self.graph.count];
        for l in links.iter().filter(|l| !l.pull && l.count > 0) {
            push[l.dst] = push[l.dst].min(sizes.back[l.dst].max(sizes.back[l.src] + l.ahead));
        }
        for l in links.iter().filter(|l| l.pull && l.count > 0 && push[l.dst] < f64::INFINITY) {
            if sizes.front[l.dst].min(sizes.front[l.src] + l.ahead) < push[l.dst] {
                sizes.loads[l.dst] += 1.0;
                parts[l.dst].glue += 1.0;
            }
        }
    }

    /// What else has to be on some segment, whichever that is: power for the other pushers and all sticky pistons, and tentacles.
    fn extras(&self, timing: Option<&Schedule>, turns: &[usize], trains: &[Train], sizes: &mut Sizes, parts: &mut [Parts]) {
        let mut extras: Vec<Extra> = self.power(timing, turns, trains, sizes);
        // Each further partner of a segment needs a tentacle of glue, each 1 longer than the last (2, 3, 4, ...). The segment or one of its partners
        // grows it.
        extras.extend(self.partners(timing).iter().enumerate().flat_map(|(i, all)| (FREE..all.len()).map(move |k| {
            std::iter::once(&i).chain(all).map(|&z| Block { z, power: 0.0, glue: (k - FREE + 2) as f64 }).collect()
        })));
        // Those with the fewest places first, each where it is lightest then, and after that better places for them while there are any.
        let mut order: Vec<(usize, f64, Extra)> = extras.into_iter().map(|extra| {
            let places: Bits = extra.iter().map(|block| block.z).collect();
            (places.count(), extra.iter().map(Block::weight).fold(f64::INFINITY, f64::min), extra)
        }).collect();
        order.sort_by(|a, b| a.0.cmp(&b.0).then(b.1.total_cmp(&a.1)));
        let extras: Vec<Extra> = order.into_iter().map(|one| one.2).collect();
        let lightest = |loads: &[f64], extra: &Extra| *extra.iter().min_by(|a, b| (Train::felt(trains, loads, a.z) + a.weight()).total_cmp(&(Train::felt(trains, loads, b.z) + b.weight()))).expect("it has a place");
        let mut at: Vec<Block> = extras.iter().map(|extra| {
            let block = lightest(&sizes.loads, extra);
            sizes.loads[block.z] += block.weight();
            block
        }).collect();
        loop {
            let mut better = false;
            for (extra, own) in extras.iter().zip(&mut at) {
                let before = Train::felt(trains, &sizes.loads, own.z);
                sizes.loads[own.z] -= own.weight();
                let new = lightest(&sizes.loads, extra);
                if Train::felt(trains, &sizes.loads, new.z) + new.weight() < before - 1e-6 {
                    (*own, better) = (new, true);
                }
                sizes.loads[own.z] += own.weight();
            }
            if !better {
                break;
            }
        }
        for block in at {
            parts[block.z].power += block.power;
            parts[block.z].glue += block.glue;
        }
    }

    /// The power blocks for those pistons, and where each of them can be.
    fn power(&self, timing: Option<&Schedule>, turns: &[usize], trains: &[Train], sizes: &Sizes) -> Vec<Extra> {
        /// A place for a power block: how much glue its segment needs to get there, and where the pistons beside it can stand.
        #[derive(Clone, Copy)]
        struct Place {
            z: usize,
            observer: bool,
            through: usize,
            far: f64,
            low: f64,
            high: f64,
        }
        let rounds = self.rounds as usize;
        // Per piston its places, and what it has in common with those that can share its power: they fire at the same tick, or take turns.
        let mut needs: Vec<(Vec<Place>, [usize; 2])> = match timing {
            None => self.graph.arrows.iter().filter(|e| self.alone(e)).flat_map(|e| {
                let anywhere = (0..self.graph.count).map(|z| Place { z, observer: false, through: z, far: 0.0, low: 0.0, high: 0.0 }).collect();
                vec![(anywhere, [0, 0]); e.moves.div_ceil(self.graph.over) as usize * rounds]
            }).collect(),
            // A power block sits beside the piston when that fires. If its segment does not reach to within a block of there, it needs glue: at most
            // `BRIDGE`, as flyers that are built find a shorter way. An observer faces glue beside the piston: glue that is there anyway, if it is of one of
            // the two segments of the arrow, and else that is there half of the time.
            Some(timing) => timing.picks.iter().zip(turns).filter(|(pick, _)| !timing.own(pick) && !pick.sources.is_empty()).flat_map(|(pick, turn)| {
                let (start, dst) = (timing.fired(pick), pick.victim());
                let piston = timing.words[dst].made(start) - pick.way.contact;
                let places = pick.sources.iter().map(|s| {
                    let at = f64::from(piston - timing.words[s.z].made(start));
                    let (low, high) = (at + sizes.back[dst], at + sizes.front[dst]);
                    let facing = if (s.observer || s.through != s.z) && s.through != pick.who[1] && s.through != dst { 0.5 } else { 0.0 };
                    let far = facing + (sizes.back[s.z] - high - 1.0).max(low - sizes.front[s.z] - 1.0).clamp(0.0, BRIDGE);
                    Place { z: s.z, observer: s.observer, through: s.through, far, low: low - f64::from(u8::from(!pick.pull)), high: high + f64::from(u8::from(pick.pull)) }
                }).collect();
                vec![(places, [start as usize % timing.period() as usize, *turn]); rounds]
            }).collect(),
        };
        needs.sort_by_key(|one| one.0.len());
        // Each power block, its pistons, and all places that do for those. A piston can be a block further from it: few segments are as short as they
        // could be.
        let mut there: Vec<(Place, Vec<[usize; 2]>, Vec<Place>)> = vec![];
        let mut loads = sizes.loads.clone();
        for (list, when) in needs {
            let meet = |one: &Place| {
                let by = list.iter().find(|p| (p.z, p.observer, p.through) == (one.z, one.observer, one.through) && p.low <= one.high + 1.0 && p.high >= one.low - 1.0)?;
                Some(Place { low: one.low.max(by.low), high: one.high.min(by.high), ..*one })
            };
            let alike = |other: &[usize; 2]| other[0] == when[0] || other[1] == when[1];
            if let Some((one, both)) = there.iter_mut().filter(|one| one.1.len() < SHARE && one.1.iter().all(alike)).find_map(|one| meet(&one.0).map(|both| (one, both))) {
                (one.0, one.2) = (both, one.2.iter().filter_map(meet).collect());
                one.1.push(when);
                continue;
            }
            // Else a new one on the lightest segment that can.
            let weight = |p: &Place| Train::felt(trains, &loads, p.z) + 1.0 + p.far;
            let best = *list.iter().min_by(|a, b| weight(a).total_cmp(&weight(b))).expect("it has a source");
            loads[best.z] += 1.0 + best.far;
            there.push((best, vec![when], list));
        }
        there.into_iter().map(|(_, _, places)| places.into_iter().map(|p| Block { z: p.z, power: 1.0, glue: p.far }).collect()).collect()
    }

    fn estimate(&self, wish: &Wish) -> Estimate {
        let Graph { count, ref arrows, moves, cycle, over, .. } = *self.graph;
        let every = over == 1; // each arrow does the same in every cycle
        let list: Vec<Arrow> = arrows.iter().enumerate().flat_map(|(of, e)| {
            let from = self.graph.bringers(e);
            from.iter().map(|src| Arrow { src, dst: e.dst, pull: e.pull, moves: e.moves as usize, of, sure: from.count() == 1 }).collect::<Vec<_>>()
        }).collect();
        let alone: f64 = arrows.iter().filter(|e| self.alone(e)).map(|e| self.graph.often(e) * self.rounds).sum();
        let of = |timing: &Schedule| {
            if !timing.starts() {
                return (f64::INFINITY, f64::INFINITY);
            }
            let (sizes, parts, _) = self.weigh(Some(timing));
            (sizes.pl(), self.graph.expected(&sizes.loads, &parts, &strain(&Self::reaches(timing), count, arrows.len())))
        };
        let weigh = Weigh { blocks: self.blocks.iter().map(|b| b.0 + b.1).collect(), power: if self.graph.finished() { (alone / SHARE as f64).ceil() } else { 0.0 }, of: &of };
        // One that shoves or fires again makes many moves, so then this is all that is certain.
        let shoving = Weigh { blocks: (0..count).map(|i| Self::blocks(self.pushed[i].min(1.0), self.pulled[i] * self.rounds, f64::from(u8::from(self.pulled[i] > 0.0))).0).collect(), power: 0.0, of: &of };
        let task = Task { count, arrows: &list, moves: moves as usize, c: cycle as i32, avoid: &wish.avoid, prefer: &wish.prefer, only: wish.only };
        let mut timing = Err(Failed { reason: Reason::Input, complete: false, cut: every });
        let (mut words, mut certain) = (WORDS, true);
        let find = |kinds, words, below, much| schedule(task, Limits { steps: much * wish.steps.unwrap_or(STEPS), kinds, words, below }, if kinds.shoves || kinds.again { &shoving } else { &weigh });
        while let Err(Failed { cut: true, .. }) = timing {
            // Unusual pistons, and then unusual words, only if it does not work without. With given words there are few ways, so there all pistons count at once.
            let usual = Kinds { heading: self.graph.heading, ..Kinds::default() };
            let odd = Kinds { glue: true, odd: true, ..usual };
            let again = Kinds { again: true, ..odd };
            let others = [1, usize::MAX].map(|others| Kinds { others, ..again });
            for (kinds, much) in [(usual, 1), (Kinds { glue: true, ..usual }, 1), (odd, 1), (again, 1), (others[0], 4), (others[1], 1)].into_iter().skip(if wish.only { 3 } else { 0 }) {
                timing = find(kinds, words, f64::INFINITY, much);
                let (Ok(Schedule { complete, .. }) | Err(Failed { complete, .. })) = &mut timing;
                *complete &= certain;
                certain = *complete;
                if wish.have || !matches!(timing, Err(Failed { reason: Reason::Timing | Reason::Power, .. })) {
                    break;
                }
            }
            if wish.have {
                break;
            }
            words *= 4;
        }
        // Is it lighter with pistons that shove?
        if every {
            let best = timing.as_ref().map_or(f64::INFINITY, |timing| of(timing).0);
            let all = Kinds { glue: true, odd: true, again: true, shoves: true, heading: self.graph.heading, ..Kinds::default() };
            let shoves = find(all, WORDS, best, 1);
            if shoves.is_ok() {
                timing = shoves;
            } else if timing.is_err() {
                // Nothing worked: all kinds together have the last word.
                timing = find(Kinds { others: usize::MAX, ..all }, words, best, 1);
            }
        }
        let other = timing.as_ref().ok().filter(|_| every && wish.both).and_then(|timing| find(Kinds { glue: true, odd: true, others: 1, heading: self.graph.heading, ..Kinds::default() }, WORDS, of(timing).0, 1).ok());
        // A piston that has no power in one way may have it in one that is not tried: when more than one other segment carries it, or when those that take
        // turns do not all do the same.
        if let Err(Failed { reason: Reason::Power, complete, .. }) = &mut timing {
            *complete = false;
        }
        let (mut sizes, parts, open) = self.weigh(timing.as_ref().ok());
        let links = timing.as_ref().map_or_else(|_| self.places().0, Self::reaches);
        sizes.stretch = stretch(&links, &sizes);
        sizes.longer = longer(&links, &sizes);
        Estimate { sizes, parts, strain: strain(&links, count, arrows.len()), open, timing, other }
    }
}

impl Schedule {
    /// What the builder starts from. Pistons that fire once in several cycles: those together are one long cycle.
    fn timing(&self, graph: &Graph) -> Timing {
        let mut arrows: BTreeMap<_, Option<usize>> = BTreeMap::new();
        for e in &graph.arrows {
            *arrows.entry((e.dst, e.src, e.pull)).or_default().get_or_insert(0) += self.rounds as usize * e.moves as usize;
        }
        let words = self.words.iter().map(|w| Track::new(self.period(), (0..self.period()).filter(|&t| w.goes(t)).map(|t| t as usize).collect())).collect();
        Timing { c: self.period(), heading: graph.heading, words, dots: graph.dots.clone(), arrows, extra: BTreeMap::new(), given: BTreeSet::new(), fixed: BTreeSet::new(), without: Without::default() }
    }
    /// The cycle of a piston.
    fn period(&self) -> i32 {
        self.words[0].c * self.rounds
    }
    /// The tick at which it fires, in the second period: the one before is when it was brought.
    fn fired(&self, pick: &Pick) -> i32 {
        (pick.t - pick.way.lead).rem_euclid(self.period()) + self.period()
    }
    /// Is this a pusher in the row around power of its victim?
    fn own(&self, pick: &Pick) -> bool {
        pick.pusher() && pick.sources.iter().any(|s| self.at_home(pick, s)) && self.rounds as usize * self.picks.iter().filter(|p| p.pusher() && p.victim() == pick.victim()).count() > 1
    }
    /// Is this redstone of the segment that it pushes?
    fn at_home(&self, pick: &Pick, source: &Source) -> bool {
        source.z == pick.victim() && source.through == source.z && !source.observer
    }
    /// Per piston a number that it shares with those that it takes turns with: pushers that have power at the same time fire in any order.
    fn turns(&self) -> Vec<usize> {
        let mut same: Vec<usize> = (0..self.picks.len()).collect();
        for (i, pick) in self.picks.iter().enumerate() {
            // In the row around power of their victim they have that.
            let own = pick.sources.iter().find(|s| self.at_home(pick, s) && self.own(pick));
            let Some(source) = own.or(pick.sources.iter().min_by_key(|s| s.races.len())) else { continue };
            for other in source.races.iter().filter_map(|&t| self.picks.iter().position(|one| one.victim() == pick.victim() && one.fires_for(t, self.words[0].c))) {
                let (old, new) = (same[other], same[i]);
                same.iter_mut().filter(|group| **group == old).for_each(|group| *group = new);
            }
        }
        same
    }
    /// The pistons that each segment moves along, per tick. Of one that can go in several ways a part, but one of a pair counts in full: it is decided anew in every cycle what it does.
    fn riding(&self) -> Vec<Vec<f64>> {
        let c = self.words[0].c as usize;
        let mut out = vec![vec![0.0; c]; self.words.len()];
        for pick in &self.picks {
            let all = pick.way.rides.len() as f64;
            for (k, &z) in pick.who.iter().enumerate() {
                let ever = pick.way.rides.iter().fold(Bits::default(), |ever, rides| ever.or(&rides[k]));
                for t in ever.iter() {
                    let often = pick.way.rides.iter().filter(|rides| rides[k].has(t)).count() as f64;
                    out[z][(pick.t as usize + t) % c] += if pick.way.pair.is_some() { often.min(1.0) } else { often / all };
                }
            }
        }
        out
    }
    /// The most pistons that each segment moves along at once.
    pub fn carried(&self) -> Vec<f64> {
        self.riding().into_iter().map(|own| (own.into_iter().fold(0.0, f64::max) - 1e-6).ceil()).collect()
    }
    /// Per tick who takes whom along: with pistons that shove, or without one.
    fn along(&self) -> BTreeMap<usize, Vec<(usize, usize)>> {
        let mut pairs: BTreeMap<usize, Vec<(usize, usize)>> = BTreeMap::new();
        for p in &self.picks {
            for u in p.way.shoves.iter().chain(p.way.bump.then_some(0)) {
                pairs.entry((p.t as usize + u) % self.words[0].c as usize).or_default().push((p.who[1], p.victim()));
            }
        }
        pairs
    }
    /// Does a piston start every move? Segments that only take each other along stand still.
    fn starts(&self) -> bool {
        self.along().into_values().all(|mut pairs| {
            let taken: BTreeSet<usize> = pairs.iter().map(|pair| pair.1).collect();
            let mut moved: BTreeSet<usize> = pairs.iter().map(|pair| pair.0).filter(|s| !taken.contains(s)).collect();
            while let Some(k) = pairs.iter().position(|pair| moved.contains(&pair.0)) {
                moved.insert(pairs.swap_remove(k).1);
            }
            pairs.is_empty()
        })
    }
    /// What moves a segment moves those along with it that it shoves or bumps at the same tick.
    fn trains(&self) -> Vec<Train> {
        let along = self.along();
        if along.is_empty() {
            return vec![];
        }
        let (riding, most, mut trains) = (self.riding(), self.carried(), vec![]);
        for (tick, pairs) in along {
            for &(first, _) in &pairs {
                let mut all = vec![first];
                let mut next = 0;
                while let Some(&x) = all.get(next) {
                    next += 1;
                    for &(_, y) in pairs.iter().filter(|pair| pair.0 == x) {
                        if !all.contains(&y) { all.push(y); }
                    }
                }
                let more = all.iter().map(|&z| riding[z][tick] - most[z]).sum();
                trains.push(Train { all, more });
            }
        }
        trains
    }
}

/// Segments that go at the same tick as one of them takes the others along without pistons: the first has to move them all.
struct Train {
    all: Vec<usize>,
    /// What they weigh together, more than the sum of their loads: fewer pistons may go along at that tick than at others.
    more: f64,
}

impl Train {
    fn load(&self, loads: &[f64]) -> f64 {
        self.all.iter().map(|&z| loads[z]).sum::<f64>() + self.more
    }
    /// How heavy a segment is for who has to move it. A block more on this one is a block more for all of these.
    fn felt(trains: &[Train], loads: &[f64], z: usize) -> f64 {
        trains.iter().filter(|train| train.all.contains(&z)).map(|train| train.load(loads)).fold(loads[z], f64::max)
    }
}

/// What a graph needs, with the lightest timing that was found for it.
pub fn estimate(graph: &Graph, wish: &Wish) -> Estimate {
    // In a timing every piston fires once per cycle. With time for more the same shorter cycle a few times over may be lighter, or the only one that works.
    let same = graph.repeats().and_then(|times| Some(lightest(&graph.shorter(times), &wish.shorter(graph, times)?).again(times))).filter(|same| same.timing.is_ok());
    let easy = same.or_else(|| by_parts(graph, wish));
    let any = lightest(graph, &Wish { have: easy.is_some(), ..wish.clone() });
    easy.filter(|easy| any.timing.is_err() || easy.sizes.pl() < any.sizes.pl()).unwrap_or(any)
}

/// Each part that no arrow connects with the others gets its own timing. That can be easier than one for all, but it leaves out what they can do for each other. None if there is only one part, or one has no timing alone: a segment of another part may
/// carry what it lacks. With timings to avoid it is not clear which part was the trouble.
fn by_parts(graph: &Graph, wish: &Wish) -> Option<Estimate> {
    let links = graph.arrows.iter().flat_map(|e| graph.bringers(e).iter().map(|src| (e.dst, src)).collect::<Vec<_>>());
    let parts = timing::connected(graph.count, links);
    if parts.len() < 2 || !wish.avoid.is_empty() {
        return None;
    }
    let mut all: Option<Estimate> = None;
    let (mut nodes, mut arrows) = (vec![], vec![]); // the old numbers, part after part
    for part in parts {
        let to = |s: usize| part.iter().position(|&own| own == s);
        let own: Vec<usize> = (0..graph.arrows.len()).filter(|&a| to(graph.arrows[a].dst).is_some()).collect();
        let dots: Vec<usize> = (0..graph.dots.len()).filter(|&k| graph.dots[k].iter().all(|s| to(s).is_some())).collect();
        let source = |s: usize| to(s).or_else(|| dots.iter().position(|&k| k + graph.count == s).map(|k| k + part.len()));
        let alone = Graph {
            count: part.len(),
            arrows: own.iter().map(|&a| graph.arrows[a]).map(|e| Some(Edge { src: source(e.src)?, dst: to(e.dst)?, ..e })).collect::<Option<_>>()?,
            dots: dots.iter().map(|&k| graph.dots[k].iter().filter_map(to).collect()).collect(),
            ..*graph
        };
        let got = estimate(&alone, &Wish { prefer: part.iter().map(|&s| wish.prefer.get(s).cloned().flatten()).collect(), avoid: vec![], ..*wish });
        got.timing.as_ref().ok()?;
        all = Some(match all { None => got, Some(before) => before.beside(got, nodes.len(), arrows.len())? });
        nodes.extend(part);
        arrows.extend(own);
    }
    let mut place = vec![0; graph.count];
    nodes.iter().enumerate().for_each(|(new, &old)| place[old] = new);
    all.map(|all| all.named(&place, &nodes, &arrows))
}

impl Wish {
    /// The same for a cycle that is so many times as short. None if it asks for words that are not the same each time.
    fn shorter(&self, graph: &Graph, times: u32) -> Option<Wish> {
        let c = (graph.cycle / times) as usize;
        let short = |word: &Bits| -> Option<Bits> {
            let all: Bits = word.iter().filter(|&t| t < c).collect();
            (all.iter().flat_map(|t| (0..times as usize).map(move |k| t + k * c)).collect::<Bits>() == *word).then_some(all)
        };
        let prefer: Vec<Option<Bits>> = self.prefer.iter().map(|word| word.as_ref().and_then(short)).collect();
        (!self.only || prefer.iter().zip(&self.prefer).all(|(new, old)| new.is_some() == old.is_some()))
            .then(|| Wish { avoid: self.avoid.iter().filter_map(|words| words.iter().map(short).collect()).collect(), prefer, ..*self })
    }
}

impl Estimate {
    /// The same with a cycle of so many of its cycles.
    fn again(mut self, times: u32) -> Self {
        for Schedule { words, picks, .. } in self.timing.iter_mut().chain(&mut self.other) {
            let c = words[0].c;
            let later = |t: i32| (0..times as i32).map(move |k| t + k * c);
            *words = words.iter().map(|w| Track::new(c * times as i32, (0..c).filter(|&t| w.goes(t)).flat_map(later).map(|t| t as usize).collect())).collect();
            *picks = picks.iter().flat_map(|pick| later(pick.t).map(|t| Pick { t, ..pick.clone() })).collect();
        }
        self
    }

    /// With another part of the same graph, whose segments and arrows get the next numbers. None if the two cannot have one timing.
    fn beside(mut self, other: Estimate, count: usize, arrows: usize) -> Option<Self> {
        let second = other.other.is_some() || self.other.is_some();
        let both = |one: &Schedule, two: &Schedule| (one.rounds == two.rounds).then(|| Schedule {
            words: one.words.iter().chain(&two.words).cloned().collect(),
            rounds: one.rounds,
            picks: one.picks.iter().cloned().chain(two.picks.iter().map(|p| Pick {
                arrow: p.arrow + arrows,
                who: p.who.iter().map(|z| z + count).collect(),
                sources: p.sources.iter().map(|s| Source { z: s.z + count, through: s.through + count, ..s.clone() }).collect(),
                ..p.clone()
            })).collect(),
            complete: one.complete && two.complete,
        });
        let (one, two) = (self.timing.ok()?, other.timing.ok()?);
        self.other = if second { both(self.other.as_ref().unwrap_or(&one), other.other.as_ref().unwrap_or(&two)) } else { None };
        self.timing = Ok(both(&one, &two)?);
        let (sizes, more) = (&mut self.sizes, other.sizes);
        sizes.loads.extend(more.loads);
        sizes.extra.extend(more.extra);
        sizes.stretch.extend(more.stretch.into_iter().map(|list| list.into_iter().map(|a| a + arrows).collect::<Vec<_>>()));
        sizes.longer.extend(more.longer.into_iter().map(|list| list.into_iter().map(|(a, n)| (a + arrows, n)).collect::<Vec<_>>()));
        sizes.back.extend(more.back);
        sizes.front.extend(more.front);
        self.parts.extend(other.parts);
        self.strain.extend(other.strain);
        self.open.extend(other.open.into_iter().map(|a| a + arrows));
        Some(self)
    }

    /// The same with other numbers. `place`: per new segment the number that it has here, `node`: the other way around, `from`: per arrow here its new number.
    fn named(self, place: &[usize], node: &[usize], from: &[usize]) -> Self {
        fn back<T: Clone>(place: &[usize], list: &[T]) -> Vec<T> {
            place.iter().map(|&i| list[i].clone()).collect()
        }
        let own = |t: Schedule| Schedule {
            words: back(place, &t.words),
            picks: t.picks.into_iter().map(|p| Pick {
                arrow: from[p.arrow],
                who: p.who.into_iter().map(|z| node[z]).collect(),
                sources: p.sources.into_iter().map(|s| Source { z: node[s.z], through: node[s.through], ..s }).collect(),
                ..p
            }).collect(),
            ..t
        };
        Estimate {
            sizes: Sizes {
                loads: back(place, &self.sizes.loads),
                extra: back(place, &self.sizes.extra),
                stretch: back(place, &self.sizes.stretch).into_iter().map(|list| list.into_iter().map(|a| from[a]).collect()).collect(),
                longer: back(place, &self.sizes.longer).into_iter().map(|list| list.into_iter().map(|(a, n)| (from[a], n)).collect()).collect(),
                back: back(place, &self.sizes.back),
                front: back(place, &self.sizes.front),
            },
            parts: back(place, &self.parts),
            strain: (0..from.len()).map(|old| self.strain[from.iter().position(|&a| a == old).expect("each arrow has a new number")]).collect(),
            open: self.open.into_iter().map(|a| from[a]).collect(),
            timing: self.timing.map(own),
            other: self.other.map(own),
        }
    }
}

fn lightest(graph: &Graph, wish: &Wish) -> Estimate {
    let place = shape(graph);
    // Per new number the old one: of the nodes, and of the arrows.
    let mut node = vec![0; place.len()];
    place.iter().enumerate().for_each(|(i, &to)| node[to] = i);
    let mut from: Vec<usize> = (0..graph.arrows.len()).collect();
    from.sort_by_key(|&i| (place[graph.arrows[i].src], place[graph.arrows[i].dst], graph.arrows[i].pull));
    let arrows = from.iter().map(|&i| graph.arrows[i]).map(|e| Edge { src: place[e.src], dst: place[e.dst], ..e }).collect();
    let (place, node, new) = (&place[..graph.count], &node[..graph.count], &node[graph.count..]);
    let dots = new.iter().map(|&k| graph.dots[k - graph.count].iter().map(|src| place[src]).collect()).collect();
    let wish = Wish {
        steps: wish.steps,
        avoid: wish.avoid.iter().filter(|words| words.len() == graph.count).map(|words| node.iter().map(|&i| words[i].clone()).collect()).collect(),
        prefer: node.iter().map(|&i| wish.prefer.get(i).cloned().flatten()).collect(),
        ..*wish
    };
    Measure::new(&Graph { arrows, dots, ..*graph }).estimate(&wish).named(place, node, &from)
}

impl Graph {
    /// How many times over its cycle can be the same shorter one, if a piston has time to fire in each of those: out for two ticks, in for two, and two for every move.
    fn repeats(&self) -> Option<u32> {
        (2..=self.moves).rev().find(|times| self.over == 1 && [self.moves, self.cycle].iter().chain(self.arrows.iter().map(|e| &e.moves)).all(|n| n % times == 0) && self.cycle / times >= 4 + 2 * self.moves / times)
    }
    fn shorter(&self, times: u32) -> Graph {
        Graph { moves: self.moves / times, cycle: self.cycle / times, arrows: self.arrows.iter().map(|e| Edge { moves: e.moves / times, ..*e }).collect(), ..self.clone() }
    }

    /// Do its arrows make all moves of every segment?
    fn finished(&self) -> bool {
        (0..self.count).all(|i| self.arrows.iter().filter(|e| e.dst == i).map(|e| e.moves).sum::<u32>() == self.moves * self.over)
    }

    /// How often an arrow acts per cycle.
    fn often(&self, arrow: &Edge) -> f64 {
        f64::from(arrow.moves) / f64::from(self.over)
    }

    /// The strain of all arrows at every segment.
    fn torn(&self, strain: &[f64]) -> Vec<f64> {
        let mut own = vec![0.0; self.count];
        for (e, strain) in self.arrows.iter().zip(strain) {
            let from = self.bringers(e);
            own[e.dst] += strain;
            from.iter().for_each(|src| own[src] += strain / from.count() as f64);
        }
        own
    }

    /// See `Estimate::expected`.
    fn expected(&self, loads: &[f64], parts: &[Parts], strain: &[f64]) -> f64 {
        let weights = loads.iter().zip(parts).zip(self.torn(strain)).map(|((load, part), torn)| load + 0.5 * part.power - part.redstone + 0.5 * torn.sqrt());
        weights.map(f64::exp2).sum::<f64>().log2() - 2.2
    }

    /// The segments that may bring the pistons of an arrow.
    fn bringers(&self, arrow: &Edge) -> Bits {
        timing::bringers(self.count, &self.dots, arrow.src)
    }

    /// Reads a graph, and what is wished for: a line "graph COUNT MOVES CYCLE [OVER]", a line "arrow DST push SRC MOVES" per arrow (its moves in OVER cycles, usually 1), "dot 0 2" for a dot
    /// with lines from segments 0 and 2, and maybe "up" for a flyer that goes up, "steps N", "avoid WORD..." (more than once), "both" (see `Wish`), and "prefer WORD..." for words to try first or
    /// "words WORD..." for the only ones, with a dash for a segment without one.
    pub fn read(text: &str) -> Result<(Self, Wish), String> {
        let (mut graph, mut wish) = (Graph::default(), Wish::default());
        for line in text.lines() {
            let part: Vec<&str> = line.split_ascii_whitespace().collect();
            let bad = || format!("bad line: {line}");
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<u32>().ok()).ok_or_else(bad);
            let words = || part[1..].iter().map(|w| (*w != "-").then(|| word(w)));
            match part.first().copied() {
                None => {}
                Some("graph") => {
                    (graph.count, graph.moves, graph.cycle) = (number(1)? as usize, number(2)?, number(3)?);
                    graph.over = if part.len() > 4 { number(4)?.max(1) } else { 1 };
                }
                Some("arrow") => graph.arrows.push(Edge { dst: number(1)? as usize, pull: part[2] == "pull", src: number(3)? as usize, moves: number(4)? }),
                Some("dot") => graph.dots.push(timing::dot(&part[1..]).ok_or_else(bad)?),
                Some("steps") => wish.steps = Some(number(1)? as usize),
                Some("avoid") => wish.avoid.push(words().collect::<Option<_>>().ok_or_else(bad)?),
                Some("both") => wish.both = true,
                Some("up") => graph.heading = Heading::Up,
                Some(first @ ("prefer" | "words")) => (wish.prefer, wish.only) = (words().collect(), first == "words"),
                _ => return Err(bad()),
            }
        }
        if graph.count == 0 || !timing::fits(graph.count, &graph.dots, graph.arrows.iter().map(|e| (e.dst, e.src))) {
            return Err("the arrows and segments do not fit together".into());
        }
        Ok((graph, wish))
    }
}

/// A list for JSON.
fn list<T>(of: &[T], each: impl Fn(&T) -> String) -> String {
    format!("[{}]", of.iter().map(each).collect::<Vec<_>>().join(","))
}

impl Estimate {
    /// The push limit that a usual build gets, with a fraction: also to tell which of several graphs gets the lightest flyer. It says how heavy the heavy
    /// segments are, all of them and not only the heaviest. A block more on a segment makes it count twice as much, so light segments hardly do, and a
    /// longer ladder is no disadvantage. Heavier than their load says are segments that pistons pull apart, and power for pistons elsewhere gets in the way. Redstone
    /// for their own pushers weighs nothing, as long builds find better places than `Measure::blocks` thinks. The numbers come from real builds at many timings:
    /// `tools/judge_estimate.py`.
    pub fn expected(&self, graph: &Graph) -> f64 {
        graph.expected(&self.sizes.loads, &self.parts, &self.strain)
    }

    /// For the page and the tools: {pl, expected, loads, extra, stretch, longer, parts: [{glue, redstone, pistons, power}], open, timing}, where `timing` is
    /// {words, rounds, complete, fires: [arrow, tick] for every piston, text: what `Timing::read` reads} or {reason, complete}.
    pub fn json(&self, graph: &Graph) -> String {
        let number = |n: &f64| n.to_string();
        let parts = list(&self.parts, |p| format!(r#"{{"glue":{},"redstone":{},"pistons":{},"power":{}}}"#, p.glue, p.redstone, p.pistons, p.power));
        let text = |timing: &Schedule| timing.timing(graph).write().replace('\n', "\\n");
        let timing = match &self.timing {
            Ok(timing) => format!(
                r#"{{"words":{},"rounds":{},"complete":{},"fires":{},"text":"{}","other":{}}}"#,
                list(&timing.words, |w: &Track| format!("\"{}\"", (0..w.c).map(|t| if w.goes(t) { '1' } else { '0' }).collect::<String>())),
                timing.rounds, timing.complete, list(&timing.picks, |p| format!("[{},{}]", p.arrow, p.t)), text(timing),
                self.other.as_ref().map_or("null".into(), |other| format!("\"{}\"", text(other))),
            ),
            Err(failed) => format!(r#"{{"reason":"{}","complete":{}}}"#, match failed.reason {
                Reason::Input => "input",
                Reason::Moves => "moves",
                Reason::Timing => "timing",
                Reason::Power => "power",
            }, failed.complete),
        };
        format!(
            r#"{{"pl":{},"expected":{:.3},"loads":{},"extra":{},"stretch":{},"longer":{},"strain":{},"parts":{parts},"open":{},"timing":{timing}}}"#,
            self.sizes.pl(), self.expected(graph), list(&self.sizes.loads, number), list(&self.sizes.extra, usize::to_string),
            list(&self.sizes.stretch, |arrows| list(arrows, usize::to_string)),
            list(&self.sizes.longer, |arrows| list(arrows, |(arrow, n)| format!("[{arrow},{n}]"))), list(&self.strain, |s| format!("{s:.2}")), list(&self.open, usize::to_string),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Arrows as text: "0>1 2" for segment 0 that pushes 1 twice, "0<1 2" for pulls.
    fn graph(count: usize, arrows: &str, moves: u32, cycle: u32) -> Graph {
        let arrows = arrows.split(", ").map(|arrow| {
            let (ends, moves) = arrow.split_once(' ').unwrap_or((arrow, "1"));
            let (src, dst) = ends.split_once(['>', '<']).unwrap();
            Edge { src: src.parse().unwrap(), dst: dst.parse().unwrap(), pull: ends.contains('<'), moves: moves.parse().unwrap() }
        }).collect();
        Graph { count, arrows, dots: vec![], moves, cycle, over: 1, heading: Heading::Sideways }
    }
    fn ring(count: usize, kind: char, moves: u32, cycle: u32) -> Graph {
        let arrows: Vec<String> = (0..count).map(|i| format!("{i}{kind}{} {moves}", (i + 1) % count)).collect();
        graph(count, &arrows.join(", "), moves, cycle)
    }
    /// A ladder gives every piston the distance that it wants, a ring of pushes cannot; and how it is numbered does not matter.
    #[test]
    fn rings_are_pulled_apart() {
        let strain = |graph: &Graph| estimate(graph, &Wish::default()).strain.iter().sum::<f64>();
        assert!(strain(&graph(3, "0>1 3, 1>2 3, 1<0 3", 3, 10)) < 3.0);
        assert!(strain(&ring(6, '>', 3, 10)) > 3.0);
        let same = [graph(3, "0>1 3, 1>2 3, 2>0 3", 3, 10), graph(3, "2>1 3, 1>0 3, 0>2 3", 3, 10)].map(|g| estimate(&g, &Wish::default()).expected(&g));
        assert!((same[0] - same[1]).abs() < 1e-6);
    }

    /// Segment 4 moves with 0, which pushes it without a piston and carries its weight then. Built, this graph gets PL13 with short and long builds.
    #[test]
    fn a_segment_that_another_one_just_pushes_along_weighs_on_that() {
        let words = |first: &str| format!("graph 5 2 8\narrow 1 push 0 2\narrow 2 push 1 2\narrow 3 push 2 2\narrow 0 push 3 2\narrow 4 push 0 2\n{first} 10100000 00101000 00001010 10000010 10100000");
        let (graph, wish) = Graph::read(&words("words")).unwrap();
        let got = estimate(&graph, &wish);
        let timing = got.timing.unwrap();
        let bumps: Vec<&Pick> = timing.picks.iter().filter(|pick| pick.way.bump).collect();
        assert!(bumps.len() == 1 && bumps[0].who == [4, 0] && bumps[0].way.shoves.count() == 1 && bumps[0].sources.is_empty());
        assert!(got.sizes.loads[4] < 5.0 && got.sizes.loads[0] > got.sizes.loads[1] && (11.0..=14.0).contains(&got.sizes.pl()), "{:?}", got.sizes.loads);
        // Words that are only tried first may give way to better ones.
        let (graph, wish) = Graph::read(&words("prefer")).unwrap();
        assert!(estimate(&graph, &wish).sizes.pl() < got.sizes.pl());
    }

    /// Segment 3 pushes 14 along without a piston. What is on 14 weighs on 3 too, so power for others has to go elsewhere (it said 21). Long builds of this graph get PL16.
    #[test]
    fn a_segment_that_is_pushed_along_is_no_place_for_power() {
        let (graph, wish) = Graph::read("graph 15 4 13\narrow 0 pull 8 1\narrow 0 push 1 3\narrow 1 pull 0 2\narrow 1 push 7 2\narrow 2 pull 1 1\narrow 2 pull 7 2\narrow 2 pull 9 1\narrow 3 push 5 4\narrow 4 pull 13 1\narrow 4 push 8 3\narrow 5 push 6 4\narrow 6 push 9 4\narrow 7 pull 1 1\narrow 7 pull 9 1\narrow 7 push 2 2\narrow 8 pull 4 1\narrow 8 push 0 3\narrow 9 pull 6 1\narrow 9 push 7 3\narrow 10 push 11 4\narrow 11 push 12 4\narrow 12 push 13 4\narrow 13 pull 12 1\narrow 13 push 4 3\narrow 14 push 3 4\nwords 1001000001010 1010100100000 0010000010101 1010100000010 0101010010000 0001010101000 0100000010101 0000101010010 0000010101001 1010101000000 0100000010101 1010101000000 0000010101010 0101000000101 1010100000010").unwrap();
        let got = estimate(&graph, &wish);
        assert!(got.sizes.loads[14] < 5.0 && got.sizes.pl() < 18.0, "{:?}", got.sizes.loads);
    }

    /// Two moves in a cycle of twelve ticks are the same as one in six: then one piston does both.
    #[test]
    fn a_cycle_can_be_a_shorter_one_a_few_times_over() {
        let pair = |moves| graph(2, &format!("0>1 {moves}, 0<1 {moves}").replace("0<1", "1<0"), moves, 6 * moves);
        let [one, two] = [1, 2].map(|moves| (pair(moves), estimate(&pair(moves), &Wish::default()))).map(|(graph, got)| (got.sizes.pl(), got.timing.unwrap().timing(&graph)));
        assert!(one.0 == two.0 && two.1.c == 12);
        assert!((0..12).all(|t| two.1.words[0].goes(t) == one.1.words[0].goes(t % 6)));
    }

    /// A pair and a ring, with their segments and arrows mixed up.
    #[test]
    fn every_part_gets_its_own_timing_and_keeps_its_numbers() {
        let both = graph(5, "0>2 1, 1>3 1, 2>4 1, 3<1 1, 4>0 1", 1, 6);
        let got = by_parts(&both, &Wish::default()).unwrap();
        let (pair, three) = (estimate(&graph(2, "0>1 1, 1<0 1", 1, 6), &Wish::default()), estimate(&ring(3, '>', 1, 6), &Wish::default()));
        assert!(got.sizes.loads[1].max(got.sizes.loads[3]) == pair.sizes.pl() && [0, 2, 4].map(|s| got.sizes.loads[s]).into_iter().fold(0.0, f64::max) == three.sizes.pl());
        let timing = got.timing.unwrap();
        assert!(timing.words.len() == 5 && timing.picks.len() == 5 && timing.picks.iter().all(|p| p.victim() == both.arrows[p.arrow].dst));
        assert!(by_parts(&ring(3, '>', 1, 6), &Wish::default()).is_none());
    }

    /// Ruben's graph of five: PL9 with ordinary pistons, PL8 if one piston shoves segment 0 along for its second move. Built it is PL8 as well.
    #[test]
    fn shoving_is_chosen_where_it_is_lighter() {
        let five = estimate(&graph(5, "1>0 2, 1>2 1, 2>3 2, 3<2 1, 3>4 2, 2<1 1, 0<1 1", 2, 8), &Wish::default());
        assert!(five.sizes.pl() == 8.0 && five.timing.unwrap().picks.iter().any(|pick| !pick.way.shoves.is_empty()));
    }

    #[test]
    fn another_timing_is_offered_only_if_asked_and_if_it_seems_lighter() {
        let four = graph(4, "1<0 1, 2<0 1, 0>1 1, 2>1 1, 3<2 1, 0>2 1, 1<3 1, 2>3 1", 2, 8);
        let [one, both] = [false, true].map(|both| estimate(&four, &Wish { both, ..Wish::default() }));
        assert!(one.other.is_none() && both.timing.as_ref().unwrap().words == one.timing.as_ref().unwrap().words);
        assert!(both.other.unwrap().words != one.timing.unwrap().words);
    }

    #[test]
    fn a_graph_with_a_pair_has_a_timing_only_if_it_goes_up() {
        // Two chains that share their back segment, which both pull: one pull is made by either of two pistons.
        let mut two = graph(8, "1<0 1, 2<0 1, 0>1 1, 0>2 1, 1>3 1, 3<1 1, 2>4 1, 4<2 1, 3>5 2, 4>6 2, 5<3 1, 6<4 1, 5>7 1, 6>7 1", 2, 8);
        let words = ["10100000", "00001010", "00001010", "10100000", "10100000", "00001010", "00001010", "10100000"];
        let wish = Wish { prefer: words.iter().map(|w| Some(word(w))).collect(), only: true, ..Wish::default() };
        assert!(estimate(&two, &wish).timing.is_err());
        two.heading = Heading::Up;
        let got = estimate(&two, &wish);
        let timing = got.timing.unwrap();
        let pair: Vec<&Pick> = timing.picks.iter().filter(|pick| pick.way.pair.is_some()).collect();
        assert!(got.sizes.pl() == 7.0 && pair.len() == 2 && pair.iter().all(|pick| pick.victim() == 0 && !pick.sources.is_empty()));
    }

    /// The push limit, if there is a timing.
    fn pl(graph: &Graph) -> Option<f64> {
        let got = estimate(graph, &Wish::default());
        got.timing.ok().map(|_| got.sizes.pl())
    }

    #[test]
    fn a_ring_of_pushes_works_without_shoving_only_with_the_right_number_of_segments() {
        let shoves = |graph: &Graph| estimate(graph, &Wish::default()).timing.ok().map(|timing| timing.picks.iter().any(|p| !p.way.shoves.is_empty()));
        let rings = |sizes: &[usize], moves: u32| sizes.iter().map(|&n| shoves(&ring(n, '>', moves, 2 * moves + 4))).collect::<Vec<_>>();
        assert_eq!(rings(&[2, 3, 4], 2), [Some(false), Some(true), Some(false)]);
        // The one of three only with a segment that takes another one along without a piston: built, PL30.
        assert_eq!(rings(&[3, 4, 5, 6], 3), [Some(true), Some(true), Some(false), Some(true)]);
        assert_eq!(rings(&[3, 4, 6], 4), [Some(false), Some(true), Some(false)]);
        assert_eq!([2, 4].map(|n| pl(&ring(n, '>', 2, 8))), [Some(9.0); 2]);
        // A pair that pushes and pulls each other: with 1 move per cycle (bank/pl3), and with 3 if it shoves.
        assert_eq!([graph(2, "0>1, 1<0", 1, 6), graph(2, "0>1 3, 1<0 3", 3, 10)].map(|graph| shoves(&graph)), [Some(false), Some(true)]);
    }

    #[test]
    fn the_numbers_of_the_segments_do_not_matter_and_unfinished_graphs_have_a_timing() {
        let sorted = |graph: &Graph| {
            let got = estimate(graph, &Wish::default());
            let mut loads = got.sizes.loads;
            loads.sort_by(f64::total_cmp);
            (loads, got.timing.unwrap().complete)
        };
        // The PL6 graph at 2.5 bps from tools/graph_search.py.
        let one = graph(5, "3<1, 0>1, 4<2, 0>2, 2>3, 2>4, 1>3, 1>4, 2<0, 1<0", 2, 8);
        let name = [4, 2, 0, 3, 1];
        let mut other = Graph { arrows: one.arrows.iter().rev().map(|e| Edge { src: name[e.src], dst: name[e.dst], ..*e }).collect(), ..one.clone() };
        let (loads, complete) = sorted(&one);
        assert!(loads[4] == 6.0 && complete && loads == sorted(&other).0);
        other.arrows.truncate(7);
        assert!(pl(&other).unwrap() <= 6.0);
    }

    #[test]
    fn an_arrow_makes_a_segment_so_much_longer() {
        let link = |arrow, src, dst, ahead| Reach { arrow, src, dst, pull: false, ahead, slack: 0.0, count: 1 };
        let of = |links: &[Reach], extra: usize, arrows: Vec<usize>| {
            longer(links, &Sizes { extra: vec![0, extra], stretch: vec![vec![], arrows], ..Sizes::default() })[1].clone()
        };
        // Segment 1 is reached by 0 at three places: without the furthest it only has to get to the one before, on either side.
        assert_eq!(of(&[link(0, 0, 1, 1.0), link(1, 0, 1, 2.0), link(2, 0, 1, 5.0)], 4, vec![0, 2]), [(0, 1), (2, 3)]);
        // Two that ask for the same: neither helps alone.
        assert_eq!(of(&[link(0, 0, 1, 1.0), link(1, 0, 1, 5.0), link(2, 0, 1, 5.0)], 4, vec![0, 1]), [(0, 4)]);
        // In a whole graph: only arrows that stretch it, and never more than it is long.
        let sizes = estimate(&graph(3, "2<0 3, 0>1 1, 0<1 2, 1<2 2, 0>2 1", 3, 14), &Wish::default()).sizes;
        assert!(sizes.longer.iter().any(|list| !list.is_empty()));
        assert!((0..3).all(|i| sizes.longer[i].iter().all(|&(arrow, n)| sizes.stretch[i].contains(&arrow) && (1..=sizes.extra[i]).contains(&n))));
    }

    #[test]
    fn every_move_has_its_piston_that_rides_for_all_its_moves() {
        let graph = ring(5, '>', 3, 10);
        let timing = estimate(&graph, &Wish::default()).timing.unwrap();
        assert_eq!((timing.rounds, timing.picks.len(), timing.carried()), (1, 15, vec![3.0; 5]));
        assert!(timing.picks.iter().all(|p| timing.words[p.victim()].goes(p.t) && p.way.courses.iter().all(|moves| moves.count() == 3) && !p.sources.is_empty()));
        // Pistons that touch two segments that move at once ride with both.
        assert_eq!(estimate(&ring(3, '<', 4, 12), &Wish::default()).timing.unwrap().carried(), [6.0; 3]);
        // Those that fire once in two cycles make one long cycle for the builder.
        let graph = ring(5, '>', 1, 5);
        let timing = estimate(&graph, &Wish::default()).timing.unwrap();
        let long = Timing::read(&timing.timing(&graph).write()).unwrap();
        assert!(timing.rounds == 2 && long.c == 10 && long.arrows[&(1, 0, false)] == Some(2) && long.words.iter().all(|w| (0..5).all(|t| w.goes(t) == w.goes(t + 5))));
        // One that cannot be built is left out for another one.
        let words = |timing: &Schedule| timing.words.iter().map(|w| w.moves.clone()).collect::<Vec<_>>();
        let graph = super::tests::graph(3, "2<0 3, 0>1 1, 0<1 2, 1<2 2, 0>2 1", 3, 14);
        let first = words(&estimate(&graph, &Wish::default()).timing.unwrap());
        assert_ne!(words(&estimate(&graph, &Wish { avoid: vec![first.clone()], ..Wish::default() }).timing.unwrap()), first);
    }

    #[test]
    fn in_a_short_cycle_every_piston_needs_power() {
        // Two sticky pistons take turns to make each move, and at best two share a power block.
        let got = estimate(&ring(4, '<', 1, 4), &Wish::default());
        assert_eq!((got.timing.unwrap().rounds, got.parts.iter().map(|part| part.power).sum::<f64>()), (2, 4.0));
        // It was built at PL9: bank/pl9/pulling_loop4.
        assert_eq!(got.sizes.pl(), 8.0);
    }

    #[test]
    fn pistons_are_carried_by_others_or_stay_out_where_it_does_not_work_without() {
        let words = ["00100010", "10001000", "10100000"].map(|w| Some(w.char_indices().filter(|one| one.1 == '1').map(|one| one.0).collect()));
        let wish = Wish { prefer: words.to_vec(), only: true, ..Wish::default() };
        let timing = estimate(&graph(3, "1>0 2, 0>1, 2>1, 0>2 2", 2, 8), &wish).timing.unwrap();
        let pick = timing.picks.iter().find(|p| p.way.blocks(2) > 0).unwrap();
        assert!(pick.who.iter().zip(&pick.way.rides[0]).all(|(&z, ticks)| ticks.iter().all(|t| timing.words[z].goes(pick.t + t as i32))));
        let timing = estimate(&graph(3, "1>0, 0<1, 0<2", 1, 7), &Wish::default()).timing.unwrap();
        let pick = timing.picks.iter().find(|p| p.way.hold > 0).unwrap();
        let start = timing.fired(pick);
        // All that time its power stands still.
        assert!(pick.sources.iter().all(|s| timing.words[s.z].made(start + 1 + pick.way.hold) == timing.words[s.z].made(start)));
    }

    #[test]
    fn it_knows_pistons_that_shove_and_those_that_go_along_by_chance() {
        // The fledger, built at PL9.
        let got = estimate(&graph(4, "1<0, 2<0, 0>1 2, 1>2 2, 2>3 2", 2, 8), &Wish::default());
        assert!(got.sizes.pl() == 9.0 && got.timing.unwrap().picks.iter().any(|p| !p.way.shoves.is_empty()));
        // mv4: each move is made by one of four pistons that take turns.
        let timing = estimate(&ring(3, '>', 1, 3), &Wish::default()).timing.unwrap();
        assert!(timing.rounds == 4 && timing.picks.iter().all(|p| p.way.courses.len() > 1));
    }

    #[test]
    fn a_piston_can_fire_twice_and_get_its_power_through_another_segment() {
        let timing = |text: &str| { let (graph, wish) = Graph::read(text).unwrap(); estimate(&graph, &wish).timing.unwrap() };
        // Built: PL24. At 5 moves in 18 ticks there is time for two shots.
        let twice = timing("graph 7 5 18\narrow 0 pull 1 1\narrow 0 push 5 4\narrow 1 push 0 1\narrow 1 pull 2 1\narrow 1 push 3 1\narrow 1 pull 3 2\narrow 2 push 1 4\narrow 2 pull 4 1\narrow 3 pull 2 1\narrow 3 push 5 4\narrow 4 pull 2 1\narrow 4 push 3 2\narrow 4 pull 3 2\narrow 5 push 6 4\narrow 5 pull 6 1\narrow 6 push 3 2\narrow 6 pull 3 2\narrow 6 pull 5 1\nwords 001010100000101000 101000001010100000 000010101000001010 001010000010101000 101000001010100000 000010101000001010 101000001010100000");
        assert!(twice.picks.iter().any(|pick| !pick.way.later.is_empty()) && twice.picks.len() < 7 * 5);
        // At 3 in 13 some pistons only have power for a moment, when an observer faces glue of another segment beside them.
        let through = timing("graph 6 3 13\narrow 0 pull 1 1\narrow 0 pull 3 1\narrow 0 pull 4 1\narrow 1 pull 3 1\narrow 1 push 0 2\narrow 2 pull 4 1\narrow 2 push 1 2\narrow 3 pull 5 1\narrow 3 push 1 2\narrow 4 push 2 3\narrow 5 push 3 3\nwords 0101010000000 0100000001010 0001010010000 0001000100100 1010000000100 0100100000001");
        assert!(through.picks.iter().any(|pick| pick.sources.iter().all(|source| source.through != source.z)));
    }

    #[test]
    fn parts_of_moves_have_no_timing() {
        let reason = |text: &str| estimate(&Graph::read(text).unwrap().0, &Wish::default()).timing.map_err(|failed| failed.reason);
        assert!(reason("graph 4 2 8\narrow 1 push 0 1\narrow 1 pull 2 1\narrow 0 push 1 2\narrow 2 push 1 2\narrow 3 push 2 2").is_ok());
        let halves = reason("graph 4 2 8 2\narrow 1 push 0 3\narrow 1 pull 2 1\narrow 0 push 1 4\narrow 2 push 1 4\narrow 3 push 2 4");
        assert!(halves.is_err_and(|reason| reason == Reason::Input));
    }

    #[test]
    fn three_thirds_are_a_whole_move() {
        let back = "arrow 1 push 0 3\narrow 2 push 0 3\narrow 3 push 0 3";
        let power = |text: &str| estimate(&Graph::read(text).unwrap().0, &Wish::default()).parts.iter().map(|part| part.power).sum::<f64>();
        let thirds = power(&format!("graph 4 1 6 3\narrow 0 push 1 1\narrow 0 push 2 1\narrow 0 push 3 1\n{back}"));
        let halves = power("graph 3 1 6 2\narrow 0 push 1 1\narrow 0 push 2 1\narrow 1 push 0 2\narrow 2 push 0 2");
        assert!(halves > 0.0 && thirds >= halves);
    }

    #[test]
    fn a_segment_that_takes_another_one_along_makes_more_graphs_possible() {
        // Built: PL24.
        let got = estimate(&graph(3, "1>0, 2>0, 2>1, 0<1, 1>2 2", 2, 6), &Wish::default());
        assert!(got.timing.unwrap().picks.iter().any(|pick| pick.way.bump));
    }

    #[test]
    fn it_only_says_that_no_timing_works_if_that_is_certain() {
        let failed = estimate(&graph(2, "0>1, 0<1 2, 1>0 2, 1<0", 3, 8), &Wish::default()).timing.unwrap_err();
        assert_eq!((failed.reason, failed.complete), (Reason::Power, false));
    }

    #[test]
    fn any_segment_with_a_line_to_a_dot_may_bring_its_pistons() {
        // Segment 2 gets its moves from 0 or 1, whichever comes by: like the first arrow alone, or lighter.
        let read = |text: &str| Graph::read(text).map(|read| read.0);
        let one = read("graph 4 2 8\narrow 1 push 0 2\narrow 0 push 1 2\narrow 3 push 2 2\narrow 2 push 4 2\ndot 0 1").unwrap();
        let got = estimate(&one, &Wish::default()).timing.unwrap();
        assert!(got.picks.iter().filter(|p| p.victim() == 2).all(|p| p.arrow == 3 && [0, 1].contains(&p.who[1])));
        // The builder takes it, as text too, and one of them alone will do as well.
        let timing = got.timing(&one);
        assert!(timing.arrows[&(2, 4, false)] == Some(2) && Timing::read(&timing.write()).is_ok_and(|back| back == timing));
        let plan = super::super::plan::Plan::new(&timing).unwrap();
        let sources: BTreeSet<usize> = plan.spots.iter().zip(&plan.world.pistons).filter(|one| one.1.victim == 2).map(|one| one.0.source).collect();
        assert!(!sources.is_empty() && sources.is_subset(&[0, 1].into()));
        // No segment can bring its own pistons, and a dot has lines from segments that are there.
        assert!(["dot 0 2", "dot", "dot 0 9"].iter().all(|dot| read(&format!("graph 3 2 8\narrow 2 push 3 2\n{dot}")).is_err()));
        assert!(read("graph 3 2 8\narrow 2 push 3 2").is_err());
    }

    #[test]
    fn where_there_are_too_many_words_the_search_starts_again_in_another_order() {
        // 40/13 bps with 14 segments, read from a flyer with PL19. The first pass alone stops at 23.
        let arrows = "2>0 4, 2>1 2, 2<1 1, 4<1 1, 0<2 1, 8<2 1, 9>2 2, 4>3 3, 5<3 1, 1>4 3, 3<4 1, 3>5 4, 8>6 4, 4>7 4, 7>8 4, 7<9 1, 8<9 1, 11<9 1, 12<9 1, 12>10 4, 9>11 3, 12<11 1, 11>12 4, 6>13 4";
        let got = estimate(&graph(14, arrows, 4, 13), &Wish::default());
        assert!(got.sizes.pl() <= 20.0 && !got.timing.unwrap().complete);
    }
}
