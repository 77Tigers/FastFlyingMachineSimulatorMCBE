//! Explorer mode: a lighter flyer of the same speed, by small changes to its graph. A graph is only the words of its segments here: any segment
//! may make the moves of any other, so the squeezers change the arrows on their own. Other changes are edits: a segment moves at other ticks, goes,
//! is split, or is joined to another one, or the cycle gets longer or shorter. What is left of the flyer stays where it is, the rest is put in
//! again, and then it gets some turns of squeezers.
//!
//! Flyers of another size are hard to compare: a segment more makes a flyer heavier at first. So the lightest one of every size is kept, and all
//! of them are changed on and on.
use super::{Layout, Bits, ranked, Mixer, score, Cell, Kind, Lane, Memory, Crew, Watch, Plan, Tables, Builder, SQUEEZERS, Found, crew, BUILDERS, State};
use crate::construct::{physics::{Track, World}, timing::{Arrow, Timing, Without}};
use crate::construct::behaviours::possible;
use std::collections::BTreeMap;
use std::sync::Mutex;

/// What exploring may change of the graph, and the segments that stay as they are: their blocks, their moves, and the pistons that move them.
#[derive(Clone, Debug, Default)]
pub struct Rules {
    /// No flyer may have fewer segments.
    pub keep: bool,
    /// Nothing at all may change but the blocks.
    pub same: bool,
    /// Their numbers.
    pub locked: Vec<usize>,
}

/// The blocks and the pistons of the first segments, wherever the flyer is. A piston is where the block is that it acts on: its own x depends on which of
/// its roles comes first.
type Look = (Vec<(usize, Kind, [i32; 3])>, Vec<(usize, bool, i32, [i32; 3])>);
fn look(layout: &Layout, locked: usize) -> Look {
    let own = || layout.cells.iter().filter(|c| c.segment < locked);
    let least = |of: fn(&Cell) -> i32| own().map(of).min().unwrap_or(0);
    let corner = [least(|c| c.lane.0), least(|c| c.lane.1), least(|c| c.x)];
    let from = |lane: Lane, x: i32| [lane.0 - corner[0], lane.1 - corner[1], x - corner[2]];
    let mut cells: Vec<_> = own().map(|c| (c.segment, c.kind, from(c.lane, c.x))).collect();
    let mut pistons: Vec<_> = layout.world.pistons.iter().zip(&layout.pistons).filter(|(p, _)| p.victim < locked)
        .map(|(p, at)| (p.victim, p.sticky, p.face, from(at.0, at.1 + layout.world.contact(p, &p.roles[0])))).collect();
    cells.sort_unstable();
    pistons.sort_unstable();
    (cells, pistons)
}

/// So many flyers of every size are kept.
const KEEP: usize = 6;
/// Out of so many flyers, the lightest one is changed next.
const PICK: usize = 3;
/// How much less a flyer is worth when it was the start twice as often, in PL.
const TIRED: f64 = 0.5;
/// The steps of the squeezers after a change, and how much heavier the flyer may get at first.
const TRIAL: usize = 300;
const HEAT: f64 = 0.2;
/// In a try a segment may get pistons from so many others, besides the ones that bring some already. Mostly close ones, but it can be any.
const OTHERS: usize = 4;
/// The builders tell each other what they found after so much work: steps times segments. A plan is worth so many steps.
const WORK: usize = 16000;
const PLANNING: usize = 25;

#[derive(Clone)]
struct Site {
    layout: Layout,
    loads: Vec<usize>,
    energy: f64,
    /// The words, up to their order and a turn of the clock.
    words: Vec<Bits>,
    /// How often it was the start of something.
    tried: usize,
}

