//! Explorer mode: a lighter flyer of the same speed, by small changes to its graph. A graph is only the words of its segments here: any segment
//! may make the moves of any other, so the squeezers change the arrows on their own. Other changes are edits: a segment moves at other ticks, goes,
//! is split, or is joined to another one, or the cycle gets longer or shorter. What is left of the flyer stays where it is, the rest is put in
//! again, and then it gets some turns of squeezers.
//!
//! Flyers of another size are hard to compare: a segment more makes a flyer heavier at first. So the lightest one of every size is kept, and all
//! of them are changed on and on.
use super::*;
use crate::construct::{physics::{Track, World}, timing::Without};
use crate::construct::ways::Ways;
use std::collections::BTreeMap;

/// So many flyers of every size are kept.
const KEEP: usize = 6;
/// Out of so many flyers, the lightest one is changed next.
const PICK: usize = 3;
/// How much less a flyer is worth when it was the start twice as often, in PL.
const TIRED: f64 = 0.5;
/// The steps of the squeezers after a change, and how much heavier the flyer may get at first.
const TRIAL: usize = 300;
pub(super) const HEAT: f64 = 0.2;
/// A segment gets pistons from so many of those close to it, besides the ones that have brought some already.
const CLOSE: usize = 4;
/// The builders tell each other what they found after so much work: steps times segments. A plan is worth so many steps.
const WORK: usize = 16000;
pub(super) const PLANNING: usize = 25;

#[derive(Clone)]
pub(super) struct Site {
    pub(super) layout: Layout,
    pub(super) loads: Vec<usize>,
    energy: f64,
    /// The words, up to their order and a turn of the clock.
    words: Vec<Bits>,
    /// How often it was the start of something.
    tried: usize,
    /// See `relief`.
    pub(super) burdens: Vec<relief::Burden>,
    pub(super) ease: f64,
}

/// Cycle and number of segments.
type Size = (i32, usize);

impl Site {
    pub(super) fn new(layout: Layout) -> Self {
        let (loads, c) = (ranked(&layout.loads()), layout.world.c);
        let words = (0..c).map(|t| {
            let mut words: Vec<Bits> = layout.world.segments.iter().map(|w| Track::later(c, &w.moves, t)).collect();
            words.sort();
            words
        }).min().unwrap();
        Site { layout, energy: loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum(), loads, words, tried: 0, burdens: vec![], ease: 0.0 }
    }
    fn size(&self) -> Size {
        (self.layout.world.c, self.loads.len())
    }
}

/// The load that stands for a flyer that will not do.
const NOTHING: usize = 999;

/// What can be changed, and how many turns it gets.
pub(super) const EDITS: [(&str, usize); 7] = [("none", 4), ("word", 4), ("goes", 2), ("split", 3), ("join", 1), ("half", 2), ("cycle", 1)];

/// The number of one more: something else altogether.
const ANEW: usize = EDITS.len();

/// The lightest flyers of every size, each with other words.
struct Pool(BTreeMap<Size, Vec<Site>>);

impl Pool {
    /// Is it light enough for its size?
    fn add(&mut self, site: Site) -> bool {
        let list = self.0.entry(site.size()).or_default();
        if let Some(old) = list.iter().position(|old| old.words == site.words) {
            if list[old].energy <= site.energy * (1.0 + 1e-9) {
                return false;
            }
            list.remove(old);
        }
        let at = list.partition_point(|old| old.energy <= site.energy);
        list.insert(at, site);
        list.truncate(KEEP);
        at < KEEP
    }
    /// The one to change next: light, and not the start too often.
    fn pick(&mut self, mixer: &mut Mixer) -> &mut Site {
        let sizes: Vec<Size> = self.0.keys().copied().collect();
        let (size, i) = (0..PICK).map(|_| {
            let size = sizes[mixer.below(sizes.len())];
            (size, mixer.below(self.0[&size].len()))
        }).min_by(|a, b| {
            let weight = |(size, i): &(Size, usize)| { let s = &self.0[size][*i]; score(&s.loads) + s.ease + TIRED * (1.0 + s.tried as f64).log2() };
            weight(a).total_cmp(&weight(b))
        }).unwrap();
        &mut self.0.get_mut(&size).unwrap()[i]
    }
}

