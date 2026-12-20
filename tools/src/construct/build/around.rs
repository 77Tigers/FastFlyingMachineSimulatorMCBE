//! What the pistons of a share need around them. There may be more than a hundred sets of glue that can carry a piston, but they are made of the
//! same few dozen blocks. So every block gets its price once per place, and then a set only costs some additions.
use super::*;

/// A block near a piston, and what it has to be. `face`: an observer that faces the place, for a piston that faces this way.
#[derive(Clone, Copy, PartialEq)]
pub(super) struct Want {
    pub near: Near,
    pub what: usize,
    pub face: Option<i32>,
    /// Is it power? Then the block may be one that is there already, whatever it is.
    pub feed: Option<Atom>,
}

/// The numbers in here are those of `Around::wants`; the one after the last of them stands for nothing.
pub(super) struct Needs {
    /// The glue that it pushes or pulls.
    pub contact: usize,
    /// So many numbers per set of glue.
    pub long: usize,
    pub sets: Vec<u16>,
    /// The same for sets with one redstone block that also powers the piston, and which sets those come from.
    pub alone: Vec<u16>,
    pub from: Vec<usize>,
    pub feeds: Vec<u16>,
    /// All of them, each once.
    pub all: Vec<u16>,
    /// How far along x the blocks that it needs can be.
    pub far: i32,
}

/// What the spots of a share need, in their order.
pub(super) struct Around {
    pub wants: Vec<Want>,
    pub needs: Vec<Needs>,
}

/// What a block has to be to carry a piston.
fn what(n: &Near) -> usize {
    if n.behind() { ANY } else { GLUE }
}

impl Around {
    /// What any of these needs, each once.
    pub fn used<'a>(&self, needs: impl Iterator<Item = &'a Needs>) -> Vec<usize> {
        let mut used = vec![false; self.wants.len()];
        needs.flat_map(|n| &n.all).for_each(|&i| used[i as usize] = true);
        (0..used.len()).filter(|&i| used[i]).collect()
    }

    pub fn new(plan: &Plan, spots: &[usize]) -> Self {
        let mut wants: Vec<Want> = vec![];
        let needs = spots.iter().map(|&spot| {
            let (spot, piston) = (&plan.spots[spot], &plan.world.pistons[spot]);
            let mut all = vec![];
            let mut number = |near: Near, what: usize, face: Option<i32>, feed: Option<Atom>| {
                let want = Want { near, what, face, feed };
                let i = wants.iter().position(|w| *w == want).unwrap_or_else(|| {
                    wants.push(want);
                    wants.len() - 1
                }) as u16;
                if !all.contains(&i) {
                    all.push(i);
                }
                i
            };
            let contact = number(Near { segment: piston.victim, side: false, dx: spot.contact + spot.plate }, GLUE, None, None) as usize;
            let long = spot.covers.iter().map(Vec::len).max().unwrap_or(0).max(1);
            let (mut sets, mut alone, mut from) = (vec![], vec![], vec![]);
            for (k, set) in spot.covers.iter().enumerate() {
                let first = sets.len();
                sets.extend(set.iter().map(|n| number(*n, what(n), None, None)));
                sets.resize(first + long, u16::MAX);
                if let Some(i) = set.iter().position(|n| spot.both(n)) {
                    alone.extend_from_slice(&sets[first..]);
                    alone[from.len() * long + i] = number(set[i], BLOCK, None, None);
                    from.push(k);
                }
            }
            let feeds = spot.feeds.iter().map(|f| number(f.near, f.kind(), f.direct.then_some(piston.face), Some(f.atom()))).collect();
            Needs { contact, long, sets, alone, from, feeds, all, far: spot.far() }
        }).collect();
        let mut around = Around { wants, needs };
        let none = around.wants.len() as u16;
        around.needs.iter_mut().flat_map(|n| n.sets.iter_mut().chain(&mut n.alone)).filter(|i| **i == u16::MAX).for_each(|i| *i = none);
        around
    }
}

/// The least that any of these sets costs: `extra` and the prices of its blocks.
#[inline(always)]
fn least(sets: &[u16], long: usize, extra: impl Iterator<Item = f64>, prices: &[f64]) -> f64 {
    sets.chunks_exact(long).zip(extra).map(|(set, extra)| extra + set.iter().map(|&i| prices[i as usize]).sum::<f64>()).fold(f64::INFINITY, f64::min)
}

/// A small random number for a piston in some place: it makes that look a bit more expensive.
fn noise(seed: u64, spot: usize, at: At) -> f64 {
    let place = (at.0 as u64) << 16 ^ at.1 as u64;
    Mixer(seed ^ place.wrapping_mul(0x9e3779b97f4a7c15) ^ (spot as u64).wrapping_mul(0xd6e8feb86659fd93)).below(64) as f64 / 256.0
}