impl Site {
    /// How its segments move.
    fn moves(&self) -> Vec<Bits> {
        self.layout.world.segments.iter().map(|w| w.moves.clone()).collect()
    }
    fn new(layout: Layout) -> Self {
        let (loads, c) = (ranked(&layout.loads()), layout.world.c);
        let words = (0..c).map(|t| {
            let mut words: Vec<Bits> = layout.world.segments.iter().map(|w| Track::later(c, &w.moves, t)).collect();
            words.sort();
            words
        }).min().unwrap();
        Site { layout, energy: loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum(), loads, words, tried: 0 }
    }
    fn size(&self) -> usize {
        self.loads.len()
    }
}

/// The load that stands for a flyer that will not do.
const NOTHING: usize = 999;

/// What can be changed, and how many turns it gets.
const EDITS: [Edit; 8] = [
    Edit { name: "none", turns: 4, changes: false, run: |_, from, _| Some((from.layout.clone(), Bits::default())) },
    Edit { name: "word", turns: 4, changes: true, run: Desk::word },
    Edit { name: "goes", turns: 2, changes: true, run: Desk::goes },
    Edit { name: "split", turns: 3, changes: true, run: Desk::split },
    Edit { name: "join", turns: 1, changes: true, run: Desk::join },
    Edit { name: "half", turns: 2, changes: false, run: Desk::half },
    Edit { name: "link", turns: 2, changes: false, run: Desk::link },
    Edit { name: "anew", turns: 0, changes: false, run: Desk::anew },
];

/// The last one has no turns of its own: it is for when there is no flyer yet that will do.
const ANEW: usize = EDITS.len() - 1;

/// The lightest flyers per number of segments, each with other words.
struct Pool(BTreeMap<usize, Vec<Site>>);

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
        let sizes: Vec<usize> = self.0.keys().copied().collect();
        let (size, i) = (0..PICK).map(|_| {
            let size = sizes[mixer.below(sizes.len())];
            (size, mixer.below(self.0[&size].len()))
        }).min_by(|a, b| {
            let weight = |(size, i): &(usize, usize)| { let s = &self.0[size][*i]; score(&s.loads) + TIRED * (1.0 + s.tried as f64).log2() };
            weight(a).total_cmp(&weight(b))
        }).unwrap();
        &mut self.0.get_mut(&size).unwrap()[i]
    }
}

/// The same without some segments.
fn without(layout: &Layout, gone: &[usize]) -> Layout {
    let left: Vec<usize> = (0..layout.world.segments.len()).filter(|i| !gone.contains(i)).collect();
    let words: Vec<Track> = left.iter().map(|&i| layout.world.segments[i].clone()).collect();
    let names: Vec<Option<usize>> = (0..layout.world.segments.len()).map(|i| left.iter().position(|&l| l == i)).collect();
    layout.onto(&words, &names)
}

/// A flyer with another graph, and the segments whose blocks are only a hint. None if this edit is impossible.
type Edited = Option<(Layout, Bits)>;

/// A way to change a graph.
struct Edit {
    name: &'static str,
    /// It gets so many turns.
    turns: usize,
    /// Does it change the segment that it is about? That one may not be locked then.
    changes: bool,
    run: fn(&mut Desk, &Site, usize) -> Edited,
}

/// What all edits need: random numbers, and what is known about words.
struct Desk {
    mixer: Mixer,
    without: Without,
    /// So many segments, the first ones, stay as they are.
    locked: usize,
}

impl Desk {
    /// Changes a flyer.
    fn edit(&mut self, edit: &Edit, from: &Site) -> Edited {
        // Those that are locked can only get more to do.
        let (free, n) = (if edit.changes { self.locked } else { 0 }, from.loads.len());
        (free < n).then_some(())?;
        let s = free + self.mixer.below(n - free);
        (edit.run)(self, from, s)
    }