/// What all edits need: random numbers, and what is known about words.
pub(super) struct Desk {
    pub(super) mixer: Mixer,
    /// Per cycle.
    ways: BTreeMap<i32, Ways>,
    pub(super) without: Without,
}

impl Desk {
    pub(super) fn ways(&mut self, c: i32) -> &mut Ways {
        self.ways.entry(c).or_insert_with(|| Ways::new(c, self.without))
    }

    /// A flyer with another graph, and the segments whose blocks are only a hint.
    pub(super) fn edit(&mut self, which: usize, from: &Site) -> Option<(Layout, Bits)> {
        let (layout, n, c) = (&from.layout, from.loads.len(), from.layout.world.c);
        let words: Vec<Bits> = layout.world.segments.iter().map(|w| w.moves.clone()).collect();
        let s = self.mixer.below(n);
        let mut next = layout.clone();
        let without = |gone: &[usize]| {
            let names: Vec<Option<usize>> = (0..n).map(|i| (!gone.contains(&i)).then(|| i - gone.iter().filter(|&&g| g < i).count())).collect();
            let words: Vec<Track> = (0..n).filter(|i| !gone.contains(i)).map(|i| layout.world.segments[i].clone()).collect();
            layout.onto(&words, &names)
        };
        match which {
            0 => Some((next, Bits::default())),
            1 => {
                // Another word, if the others can make its moves and can do without its old ones.
                for _ in 0..20 {
                    let mut new = words.clone();
                    new[s] = match self.mixer.below(4) {
                        0 => words[self.mixer.below(n)].clone(),
                        1 => Track::later(c, &words[self.mixer.below(n)], self.mixer.below(c as usize) as i32),
                        _ => {
                            let t = self.mixer.below(c as usize);
                            let two = [t, (t + 1 + self.mixer.below(2)) % c as usize];
                            let mut word = words[s].clone();
                            if word.has(two[0]) != word.has(two[1]) {
                                two.into_iter().for_each(|t| if word.has(t) { word.remove(t) } else { word.add(t) });
                            }
                            word
                        }
                    };
                    if new[s] != words[s] && self.ways(c).work(&new) {
                        next.world.segments[s] = Track::new(c, new[s].clone());
                        return Some((next, Bits::one(s)));
                    }
                }
                None
            }
            2 => {
                let left: Vec<Bits> = (0..n).filter(|&i| i != s).map(|i| words[i].clone()).collect();
                (n > 2 && self.ways(c).work(&left)).then(|| (without(&[s]), Bits::default()))
            }
            3 => {
                let axis = self.mixer.below(3);
                let of = |cell: &Cell| [cell.lane.0, cell.lane.1, cell.x][axis];
                let mut places: Vec<i32> = layout.cells.iter().filter(|c| c.segment == s).map(of).collect();
                places.sort();
                let cut = places[places.len() / 3 + self.mixer.below(places.len() / 3 + 1)];
                (cut > places[0]).then_some(())?;
                let up = self.mixer.below(2) == 1;
                next.world.segments.push(layout.world.segments[s].clone());
                next.world.slime.push(self.without.glue().unwrap_or(!layout.world.slime[s]));
                next.cells.iter_mut().filter(|c| c.segment == s && (of(c) >= cut) == up).for_each(|c| c.segment = n);
                Some((next, Bits::one(n)))
            }
            4 => {
                let same: Vec<usize> = (0..n).filter(|&i| i != s && words[i] == words[s]).collect();
                (!same.is_empty()).then_some(())?;
                let to = same[self.mixer.below(same.len())];
                next.cells.iter_mut().filter(|c| c.segment == s).for_each(|c| c.segment = to);
                let names: Vec<Option<usize>> = (0..n).map(|i| (i != s).then_some(i - (i > s) as usize)).collect();
                let words: Vec<Track> = (0..n).filter(|&i| i != s).map(|i| layout.world.segments[i].clone()).collect();
                Some((next.onto(&words, &names), Bits::one(names[to].unwrap())))
            }
            5 => {
                // Only those close to one place stay.
                (n > 4).then_some(())?;
                let place = |s: usize| {
                    let own: Vec<&Cell> = layout.cells.iter().filter(|c| c.segment == s).collect();
                    let mean = |of: &dyn Fn(&Cell) -> i32| own.iter().map(|c| of(c)).sum::<i32>() as f64 / own.len().max(1) as f64;
                    [mean(&|c| c.lane.0), mean(&|c| c.lane.1), mean(&|c| c.x)]
                };
                let at = place(s);
                let mut far: Vec<(f64, usize)> = (0..n).map(|i| (place(i).iter().zip(&at).map(|(a, b)| (a - b).powi(2)).sum(), i)).collect();
                far.sort_by(|a, b| b.0.total_cmp(&a.0));
                let mut gone: Vec<usize> = vec![];
                let keep = 3 + self.mixer.below(n - 3);
                for (_, i) in far {
                    let left: Vec<Bits> = (0..n).filter(|j| *j != i && !gone.contains(j)).map(|j| words[j].clone()).collect();
                    if left.len() >= keep && self.ways(c).work(&left) {
                        gone.push(i);
                    }
                }
                (!gone.is_empty()).then(|| (without(&gone), Bits::default()))
            }
            6 => {
                // A part of the cycle in which every segment makes its share of the moves goes, or comes twice.
                let m = words[0].count() as i32;
                let part = (1..=c).find(|p| c % p == 0 && m * p % c == 0)?;
                let part = part * (1 + self.mixer.below((c / part) as usize) as i32);
                let share = (m * part / c) as usize;
                let t = self.mixer.below(c as usize) as i32;
                let turned = layout.later(t);
                let words: Vec<Bits> = turned.world.segments.iter().map(|w| w.moves.clone()).collect();
                let (window, part) = (Bits::all(part as usize), part as usize);
                words.iter().all(|w| w.clone().and(&window).count() == share).then_some(())?;
                let longer = self.mixer.below(2) == 1;
                let new = if longer { c + part as i32 } else { c - part as i32 };
                (2 * (m * new / c) < new && m * new / c >= 1).then_some(())?;
                let words: Vec<Bits> = words.into_iter().map(|w| {
                    if longer { w.iter().map(|t| t + part).collect::<Bits>().or(&w.and(&window)) } else { w.iter().filter_map(|t| t.checked_sub(part)).collect() }
                }).collect();
                self.ways(new).work(&words).then_some(())?;
                let mut next = turned;
                next.world.c = new;
                next.world.segments = words.iter().map(|w| Track::new(new, w.clone())).collect();
                // All pistons are other ones now.
                next.pistons.clear();
                next.world.pistons.clear();
                Some((next, Bits::all(n)))
            }
            _ => {
                // Something else altogether: a few segments with words that are turns of one or two others. Perhaps it takes twice the cycle.
                let times = 1 + self.mixer.below(2) as i32;
                let (c, m) = (times * c, times * words[0].count() as i32);
                for _ in 0..20 {
                    let some: Vec<Bits> = (0..1 + self.mixer.below(2)).map(|_| {
                        // Moves are at least 2 ticks apart: the free ticks that are left go between them at random.
                        let mut gaps = vec![2; m as usize];
                        (0..c - 2 * m).for_each(|_| gaps[self.mixer.below(m as usize)] += 1);
                        gaps.iter().scan(0, |t, gap| { *t += gap; Some(*t - gap) }).collect()
                    }).collect();
                    let words: Vec<Bits> = (0..2 + self.mixer.below(5)).map(|_| Track::later(c, &some[self.mixer.below(some.len())], self.mixer.below(c as usize) as i32)).collect();
                    if self.ways(c).work(&words) {
                        let world = World { c, segments: words.iter().map(|w| Track::new(c, w.clone())).collect(), slime: vec![true; words.len()], pistons: vec![], together: vec![], relays: vec![] };
                        return Some((Layout { world, cells: vec![], pistons: vec![], counted: None }, Bits::default()));
                    }
                }
                None
            }
        }
    }
}

