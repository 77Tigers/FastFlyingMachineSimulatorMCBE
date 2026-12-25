//! What the pistons of a share need around them. There may be more than a hundred sets of glue that can carry a piston, but they are made of the
//! same few dozen blocks. So every block gets its price once per place, and then a set only costs some additions.
use super::{Near, Atom, ANY, GLUE, Plan, BLOCK, HashMap, Arc, At, Mixer, Costs, Builder, State, Weights, Job, Area, Window, moved, behind, SIDE, number, MIDDLE, loads, OBSERVER, FAR, places, beyond};

/// A block near a piston, and what it has to be. `face`: an observer that faces the place, for a piston that faces this way.
#[derive(Clone, Copy, PartialEq)]
pub(super) struct Want {
    pub near: Near,
    pub what: usize,
    pub face: Option<i32>,
    /// Is it power? Then the block may be one that is there already, whatever it is.
    pub feed: Option<Atom>,
    /// Power through this glue comes from another segment: which one, and how much further the place is that it faces.
    pub from: Option<(usize, i32)>,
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
    pub sets: Vec<u16>,
    /// The same sets, and those with one redstone block that also powers the piston.
    pub tree: Tree,
    pub alone: Tree,
    pub feeds: Vec<u16>,
    /// All of them, each once.
    pub all: Vec<u16>,
    /// How far along x the blocks that it needs can be.
    pub far: i32,
}

/// Sets of blocks, put together by what they begin with: that only has to be looked at once for all of them.
#[derive(Clone, Default, PartialEq, Eq, Hash)]
pub(super) struct Tree(Vec<Node>);

/// One more block for the sets that begin with those of the nodes that this one hangs on. The nodes that hang on it come right after it.
#[derive(Clone, PartialEq, Eq, Hash)]
struct Node {
    want: u16,
    /// So many blocks come before it.
    level: usize,
    /// The next node that does not hang on this one.
    past: usize,
    /// The set that is complete with it, if any.
    set: Option<usize>,
}

impl Tree {
    /// `sets`: `long` numbers each, and `of` says which set that is. Those that are too short end with `none`.
    fn new(sets: &[u16], long: usize, none: u16, of: impl Fn(usize) -> usize) -> Self {
        let mut all: Vec<(&[u16], usize)> = sets.chunks_exact(long).enumerate().map(|(k, set)| {
            (&set[..set.iter().position(|&i| i == none).unwrap_or(long).max(1)], of(k))
        }).collect();
        all.sort_unstable();
        let mut nodes: Vec<Node> = vec![];
        let mut before: &[u16] = &[];
        for (set, k) in all {
            // The last block always gets a node of its own, as two sets may be the same.
            let same = set.iter().zip(before).take_while(|(a, b)| a == b).count().min(set.len() - 1);
            nodes.extend((same..set.len()).map(|level| Node { want: set[level], level, past: 0, set: (level + 1 == set.len()).then_some(k) }));
            before = set;
        }
        for i in 0..nodes.len() {
            nodes[i].past = (i + 1..nodes.len()).find(|&j| nodes[j].level <= nodes[i].level).unwrap_or(nodes.len());
        }
        Tree(nodes)
    }

    /// Those of these places where all blocks of some set can be had. `parts`: room for the places of what a set begins with.
    fn places(&self, places: u64, masks: &[u64], parts: &mut [u64]) -> u64 {
        let (mut any, mut i) = (0, 0);
        parts[0] = places;
        while let Some(node) = self.0.get(i).filter(|_| any != places) {
            let part = parts[node.level] & masks[node.want as usize];
            // With more blocks it only gets less.
            if part & !any == 0 {
                i = node.past;
                continue;
            }
            parts[node.level + 1] = part;
            if node.set.is_some() { any |= part; }
            i += 1;
        }
        any
    }

