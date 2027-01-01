//! What the pistons of a share need around them. There may be more than a hundred sets of glue that can carry a piston, but they are made of the
//! same few dozen blocks. So every block gets its price once per place, and then a set only costs some additions.
use super::{Near, Atom, ANY, GLUE, PLATE, Plan, BLOCK, HashMap, HashSet, Arc, At, Mixer, Costs, Builder, State, Weights, Job, Area, Window, moved, behind, SIDE, number, MIDDLE, loads, OBSERVER, FAR, places, beyond, Link};

/// A block near a piston, and what it has to be. `face`: an observer that faces the place, for a piston that faces this way.
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
pub(super) struct Want {
    pub near: Near,
    pub what: usize,
    pub face: Option<i32>,
    /// Is it power? Then the block may be one that is there already, whatever it is.
    pub feed: Option<Atom>,
    /// Power that comes from another segment through this block.
    pub link: Option<(Link, Atom)>,
}

/// The numbers in here are those of `Around::wants`; the one after the last of them stands for nothing.
#[derive(Clone, PartialEq, Eq, Hash)]
pub(super) struct Needs {
    /// Redstone blocks before that glue: so many, from so far on.
    pub plate: i32,
    pub front: i32,
    /// The glue that it pushes or pulls.
    pub contact: usize,
    /// So many numbers per set of glue.
    pub long: usize,
    pub sets: Vec<u32>,
    /// The same for sets with one redstone block that also powers the piston, and which sets those come from.
    pub alone: Vec<u32>,
    pub from: Vec<usize>,
    pub feeds: Vec<u32>,
    /// All of them, each once.
    pub all: Vec<u32>,
    /// How far along x the blocks that it needs can be.
    pub far: i32,
}

/// What the spots of a share need. Many need the same, as they only differ in what the other pistons of their column do.
pub(super) struct Around {
    pub wants: Vec<Want>,
    pub needs: Vec<Needs>,
    /// Which of these each spot has.
    pub of: Vec<usize>,
    /// Spots with the same number here need the same and are carried at the same ticks by the same blocks, so they cost the same as riders. How
    /// many numbers there are.
    pub alike: Vec<usize>,
    pub kinds: usize,
}

/// What a block has to be to carry a piston.
fn what(n: &Near) -> usize {
    if n.behind() { ANY } else { GLUE }
}

impl Around {
    /// What any of these needs, each once.
    pub fn used(&self, needs: impl Iterator<Item = usize>) -> Vec<usize> {
        let mut used = vec![false; self.wants.len()];
        needs.flat_map(|n| &self.needs[n].all).for_each(|&i| used[i as usize] = true);
        (0..used.len()).filter(|&i| used[i]).collect()
    }