/// Per segment: those that may bring pistons to it. The ones that do, and the closest others.
pub(super) fn pairs(layout: &Layout, mixer: &mut Mixer) -> Vec<Bits> {
    let n = layout.world.segments.len();
    let mut blocks = vec![vec![]; n];
    layout.cells.iter().filter(|c| c.kind == Kind::Glue).for_each(|c| blocks[c.segment].push((c.lane, c.x)));
    let apart = |a: &(Lane, i32), b: &(Lane, i32)| (a.0.0 - b.0.0).abs() + (a.0.1 - b.0.1).abs() + (a.1 - b.1).abs() / 2;
    let mut out = vec![Bits::default(); n];
    // Who holds each piston, besides its victim.
    for (q, at) in layout.world.pistons.iter().zip(&layout.pistons) {
        for (s, blocks) in blocks.iter().enumerate().filter(|b| b.0 != q.victim) {
            if blocks.iter().any(|b| (b.0.0 - at.0.0).abs() + (b.0.1 - at.0.1).abs() <= 1 && (b.1 - at.1).abs() <= 3) {
                out[q.victim].add(s);
            }
        }
    }
    for v in 0..n {
        let mut far: Vec<(i32, usize)> = (0..n).filter(|&s| s != v).map(|s| {
            (4 * blocks[s].iter().flat_map(|a| blocks[v].iter().map(move |b| apart(a, b))).min().unwrap_or(99) + mixer.below(6) as i32, s)
        }).collect();
        far.sort();
        far.iter().take(CLOSE).for_each(|f| out[v].add(f.1));
    }
    out
}

