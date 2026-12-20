//! Explorer mode: a lighter flyer of the same speed, by small changes to its graph. A graph is only the words of its segments here: any segment
//! may make the moves of any other, so the squeezers change the arrows on their own. Other changes are edits: a segment moves at other ticks, goes,
//! is split, or is joined to another one, or the cycle gets longer or shorter. What is left of the flyer stays where it is, the rest is put in
//! again, and then it gets some turns of squeezers.
//!
//! Flyers of another size are hard to compare: a segment more makes a flyer heavier at first. So the lightest one of every size is kept, and all
//! of them are changed on and on.
use super::*;
use crate::construct::physics::Track;
use crate::construct::ways::Ways;
use std::collections::BTreeMap;
use std::time::Instant;

fn knob(name: &str, usual: f64) -> f64 {
    std::env::var(name).ok().map_or(usual, |v| v.parse().unwrap())
}

#[derive(Clone)]
struct Site {
    layout: Layout,
    loads: Vec<usize>,
    energy: f64,
    /// The words, up to their order and a turn of the clock.
    words: Vec<u64>,
    /// How often it was the start of something.
    tried: usize,
}

/// Cycle and number of segments.
type Size = (i32, usize);

impl Site {
    fn new(layout: Layout) -> Self {
        let (loads, c) = (ranked(&layout.loads()), layout.world.c);
        let words = (0..c).map(|t| {
            let mut words: Vec<u64> = layout.world.segments.iter().map(|w| Track::later(c, w.moves, t)).collect();
            words.sort();
            words
        }).min().unwrap();
        Site { layout, energy: loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum(), loads, words, tried: 0 }
    }
    fn size(&self) -> Size {
        (self.layout.world.c, self.loads.len())
    }
}

const EDITS: [&str; 7] = ["none", "word", "goes", "split", "join", "half", "cycle"];

/// The lightest flyers of every size, each with other words.
struct Pool(BTreeMap<Size, Vec<Site>>, usize);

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
        list.truncate(self.1);
        at < self.1
    }
    /// What a flyer of this size has to beat.
    fn least(&self, size: Size) -> f64 {
        self.0.get(&size).filter(|l| l.len() == self.1).map_or(f64::INFINITY, |l| l.last().unwrap().energy)
    }
    fn pick(&mut self, mixer: &mut Mixer, count: usize, tired: f64) -> &mut Site {
        let sizes: Vec<Size> = self.0.keys().copied().collect();
        let (size, i) = (0..count).map(|_| {
            let size = sizes[mixer.below(sizes.len())];
            (size, mixer.below(self.0[&size].len()))
        }).min_by(|a, b| {
            let weight = |(size, i): &(Size, usize)| { let s = &self.0[size][*i]; score(&s.loads) + tired * (1.0 + s.tried as f64).log2() };
            weight(a).total_cmp(&weight(b))
        }).unwrap();
        &mut self.0.get_mut(&size).unwrap()[i]
    }
}

/// What all edits need: random numbers, and what is known about words.
struct Desk {
    mixer: Mixer,
    ways: BTreeMap<(i32, i32), Ways>,
}

impl Desk {
    fn ways(&mut self, c: i32, words: &[u64]) -> &mut Ways {
        let m = words[0].count_ones() as i32;
        self.ways.entry((c, m)).or_insert_with(|| Ways::new(c, m))
    }