    pub fn new(plan: &Plan, spots: &[usize], rides: &[Vec<Arc<Vec<u64>>>]) -> Self {
        let mut wants: Vec<Want> = vec![];
        // In large flyers there are thousands of them.
        let mut numbers: HashMap<Want, u32> = HashMap::new();
        let mut needs: Vec<Needs> = spots.iter().map(|&spot| {
            let (spot, piston) = (&plan.spots[spot], &plan.world.pistons[spot]);
            let (mut all, mut seen) = (vec![], HashSet::new());
            let mut number = |near: Near, what: usize, face: Option<i32>, feed: Option<(Atom, Option<(usize, Atom)>)>| {
                let link = feed.and_then(|f| f.1).map(|(relay, block)| (plan.world.relays[relay], block));
                let feed = feed.map(|f| f.0);
                let want = Want { near, what, face, feed, link };
                let i = *numbers.entry(want).or_insert_with(|| {
                    wants.push(want);
                    (wants.len() - 1) as u32
                });
                if seen.insert(i) {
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
                sets.resize(first + long, u32::MAX);
                if let Some(i) = set.iter().position(|n| spot.both(n)) {
                    alone.extend_from_slice(&sets[first..]);
                    alone[from.len() * long + i] = number(set[i], BLOCK, None, None);
                    from.push(k);
                }
            }
            let mut feeds: Vec<u32> = spot.feeds.iter().map(|f| number(f.near, f.kind(), f.direct.then_some(piston.face), Some((f.atom(), f.relay.zip(f.passer()))))).collect();
            feeds.extend(spot.shared.iter().map(|&(q, near)| number(near, GLUE, None, Some((Atom::Shared(q), None)))));
            Needs { plate: spot.plate, front: spot.contact, contact, long, sets, alone, from, feeds, all, far: spot.far() }
        }).collect();
        let none = wants.len() as u32;
        needs.iter_mut().flat_map(|n| n.sets.iter_mut().chain(&mut n.alone)).filter(|i| **i == u32::MAX).for_each(|i| *i = none);
        let mut known = HashMap::new();
        let mut around = Around { wants, needs: vec![], of: vec![], alike: vec![], kinds: 0 };
        for one in needs {
            let i = *known.entry(one).or_insert_with_key(|one| {
                around.needs.push(one.clone());
                around.needs.len() - 1
            });
            around.of.push(i);
        }
        let mut known = HashMap::new();
        for (&spot, &needs) in spots.iter().zip(&around.of) {
            // The same ticks are nearly always the same list.
            let next = known.len();
            around.alike.push(*known.entry((needs, rides[spot].iter().map(Arc::as_ptr).collect::<Vec<_>>())).or_insert(next));
        }
        around.kinds = known.len();
        around
    }
}

/// The least that any of these sets costs: `extra` and the prices of its blocks.
#[inline(always)]
fn least(sets: &[u32], long: usize, extra: impl Iterator<Item = f64>, prices: &[f64]) -> f64 {
    sets.chunks_exact(long).zip(extra).map(|(set, extra)| extra + set.iter().map(|&i| prices[i as usize]).sum::<f64>()).fold(f64::INFINITY, f64::min)
}

/// A small random number for a piston in some place: it makes that look a bit more expensive.
fn noise(seed: u64, spot: usize, at: At) -> f64 {
    let place = (at.0 as u64) << 16 ^ at.1 as u64;
    Mixer(seed ^ place.wrapping_mul(0x9e37_79b9_7f4a_7c15) ^ (spot as u64).wrapping_mul(0xd6e8_feb8_6659_fd93)).below(64) as f64 / 256.0
}

/// What the places for a piston are chosen by.
pub(super) struct Market<'a> {
    pub around: &'a Around,
    /// Those of its wants that the options have.
    pub wants: &'a [usize],
    /// The spots that the piston can have with the numbers of their needs and of those that are alike, and what each of those costs as a rider with
    /// each set of glue.
    pub options: &'a [(usize, usize, usize)],
    pub riding: &'a [Vec<f64>],
    pub costs: &'a [Costs],
    pub loads: &'a [usize],
    /// It may cost this much, and so many places are enough.
    pub room: f64,
    pub tries: usize,
}

/// Options that cost the same in every place, but for the noise.
struct Alike<'a> {
    ride: &'a [f64],
    /// What they cost at least as riders.
    lightest: f64,
    options: Vec<usize>,
}

/// Where a piston could go, and what it costs there at least. `masks`: where those of its lane begin.
struct Place {
    least: f64,
    lane: usize,
    x: i32,
    at: At,
    masks: usize,
}

