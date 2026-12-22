//! Estimates the push limit that a carry graph needs, from the graph alone: no block positions. How the rules were found and how well they fit the
//! bank: `flyers/WIP/experiments/pl_from_graph_20261214/NOTES.md`.
use super::bits::Bits;
use super::physics::Track;
use super::schedule::{schedule, Arrow, Failed, Limits, Pick, Reason, Schedule, Task, Weigh, STEPS};
use super::timing::{word, Timing, Without};
use super::ways::Unusual;
use std::collections::{BTreeMap, BTreeSet, HashMap};

/// So many words are tried at first.
const WORDS: usize = 400;
/// A segment meets so many partners for free.
const FREE: usize = 3;
/// Pistons per power block, at best (the lightest builds of 21 of 22 graphs).
const SHARE: usize = 2;

/// Segment `src` pushes or pulls `dst` so many times per cycle. A part of a move: not in every cycle.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Edge {
    pub src: usize,
    pub dst: usize,
    pub pull: bool,
    pub moves: f64,
}

/// A graph in which every segment moves so many times in a cycle of so many rt. Segments that get fewer moves are unfinished.
#[derive(Clone, Debug, Default)]
pub struct Graph {
    pub count: usize,
    pub arrows: Vec<Edge>,
    pub moves: f64,
    pub cycle: f64,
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
    /// Arrows on loops that do not add up to whole blocks.
    pub open: Vec<usize>,
    pub timing: Result<Schedule, Failed>,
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

/// What the arrows ask of the ends: segment i has its back end at node i and its front end at node `count` + i.
fn limits(links: &[Reach], count: usize) -> Vec<Limit> {
    let limit = |a, b, w, arrow| Limit { a, b, w, arrow: Some(arrow) };
    links.iter().flat_map(|l| [
        limit(count + l.src, l.dst, (l.ahead + l.slack).floor(), l.arrow),
        limit(count + l.dst, l.src, (l.slack - l.ahead).floor(), l.arrow),
    ]).collect()
}

/// `Sizes::longer`. Only the arrows of `Sizes::stretch` can count.
fn longer(links: &[Reach], sizes: &Sizes) -> Vec<Vec<(usize, usize)>> {
    let count = sizes.extra.len();
    let mut all = limits(links, count);
    all.extend(sizes.extra.iter().enumerate().flat_map(|(i, &n)| [(i, count + i, n as f64), (count + i, i, 0.0)]).map(|(a, b, w)| Limit { a, b, w, arrow: None }));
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
    let mut most = 20;
    loop {
        let mut loads: Vec<f64> = (0..count).flat_map(|i| (0..=most).map(move |n| (i, n))).map(|(i, n)| base[i] + bridge(i, n)).collect();
        loads.sort_by(f64::total_cmp);
        loads.dedup();
        let (mut low, mut high) = (0, loads.len() - 1);
        while low < high {
            let middle = usize::midpoint(low, high);
            if fits(&mut limits, loads[middle], most) { high = middle } else { low = middle + 1 }
        }
        if fits(&mut limits, loads[low], most) {
            break;
        }
        most *= 4;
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
    // What makes a segment long: the arrows on the chain of limits that holds its back end that far behind its front end.
    let stretch = (0..count).map(|i| {
        let mut arrows: Vec<usize> = vec![];
        if extra[i] > 0 {
            let by = reach(&limits, Some(count + i)).1;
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
    }).collect();
    let loads = (0..count).map(|i| base[i] + bridge(i, extra[i])).collect();
    Sizes { loads, extra, stretch, longer: vec![], back: at[..count].to_vec(), front: at[count..].to_vec() }
}

/// An order of the segments that depends on the shape of the graph only, not on how it was numbered: the same graph gets the same estimate however
/// it was drawn. Segments that still look the same when their neighbours, and theirs, are compared are told apart one by one. Returns the new
/// number of every segment.
fn shape(graph: &Graph) -> Vec<usize> {
    type Looks = Vec<(usize, Vec<(bool, bool, u64, usize)>)>;
    let mut near = vec![vec![]; graph.count];
    for e in &graph.arrows {
        near[e.src].push((true, e.pull, e.moves.to_bits(), e.dst));
        near[e.dst].push((false, e.pull, e.moves.to_bits(), e.src));
    }
    let refine = |mut color: Vec<usize>| -> (Vec<usize>, Looks) {
        let mut kinds = color.iter().collect::<BTreeSet<_>>().len();
        loop {
            let mut looks: Looks = (0..graph.count).map(|i| {
                let mut own: Vec<_> = near[i].iter().map(|&(out, pull, moves, j)| (out, pull, moves, color[j])).collect();
                own.sort_unstable();
                (color[i], own)
            }).collect();
            let ranks: BTreeMap<_, usize> = looks.iter().collect::<BTreeSet<_>>().into_iter().cloned().zip(0..).collect();
            color = looks.iter().map(|look| ranks[look]).collect();
            if ranks.len() == kinds || ranks.len() == graph.count {
                looks.sort_unstable();
                return (color, looks);
            }
            kinds = ranks.len();
        }
    };
    let mut now = refine(vec![0; graph.count]).0;
    while let Some(color) = (0..graph.count).find(|c| now.iter().filter(|own| *own == c).count() > 1) {
        let alone = |i: usize| refine(now.iter().enumerate().map(|(j, &c)| 2 * c + usize::from(c == color && j != i)).collect());
        now = (0..graph.count).filter(|&i| now[i] == color).map(alone).min_by(|a, b| a.1.cmp(&b.1)).expect("two look the same").0;
    }
    now
}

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
    partners: Vec<BTreeSet<usize>>,
}

impl<'a> Measure<'a> {
    fn new(graph: &'a Graph) -> Self {
        let sums = |of: &dyn Fn(&Edge) -> Option<usize>| {
            let mut out = vec![0.0; graph.count];
            graph.arrows.iter().for_each(|e| if let Some(i) = of(e) { out[i] += e.moves });
            out
        };
        let (brought, pushed, pulled) = (sums(&|e| Some(e.src)), sums(&|e| (!e.pull).then_some(e.dst)), sums(&|e| e.pull.then_some(e.dst)));
        let spare = graph.cycle - 2.0 * graph.moves;
        let rounds = if spare >= 1.0 { (4.0 / spare).max(1.0).ceil() } else { 1.0 };
        let blocks = (0..graph.count).map(|i| {
            // The pushers stand in a row with redstone of the segment between them, so one block serves two. A sticky piston takes the other side of
            // the same glue. (Above 6 pushes a grid is lighter.) A single pusher and sticky pistons can get their power from any segment.
            let (p, q) = (pushed[i] * rounds, pulled[i] * rounds);
            let (redstone, mut glue) = (if p > 1.0 { (p / 2.0).ceil() } else { 0.0 }, (2.0 * p - 1.0).max(q));
            // Pulls cost more glue than their own block where they meet other work: beside a row of pushers the row needs a side arm, each further
            // segment that pulls does it from another place, and with more than two pulls the sticky pistons are in each other's way.
            let from = graph.arrows.iter().filter(|e| e.dst == i && e.pull).count();
            if from > 0 {
                glue += f64::from(u8::from(pushed[i] > 1.0) + u8::from(pulled[i] > 2.0)) + (from - 1) as f64;
            }
            (glue, redstone)
        }).collect();
        let mut partners = vec![BTreeSet::new(); graph.count];
        for e in graph.arrows.iter().filter(|e| e.src != e.dst) {
            partners[e.src].insert(e.dst);
            partners[e.dst].insert(e.src);
        }
        Measure { graph, rounds, blocks, brought, pushed, pulled, partners }
    }

    /// Does each piston of this arrow need a power block somewhere else?
    fn alone(&self, e: &Edge) -> bool {
        e.pull || self.pushed[e.dst] * self.rounds == 1.0
    }

    /// Without a timing: a pushed segment sits a step ahead of the one that brought the piston, a pulled one as far behind. Also the arrows on loops
    /// whose steps do not add up to whole blocks.
    fn places(&self) -> (Vec<Reach>, Vec<usize>) {
        let (count, arrows, step) = (self.graph.count, &self.graph.arrows, 1.0 + 4.0 * self.graph.moves / self.graph.cycle);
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
                for (i, e) in arrows.iter().enumerate() {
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
        let loose: Vec<bool> = arrows.iter().map(|e| {
            let gap = wrap(part[e.src] + signed(e) - part[e.dst]);
            gap.min(1.0 - gap) > 1e-6
        }).collect();
        let mut open = BTreeSet::new();
        for (i, e) in arrows.iter().enumerate().filter(|(i, _)| loose[*i]) {
            open.insert(i);
            let (mut a, mut b) = (e.src, e.dst);
            while a != b {
                if depth[a] < depth[b] {
                    std::mem::swap(&mut a, &mut b);
                }
                let Some((next, arrow)) = up[a] else { break };
                open.insert(arrow);
                a = next;
            }
        }
        let links = arrows.iter().enumerate().map(|(arrow, e)| Reach {
            arrow, src: e.src, dst: e.dst, pull: e.pull, ahead: signed(e) - part[e.dst] + part[e.src], slack: if loose[arrow] { 0.5 } else { 1e-6 }, count: 1,
        }).collect();
        (links, open.into_iter().collect())
    }

    /// The same from a timing, exactly.
    fn reaches(timing: &Schedule) -> Vec<Reach> {
        let mut links: Vec<Reach> = vec![];
        let mut known = HashMap::new();
        for pick in &timing.picks {
            let ahead = |z: usize, ticks: &Bits| pick.way.ahead(timing.fired(pick), pick.pull, &timing.words[pick.y], (&timing.words[z], ticks), timing.period());
            let mut link = |src: usize, ahead: i32, key: (usize, i32, usize), count: usize| {
                let i = *known.entry(key).or_insert_with(|| {
                    links.push(Reach { arrow: pick.arrow, src, dst: pick.y, pull: pick.pull, ahead: f64::from(ahead), slack: 0.0, count: 0 });
                    links.len() - 1
                });
                links[i].count += count;
            };
            let src = timing.source(pick);
            let by_source = ahead(src, &pick.way.by_x);
            link(src, by_source, (pick.arrow, by_source, usize::MAX), 1);
            // Other segments that carry it must reach it too.
            for (z, ticks) in &pick.by {
                link(*z, ahead(*z, ticks), (pick.arrow, ahead(*z, ticks), *z), 0);
            }
        }
        links
    }

    /// How heavy the segments are, for a timing if there is one.
    fn weigh(&self, timing: Option<&Schedule>) -> (Sizes, Vec<Parts>, Vec<usize>) {
        let count = self.graph.count;
        let (links, open) = timing.map_or_else(|| self.places(), |timing| (Self::reaches(timing), vec![]));
        let carried = timing.map_or_else(|| self.brought.iter().map(|n| n.max(self.graph.moves - 1.0)).collect(), super::schedule::Schedule::carried);
        let hold = timing.map_or(vec![0.0; count], |timing| Self::beside(timing, &links));
        let mut parts: Vec<Parts> = (0..count).map(|i| Parts { glue: self.blocks[i].0 + hold[i], redstone: self.blocks[i].1, pistons: carried[i], power: 0.0 }).collect();
        let base: Vec<f64> = parts.iter().map(|part| part.glue + part.redstone + part.pistons).collect();
        // One block further is one block, with room around it. More takes a bridge with places to hold the pistons at the far end, or just the
        // length if that is more. Glue that holds a pusher is part of the bridge.
        let held: Vec<f64> = (0..count).map(|i| self.graph.arrows.iter().filter(|e| e.src == i).map(|e| e.moves).min_by(f64::total_cmp).unwrap_or(0.0) * self.rounds).collect();
        let mut sizes = solve(&links, &base, |i, n| if n < 2 { n as f64 } else { ((held[i] / 2.0).ceil() + 2.0).max(n as f64) - f64::from(u8::from(hold[i] > 0.0)) });
        if let Some(timing) = timing {
            self.apart(&links, &mut sizes, &mut parts);
            // Pushers stand around power of the segment that they push, if that can fire them.
            for (i, part) in parts.iter_mut().enumerate().filter(|(_, part)| part.redstone > 0.0) {
                let now = (timing.picks.iter().filter(|pick| pick.y == i && self.own(pick)).count() as f64 / 2.0).ceil();
                sizes.loads[i] += now - part.redstone;
                part.redstone = now;
            }
        }
        self.power(timing, &mut sizes, &mut parts);
        self.crowds(&mut sizes, &mut parts);
        (sizes, parts, open)
    }

    /// Glue that pistons need beside the row, per segment.
    fn beside(timing: &Schedule, links: &[Reach]) -> Vec<f64> {
        let mut hold = vec![0.0; timing.words.len()];
        // Pushers that have power at the same time fire in any order, so each of them needs what all their ways need together.
        let mut same: Vec<usize> = (0..timing.picks.len()).collect();
        for (i, pick) in timing.picks.iter().enumerate() {
            let Some(source) = pick.sources.iter().min_by_key(|s| s.races.len()) else { continue };
            for other in source.races.iter().filter_map(|&t| timing.picks.iter().position(|one| one.y == pick.y && one.t == t)) {
                let (old, new) = (same[other], same[i]);
                same.iter_mut().filter(|group| **group == old).for_each(|group| *group = new);
            }
        }
        for (i, pick) in timing.picks.iter().enumerate() {
            let src = timing.source(pick);
            let any = |what: &dyn Fn(&Pick) -> bool| timing.picks.iter().zip(&same).any(|(one, group)| *group == same[i] && what(one));
            let powers = |z: usize| pick.sources.iter().any(|s| s.z == z);
            // A second cell of the source in a row (two pistons can share it), or a cell of the victim beside it.
            if any(&|one| one.way.cells > 1) {
                hold[src] += 0.5;
            }
            if any(&|one| one.way.beside.is_some()) {
                hold[pick.y] += 1.0;
            }
            // A pusher that its victim cannot power stands apart from the row around the redstone of that: glue on both sides, and more if the
            // power comes from the source too.
            if !pick.pull && !powers(pick.y) {
                hold[src] += 1.0;
                hold[pick.y] += if powers(src) { 2.0 } else { 1.0 };
            }
            // Another segment that carries a piston for a while needs glue beside it, and a block to get there.
            pick.by.iter().for_each(|(z, _)| hold[*z] += 2.0);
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
    /// on the same block, nor in the same row: it needs a block of its own.
    fn apart(&self, links: &[Reach], sizes: &mut Sizes, parts: &mut [Parts]) {
        let mut push = vec![f64::INFINITY; self.graph.count];
        for l in links.iter().filter(|l| !l.pull && l.count > 0) {
            push[l.dst] = push[l.dst].min(sizes.back[l.dst].max(sizes.back[l.src] + l.ahead));
        }
        for l in links.iter().filter(|l| l.pull && l.count > 0 && push[l.dst] < f64::INFINITY) {
            if sizes.front[l.dst].min(sizes.front[l.src] + l.ahead) < push[l.dst] {
                sizes.loads[l.dst] += l.count as f64;
                parts[l.dst].glue += l.count as f64;
            }
        }
    }

    /// Is this a pusher in the row around power of its victim?
    fn own(&self, pick: &Pick) -> bool {
        !pick.pull && !self.alone(&self.graph.arrows[pick.arrow]) && pick.sources.iter().any(|s| s.z == pick.y && !s.observer)
    }

    /// The other pushers, and all sticky pistons, need power from elsewhere.
    fn power(&self, timing: Option<&Schedule>, sizes: &mut Sizes, parts: &mut [Parts]) {
        /// A place for a power block: how much glue its segment needs to get there, and where the pistons beside it can stand.
        #[derive(Clone, Copy)]
        struct Place {
            z: usize,
            observer: bool,
            far: f64,
            low: f64,
            high: f64,
        }
        let mut needs: Vec<Vec<Place>> = match timing {
            None => self.graph.arrows.iter().filter(|e| self.alone(e)).flat_map(|e| {
                let anywhere = (0..self.graph.count).map(|z| Place { z, observer: false, far: 0.0, low: 0.0, high: 0.0 }).collect();
                vec![anywhere; e.moves.ceil() as usize]
            }).collect(),
            // A power block sits beside the piston when that fires. If its segment does not reach to within a block of there, it needs that much more
            // glue. An observer faces glue beside the piston: glue that is there anyway, if it is of one of the two segments of the arrow.
            Some(timing) => timing.picks.iter().filter(|pick| !self.own(pick)).map(|pick| {
                let (start, src, dst) = (timing.fired(pick), timing.source(pick), pick.y);
                let piston = pick.way.stands(start, pick.pull, &timing.words[dst]);
                pick.sources.iter().map(|s| {
                    let at = f64::from(piston - timing.words[s.z].made(start));
                    let (low, high) = (at + sizes.back[dst], at + sizes.front[dst]);
                    let facing = f64::from(u8::from(s.observer && s.z != src && s.z != dst));
                    let far = facing + (sizes.back[s.z] - high - 1.0).max(low - sizes.front[s.z] - 1.0).max(0.0);
                    Place { z: s.z, observer: s.observer, far, low: low - f64::from(u8::from(!pick.pull)), high: high + f64::from(u8::from(pick.pull)) }
                }).collect()
            }).filter(|list: &Vec<Place>| !list.is_empty()).collect(),
        };
        needs.sort_by_key(Vec::len);
        // The power blocks with how many pistons they can still fire. A piston can be a block further from them: few segments are as short as they
        // could be.
        let mut there: Vec<(Place, usize)> = vec![];
        for list in needs {
            let near = |one: &Place| list.iter().find(|p| p.z == one.z && p.observer == one.observer && p.low <= one.high + 1.0 && p.high >= one.low - 1.0);
            if let Some(((one, left), by)) = there.iter_mut().filter(|one| one.1 > 0).find_map(|one| near(&one.0).map(|by| ((&mut one.0, &mut one.1), by))) {
                *left -= 1;
                (one.low, one.high) = (one.low.max(by.low), one.high.min(by.high));
                continue;
            }
            // Else a new one on the lightest segment that can.
            let weight = |p: &Place| sizes.loads[p.z] + 1.0 + p.far;
            let best = *list.iter().min_by(|a, b| weight(a).total_cmp(&weight(b))).expect("it has a source");
            sizes.loads[best.z] += 1.0 + best.far;
            parts[best.z].power += 1.0;
            parts[best.z].glue += best.far;
            there.push((best, SHARE - 1));
        }
    }

    /// Each further partner of a segment needs a tentacle of glue, each 1 longer than the last (2, 3, 4, ...). The segment or one of its partners
    /// grows it, whichever is lightest.
    fn crowds(&self, sizes: &mut Sizes, parts: &mut [Parts]) {
        let mut tentacles: Vec<(usize, usize)> = self.partners.iter().enumerate().flat_map(|(i, all)| (FREE..all.len()).map(move |k| (k - FREE + 2, i))).collect();
        tentacles.sort_by_key(|one| std::cmp::Reverse(one.0));
        for (long, i) in tentacles {
            let best = std::iter::once(&i).chain(&self.partners[i]).copied().min_by(|&a, &b| sizes.loads[a].total_cmp(&sizes.loads[b])).unwrap_or(i);
            sizes.loads[best] += long as f64;
            parts[best].glue += long as f64;
        }
    }

    fn estimate(&self, wish: &Wish) -> Estimate {
        let Graph { count, ref arrows, moves, cycle } = *self.graph;
        let whole = |n: f64| n.fract() == 0.0 && n >= 0.0;
        let all_whole = arrows.iter().all(|e| whole(e.moves)) && whole(moves) && whole(cycle);
        let list: Vec<Arrow> = arrows.iter().map(|e| Arrow { src: e.src, dst: e.dst, pull: e.pull, moves: e.moves as usize }).collect();
        let finished = (0..count).all(|i| self.pushed[i] + self.pulled[i] == moves);
        let alone: f64 = arrows.iter().filter(|e| self.alone(e)).map(|e| e.moves).sum();
        let of = |timing: &Schedule| {
            let sizes = self.weigh(Some(timing)).0;
            (sizes.pl(), sizes.loads.iter().map(|load| 1.6_f64.powf(*load)).sum()) // all segments count a bit
        };
        let weigh = Weigh { blocks: self.blocks.iter().map(|b| b.0 + b.1).collect(), power: if finished { (alone / SHARE as f64).ceil() } else { 0.0 }, of: &of };
        let task = Task { count, arrows: &list, moves: moves as usize, c: cycle as i32, avoid: &wish.avoid, prefer: &wish.prefer };
        // Unusual ways for the pistons, and then unusual words, only if it does not work without.
        let mut timing = Err(Failed { reason: Reason::Input, complete: false, cut: all_whole });
        let (mut words, mut certain) = (WORDS, true);
        while let Err(Failed { cut: true, .. }) = timing {
            for unusual in [Unusual::No, Unusual::Glue, Unusual::Hold, Unusual::Carried] {
                timing = schedule(task, Limits { steps: wish.steps.unwrap_or(STEPS), unusual, words }, &weigh);
                let (Ok(Schedule { complete, .. }) | Err(Failed { complete, .. })) = &mut timing;
                *complete &= certain;
                certain = *complete;
                if !matches!(timing, Err(Failed { reason: Reason::Timing | Reason::Power, .. })) {
                    break;
                }
            }
            words *= 4;
        }
        let (mut sizes, parts, open) = self.weigh(timing.as_ref().ok());
        sizes.longer = longer(&timing.as_ref().map_or_else(|_| self.places().0, Self::reaches), &sizes);
        Estimate { sizes, parts, open, timing }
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
        Timing { c: self.period(), words, arrows, extra: BTreeMap::new(), without: Without::default() }
    }
    /// The cycle of a piston.
    fn period(&self) -> i32 {
        self.words[0].c * self.rounds
    }
    /// The tick at which it fires, in the second period: the one before is when it was brought.
    fn fired(&self, pick: &Pick) -> i32 {
        (pick.t - pick.way.lead(pick.pull)).rem_euclid(self.period()) + self.period()
    }
    fn source(&self, pick: &Pick) -> usize {
        self.sources[pick.arrow]
    }
    /// The most pistons that each segment moves along at once.
    pub fn carried(&self) -> Vec<f64> {
        let c = self.words[0].c as usize;
        let mut out = vec![vec![0_u32; c]; self.words.len()];
        for pick in &self.picks {
            let ends = [(self.source(pick), &pick.way.by_x), (pick.y, &pick.way.by_y)];
            for (z, ticks) in ends.into_iter().chain(pick.by.iter().map(|(z, ticks)| (*z, ticks))) {
                ticks.iter().for_each(|t| out[z][(pick.t as usize + t) % c] += 1);
            }
        }
        out.into_iter().map(|own| f64::from(own.into_iter().max().unwrap_or(0))).collect()
    }
}

/// What a graph needs, with the lightest timing that was found for it.
pub fn estimate(graph: &Graph, wish: &Wish) -> Estimate {
    let place = shape(graph);
    // Per new number the old one: of the segments, and of the arrows.
    let mut node = vec![0; graph.count];
    place.iter().enumerate().for_each(|(i, &to)| node[to] = i);
    let mut from: Vec<usize> = (0..graph.arrows.len()).collect();
    from.sort_by_key(|&i| (place[graph.arrows[i].src], place[graph.arrows[i].dst], graph.arrows[i].pull));
    let arrows = from.iter().map(|&i| graph.arrows[i]).map(|e| Edge { src: place[e.src], dst: place[e.dst], ..e }).collect();
    let wish = Wish {
        steps: wish.steps,
        avoid: wish.avoid.iter().filter(|words| words.len() == graph.count).map(|words| node.iter().map(|&i| words[i].clone()).collect()).collect(),
        prefer: node.iter().map(|&i| wish.prefer.get(i).cloned().flatten()).collect(),
    };
    let got = Measure::new(&Graph { arrows, ..*graph }).estimate(&wish);
    fn back<T: Clone>(place: &[usize], list: &[T]) -> Vec<T> {
        place.iter().map(|&i| list[i].clone()).collect()
    }
    Estimate {
        sizes: Sizes {
            loads: back(&place, &got.sizes.loads),
            extra: back(&place, &got.sizes.extra),
            stretch: back(&place, &got.sizes.stretch).into_iter().map(|list| list.into_iter().map(|a| from[a]).collect()).collect(),
            longer: back(&place, &got.sizes.longer).into_iter().map(|list| list.into_iter().map(|(a, n)| (from[a], n)).collect()).collect(),
            back: back(&place, &got.sizes.back),
            front: back(&place, &got.sizes.front),
        },
        parts: back(&place, &got.parts),
        open: got.open.into_iter().map(|a| from[a]).collect(),
        timing: got.timing.map(|t| Schedule {
            words: back(&place, &t.words),
            sources: graph.arrows.iter().map(|e| e.src).collect(),
            picks: t.picks.into_iter().map(|p| Pick {
                arrow: from[p.arrow],
                y: node[p.y],
                by: p.by.into_iter().map(|(z, ticks)| (node[z], ticks)).collect(),
                sources: p.sources.into_iter().map(|s| super::schedule::Source { z: node[s.z], ..s }).collect(),
                ..p
            }).collect(),
            ..t
        }),
    }
}

impl Graph {
    /// Reads a graph, and what is wished for: a line "graph COUNT MOVES CYCLE", a line "arrow DST push SRC MOVES" per arrow, and maybe "steps N",
    /// "avoid WORD..." (more than once) and "prefer WORD...", with a dash for a segment without one.
    pub fn read(text: &str) -> Result<(Self, Wish), String> {
        let (mut graph, mut wish) = (Graph::default(), Wish::default());
        for line in text.lines() {
            let part: Vec<&str> = line.split_ascii_whitespace().collect();
            let bad = || format!("bad line: {line}");
            let number = |i: usize| part.get(i).and_then(|p| p.parse::<f64>().ok()).filter(|n| n.is_finite() && *n >= 0.0).ok_or_else(bad);
            let words = || part[1..].iter().map(|w| (*w != "-").then(|| word(w)));
            match part.first().copied() {
                None => {}
                Some("graph") => (graph.count, graph.moves, graph.cycle) = (number(1)? as usize, number(2)?, number(3)?),
                Some("arrow") => graph.arrows.push(Edge { dst: number(1)? as usize, pull: part[2] == "pull", src: number(3)? as usize, moves: number(4)? }),
                Some("steps") => wish.steps = Some(number(1)? as usize),
                Some("avoid") => wish.avoid.push(words().collect::<Option<_>>().ok_or_else(bad)?),
                Some("prefer") => wish.prefer = words().collect(),
                _ => return Err(bad()),
            }
        }
        if graph.count == 0 || graph.arrows.iter().any(|e| e.src.max(e.dst) >= graph.count) {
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
    /// For the page and the tools: {pl, loads, extra, stretch, longer, parts: [{glue, redstone, pistons, power}], open, timing}, where `timing` is
    /// {words, rounds, complete, fires: [arrow, tick] for every piston, text: what `Timing::read` reads} or {reason, complete}.
    pub fn json(&self, graph: &Graph) -> String {
        let number = |n: &f64| n.to_string();
        let parts = list(&self.parts, |p| format!(r#"{{"glue":{},"redstone":{},"pistons":{},"power":{}}}"#, p.glue, p.redstone, p.pistons, p.power));
        let timing = match &self.timing {
            Ok(timing) => format!(
                r#"{{"words":{},"rounds":{},"complete":{},"fires":{},"text":"{}"}}"#,
                list(&timing.words, |w: &Track| format!("\"{}\"", (0..w.c).map(|t| if w.goes(t) { '1' } else { '0' }).collect::<String>())),
                timing.rounds, timing.complete, list(&timing.picks, |p| format!("[{},{}]", p.arrow, p.t)), timing.timing(graph).write().replace('\n', "\\n"),
            ),
            Err(failed) => format!(r#"{{"reason":"{}","complete":{}}}"#, match failed.reason {
                Reason::Input => "input",
                Reason::Moves => "moves",
                Reason::Timing => "timing",
                Reason::Power => "power",
            }, failed.complete),
        };
        format!(
            r#"{{"pl":{},"loads":{},"extra":{},"stretch":{},"longer":{},"parts":{parts},"open":{},"timing":{timing}}}"#,
            self.sizes.pl(), list(&self.sizes.loads, number), list(&self.sizes.extra, usize::to_string),
            list(&self.sizes.stretch, |arrows| list(arrows, usize::to_string)),
            list(&self.sizes.longer, |arrows| list(arrows, |(arrow, n)| format!("[{arrow},{n}]"))), list(&self.open, usize::to_string),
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
        Graph { count, arrows, moves: moves.into(), cycle: cycle.into() }
    }
    fn ring(count: usize, kind: char, moves: u32, cycle: u32) -> Graph {
        let arrows: Vec<String> = (0..count).map(|i| format!("{i}{kind}{} {moves}", (i + 1) % count)).collect();
        graph(count, &arrows.join(", "), moves, cycle)
    }
    /// The push limit, if there is a timing.
    fn pl(graph: &Graph) -> Option<f64> {
        let got = estimate(graph, &Wish::default());
        got.timing.ok().map(|_| got.sizes.pl())
    }

    #[test]
    fn a_ring_of_pushes_works_only_with_the_right_number_of_segments() {
        let rings = |sizes: &[usize], moves: u32| sizes.iter().map(|&n| pl(&ring(n, '>', moves, 2 * moves + 4))).collect::<Vec<_>>();
        assert_eq!(rings(&[2, 3, 4], 2), [Some(9.0), None, Some(9.0)]);
        assert_eq!(rings(&[3, 4, 5, 6], 3), [None, None, Some(14.0), None]);
        assert_eq!(rings(&[3, 4, 6], 4), [Some(17.0), None, Some(17.0)]);
        // A pair that pushes and pulls each other: possible with 1 move per cycle (bank/pl3), not with 3.
        assert_eq!([pl(&graph(2, "0>1, 1<0", 1, 6)), pl(&graph(2, "0>1 3, 1<0 3", 3, 10))], [Some(3.0), None]);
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
        let mut other = Graph { arrows: one.arrows.iter().rev().map(|e| Edge { src: name[e.src], dst: name[e.dst], ..*e }).collect(), ..one };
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
        assert!(timing.picks.iter().all(|p| timing.words[p.y].goes(p.t) && p.way.moves().count() == 3 && !p.sources.is_empty()));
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
    fn pistons_are_carried_by_others_or_stay_out_where_it_does_not_work_without() {
        let timing = estimate(&graph(3, "1>0 2, 0>1, 2>1, 0>2 2", 2, 8), &Wish::default()).timing.unwrap();
        let pick = timing.picks.iter().find(|p| !p.by.is_empty()).unwrap();
        assert!(pick.by.iter().all(|(z, ticks)| ticks.iter().all(|t| timing.words[*z].goes(pick.t + t as i32))));
        let timing = estimate(&graph(3, "1>0, 0<1, 0<2", 1, 7), &Wish::default()).timing.unwrap();
        let pick = timing.picks.iter().find(|p| p.way.hold > 0).unwrap();
        let start = timing.fired(pick);
        // All that time its power stands still.
        assert!(pick.sources.iter().all(|s| timing.words[s.z].made(start + 1 + pick.way.hold) == timing.words[s.z].made(start)));
    }

    #[test]
    fn where_there_are_too_many_words_the_search_starts_again_in_another_order() {
        // 40/13 bps with 14 segments, read from a flyer with PL19. The first pass alone stops at 23.
        let arrows = "2>0 4, 2>1 2, 2<1 1, 4<1 1, 0<2 1, 8<2 1, 9>2 2, 4>3 3, 5<3 1, 1>4 3, 3<4 1, 3>5 4, 8>6 4, 4>7 4, 7>8 4, 7<9 1, 8<9 1, 11<9 1, 12<9 1, 12>10 4, 9>11 3, 12<11 1, 11>12 4, 6>13 4";
        let got = estimate(&graph(14, arrows, 4, 13), &Wish::default());
        assert!(got.sizes.pl() <= 20.0 && !got.timing.unwrap().complete);
    }
}