    /// Another word, if the others can make its moves and can do without its old ones.
    fn word(&mut self, from: &Site, s: usize) -> Edited {
        let (n, c, words, mut next) = (from.loads.len(), from.layout.world.c, from.moves(), from.layout.clone());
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
                        for t in two { if word.has(t) { word.remove(t) } else { word.add(t) } }
                    }
                    word
                }
            };
            if new[s] != words[s] && possible(&new, c, self.without) {
                next.world.segments[s] = Track::new(c, new[s].clone());
                return Some((next, Bits::one(s)));
            }
        }
        None
    }

    /// It goes, if the others can do without it.
    fn goes(&mut self, from: &Site, s: usize) -> Edited {
        let (n, c, words) = (from.loads.len(), from.layout.world.c, from.moves());
        let left: Vec<Bits> = (0..n).filter(|&i| i != s).map(|i| words[i].clone()).collect();
        (n > 2 && possible(&left, c, self.without)).then(|| (without(&from.layout, &[s]), Bits::default()))
    }

    /// A part of its blocks becomes a segment that moves like it.
    fn split(&mut self, from: &Site, s: usize) -> Edited {
        let (layout, n, mut next) = (&from.layout, from.loads.len(), from.layout.clone());
        let axis = self.mixer.below(3);
        let of = |cell: &Cell| [cell.lane.0, cell.lane.1, cell.x][axis];
        let mut places: Vec<i32> = layout.cells.iter().filter(|c| c.segment == s).map(of).collect();
        places.sort_unstable();
        let cut = places[places.len() / 3 + self.mixer.below(places.len() / 3 + 1)];
        (cut > places[0]).then_some(())?;
        let up = self.mixer.below(2) == 1;
        next.world.segments.push(layout.world.segments[s].clone());
        next.world.slime.push(self.without.glue().unwrap_or(!layout.world.slime[s]));
        next.cells.iter_mut().filter(|c| c.segment == s && (of(c) >= cut) == up).for_each(|c| c.segment = n);
        Some((next, Bits::one(n)))
    }

    /// It becomes one with another segment that moves the same.
    fn join(&mut self, from: &Site, s: usize) -> Edited {
        let (words, mut next) = (from.moves(), from.layout.clone());
        let same: Vec<usize> = (0..words.len()).filter(|&i| i != s && words[i] == words[s]).collect();
        (!same.is_empty()).then_some(())?;
        let to = same[self.mixer.below(same.len())];
        next.cells.iter_mut().filter(|c| c.segment == s).for_each(|c| c.segment = to);
        Some((without(&next, &[s]), Bits::one(to - usize::from(to > s))))
    }

    /// Only those close to it stay.
    fn half(&mut self, from: &Site, s: usize) -> Edited {
        let (layout, n, c, words) = (&from.layout, from.loads.len(), from.layout.world.c, from.moves());
        (n > 4).then_some(())?;
        let place = |s: usize| {
            let own: Vec<&Cell> = layout.cells.iter().filter(|c| c.segment == s).collect();
            let mean = |of: &dyn Fn(&Cell) -> i32| f64::from(own.iter().map(|c| of(c)).sum::<i32>()) / own.len().max(1) as f64;
            [mean(&|c| c.lane.0), mean(&|c| c.lane.1), mean(&|c| c.x)]
        };
        let at = place(s);
        let mut far: Vec<(f64, usize)> = (0..n).map(|i| (place(i).iter().zip(&at).map(|(a, b)| (a - b).powi(2)).sum(), i)).collect();
        far.sort_by(|a, b| b.0.total_cmp(&a.0));
        let mut gone: Vec<usize> = vec![];
        let keep = 3 + self.mixer.below(n - 3);
        for (_, i) in far.into_iter().filter(|f| f.1 >= self.locked) {
            let left: Vec<Bits> = (0..n).filter(|j| *j != i && !gone.contains(j)).map(|j| words[j].clone()).collect();
            if left.len() >= keep && possible(&left, c, self.without) {
                gone.push(i);
            }
        }
        (!gone.is_empty()).then(|| (without(&from.layout, &gone), Bits::default()))
    }

    /// One more segment at the end of a chain: some ticks later than this one, which can push it and be pulled back by it. Its blocks are
    /// only a hint, beside those of this one, so that it is close.
    fn link(&mut self, from: &Site, s: usize) -> Edited {
        let (layout, n, c, words, mut next) = (&from.layout, from.loads.len(), from.layout.world.c, from.moves(), from.layout.clone());
        let own: Vec<&Cell> = layout.cells.iter().filter(|cell| cell.segment == s && cell.kind == Kind::Glue).collect();
        (!own.is_empty()).then_some(())?;
        let mut new = words.clone();
        new.push(Track::later(c, &words[s], 1 + self.mixer.below(c as usize - 1) as i32));
        possible(&new, c, self.without).then_some(())?;
        let side = self.mixer.below(4);
        let wide = |of: fn(&Cell) -> i32| own.iter().map(|cell| of(cell)).max().unwrap() - own.iter().map(|cell| of(cell)).min().unwrap() + 1;
        let by = match side { 0 => (wide(|c| c.lane.0), 0), 1 => (-wide(|c| c.lane.0), 0), 2 => (0, wide(|c| c.lane.1)), _ => (0, -wide(|c| c.lane.1)) };
        next.cells.extend(own.iter().map(|cell| Cell { segment: n, lane: (cell.lane.0 + by.0, cell.lane.1 + by.1), ..**cell }));
        next.world.segments.push(Track::new(c, new[n].clone()));
        next.world.slime.push(self.without.glue().unwrap_or(!layout.world.slime[s]));
        Some((next, Bits::one(n)))
    }

    /// Something else altogether: a few segments with words that are turns of one or two others.
    fn anew(&mut self, from: &Site, _: usize) -> Edited {
        let (c, words) = (from.layout.world.c, from.moves());
        let m = words[0].count() as i32;
        for _ in 0..20 {
            let some: Vec<Bits> = (0..=self.mixer.below(2)).map(|_| {
                // Moves are at least 2 ticks apart: the free ticks that are left go between them at random.
                let mut gaps = vec![2; m as usize];
                (0..c - 2 * m).for_each(|_| gaps[self.mixer.below(m as usize)] += 1);
                gaps.iter().scan(0, |t, gap| { *t += gap; Some(*t - gap) }).collect()
            }).collect();
            let words: Vec<Bits> = (0..2 + self.mixer.below(5)).map(|_| Track::later(c, &some[self.mixer.below(some.len())], self.mixer.below(c as usize) as i32)).collect();
            if possible(&words, c, self.without) {
                let world = World::new(c, words.iter().map(|w| Track::new(c, w.clone())).collect());
                return Some((Layout { world, cells: vec![], pistons: vec![], counted: None }, Bits::default()));
            }
        }
        None
    }
}