/// What the places for a piston are chosen by.
pub(super) struct Market<'a> {
    pub around: &'a Around,
    /// Those of its wants that the options have.
    pub wants: &'a [usize],
    /// The spots that the piston can have, and what each costs as a rider with each set of glue.
    pub options: &'a [(usize, &'a Needs)],
    pub riding: &'a [Vec<f64>],
    pub costs: &'a [Costs],
    pub loads: &'a [usize],
    /// It may cost this much, and so many places are enough.
    pub room: f64,
    pub tries: usize,
}

impl Builder<'_> {
    /// The places that cost least: the price, the number of the option and the place. Also whether there are none only because all cost too much.
    pub(super) fn cheapest(&mut self, state: &State, job: Job, atoms: &[(Atom, At)], area: &Area, w: &Window, market: &Market) -> (Vec<(f64, usize, At)>, bool) {
        let &Market { around, wants, options, riding, costs, loads, room, tries } = market;
        let (plan, seed) = (self.plan, self.mixer.next());
        let (words, sides, count) = (w.words, w.sides(), around.wants.len() + 1);
        // What more blocks cost, at hand for the first ones.
        let table: Vec<[f64; 16]> = (0..self.n).map(|s| std::array::from_fn(|c| self.price.extra(loads, s, c as u16))).collect();
        let extra = |s: usize, c: u16| table[s].get(c as usize).copied().unwrap_or_else(|| self.price.extra(loads, s, c));
        // Where the power is that they want.
        let mut sources: Vec<(Atom, Vec<u64>)> = vec![];
        let power: Vec<usize> = around.wants.iter().map(|want| want.feed.map_or(0, |feed| sources.iter().position(|s| s.0 == feed).unwrap_or_else(|| {
            let mut board = w.board();
            atoms.iter().filter(|a| a.0 == feed).for_each(|a| w.set(&mut board, a.1));
            sources.push((feed, board));
            sources.len() - 1
        }))).collect();
        // Where a want can be had, or has been met if it is power, for a piston at any x of a lane.
        let mask = |i: usize, lane: usize, k: usize| {
            let want = &around.wants[i];
            let board = match want.feed {
                Some(_) => &sources[power[i]].1,
                None if want.what == GLUE => &costs[want.near.segment].glue,
                None if want.what == ANY => &costs[want.near.segment].any,
                None => return u64::MAX,
            };
            moved(|k| if want.near.side { sides.iter().fold(0, |set, &d| set | board[(lane + k).wrapping_add(d)]) } else { board[lane + k] }, k, words, -want.near.dx)
        };
        let price = |i: usize, lane: usize, x: i32, at: At| {
            let want = &around.wants[i];
            let c = match want.face {
                Some(face) => behind(at, want.near.dx, face).map(|(_, p)| costs[want.near.segment].at(want.what, p)).min().unwrap(),
                None => costs[want.near.segment].least(want.what, lane, x + want.near.dx, want.near.side),
            };
            extra(want.near.segment, c)
        };
        let mut contacts: Vec<usize> = options.iter().map(|o| o.1.contact).collect();
        contacts.sort_unstable();
        contacts.dedup();
        let lightest: Vec<f64> = riding.iter().map(|r| r.iter().copied().fold(f64::INFINITY, f64::min)).collect();
        let (mut masks, mut prices, mut places) = (vec![u64::MAX; count], vec![0.0; 64 * count], vec![0; options.len()]);
        // Places are only checked when they would be among the best.
        let (mut best, mut heavy): (Vec<(f64, usize, At)>, Vec<(usize, At)>) = (vec![], vec![]);
        let mut near: (usize, Vec<(Atom, At)>) = (usize::MAX, vec![]);
        let mut free = |spot: usize, at: At| {
            if near.0 != at.0 {
                let beside = |i: usize| i == at.0 || SIDE.iter().any(|&d| at.0.wrapping_add(d) == i);
                near = (at.0, atoms.iter().copied().filter(|a| beside(a.1.0)).collect());
            }
            self.allowed(state, &near.1, Atom::Piston(spot), at)
        };
        area.lanes(w, |lane, i| for k in 0..words {
            contacts.iter().for_each(|&c| masks[c] = mask(c, lane, k));
            let mut inside = area.bits(w, k);
            if atoms.is_empty() {
                inside &= w.find((number((MIDDLE, MIDDLE)), MIDDLE)).filter(|f| f.0 == lane + k).map_or(0, |f| 1 << f.1);
            }
            if contacts.iter().all(|&c| masks[c] & inside == 0) {
                continue;
            }
            wants.iter().for_each(|&i| masks[i] = mask(i, lane, k));
            let mut all = 0;
            for (places, (_, needs)) in places.iter_mut().zip(options) {
                *places = masks[needs.contact] & inside;
                if *places != 0 {
                    *places &= needs.sets.chunks_exact(needs.long).fold(0, |any, set| any | set.iter().fold(u64::MAX, |all, &i| all & masks[i as usize]));
                }
                all |= *places;
            }
            loads::each(all, |bit| {
                let x = (64 * k + bit) as i32;
                let (at, prices) = ((i, w.x(x)), &mut prices[bit * count..][..count]);
                for &i in wants {
                    let shut = around.wants[i].feed.is_none() && masks[i] >> bit & 1 == 0;
                    prices[i] = if shut { f64::INFINITY } else { price(i, lane, x, at) };
                }
            });
            for (o, (&places, &(spot, needs))) in places.iter().zip(options).enumerate() {
                let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
                loads::each(places, |bit| {
                    let at = (i, w.x((64 * k + bit) as i32));
                    let prices = &prices[bit * count..][..count];
                    let mut cost = prices[needs.contact];
                    for j in 0..want.plate {
                        let block = costs[victim].least(BLOCK, lane, (64 * k + bit) as i32 + want.contact + j, false);
                        // In a longer row the first ones hang on the last.
                        cost += if block == 0 { 0.0 } else if block == FAR && want.plate == 1 { f64::INFINITY } else { extra(victim, 1) };
                    }
                    if cost == f64::INFINITY {
                        return;
                    }
                    let last = best.last().filter(|_| best.len() == tries).copied();
                    if last.is_some_and(|last| cost + lightest[o] > last.0) {
                        return;
                    }
                    let alone = least(&needs.alone, needs.long, needs.from.iter().map(|&k| riding[o][k]), prices);
                    let sets = least(&needs.sets, needs.long, riding[o].iter().copied(), prices);
                    let met = needs.feeds.iter().any(|&f| masks[f as usize] >> bit & 1 == 1);
                    let power = if met { 0.0 } else { needs.feeds.iter().map(|&f| prices[f as usize]).fold(f64::INFINITY, f64::min) };
                    cost += alone.min(sets + power);
                    if cost > room || cost == f64::INFINITY {
                        if best.is_empty() && cost > room {
                            heavy.push((o, at));
                        }
                        return;
                    }
                    let new = (cost * (1.0 + noise(seed, spot, at)), o, at);
                    let less = |a: &(f64, usize, At), b: &(f64, usize, At)| a.0.total_cmp(&b.0).then((a.1, a.2).cmp(&(b.1, b.2))).is_lt();
                    if last.is_none_or(|last| less(&new, &last)) && free(spot, at) && self.repeats(state, job, spot, at) {
                        best.insert(best.partition_point(|b| less(b, &new)), new);
                        best.truncate(tries);
                    }
                });
            }
        });
        let filled = best.is_empty() && heavy.into_iter().any(|(o, at)| free(options[o].0, at));
        (best, filled)
    }

    /// What a piston costs as a rider, with each set of glue that can carry it.
    pub(super) fn riding(&self, spot: usize, around: &Around, needs: &Needs, (own, ride): &(Vec<usize>, Vec<u16>), loads: &[usize]) -> Vec<f64> {
        let (c, clock) = (self.plan.world.c as usize, self.tables.clock);
        let rides = &self.tables.rides[spot];
        // Per block and role: the ticks at which it carries the piston.
        let size = rides.len() * clock;
        let mut ticks = vec![0u64; (around.wants.len() + 1) * size];
        for &i in &needs.all {
            for (to, role) in ticks[i as usize * size..].chunks_exact_mut(clock).zip(rides) {
                self.taken(role, &around.wants[i as usize].near).into_iter().for_each(|ticks| to.copy_from_slice(ticks));
            }
        }
        let none = around.wants.len();
        let segment = |i: usize| if i == none { usize::MAX } else { around.wants[i].near.segment };
        let mut count = vec![0u16; c];
        let mut known: HashMap<(usize, Vec<u64>), f64> = HashMap::new();
        let mut key = vec![];
        needs.sets.chunks_exact(needs.long).map(|set| {
            let all = || [needs.contact].into_iter().chain(set.iter().map(|&i| i as usize)).filter(|&i| i != none);
            // In the order of the segments.
            let mut sum = 0.0;
            let mut last = None;
            while let Some(s) = all().map(segment).filter(|&s| last.is_none_or(|last| s > last)).min() {
                last = Some(s);
                key.clear();
                key.resize(size, 0);
                for i in all().filter(|&i| segment(i) == s) {
                    key.iter_mut().zip(&ticks[i * size..]).for_each(|(to, ticks)| *to |= ticks);
                }
                let known = known.entry((s, std::mem::take(&mut key)));
                sum += *known.or_insert_with_key(|(_, ticks)| {
                    count.copy_from_slice(&ride[s * c..(s + 1) * c]);
                    ticks.iter().enumerate().for_each(|(w, &ticks)| loads::each(ticks, |t| count[64 * (w % clock) + t] += 1));
                    self.price.of(own[s] + *count.iter().max().unwrap() as usize) - self.price.of(loads[s])
                });
            }
            sum
        }).collect()
    }
}