/// One of the builders that explore together.
pub struct Explorer {
    desk: Desk,
    memory: Memory,
    pool: Pool,
    best: Site,
    /// Per edit: how often it was tried, kept, and gave the lightest one so far.
    pub used: [[usize; 3]; relief::CHANGES.len()],
    relief: Option<relief::Numbers>,
}

impl Explorer {
    /// Goes on from this flyer, as builder `me`. If it has blocks that it should be `without`, any flyer without them is better.
    pub fn new(start: &Layout, without: Without, seed: u64, me: usize) -> Self {
        let mut best = Site::new(start.clone());
        if start.cells.iter().any(|c| without.bars(c.kind, start.world.slime[c.segment])) || start.world.pistons.iter().any(|p| without.has(if p.sticky { "sticky" } else { "piston" })) {
            best.loads.fill(NOTHING);
            best.energy = f64::INFINITY;
        }
        let mut pool = Pool(BTreeMap::new());
        pool.add(best.clone());
        Explorer { desk: Desk { mixer: Mixer(seed * 1000 + me as u64), ways: BTreeMap::new(), without }, memory: Memory::default(), pool, best, used: Default::default(), relief: None }
    }

    /// The lightest flyer that any of the builders found.
    pub fn best(&self) -> &Layout {
        &self.best.layout
    }

    /// Its weight, see `score`. 999 if it still has blocks that it should not have.
    pub fn weight(&self) -> f64 {
        score(&self.best.loads)
    }