    /// A flyer with another graph, and the segments whose blocks are only a hint, as bits.
    fn edit(&mut self, which: usize, from: &Site) -> Option<(Layout, u64)> {
        let (layout, n, c) = (&from.layout, from.loads.len(), from.layout.world.c);
        let words: Vec<u64> = layout.world.segments.iter().map(|w| w.moves).collect();
        let s = self.mixer.below(n);
        let mut next = layout.clone();
        let without = |gone: &[usize]| {
            let names: Vec<Option<usize>> = (0..n).map(|i| (!gone.contains(&i)).then(|| i - gone.iter().filter(|&&g| g < i).count())).collect();
            let words: Vec<Track> = (0..n).filter(|i| !gone.contains(i)).map(|i| layout.world.segments[i].clone()).collect();
            layout.onto(&words, &names)
        };
        match which {
            0 => Some((next, 0)),
            1 => {
                // Another word, if the others can make its moves and can do without its old ones.
                for _ in 0..20 {
                    let mut new = words.clone();
                    new[s] = match self.mixer.below(4) {
                        0 => words[self.mixer.below(n)],
                        1 => Track::later(c, words[self.mixer.below(n)], self.mixer.below(c as usize) as i32),
                        _ => {
                            let t = self.mixer.below(c as usize) as i32;
                            let (a, b) = (1 << t, 1 << ((t + 1 + self.mixer.below(2) as i32) % c));
                            if (words[s] & a != 0) == (words[s] & b != 0) { words[s] } else { words[s] ^ (a | b) }
                        }
                    };
                    if new[s] != words[s] && self.ways(c, &words).work(&new) {
                        next.world.segments[s] = Track::new(c, new[s]);
                        return Some((next, 1 << s));
                    }
                }
                None
            }
            2 => {
                let left: Vec<u64> = (0..n).filter(|&i| i != s).map(|i| words[i]).collect();
                (n > 2 && self.ways(c, &words).work(&left)).then(|| (without(&[s]), 0))
            }
            3 => {
                (n < 40).then_some(())?;
                let axis = self.mixer.below(3);
                let of = |cell: &Cell| [cell.lane.0, cell.lane.1, cell.x][axis];
                let mut places: Vec<i32> = layout.cells.iter().filter(|c| c.segment == s).map(of).collect();
                places.sort();
                let cut = places[places.len() / 3 + self.mixer.below(places.len() / 3 + 1)];
                (cut > places[0]).then_some(())?;
                let up = self.mixer.below(2) == 1;
                next.world.segments.push(layout.world.segments[s].clone());
                next.world.slime.push(!layout.world.slime[s]);
                next.cells.iter_mut().filter(|c| c.segment == s && (of(c) >= cut) == up).for_each(|c| c.segment = n);
                Some((next, 1 << n))
            }
            4 => {
                let same: Vec<usize> = (0..n).filter(|&i| i != s && words[i] == words[s]).collect();
                (!same.is_empty()).then_some(())?;
                let to = same[self.mixer.below(same.len())];
                next.cells.iter_mut().filter(|c| c.segment == s).for_each(|c| c.segment = to);
                let names: Vec<Option<usize>> = (0..n).map(|i| (i != s).then_some(i - (i > s) as usize)).collect();
                let words: Vec<Track> = (0..n).filter(|&i| i != s).map(|i| layout.world.segments[i].clone()).collect();
                Some((next.onto(&words, &names), 1 << names[to].unwrap()))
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
                    let left: Vec<u64> = (0..n).filter(|j| *j != i && !gone.contains(j)).map(|j| words[j]).collect();
                    if left.len() >= keep && self.ways(c, &words).work(&left) {
                        gone.push(i);
                    }
                }
                (!gone.is_empty()).then(|| (without(&gone), 0))
            }
            _ => {
                // A part of the cycle in which every segment makes its share of the moves goes, or comes twice.
                let m = words[0].count_ones() as i32;
                let part = (1..=c).find(|p| c % p == 0 && m * p % c == 0)?;
                let part = part * (1 + self.mixer.below((c / part) as usize) as i32);
                let share = (m * part / c) as u32;
                let t = self.mixer.below(c as usize) as i32;
                let turned = layout.later(t);
                let words: Vec<u64> = turned.world.segments.iter().map(|w| w.moves).collect();
                let window = (1u64 << part) - 1;
                words.iter().all(|w| (w & window).count_ones() == share).then_some(())?;
                let longer = self.mixer.below(2) == 1;
                let new = if longer { c + part } else { c - part };
                (2 * (m * new / c) < new && (4..=16).contains(&new) && m * new / c >= 1).then_some(())?;
                let word = |w: u64| if longer { w << part | w & window } else { w >> part };
                let words: Vec<u64> = words.into_iter().map(word).collect();
                self.ways(new, &words).work(&words).then_some(())?;
                let mut next = turned;
                next.world.c = new;
                next.world.segments = words.iter().map(|&w| Track::new(new, w)).collect();
                // All pistons are other ones now.
                next.pistons.clear();
                next.world.pistons.clear();
                Some((next, u64::MAX >> (64 - n)))
            }
        }
    }
}