/// Per segment: those that may bring pistons to it. The ones that do, and some others.
fn pairs(layout: &Layout, mixer: &mut Mixer) -> Vec<Bits> {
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
        // Where one is so many times closer, it is so much more likely to be taken.
        let mut turn: Vec<(f64, usize)> = (0..n).filter(|&s| s != v).map(|s| {
            let far = blocks[s].iter().flat_map(|a| blocks[v].iter().map(move |b| apart(a, b))).min().unwrap_or(99);
            let chance = (mixer.below(1 << 20) + 1) as f64 / f64::from(1 << 20);
            (-chance.ln() * f64::from(1 + far).powi(3), s)
        }).collect();
        turn.sort_by(|a, b| a.0.total_cmp(&b.0));
        turn.iter().take(OTHERS).for_each(|t| out[v].add(t.1));
    }
    out
}

/// Who moves whom, how, and how often.
type Arrows = BTreeMap<Arrow, Option<usize>>;
fn arrows(layout: &Layout) -> Option<Arrows> {
    Timing::of(layout).ok().map(|timing| timing.arrows)
}

/// One of the builders that explore together.
pub struct Explorer {
    desk: Desk,
    memory: Memory,
    pool: Pool,
    best: Site,
    /// Flyers with fewer segments are left out.
    least: usize,
    /// The arrows, if they have to stay.
    same: Option<Arrows>,
    /// When to stop trying changes, if there is a time limit. A web page has none: it counts meetings, and it has no clock.
    until: Option<std::time::Instant>,
    /// Per edit: how often it was tried, kept, and gave the lightest one so far.
    pub used: [[usize; 3]; EDITS.len()],
}