    /// Changes flyers until it has met the others so many times.
    pub async fn go(&mut self, crew: &Crew<'_>, meetings: usize, watch: Watch<'_>) {
        for _ in 0..meetings {
            let mut work = 0;
            let mut new: Vec<Site> = vec![];
            while work < WORK {
                let (which, site) = self.change(&mut work);
                self.used[which][0] += 1;
                let Some(site) = site.filter(|site| self.pool.add(site.clone())) else { continue };
                self.used[which][1] += 1;
                if self.better(&site) {
                    self.used[which][2] += 1;
                    watch(&self.best.loads, &|| self.best.layout.clone());
                }
                new.retain(|old| (old.size(), &old.words) != (site.size(), &site.words));
                new.push(site);
            }
            let news = crew.share(0..crew.count, new.iter().map(|site| (site.layout.clone(), site.burdens.clone(), site.ease)).collect::<Vec<_>>()).await;
            for site in news.into_iter().enumerate().filter(|n| n.0 != crew.me).flat_map(|n| n.1).map(|(layout, burdens, ease)| Site { burdens, ease, ..Site::new(layout) }) {
                self.better(&site);
                self.pool.add(site);
            }
        }
    }

    /// Is it the lightest so far?
    fn better(&mut self, site: &Site) -> bool {
        let better = site.loads < self.best.loads;
        if better {
            self.best = site.clone();
        }
        better
    }

    /// Makes one change to one of the flyers, and gives it some turns of squeezers. `work` counts what that costs: a step takes as long as the
    /// flyer has segments. Also says which edit it was.
    fn change(&mut self, work: &mut usize) -> (usize, Option<Site>) {
        let from = self.pool.pick(&mut self.desk.mixer);
        from.tried += 1;
        if let Some(numbers) = &self.relief {
            if self.memory.full() {
                self.memory = Memory::default();
            }
            return self.desk.relieved(from, &mut self.memory, numbers, work);
        }
        let mut turn = self.desk.mixer.below(EDITS.iter().map(|e| e.1).sum());
        let mut which = EDITS.iter().position(|e| { let own = turn < e.1; turn = turn.wrapping_sub(e.1); own }).unwrap();
        // It may be impossible to make a flyer that will do out of this one.
        if self.best.loads[0] == NOTHING && self.desk.mixer.below(4) > 0 {
            which = ANEW;
        }
        *work += 30;
        let Some((layout, loose)) = self.desk.edit(which, from) else { return (which, None) };
        let words: Vec<Bits> = layout.world.segments.iter().map(|w| w.moves.clone()).collect();
        let pairs = pairs(&layout, &mut self.desk.mixer);
        let timing = self.desk.ways(layout.world.c).timing(&words, &|s, v| pairs[v].has(s));
        if self.memory.full() {
            self.memory = Memory::default();
        }
        let Ok(plan) = Plan::with(&timing, &mut self.memory) else {
            *work += TRIAL * words.len();
            return (which, None);
        };
        let tables = Tables::with(&plan, &mut self.memory);
        let mut b = Builder::new(&plan, &tables, &SQUEEZERS.map(|s| s.1), self.desk.mixer.below(1 << 30) as u64);
        let state = if layout.cells.is_empty() { b.start(3) } else { b.adopt(&layout, loose) };
        let first = b.steps;
        let site = state.map(|state| {
            let loads = b.loads(&state);
            let mut found = Found { energy: b.energy(&loads), rank: ranked(&loads), best: state.clone(), state };
            while b.steps < first + TRIAL {
                let heat = HEAT * (1.0 - (b.steps - first) as f64 / TRIAL as f64);
                if let Some(next) = b.turn(&found, heat) {
                    b.accept(&mut found, next, f64::INFINITY);
                }
            }
            Site::new(b.layout(&found.best))
        });
        *work += (b.steps + PLANNING) * words.len();
        (which, site)
    }
}