/// Per segment, as bits: those that may bring pistons to it. The ones that do, and the closest others.
fn pairs(layout: &Layout, count: usize, mixer: &mut Mixer) -> Vec<u64> {
    let n = layout.world.segments.len();
    let mut blocks = vec![vec![]; n];
    layout.cells.iter().filter(|c| c.kind == Kind::Glue).for_each(|c| blocks[c.segment].push((c.lane, c.x)));
    let apart = |a: &(Lane, i32), b: &(Lane, i32)| (a.0.0 - b.0.0).abs() + (a.0.1 - b.0.1).abs() + (a.1 - b.1).abs() / 2;
    let mut out = vec![0u64; n];
    // Who holds each piston, besides its victim.
    for (q, at) in layout.world.pistons.iter().zip(&layout.pistons) {
        for (s, blocks) in blocks.iter().enumerate().filter(|b| b.0 != q.victim) {
            if blocks.iter().any(|b| (b.0.0 - at.0.0).abs() + (b.0.1 - at.0.1).abs() <= 1 && (b.1 - at.1).abs() <= 3) {
                out[q.victim] |= 1 << s;
            }
        }
    }
    for v in 0..n {
        let mut far: Vec<(i32, usize)> = (0..n).filter(|&s| s != v).map(|s| {
            (4 * blocks[s].iter().flat_map(|a| blocks[v].iter().map(move |b| apart(a, b))).min().unwrap_or(99) + mixer.below(6) as i32, s)
        }).collect();
        far.sort();
        far.iter().take(count).for_each(|f| out[v] |= 1 << f.1);
    }
    out
}

#[derive(Default, Clone)]
struct Used {
    tried: usize,
    edited: usize,
    planned: usize,
    put: usize,
    kept: usize,
    best: usize,
    seconds: [f64; 3],
    steps: [usize; 2],
}