impl Builder<'_> {
    /// The places that cost least: the price, the number of the option and the place. Also whether there are none only because all cost too much,
    /// if `settled` does not say so already.
    pub(super) fn cheapest(&mut self, state: &State, job: Job, atoms: &[(Atom, At)], area: &Area, w: &Window, market: &Market) -> (Vec<(f64, usize, At)>, bool) {
        let &Market { around, wants, options, riding, costs, loads, room, tries } = market;
        let (plan, seed) = (self.plan, self.mixer.next());
        let (words, sides, count) = (w.words, w.sides(), around.wants.len() + 1);
        // What more blocks cost, at hand for the first ones.
        let table: Vec<[f64; 16]> = (0..self.n).map(|s| std::array::from_fn(|c| self.price.extra(loads, s, c as u16))).collect();
        let extra = |s: usize, c: u16| table[s].get(c as usize).copied().unwrap_or_else(|| self.price.extra(loads, s, c));
        // Where the power is that they want. Most of it is nowhere yet, so it is met nowhere.
        let mut sources: Vec<(Atom, Vec<u64>)> = vec![];
        for &(atom, at) in atoms.iter().filter(|a| a.0.is_power()) {
            let i = sources.iter().position(|s| s.0 == atom).unwrap_or_else(|| {
                sources.push((atom, w.board()));
                sources.len() - 1
            });
            w.set(&mut sources[i].1, at);
        }
        let power: Vec<Option<usize>> = around.wants.iter().map(|want| want.feed.and_then(|feed| sources.iter().position(|s| s.0 == feed))).collect();
        let absent: Vec<bool> = around.wants.iter().zip(&power).map(|(want, p)| want.feed.is_some() && p.is_none()).collect();
        let (linked, wants): (Vec<usize>, Vec<usize>) = wants.iter().partition(|&&i| around.wants[i].link.is_some());
        // Which of them can be somewhere, and where those are in a row of `masks`.
        let some: Vec<usize> = (0..=around.wants.len()).filter(|&i| !absent.get(i).is_some_and(|&absent| absent)).collect();
        let mut slot = vec![None; count];
        some.iter().enumerate().for_each(|(k, &i)| slot[i] = Some(k));
        // Most of those that face something of another segment are too far away.
        let mut faced: Vec<Arc<[u8]>> = vec![Arc::default(); around.wants.len()];
        for &i in &linked {
            if let Some((link, block)) = around.wants[i].link.filter(|(link, _)| [link.from, link.to].iter().all(|&s| !costs[s].is_empty())) { faced[i] = self.sides(state, link, block); }
        }
        // Where a want can be had, or has been met if it is power, for a piston at any x of a lane.
        let mask = |i: usize, lane: usize, k: usize| {
            let want = &around.wants[i];
            let board = match want.feed {
                Some(_) => &sources[power[i].expect("absent power has no mask")].1,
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
        // The same for power through something that another block faces, if that is less than `most`.
        let through = |i: usize, at: At, most: f64| {
            let (want, link) = (&around.wants[i], around.wants[i].link.expect("only for links").0);
            places(at, &want.near).fold(most, |most, glue| {
                let first = extra(want.near.segment, costs[want.near.segment].at(want.what, glue));
                if first >= most { return most; }
                let block = faced[i].iter().map(|&d| costs[link.from].at(OBSERVER, beyond((glue.0, glue.1 + link.ahead), d))).min().unwrap_or(FAR);
                most.min(first + extra(link.from, block))
            })
        };
        // The options that cost the same everywhere, by what they need.
        let mut groups: Vec<(usize, Vec<Alike>)> = vec![];
        let (mut known, mut seen) = (HashMap::new(), vec![None::<(usize, usize)>; around.kinds]);
        for (o, &(_, needs, kind)) in options.iter().enumerate() {
            if let Some((place, group)) = seen[kind] {
                groups[place].1[group].options.push(o);
                continue;
            }
            let ride = &riding[kind];
            let place = *known.entry((needs, None)).or_insert_with(|| {
                groups.push((needs, vec![]));
                groups.len() - 1
            });
            let alike = &mut groups[place].1;
            let group = *known.entry((needs, Some(ride.iter().map(|r| r.to_bits()).collect::<Vec<_>>()))).or_insert_with(|| {
                alike.push(Alike { ride, lightest: ride.iter().copied().fold(f64::INFINITY, f64::min), options: vec![] });
                alike.len() - 1
            });
            alike[group].options.push(o);
            seen[kind] = Some((place, group));
        }
        let lightest: Vec<f64> = groups.iter().map(|g| g.1.iter().map(|alike| alike.lightest).fold(f64::INFINITY, f64::min)).collect();
        let victim = plan.groups[job.0].victim;
        let mut contacts: Vec<usize> = groups.iter().map(|g| around.needs[g.0].contact).collect();
        contacts.sort_unstable();
        contacts.dedup();
        // Places are only checked when they would be among the best.
        let (mut best, mut heavy): (Vec<(f64, usize, At)>, Vec<(&[usize], At)>) = (vec![], vec![]);
        let mut near: (usize, Vec<(Atom, At)>) = (usize::MAX, vec![]);
        // Whether the chunk borders still have a place only depends on the lane and who brings it.
        let mut parted: HashMap<(usize, usize), bool> = HashMap::new();
        let mut free = |spot: usize, at: At| {
            if !*parted.entry((plan.spots[spot].source, at.0)).or_insert_with(|| self.parted(state, Some((job, spot, at)))) { return false; }
            if near.0 != at.0 {
                let beside = |i: usize| i == at.0 || SIDE.iter().any(|&d| at.0.wrapping_add(d) == i);
                near = (at.0, atoms.iter().copied().filter(|a| beside(a.1.0)).collect());
            }
            // What is in the way of one is often in the way of the next one.
            let hit = near.1.iter().position(|&atom| !self.allowed(state, &[atom], Atom::Piston(spot), at));
            if let Some(k) = hit { near.1.swap(0, k); }
            hit.is_none()
        };
        // What it pushes or pulls costs, blocks in between included.
        let front = |needs: &Needs, lane: usize, x: i32| {
            let first = extra(victim, costs[victim].least(GLUE, lane, x + around.wants[needs.contact].near.dx, false));
            (0..needs.plate).fold(first, |sum, j| {
                let block = [BLOCK, OBSERVER, PLATE].map(|kind| costs[victim].least(kind, lane, x + needs.front + j, false)).into_iter().min().unwrap_or(FAR);
                // In a longer row the first ones hang on the last.
                sum + if block == 0 { 0.0 } else if block == FAR && needs.plate == 1 { f64::INFINITY } else { extra(victim, 1) }
            })
        };
        // First what every place costs at least, so that the cheap ones come first and most of the others need no prices.
        let (mut masks, mut spare, mut places) = (vec![], vec![u64::MAX; count + groups.len()], vec![]);
        absent.iter().zip(&mut spare).filter(|one| *one.0).for_each(|(_, mask)| *mask = 0);
        let looked: Vec<usize> = wants.iter().chain(&linked).copied().filter(|&i| !absent[i]).collect();
        area.lanes(w, |lane, i| for k in 0..words {
            for &c in &contacts { spare[c] = mask(c, lane, k); }
            let mut inside = area.bits(w, k);
            if atoms.is_empty() {
                inside &= w.find((number((MIDDLE, MIDDLE)), MIDDLE)).filter(|f| f.0 == lane + k).map_or(0, |f| 1 << f.1);
            }
            if contacts.iter().all(|&c| spare[c] & inside == 0) {
                continue;
            }
            for &i in &looked { spare[i] = mask(i, lane, k); }
            let mut any = 0;
            for (g, &(needs, _)) in groups.iter().enumerate() {
                let needs = &around.needs[needs];
                let mut all = spare[needs.contact] & inside;
                if all != 0 {
                    all &= needs.sets.chunks_exact(needs.long).fold(0, |any, set| any | set.iter().fold(u64::MAX, |all, &i| all & spare[i as usize]));
                }
                spare[count + g] = all;
                any |= all;
            }
            loads::each(any, |bit| {
                let x = (64 * k + bit) as i32;
                let here = groups.iter().zip(&lightest).zip(&spare[count..]).filter(|g| g.1 >> bit & 1 == 1);
                let least = here.map(|((group, lightest), _)| front(&around.needs[group.0], lane, x) + lightest).fold(f64::INFINITY, f64::min);
                if least < f64::INFINITY {
                    places.push(Place { least, lane, x, at: (i, w.x(x)), masks: masks.len() });
                }
            });
            if any != 0 {
                masks.extend(some.iter().map(|&i| spare[i]));
                masks.extend_from_slice(&spare[count..]);
            }
        });
        places.sort_unstable_by(|a, b| a.least.total_cmp(&b.least));
        let mut prices = vec![0.0; count];
        // What can power each group: what is there, new blocks, and new ones that go through a block of another segment.
        let one_more = |f: usize| extra(around.wants[f].link.expect("only for links").0.from, 1);
        let power: Vec<[Vec<usize>; 3]> = groups.iter().map(|g| {
            let feeds = || around.needs[g.0].feeds.iter().map(|&f| f as usize);
            let far = |f: &usize| around.wants[*f].link.is_some();
            // The new ones are one block at least: the cheapest of those first, as the others often cannot be cheaper than what is found by then.
            let mut through: Vec<usize> = feeds().filter(|f| far(f) && !faced[*f].is_empty()).collect();
            through.sort_by(|&a, &b| one_more(a).total_cmp(&one_more(b)));
            [feeds().filter(|&f| !absent[f]).collect(), feeds().filter(|f| !far(f)).collect(), through]
        }).collect();
        for &Place { least: lower, lane, x, at, masks: from } in &places {
            if best.get(tries - 1).is_some_and(|last| lower > last.0) || lower > room && (self.settled || !best.is_empty()) {
                break;
            }
            let bit = |k: usize| masks[from + k] >> (x % 64) & 1 == 1;
            let has = |i: usize| slot[i].is_some_and(bit);
            for &i in if lower > room { &[][..] } else { &wants } {
                // A shared block that is not there comes from `repower` only.
                let shut = !has(i) && matches!(around.wants[i].feed, None | Some(Atom::Shared(_)));
                prices[i] = if shut { f64::INFINITY } else { price(i, lane, x, at) };
            }
            for (g, (needs, alikes)) in groups.iter().enumerate().filter(|g| bit(some.len() + g.0)) {
                let needs = &around.needs[*needs];
                let front = front(needs, lane, x);
                if front == f64::INFINITY {
                    continue;
                }
                if front + lightest[g] > room {
                    if best.is_empty() { heavy.extend(alikes.iter().map(|alike| (&alike.options[..], at))); }
                    continue;
                }
                // Most sets cost too much or less than their power, so only few places need the price of that.
                let mut fed: Option<f64> = None;
                // Nothing if it costs more than `most`.
                let mut power = |most: f64| {
                    let [there, near, far] = &power[g];
                    let own = *fed.get_or_insert_with(|| {
                        if needs.feeds.is_empty() || there.iter().any(|&f| has(f)) { return 0.0; }
                        near.iter().map(|&f| prices[f]).fold(f64::INFINITY, f64::min)
                    });
                    let new = far.iter().try_fold(own.min(most), |least, &f| if one_more(f) >= least { Err(least) } else { Ok(through(f, at, least)) }).unwrap_or_else(|least| least);
                    if new < most { new } else if own <= most { own } else { f64::INFINITY }
                };
                for alike in alikes {
                    let full = best.len() == tries;
                    if full && front + alike.lightest > best[tries - 1].0 {
                        continue;
                    }
                    let alone = least(&needs.alone, needs.long, needs.from.iter().map(|&k| alike.ride[k]), &prices);
                    let sets = least(&needs.sets, needs.long, alike.ride.iter().copied(), &prices);
                    let most = if full { best[tries - 1].0.min(room) } else { room };
                    let cost = front + if sets < alone && front + sets <= most { alone.min(sets + power(most - front - sets)) } else { alone.min(sets) };
                    if cost > room {
                        if best.is_empty() {
                            heavy.push((&alike.options, at));
                        }
                        continue;
                    }
                    if cost == f64::INFINITY || full && cost > best[tries - 1].0 {
                        continue;
                    }
                    for &o in &alike.options {
                        let new = (cost * (1.0 + noise(seed, options[o].0, at)), o, at);
                        let less = |a: &(f64, usize, At), b: &(f64, usize, At)| a.0.total_cmp(&b.0).then((a.1, a.2).cmp(&(b.1, b.2))).is_lt();
                        let last = best.last().filter(|_| best.len() == tries);
                        if last.is_none_or(|last| less(&new, last)) && free(options[o].0, at) && self.repeats(state, job, options[o].0, at) {
                            best.insert(best.partition_point(|b| less(b, &new)), new);
                            best.truncate(tries);
                        }
                    }
                }
            }
        }
        let filled = best.is_empty() && !self.settled && heavy.into_iter().any(|(all, at)| all.iter().any(|&o| free(options[o].0, at)));
        (best, filled)
    }

    /// What a piston costs as a rider, with each set of glue that can carry it.
    pub(super) fn riding(&self, spot: usize, around: &Around, needs: &Needs, (own, ride): &Weights, loads: &[usize]) -> Vec<f64> {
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
        // What it costs that a segment carries the piston at these ticks: the segment, the ticks and the price. There are only a few different ones.
        let mut known: Vec<(usize, Vec<u64>, f64)> = vec![];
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
                let there = known.iter().find(|k| k.0 == s && k.1 == key).map(|k| k.2);
                sum += if let Some(price) = there { price } else {
                    count.copy_from_slice(&ride[s * c..(s + 1) * c]);
                    key.iter().enumerate().for_each(|(w, &ticks)| loads::each(ticks, |t| count[64 * (w % clock) + t] += 1));
                    let price = self.price.of(own[s] + *count.iter().max().unwrap() as usize + self.press(s)) - self.price.of(loads[s]);
                    known.push((s, key.clone(), price));
                    price
                };
            }
            sum
        }).collect()
    }
}