    /// The least that any of these sets costs: as a rider and for its blocks. `lightest`: the least as a rider. What is `dear` does not count.
    #[inline(always)]
    fn least(&self, ride: &[f64], lightest: f64, sums: &mut [f64], mut price: impl FnMut(usize) -> f64, dear: impl Fn(f64) -> bool) -> f64 {
        let (mut best, mut i) = (f64::INFINITY, 0);
        sums[0] = 0.0;
        while let Some(node) = self.0.get(i) {
            let sum = sums[node.level] + price(node.want as usize);
            if lightest + sum >= best || dear(lightest + sum) {
                i = node.past;
                continue;
            }
            sums[node.level + 1] = sum;
            if let Some(k) = node.set { best = best.min(ride[k] + sum); }
            i += 1;
        }
        best
    }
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

    pub fn new(plan: &Plan, spots: &[usize], rich: bool, rides: &[Vec<Arc<Vec<u64>>>]) -> Self {
        let mut wants: Vec<Want> = vec![];
        let needs: Vec<(Needs, Vec<u16>, Vec<usize>)> = spots.iter().map(|&spot| {
            let (spot, piston) = (&plan.spots[spot], &plan.world.pistons[spot]);
            let mut all = vec![];
            let mut number = |near: Near, what: usize, face: Option<i32>, feed: Option<Atom>| {
                let link = if let Some(Atom::Through(r)) = feed { Some(plan.world.relays[r]) } else { None };
                let want = Want { near, what, face, feed, from: link.map(|l| (l.from, l.ahead)) };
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
            let feeds = spot.powers(rich).map(|f| number(f.near, f.kind(), f.direct.then_some(piston.face), Some(f.atom()))).collect();
            (Needs { plate: spot.plate, front: spot.contact, contact, long, sets, tree: Tree::default(), alone: Tree::default(), feeds, all, far: spot.far() }, alone, from)
        }).collect();
        let none = wants.len() as u16;
        let mut known = HashMap::new();
        let mut around = Around { wants, needs: vec![], of: vec![], alike: vec![], kinds: 0 };
        for (mut one, mut alone, from) in needs {
            one.sets.iter_mut().chain(&mut alone).filter(|i| **i == u16::MAX).for_each(|i| *i = none);
            one.tree = Tree::new(&one.sets, one.long, none, |k| k);
            one.alone = Tree::new(&alone, one.long, none, |k| from[k]);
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
            if let Some((from, ahead)) = want.from {
                return places(at, &want.near).map(|glue| {
                    let block = (0..6).map(|d| costs[from].at(OBSERVER, beyond((glue.0, glue.1 + ahead), d))).min().unwrap();
                    extra(want.near.segment, costs[want.near.segment].at(GLUE, glue)) + extra(from, block)
                }).fold(f64::INFINITY, f64::min);
            }
            let c = match want.face {
                Some(face) => behind(at, want.near.dx, face).map(|(_, p)| costs[want.near.segment].at(want.what, p)).min().unwrap(),
                None => costs[want.near.segment].least(want.what, lane, x + want.near.dx, want.near.side),
            };
            extra(want.near.segment, c)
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
        let victim = plan.groups[job.0].victim;
        let mut contacts: Vec<usize> = groups.iter().map(|g| around.needs[g.0].contact).collect();
        contacts.sort_unstable();
        contacts.dedup();
        let (mut masks, mut prices, mut places) = (vec![u64::MAX; count], vec![0.0; 64 * count], vec![0; groups.len()]);
        // Per want: the places where its price is known by now.
        let mut known = vec![0u64; count];
        let long = 1 + groups.iter().map(|g| around.needs[g.0].long).max().unwrap_or(0);
        let (mut parts, mut sums) = (vec![0u64; long], vec![0.0; long]);
        // Places are only checked when they would be among the best.
        let (mut best, mut heavy): (Vec<(f64, usize, At)>, Vec<(&[usize], At)>) = (vec![], vec![]);
        let mut near: (usize, Vec<(Atom, At)>) = (usize::MAX, vec![]);
        let mut free = |spot: usize, at: At| {
            if near.0 != at.0 {
                let beside = |i: usize| i == at.0 || SIDE.iter().any(|&d| at.0.wrapping_add(d) == i);
                near = (at.0, atoms.iter().copied().filter(|a| beside(a.1.0)).collect());
            }
            // What is in the way of one is often in the way of the next one.
            let hit = near.1.iter().position(|&atom| !self.allowed(state, &[atom], Atom::Piston(spot), at));
            if let Some(k) = hit { near.1.swap(0, k); }
            hit.is_none()
        };
        area.lanes(w, |lane, i| for k in 0..words {
            for &c in &contacts { masks[c] = mask(c, lane, k); }
            let mut inside = area.bits(w, k);
            if atoms.is_empty() {
                inside &= w.find((number((MIDDLE, MIDDLE)), MIDDLE)).filter(|f| f.0 == lane + k).map_or(0, |f| 1 << f.1);
            }
            if contacts.iter().all(|&c| masks[c] & inside == 0) {
                continue;
            }
            for &i in wants { masks[i] = mask(i, lane, k); }
            let mut all = 0;
            for (places, group) in places.iter_mut().zip(&groups) {
                let needs = &around.needs[group.0];
                *places = needs.tree.places(masks[needs.contact] & inside, &masks, &mut parts);
                all |= *places;
            }
            if all == 0 {
                continue;
            }
            for &i in wants { known[i] = 0; }
            known[count - 1] = u64::MAX;
            for (&places, (needs, groups)) in places.iter().zip(&groups) {
                let needs = &around.needs[*needs];
                loads::each(places, |bit| {
                    let x = (64 * k + bit) as i32;
                    let at = (i, w.x(x));
                    let mut price = |i: usize| {
                        let place = bit * count + i;
                        if known[i] >> bit & 1 == 0 {
                            known[i] |= 1 << bit;
                            let shut = around.wants[i].feed.is_none() && masks[i] >> bit & 1 == 0;
                            prices[place] = if shut { f64::INFINITY } else { price(i, lane, x, at) };
                        }
                        prices[place]
                    };
                    let mut cost = price(needs.contact);
                    for j in 0..needs.plate {
                        let block = [BLOCK, OBSERVER].map(|kind| costs[victim].least(kind, lane, x + needs.front + j, false)).into_iter().min().unwrap_or(FAR);
                        // In a longer row the first ones hang on the last.
                        cost += if block == 0 { 0.0 } else if block == FAR && needs.plate == 1 { f64::INFINITY } else { extra(victim, 1) };
                    }
                    if cost == f64::INFINITY {
                        return;
                    }
                    let met = needs.feeds.iter().any(|&f| masks[f as usize] >> bit & 1 == 1);
                    let mut power = met.then_some(0.0);
                    for group in groups {
                        let full = best.len() == tries;
                        if full && cost + group.lightest > best[tries - 1].0 {
                            continue;
                        }
                        let most = if full { room.min(best[tries - 1].0) } else { room };
                        let power = *power.get_or_insert_with(|| needs.feeds.iter().map(|&f| price(f as usize)).fold(f64::INFINITY, f64::min));
                        let alone = needs.alone.least(group.ride, group.lightest, &mut sums, &mut price, |sum| cost + sum > most);
                        let sets = needs.tree.least(group.ride, group.lightest, &mut sums, &mut price, |sum| cost + (sum + power) > most);
                        let cost = cost + alone.min(sets + power);
                        if cost > room {
                            if best.is_empty() {
                                heavy.push((&group.options, at));
                            }
                            continue;
                        }
                        if cost == f64::INFINITY || full && cost > best[tries - 1].0 {
                            continue;
                        }
                        for &o in &group.options {
                            let new = (cost * (1.0 + noise(seed, options[o].0, at)), o, at);
                            let less = |a: &(f64, usize, At), b: &(f64, usize, At)| a.0.total_cmp(&b.0).then((a.1, a.2).cmp(&(b.1, b.2))).is_lt();
                            let last = best.last().filter(|_| best.len() == tries);
                            if last.is_none_or(|last| less(&new, last)) && free(options[o].0, at) && self.repeats(state, job, options[o].0, at) {
                                best.insert(best.partition_point(|b| less(b, &new)), new);
                                best.truncate(tries);
                            }
                        }
                    }
                });
            }
        });
        let filled = best.is_empty() && heavy.into_iter().any(|(all, at)| all.iter().any(|&o| free(options[o].0, at)));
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
