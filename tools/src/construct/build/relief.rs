//! A try-out of another explorer mode, only on the command line (`graph-construct explore --relief`). It asks why the heaviest segments are heavy,
//! and only makes changes that take something off them: what one of them does goes to another segment that has room for it. Changes that cannot
//! work are dropped before anything is built, and a changed flyer gets a few dozen steps, at the heavy places, instead of 300 anywhere.
use super::crew::{parts, Pack};
use super::explore::{pairs, Desk, Site, HEAT, PLANNING};
use super::{Bits, Builder, State, Job, Placed, Found, Lane, Layout, Mixer, Cell, Kind, Memory, Plan, Tables, SQUEEZERS, ranked, price};
use crate::construct::{physics::Track, ways::Ways};
use std::cmp::Reverse;

/// What makes a heavy segment heavy, and can be done by others: pistons that make these moves of `victim`. Without them it is `relief` blocks lighter.
#[derive(Clone)]
pub(super) struct Burden {
    heavy: usize,
    victim: usize,
    ticks: Bits,
    relief: usize,
}

parts! {
    Burden { heavy victim ticks relief }
}

/// What can be changed, and how many turns it gets. The last ones are those of the usual explorer mode.
pub(super) const CHANGES: [(&str, usize); 8] =
    [("none", 2), ("helper", 5), ("split", 3), ("give", 3), ("goes", 2), ("word", 1), ("join", 1), ("half", 1)];

/// Numbers to try out, from the environment: `RELIEF=steps,random,drop`.
pub(super) struct Numbers {
    /// Steps to hand over what can be handed over, and squeezers after that.
    relieve: usize,
    random: usize,
    /// A change is dropped if the flyer is so much heavier than before once the heavy segments are relieved, in PL.
    drop: f64,
    /// How much it counts that a heavy flyer is easy to relieve, in PL.
    ease: f64,
}

impl Numbers {
    pub fn read() -> Self {
        let given: Vec<f64> = std::env::var("RELIEF").map_or(vec![], |s| s.split(',').map(|n| n.parse().expect("RELIEF=40,60,2,0")).collect());
        let one = |i: usize, usual: f64| given.get(i).copied().unwrap_or(usual);
        Numbers { relieve: one(0, 40.0) as usize, random: one(1, 60.0) as usize, drop: one(2, 2.0), ease: one(3, 0.0) }
    }
}

impl Builder<'_> {
    /// What can be taken off segment s: the pistons that make a share of the moves of a segment, the flyer without those, and how much lighter it
    /// makes segment s. The most first.
    fn burdens(&mut self, state: &State, s: usize, load: usize) -> Vec<(usize, Vec<Job>, State)> {
        let holds = |p: &&Placed| self.plan.world.pistons[p.spot].victim == s || p.needs.iter().any(|n| n.0 == s);
        let mut shares: Vec<(usize, usize)> = state.pistons.iter().filter(holds).map(|p| (p.job.0, p.job.1)).collect();
        shares.sort_unstable();
        shares.dedup();
        let mut out = vec![];
        for share in shares {
            let mut bare = state.clone();
            let jobs: Vec<Job> = state.pistons.iter().map(|p| p.job).filter(|job| (job.0, job.1) == share).collect();
            if self.remove(&mut bare, |p| (p.job.0, p.job.1) == share) {
                let relief = load.saturating_sub(self.loads(&bare)[s]);
                if relief > 0 {
                    out.push((relief, jobs, bare));
                }
            }
        }
        out.sort_by_key(|b| Reverse(b.0));
        out
    }

    /// Puts what the heaviest segments do elsewhere for as long as that makes the flyer lighter, and at most until step `end`. Says what is left on
    /// them, and how hard that is to get off: how much heavier it would make the flyer, as a part of its energy.
    fn relieve(&mut self, found: &mut Found, end: usize) -> (f64, Vec<Burden>) {
        'again: loop {
            let loads = self.loads(&found.state);
            let most = loads.iter().copied().max().unwrap_or(0);
            let (mut ease, mut left) = (0f64, vec![]);
            for s in (0..self.n).filter(|&s| loads[s] == most) {
                let mut least = 1.0f64;
                for (relief, jobs, bare) in self.burdens(&found.state, s, most) {
                    let (group, share) = (jobs[0].0, jobs[0].1);
                    let group = &self.plan.groups[group];
                    left.push(Burden { heavy: s, victim: group.victim, ticks: group.shares[share].moves.clone(), relief });
                    if self.steps >= end {
                        continue;
                    }
                    let Some(next) = self.insert_all(bare, jobs, 2.0 * found.energy) else { continue };
                    let energy = self.energy(&self.loads(&next));
                    if energy < found.energy * (1.0 - 1e-9) {
                        self.accept(found, next, f64::INFINITY);
                        continue 'again;
                    }
                    least = least.min(energy / found.energy - 1.0);
                }
                ease = ease.max(least);
            }
            return (ease, left);
        }
    }
}