impl Explorer {
    /// Goes on from this flyer, as builder `me`. If it has blocks that it should be `without`, any flyer without them is better.
    pub fn new(start: &Layout, without: Without, rules: &Rules, seed: u64, me: usize) -> Self {
        // The locked segments come first: no edit changes the order.
        let n = start.world.segments.len();
        let mut order = rules.locked.clone();
        order.extend((0..n).filter(|s| !rules.locked.contains(s)));
        let first = (!rules.locked.is_empty()).then(|| {
            let words: Vec<Track> = order.iter().map(|&s| start.world.segments[s].clone()).collect();
            start.onto(&words, &(0..n).map(|s| order.iter().position(|&o| o == s)).collect::<Vec<_>>())
        });
        let start = first.as_ref().unwrap_or(start);
        let mut best = Site::new(start.clone());
        if start.cells.iter().any(|c| without.bars(c.kind, start.world.slime[c.segment])) || start.world.pistons.iter().any(|p| without.piston(p.sticky)) {
            best.loads.fill(NOTHING);
            best.energy = f64::INFINITY;
        }
        let mut pool = Pool(BTreeMap::new());
        pool.add(best.clone());
        Explorer { desk: Desk { mixer: Mixer(seed * 1000 + me as u64), without, locked: rules.locked.len() }, memory: Memory::default(), pool, best, least: if rules.keep || rules.same { n } else { 0 }, same: rules.same.then(|| arrows(start)).flatten(), until: None, used: Default::default() }
    }

    /// The lightest flyer that any of the builders found.
    pub fn best(&self) -> &Layout {
        &self.best.layout
    }

    /// Its weight, see `score`. 999 if it still has blocks that it should not have.
    pub fn weight(&self) -> f64 {
        score(&self.best.loads)
    }

    /// Changes flyers until it has met the others so many times. Past the time limit it meets them at once.
    pub async fn go(&mut self, crew: &Crew<'_>, meetings: usize, watch: Watch<'_>) {
        for _ in 0..meetings {
            let mut work = 0;
            let mut new: Vec<Site> = vec![];
            // The time is looked at after every change: with a large graph one takes long, and all the work up to a meeting many minutes.
            while work < WORK && self.until.is_none_or(|until| std::time::Instant::now() < until) {
                let (which, site) = self.change(&mut work);
                self.used[which][0] += 1;
                let Some(site) = site.filter(|site| site.size() >= self.least && self.sound(site) && self.pool.add(site.clone())) else { continue };
                self.used[which][1] += 1;
                if self.better(&site) {
                    self.used[which][2] += 1;
                    watch(&self.best.loads, &|| self.best.layout.clone());
                }
                new.retain(|old| (old.size(), &old.words) != (site.size(), &site.words));
                new.push(site);
            }
            let news = crew.share(0..crew.count, new.iter().map(|site| site.layout.clone()).collect::<Vec<_>>()).await;
            for site in news.into_iter().enumerate().filter(|n| n.0 != crew.me).flat_map(|n| n.1).map(Site::new) {
                if self.sound(&site) {
                    self.better(&site);
                    self.pool.add(site);
                }
            }
        }
    }