/// Goes on from a flyer for so many seconds.
pub fn explore(start: &Layout, seconds: f64, seed: u64, watch: Watch) -> Layout {
    let began = Instant::now();
    let (trial, gen, close) = (knob("TRIAL", 300.0) as usize, knob("GEN", 2000.0) as usize, knob("CLOSE", 4.0) as usize);
    let (slack, pick) = (knob("SLACK", 4.0), knob("PICK", 3.0) as usize);
    let tired = knob("TIRED", 0.5);
    let turns: Vec<usize> = std::env::var("EDITS").unwrap_or("4,4,2,3,1,2,1".into()).split(',').map(|x| x.parse().unwrap()).collect();
    let all = crew::threads(BUILDERS, async |crew| {
        let mut desk = Desk { mixer: Mixer(seed * 1000 + crew.me as u64), ways: BTreeMap::new() };
        let first = Site::new(start.clone());
        let mut memory = Memory::default();
        let mut best = first.clone();
        let mut pool = Pool(BTreeMap::new(), knob("KEEP", 6.0) as usize);
        pool.add(first);
        let mut used = vec![Used::default(); EDITS.len()];
        let mut waited = (0.0, 0.0);
        loop {
            let mut steps = 0;
            let mut new: Vec<Site> = vec![];
            while steps < gen {
                let from = pool.pick(&mut desk.mixer, pick, tired);
                from.tried += 1;
                let mut turn = desk.mixer.below(turns.iter().sum());
                let which = turns.iter().position(|&t| { let own = turn < t; turn = turn.wrapping_sub(t); own }).unwrap();
                let used = &mut used[which];
                used.tried += 1;
                steps += 10;
                let time = Instant::now();
                let Some((layout, loose)) = desk.edit(which, from) else { used.seconds[0] += time.elapsed().as_secs_f64(); continue };
                used.edited += 1;
                let words: Vec<u64> = layout.world.segments.iter().map(|w| w.moves).collect();
                let pairs = pairs(&layout, close, &mut desk.mixer);
                let timing = desk.ways(layout.world.c, &words).timing(&words, &|s, v| pairs[v] >> s & 1 == 1);
                let Ok(plan) = Plan::with(&timing, &mut memory) else { used.seconds[0] += time.elapsed().as_secs_f64(); continue };
                let tables = Tables::with(&plan, &mut memory);
                let mut b = Builder::new(&plan, &tables, &SQUEEZERS.map(|s| s.1), desk.mixer.below(1 << 30) as u64);
                used.planned += 1;
                used.seconds[0] += time.elapsed().as_secs_f64();
                let time = Instant::now();
                let state = b.adopt(&layout, loose);
                used.seconds[1] += time.elapsed().as_secs_f64();
                used.steps[0] += b.steps;
                steps += b.steps;
                let Some(state) = state else { continue };
                used.put += 1;
                let time = Instant::now();
                let (first, least) = (b.steps, pool.least((layout.world.c, words.len())));
                let mut found = Found { energy: b.energy(&b.loads(&state)), rank: ranked(&b.loads(&state)), best: state.clone(), state };
                let mut check = trial / 8;
                while b.steps < first + trial {
                    let done = b.steps - first;
                    if done >= check {
                        // Far too heavy for how far it is.
                        if found.energy > least * (1.0 + slack * (trial - done) as f64 / trial as f64) {
                            break;
                        }
                        check *= 2;
                    }
                    let heat = 0.2 * (1.0 - done as f64 / trial as f64);
                    if let Some(next) = b.turn(&found, heat) {
                        b.accept(&mut found, next, f64::INFINITY);
                    }
                }
                used.steps[1] += b.steps - first;
                steps += b.steps - first;
                let next = Site::new(b.layout(&found.best));
                used.seconds[2] += time.elapsed().as_secs_f64();
                if pool.add(next.clone()) {
                    used.kept += 1;
                    if next.loads < best.loads {
                        used.best += 1;
                        best = next.clone();
                        watch(&best.loads, &|| best.layout.clone());
                    }
                    new.retain(|old| (old.size(), &old.words) != (next.size(), &next.words));
                    new.push(next);
                }
            }
            let mine: Vec<Layout> = new.into_iter().map(|site| site.layout).collect();
            let time = Instant::now();
            let news = crew.share(0..crew.count, mine).await;
            waited.0 += time.elapsed().as_secs_f64();
            let time = Instant::now();
            for layout in news.into_iter().enumerate().filter(|n| n.0 != crew.me).flat_map(|n| n.1) {
                pool.add(Site::new(layout));
            }
            waited.1 += time.elapsed().as_secs_f64();
            if crew.share(0..crew.count, began.elapsed().as_secs_f64() >= seconds).await.contains(&true) {
                return (best, used, pool, waited);
            }
        }
    });
    if std::env::var("SHOW").is_ok() {
        eprintln!("sizes {}", all[0].2.0.iter().map(|((c, n), s)| format!("{c}/{n}: {}", s.iter().map(|s| s.loads[0].to_string()).collect::<Vec<_>>().join(" "))).collect::<Vec<_>>().join(", "));
        eprintln!("waited {:.1} s, put in pool {:.1} s", all.iter().map(|a| a.3.0).sum::<f64>(), all.iter().map(|a| a.3.1).sum::<f64>());
        for (e, name) in EDITS.iter().enumerate() {
            let mut sum = Used::default();
            for u in all.iter().map(|a| &a.1[e]) {
                (sum.tried, sum.edited, sum.planned, sum.put, sum.kept, sum.best) = (sum.tried + u.tried, sum.edited + u.edited, sum.planned + u.planned, sum.put + u.put, sum.kept + u.kept, sum.best + u.best);
                (0..3).for_each(|i| sum.seconds[i] += u.seconds[i]);
                (0..2).for_each(|i| sum.steps[i] += u.steps[i]);
            }
            let ms = |i: usize, n: usize| 1e3 * sum.seconds[i] / n.max(1) as f64;
            eprintln!("{name:6} tried {:5} edited {:5} planned {:5} put {:5} kept {:5} best {:3}; ms: plan {:6.1} put {:6.1} squeeze {:6.1}; steps put {:3} squeeze {:3}; seconds {:.1}", sum.tried, sum.edited, sum.planned, sum.put, sum.kept, sum.best,
                ms(0, sum.tried), ms(1, sum.planned), ms(2, sum.put), sum.steps[0] / sum.planned.max(1), sum.steps[1] / sum.put.max(1), sum.seconds.iter().sum::<f64>());
        }
    }
    all.into_iter().map(|a| a.0).min_by(|a, b| a.loads.cmp(&b.loads)).unwrap().layout
}

impl Builder<'_> {
    /// The flyer with the segments of this plan, as far as it fits, and the rest put in again.
    fn adopt(&mut self, layout: &Layout, loose: u64) -> Option<State> {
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