/// How far apart the blocks of two segments are.
fn apart(a: &[(Lane, i32)], b: &[(Lane, i32)]) -> i32 {
    a.iter().flat_map(|a| b.iter().map(move |b| (a.0.0 - b.0.0).abs() + (a.0.1 - b.0.1).abs() + (a.1 - b.1).abs() / 2)).min().unwrap_or(99)
}

/// The best way to cut a segment in two: which of its cells go to the other part. Both parts should weigh as much as possible, pistons at them
/// included. `to`: how far a cell is from where the part that goes should be, if that matters.
fn cut(layout: &Layout, s: usize, mixer: &mut Mixer, to: Option<&dyn Fn(&Cell) -> i32>) -> Option<Vec<usize>> {
    let cells: Vec<usize> = (0..layout.cells.len()).filter(|&i| layout.cells[i].segment == s).collect();
    let beside = |a: (Lane, i32), b: (Lane, i32)| (a.0.0 - b.0.0).abs() + (a.0.1 - b.0.1).abs() + (a.1 - b.1).abs() == 1;
    let at = |i: usize| (layout.cells[cells[i]].lane, layout.cells[cells[i]].x);
    let glue = |i: usize| layout.cells[cells[i]].kind == Kind::Glue;
    let next: Vec<Vec<usize>> = (0..cells.len()).map(|i| (0..cells.len()).filter(|&j| (glue(i) || glue(j)) && beside(at(i), at(j))).collect()).collect();
    let weight: Vec<i32> = (0..cells.len()).map(|i| 1 + layout.pistons.iter().filter(|p| {
        (p.0.0 - at(i).0.0).abs() + (p.0.1 - at(i).0.1).abs() <= 1 && (p.1 - at(i).1).abs() <= 2
    }).count() as i32).collect();
    let mut best: Option<(i32, Vec<usize>)> = None;
    for i in 0..cells.len() {
        for &j in &next[i] {
            // Is it in two parts without this joint?
            let (mut part, mut todo) = (vec![false; cells.len()], vec![i]);
            part[i] = true;
            while let Some(k) = todo.pop() {
                for &l in next[k].iter().filter(|&&l| (k, l) != (i, j)) {
                    if !part[l] {
                        part[l] = true;
                        todo.push(l);
                    }
                }
            }
            if part[j] {
                continue;
            }
            let one: i32 = (0..cells.len()).filter(|&k| part[k]).map(|k| weight[k]).sum();
            let other: i32 = weight.iter().sum::<i32>() - one;
            let mut value = 4 * one.min(if to.is_some() { one } else { other }) + mixer.below(8) as i32;
            if let Some(to) = to {
                // The part that goes is the one close to its new segment, and something has to stay.
                value = value.min(4 * other) - 8 * (0..cells.len()).filter(|&k| part[k]).map(|k| to(&layout.cells[cells[k]])).min().unwrap_or(99);
            }
            if best.as_ref().is_none_or(|b| value > b.0) {
                best = Some((value, (0..cells.len()).filter(|&k| part[k]).map(|k| cells[k]).collect()));
            }
        }
    }
    best.map(|b| b.1)
}