    /// One that would be the lightest so far has to fly, or else it would stand in the way of all that do.
    fn sound(&self, site: &Site) -> bool {
        site.loads >= self.best.loads || site.layout.broken().is_none()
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
        let was = look(&from.layout, self.desk.locked);
        let mut turn = self.desk.mixer.below(EDITS.iter().map(|e| e.turns).sum());
        let mut which = EDITS.iter().position(|e| { let own = turn < e.turns; turn = turn.wrapping_sub(e.turns); own }).unwrap();
        // It may be impossible to make a flyer that will do out of this one.
        if self.same.is_some() {
            which = 0;
        } else if self.best.loads[0] == NOTHING && self.least == 0 && self.desk.locked == 0 && self.desk.mixer.below(4) > 0 {
            which = ANEW;
        }
        *work += 30;
        let Some((layout, loose)) = self.desk.edit(&EDITS[which], from) else { return (which, None) };
        if layout.world.segments.len() < self.least {
            return (which, None);
        }
        let words: Vec<Bits> = layout.world.segments.iter().map(|w| w.moves.clone()).collect();
        let pairs = pairs(&layout, &mut self.desk.mixer);
        let timing = Timing::free(layout.world.segments.clone(), self.desk.without, |s, v| pairs[v].has(s));
        self.memory.tidy();
        let Ok(plan) = Plan::with(&timing, &mut self.memory) else {
            *work += TRIAL * words.len();
            return (which, None);
        };
        let tables = Tables::with(&plan, &mut self.memory);
        let mut b = Builder::new(&plan, &tables, &SQUEEZERS.map(|s| s.1), self.desk.mixer.below(1 << 30) as u64);
        let state = if layout.cells.is_empty() { b.start(3) } else { b.adopt(&layout, loose, self.desk.locked) };
        let first = b.steps;
        let locked = self.desk.locked;
        let state = state.filter(|state| locked == 0 || look(&b.layout(state), locked) == was);
        let site = state.map(|state| {
            let was = b.held(&state, locked);
            let loads = b.loads(&state);
            let mut found = Found { energy: b.energy(&state), rank: ranked(&loads), best: state.clone(), state };
            while b.steps < first + TRIAL {
                let heat = HEAT * (1.0 - (b.steps - first) as f64 / TRIAL as f64);
                if let Some(next) = b.turn(&found, heat).filter(|next| locked == 0 || b.held(next, locked) == was) {
                    b.accept(&mut found, next, f64::INFINITY);
                }
            }
            Site::new(b.layout(&found.best))
        }).filter(|site| self.same.is_none() || arrows(&site.layout) == self.same);
        *work += (b.steps + PLANNING) * words.len();
        (which, site)
    }
}

/// Goes on from a flyer for so many seconds, with every builder on a thread of its own. Also says what it did: the flyers that it has, and
/// how often it tried each edit, kept the flyer, and that was the lightest one so far.
pub fn explore(start: &Layout, without: Without, rules: &Rules, seconds: f64, seed: u64, watch: Watch) -> (Layout, String) {
    let began = std::time::Instant::now();
    let memories = Mutex::new(Memory::shared(BUILDERS));
    let all = crew::threads(BUILDERS, async |crew| {
        let mut explorer = Explorer::new(start, without, rules, seed, crew.me);
        explorer.memory = memories.lock().unwrap().pop().expect("one for each");
        explorer.until = Some(began + std::time::Duration::from_secs_f64(seconds));
        loop {
            explorer.go(&crew, 1, watch).await;
            if crew.share(0..crew.count, began.elapsed().as_secs_f64() >= seconds).await.contains(&true) {
                return explorer;
            }
        }
    });
    let pls = |sites: &[Site]| sites.iter().map(|s| s.loads[0].to_string()).collect::<Vec<_>>().join(" ");
    let mut did: String = all[0].pool.0.iter().map(|(n, sites)| format!("{n} segments: PL {}\n", pls(sites))).collect();
    for (e, name) in EDITS.iter().map(|e| e.name).enumerate() {
        did += &format!("{name:6} {:?}\n", [0, 1, 2].map(|i| all.iter().map(|a| a.used[e][i]).sum::<usize>()));
    }
    (all[0].best().clone(), did)
}