/// Goes on from a flyer for so many seconds, with every builder on a thread of its own. Also says what it did: the flyers that it has, and
/// how often it tried each edit, kept the flyer, and that was the lightest one so far.
pub fn explore(start: &Layout, without: Without, seconds: f64, seed: u64, relief: bool, watch: Watch) -> (Layout, String) {
    let began = std::time::Instant::now();
    let all = crew::threads(BUILDERS, async |crew| {
        let mut explorer = Explorer::new(start, without, seed, crew.me);
        explorer.relief = relief.then(relief::Numbers::read);
        loop {
            explorer.go(&crew, 1, watch).await;
            if crew.share(0..crew.count, began.elapsed().as_secs_f64() >= seconds).await.contains(&true) {
                return explorer;
            }
        }
    });
    let pls = |sites: &[Site]| sites.iter().map(|s| s.loads[0].to_string()).collect::<Vec<_>>().join(" ");
    let mut did: String = all[0].pool.0.iter().map(|((c, n), sites)| format!("cycle {c}, {n} segments: PL {}\n", pls(sites))).collect();
    for (e, name) in if relief { relief::CHANGES.to_vec() } else { [&EDITS[..], &[("anew", 0)]].concat() }.iter().enumerate() {
        did += &format!("{:6} {:?}\n", name.0, [0, 1, 2].map(|i| all.iter().map(|a| a.used[e][i]).sum::<usize>()));
    }
    (all[0].best().clone(), did)
}

impl Builder<'_> {
    /// The flyer with the segments of this plan, as far as it fits, and the rest put in again.
    pub(super) fn adopt(&mut self, layout: &Layout, loose: Bits) -> Option<State> {
        self.points = true; // it gives up soon
        let (mut state, todo) = self.read_part(layout, loose)?;
        let before = state.clone();
        let all: Vec<usize> = (0..self.n).collect();
        self.join(&before, &mut state, &all)?;
        let mut state = self.finish(state, todo, 3)?;
        all.iter().for_each(|&s| self.prune(&mut state, s));
        Some(state)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::{export::flies, import};

    #[test]
    fn nothing_is_pushed_by_redstone_blocks_that_are_left_out() {
        let words = ["1010001010100010", "0010101000101010", "1000101010001010", "1010100010101000"].map(crate::construct::timing::word);
        let plates = |names: &[&str]| {
            let timing = Ways::new(16, Without::read(names.iter().copied()).unwrap()).timing(&words, &|_, _| true);
            Plan::with(&timing, &mut Memory::default()).unwrap_or_else(|e| panic!("{e}")).spots.iter().filter(|s| s.plate > 0).count()
        };
        assert!(plates(&[]) > 0);
        assert_eq!(plates(&["redstone"]), 0);
    }

    #[test]
    fn it_flies_as_fast_without_the_blocks_that_are_left_out() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl6/ring8_2p5.flyer");
        let start = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        for blocks in ["honey rod", "slime observer", "piston", "sticky redstone"] {
            let without = Without::read(blocks.split(' ')).unwrap();
            let best = crew::threads(2, async |crew| {
                let mut explorer = Explorer::new(&start, without, 1, crew.me);
                explorer.go(&crew, 1, &|_, _| ()).await;
                explorer
            }).remove(0).best;
            let (layout, loads) = (&best.layout, &best.loads);
            assert!(loads[0] < 30, "nothing without {blocks}");
            assert_eq!(layout.problems(), Vec::<String>::new());
            assert!(layout.cells.iter().all(|c| !without.bars(c.kind, layout.world.slime[c.segment])));
            assert!(layout.world.pistons.iter().all(|p| !without.has(if p.sticky { "sticky" } else { "piston" })));
            let (c, moves) = (layout.world.c, layout.world.segments[0].made(layout.world.c));
            assert!(flies(&layout.flyer(loads[0]), c, moves, 10, (0, 0, 0)));
            assert_eq!(moves * start.world.c, start.world.segments[0].made(start.world.c) * c);
        }
    }
}