impl Desk {
    /// A flyer with a change that should take something off a heavy segment, and the segments whose blocks are only a hint. None if there is none
    /// that can work.
    fn aim(&mut self, which: &str, from: &Site) -> Option<(Layout, Bits)> {
        let usual = |name: &str| super::explore::EDITS.iter().position(|e| e.0 == name).unwrap();
        if let "none" | "word" | "join" | "half" = which {
            return self.edit(usual(which), from);
        }
        let (layout, c) = (&from.layout, from.layout.world.c);
        let (n, loads) = (layout.world.segments.len(), layout.loads());
        let most = loads.iter().copied().max()?;
        let words: Vec<Bits> = layout.world.segments.iter().map(|w| w.moves.clone()).collect();
        let mut blocks = vec![vec![]; n];
        layout.cells.iter().filter(|c| c.kind == Kind::Glue).for_each(|c| blocks[c.segment].push((c.lane, c.x)));
        let burden = match from.burdens.len() {
            0 => return self.edit(usual("word"), from),
            count => from.burdens[self.mixer.below(count).min(self.mixer.below(count))].clone(),
        };
        let heavy = burden.heavy;
        let moves = words[0].count();
        let room = |s: usize, blocks: usize| loads[s] + blocks < most;
        let mut next = layout.clone();
        match which {
            "helper" => {
                // A light segment moves at other ticks, so that it can do what a heavy one does.
                let mut options: Vec<(i32, usize, Bits)> = vec![];
                for s in (0..n).filter(|&s| s != heavy && s != burden.victim && room(s, 1)) {
                    let far = 4 * apart(&blocks[s], &blocks[burden.victim]);
                    let mut other = |word: Bits, change: i32| if word != words[s] && word.count() == moves {
                        options.push((far + change + self.mixer.below(12) as i32, s, word));
                    };
                    other(words[heavy].clone(), 6);
                    for t in words[s].iter() {
                        for by in [-2, -1, 1, 2] {
                            let to = (t as i32 + by).rem_euclid(c) as usize;
                            if !words[s].has(to) {
                                let mut word = words[s].clone();
                                word.remove(t);
                                word.add(to);
                                other(word, by.abs());
                            }
                        }
                    }
                }
                options.sort_by_key(|o| o.0);
                for (_, s, word) in options {
                    let mut new = words.clone();
                    new[s] = word;
                    let able = |ways: &mut Ways, word: &Bits| ways.able(word, &words[burden.victim], &burden.ticks, &new);
                    // What it can do already was tried.
                    if !able(&mut self.ways, &words[s]) && able(&mut self.ways, &new[s]) && self.ways.work(&new) {
                        next.world.segments[s] = Track::new(c, new[s].clone());
                        return Some((next, Bits::one(s)));
                    }
                }
                None
            }
            "split" => {
                // The new one has to be moved as well: the others need room for that.
                let left: usize = (0..n).map(|s| (most - 1).saturating_sub(loads[s])).sum();
                (left >= moves).then_some(())?;
                let part = cut(layout, heavy, &mut self.mixer, None)?;
                next.world.segments.push(layout.world.segments[heavy].clone());
                next.world.slime.push(self.without.glue().unwrap_or(!layout.world.slime[heavy]));
                for i in part { next.cells[i].segment = n; }
                Some((next, Bits::one(n)))
            }
            "give" => {
                // A part of it goes to another one that moves the same.
                let to = (0..n).filter(|&s| s != heavy && words[s] == words[heavy] && room(s, 2)).map(|s| (apart(&blocks[s], &blocks[heavy]) + self.mixer.below(4) as i32, s)).min()?.1;
                let close = |cell: &Cell| apart(&blocks[to], &[(cell.lane, cell.x)]);
                let part = cut(layout, heavy, &mut self.mixer, Some(&close))?;
                for i in part { next.cells[i].segment = to; }
                Some((next, Bits::one(to)))
            }
            "goes" => {
                // The one that does the least, if others can do that and have room for it. What moved it has less to do.
                (n > 2).then_some(())?;
                let mut does = vec![vec![]; n];
                for q in &layout.world.pistons {
                    if let Some(s) = q.roles[0].source(q.victim) {
                        does[s].push(q.victim);
                    }
                }
                let mut order: Vec<(usize, usize)> = (0..n).map(|s| (2 * does[s].len() + self.mixer.below(4), s)).collect();
                order.sort_unstable();
                for (_, s) in order {
                    let left: usize = (0..n).filter(|&o| o != s).map(|o| (most - 1).saturating_sub(loads[o])).sum();
                    let words: Vec<Bits> = (0..n).filter(|&i| i != s).map(|i| words[i].clone()).collect();
                    if left + 2 * moves >= 2 * does[s].len() && self.ways.work(&words) {
                        let names: Vec<Option<usize>> = (0..n).map(|i| (i != s).then_some(i - usize::from(i > s))).collect();
                        let words: Vec<Track> = (0..n).filter(|&i| i != s).map(|i| layout.world.segments[i].clone()).collect();
                        return Some((layout.onto(&words, &names), Bits::default()));
                    }
                }
                None
            }
            _ => unreachable!(),
        }
    }