impl Builder<'_> {
    /// The blocks of the first segments and the pistons that move them.
    fn held(&self, state: &State, locked: usize) -> Look {
        let place = |at: &super::At| [at.0 as i32, at.1, 0];
        let mut cells: Vec<_> = state.glue[..locked].iter().enumerate().flat_map(|(s, glue)| glue.iter().map(move |at| (s, Kind::Glue, place(at)))).collect();
        cells.extend(state.sources.iter().flatten().filter(|o| o.segment < locked).map(|o| (o.segment, o.kind, place(&o.at))));
        let world = |p: &super::Placed| &self.plan.world.pistons[p.spot];
        let mut pistons: Vec<_> = state.pistons.iter().filter(|p| world(p).victim < locked).map(|p| (world(p).victim, world(p).sticky, world(p).face, place(&p.at))).collect();
        cells.sort_unstable();
        pistons.sort_unstable();
        (cells, pistons)
    }

    /// The flyer with the segments of this plan, as far as it fits, and the rest put in again. The first segments keep all their blocks.
    fn adopt(&mut self, layout: &Layout, loose: Bits, locked: usize) -> Option<State> {
        self.points = true; // it gives up soon
        let (mut state, todo) = self.read_part(layout, loose)?;
        let before = state.clone();
        let all: Vec<usize> = (0..self.n).collect();
        self.join(&before, &mut state, &all)?;
        let mut state = self.finish(state, todo, 3)?;
        for &s in &all[locked..] { self.prune(&mut state, s); }
        Some(state)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::import;

    #[test]
    fn nothing_is_pushed_by_redstone_blocks_that_are_left_out() {
        let words = ["1010001010100010", "0010101000101010", "1000101010001010", "1010100010101000"].map(crate::construct::timing::word);
        let plates = |names: &[&str]| {
            let timing = Timing::free(words.iter().map(|w| Track::new(16, w.clone())).collect(), Without::read(names.iter().copied()).unwrap(), |_, _| true);
            Plan::with(&timing, &mut Memory::default()).unwrap_or_else(|e| panic!("{e}")).spots.iter().filter(|s| s.plate > 0).count()
        };
        assert!(plates(&[]) > 0);
        assert_eq!(plates(&["redstone"]), 0);
    }

    #[test]
    fn it_keeps_all_segments_if_asked() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl6/ring8_2p5.flyer");
        let start = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let explorer = crew::threads(2, async |crew| {
            let mut explorer = Explorer::new(&start, Without::default(), &Rules { keep: true, ..Rules::default() }, 1, crew.me);
            explorer.go(&crew, 2, &|_, _| ()).await;
            explorer
        }).remove(0);
        assert!(explorer.pool.0.keys().all(|&size| size >= start.world.segments.len()));
        assert!(explorer.pool.0.values().map(Vec::len).sum::<usize>() > 1, "it found nothing at all");
    }

    #[test]
    fn locked_segments_and_the_graph_stay_as_they_are() {
        for (file, locked, same) in [("pl11/nineteen_segments_3bps", vec![1, 0, 2], false), ("pl6/ring8_2p5", vec![2], false), ("pl6/ring8_2p5", vec![], true),
            ("pl6/ring8_2p5", vec![2], true), ("pl16/six_segments_3p33", vec![2, 1], true)] {
            let file = format!("{}/../flyers/bank/{file}.flyer", env!("CARGO_MANIFEST_DIR"));
            let start = import::layout(&fastflyer::Flyer::load(&file).unwrap()).unwrap();
            let rules = Rules { same, locked: locked.clone(), ..Rules::default() };
            // The glue of every segment is found again in the file.
            let flyer = fastflyer::Flyer::load(&file).unwrap();
            let glue: Vec<_> = flyer.blocks().into_iter().filter(|(_, b)| matches!(b.kind(), fastflyer::Kind::Slime | fastflyer::Kind::Honey)).map(|b| [b.0.x, b.0.y, b.0.z]).collect();
            let corner = [0, 1, 2].map(|k| glue.iter().map(|p| p[k]).min().unwrap());
            let mut sizes = vec![0; start.world.segments.len()];
            for p in &glue { sizes[start.segment_at(&flyer, [0, 1, 2].map(|k| (p[k] - corner[k]) as i32)).unwrap()] += 1; }
            assert!((0..sizes.len()).all(|s| sizes[s] == start.cells.iter().filter(|c| c.segment == s && c.kind == Kind::Glue).count()));
            let explorer = crew::threads(2, async |crew| {
                let mut explorer = Explorer::new(&start, Without::default(), &rules, 1, crew.me);
                explorer.go(&crew, 3, &|_, _| ()).await;
                explorer
            }).remove(0);
            let first = Explorer::new(&start, Without::default(), &rules, 1, 0).best.layout;
            let sites: Vec<&Site> = explorer.pool.0.values().flatten().collect();
            println!("{file} {locked:?}: {} sites, edits {:?}", sites.len(), explorer.used);
            assert!(same || sites.len() > 1, "it found nothing at all");
            assert!(explorer.same.is_some() == same && ranked(&first.loads()) == ranked(&start.loads()));
            assert!(explorer.used[0][0] > 0);
            for site in sites {
                assert_eq!(look(&site.layout, locked.len()), look(&first, locked.len()));
                assert!((0..locked.len()).all(|s| site.layout.world.segments[s].moves == first.world.segments[s].moves));
                assert!(!same || arrows(&site.layout) == arrows(&first));
            }
        }
    }

    #[test]
    fn a_flyer_gets_lighter_blocks_with_the_same_graph_and_a_locked_segment() {
        // A quick build is never as light as it gets.
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl16/six_segments_3p33.flyer");
        let timing = Timing::of(&import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap()).unwrap();
        let start = crate::construct::build::build(&Plan::new(&timing).unwrap(), 200, 1, None).unwrap();
        let better = |locked: usize| {
            let rules = Rules { same: true, locked: vec![locked], ..Rules::default() };
            let explorer = crew::threads(2, async |crew| {
                let mut explorer = Explorer::new(&start, Without::default(), &rules, 1, crew.me);
                explorer.go(&crew, 2, &|_, _| ()).await;
                explorer
            }).remove(0);
            explorer.best.loads < ranked(&start.loads())
        };
        assert!([0, 1].into_iter().all(better));
    }

    #[test]
    fn a_flyer_that_does_not_fly_is_never_the_lightest() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl6/ring8_2p5.flyer");
        let start = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let mut bad = start.clone();
        bad.pistons.truncate(3);
        bad.world.pistons.truncate(3);
        let explorer = Explorer::new(&start, Without::default(), &Rules::default(), 1, 0);
        assert!(Site::new(bad.clone()).loads < explorer.best.loads);
        assert!(!explorer.sound(&Site::new(bad)) && explorer.sound(&Site::new(start)));
    }

    #[test]
    fn it_flies_as_fast_without_the_blocks_that_are_left_out() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl6/ring8_2p5.flyer");
        let start = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        for blocks in ["honey rod", "slime observer", "piston", "sticky redstone"] {
            let without = Without::read(blocks.split(' ')).unwrap();
            let best = crew::threads(2, async |crew| {
                let mut explorer = Explorer::new(&start, without, &Rules::default(), 1, crew.me);
                explorer.go(&crew, 1, &|_, _| ()).await;
                explorer
            }).remove(0).best;
            let (layout, loads) = (&best.layout, &best.loads);
            assert!(loads[0] < 30, "nothing without {blocks}");
            assert_eq!(layout.problems(), Vec::<String>::new());
            assert!(layout.cells.iter().all(|c| !without.bars(c.kind, layout.world.slime[c.segment])));
            assert!(layout.world.pistons.iter().all(|p| !without.piston(p.sticky)));
            let (c, moves) = (layout.world.c, layout.world.segments[0].made(layout.world.c));
            assert!(layout.flies(loads[0], 1, 10));
            assert_eq!(moves * start.world.c, start.world.segments[0].made(start.world.c) * c);
        }
    }
}