    /// Makes one change to a flyer. Also says which one, and counts in `work` what it costs.
    pub(super) fn relieved(&mut self, from: &Site, memory: &mut Memory, numbers: &Numbers, work: &mut usize) -> (usize, Option<Site>) {
        let mut turn = self.mixer.below(CHANGES.iter().map(|e| e.1).sum());
        let which = CHANGES.iter().position(|e| { let own = turn < e.1; turn = turn.wrapping_sub(e.1); own }).unwrap();
        *work += 30;
        let Some((layout, loose)) = self.aim(CHANGES[which].0, from) else { return (which, None) };
        let words: Vec<Bits> = layout.world.segments.iter().map(|w| w.moves.clone()).collect();
        let pairs = pairs(&layout, &mut self.mixer);
        let timing = self.ways.timing(&words, &|s, v| pairs[v].has(s));
        *work += PLANNING * words.len();
        let Ok(plan) = Plan::with(&timing, memory) else { return (which, None) };
        let tables = Tables::with(&plan, memory);
        let mut b = Builder::new(&plan, &tables, &SQUEEZERS.map(|s| s.1), self.mixer.below(1 << 30) as u64);
        let first = b.steps;
        let site = b.adopt(&layout, loose, 0).and_then(|state| {
            let loads = b.loads(&state);
            let mut found = Found { energy: b.energy(&loads), rank: ranked(&loads), best: state.clone(), state };
            b.relieve(&mut found, first + numbers.relieve);
            if price::weight(&found.rank) > price::weight(&from.loads) + numbers.drop && found.rank.len() <= from.loads.len() {
                return None;
            }
            let start = b.steps;
            while b.steps < start + numbers.random {
                let heat = HEAT * (1.0 - (b.steps - start) as f64 / numbers.random as f64);
                if let Some(next) = b.turn(&found, heat) {
                    b.accept(&mut found, next, f64::INFINITY);
                }
            }
            (found.state, found.energy) = (found.best.clone(), b.energy(&found.rank));
            let end = b.steps + numbers.relieve;
            let (ease, mut burdens) = b.relieve(&mut found, end);
            burdens.sort_by_key(|b| Reverse(b.relief));
            let mut site = Site::new(b.layout(&found.best));
            (site.ease, site.burdens) = (numbers.ease * ease.min(1.0), burdens);
            Some(site)
        });
        *work += (b.steps - first) * words.len();
        (which, site)
    }
}
