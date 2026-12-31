//! Puts a piston where it costs least, with its glue and power, and takes pistons out.
use super::{lane, Spot, Near, At, Atom, SIDE, Feed, OBSERVER, On, BLOCK, ROD, PULSE, Builder, State, Weighed, Placed, Job, FAR, Area, Window, KINDS, PLATE, stand::StandIn, Link, MIDDLE, number, Market, Miss, Costs, places, Few, ANY, GLUE, SLICK, Source, Kind, behind, beyond};
use std::borrow::Cow;
use std::sync::Arc;

/// A piston is first looked a place for with no longer path of new glue than this, which is nearly always enough, and then with any.
const SHORT: u16 = 6;
/// So many of the lists that `Builder::sides` made are kept.
const MOST_SIDES: usize = 100_000;
/// The blocks of a source are at most so much further from its piston than the block that the piston needs, in every direction.
const CLOSE: i32 = 3;

/// New power for a piston, with the stone or terracotta that it goes through, if any.
pub(super) type Fresh = (Source, Option<Source>);

impl Spot {
    /// Can one redstone block here push it along and give it power?
    pub(super) fn both(&self, n: &Near) -> bool {
        n.behind() && self.feeds.iter().any(|f| !f.direct && f.through.is_none() && f.near == *n)
    }
    /// How far along x the blocks that it needs can be.
    pub(super) fn far(&self) -> i32 {
        let blocks = self.covers.iter().flatten().chain(self.feeds.iter().map(|f| &f.near)).chain(self.shared.iter().map(|one| &one.1));
        blocks.map(|n| n.dx).chain([self.contact, self.contact + self.plate]).map(i32::abs).max().unwrap_or(0) + 1
    }
    /// Does this block fire the piston if that is at `at`?
    pub(super) fn fed(&self, at: At, (atom, (i, x)): (Atom, At)) -> bool {
        // In large flyers there are thousands of feeds, and most blocks are nowhere near.
        let side = SIDE.iter().any(|&d| at.0.wrapping_add(d) == i);
        if !side && i != at.0 { return false; }
        let there = |near: &Near| x == at.1 + near.dx && near.side == side;
        self.feeds.iter().any(|f| atom == f.atom() && there(&f.near)) || self.shared.iter().any(|(q, near)| atom == Atom::Shared(*q) && there(near))
    }
}

impl Feed {
    pub(super) fn kind(&self) -> usize {
        match (self.relay, self.through) {
            (None, _) if self.direct => OBSERVER,
            (None, None) => BLOCK,
            (None, _) => if self.on == On::Still { ROD } else { PULSE },
            (_, Some(Kind::Terracotta)) => SLICK,
            (_, Some(Kind::Stone)) => OBSERVER,
            _ => GLUE,
        }
    }
}

/// Power for a new piston comes from so many segments in turn, to see which is the lightest.
const POWERS: usize = 4;

impl Builder<'_> {
    /// Takes pistons out, with the glue and power that only they need. False if two materials are not enough for what is left: only a new
    /// choice can do that. Pistons that need one of those go too, and their jobs are returned.
    pub(super) fn remove(&mut self, state: &mut State, gone: impl Fn(&Placed) -> bool) -> (bool, Vec<Job>) {
        let mut touched = vec![false; self.n];
        let mut take = |p: &Placed| p.needs.iter().for_each(|n| touched[n.0] = true);
        state.pistons.retain(|p| {
            let gone = gone(p);
            if gone { take(p); }
            !gone
        });
        let fallen = Self::fallen(state);
        fallen.iter().for_each(take);
        let mut used = vec![false; state.sources.len()];
        state.pistons.iter().flat_map(|p| p.blocks.iter().chain(&p.source)).for_each(|&i| used[i] = true);
        for source in state.sources.iter().zip(&used).filter(|one| !one.1).filter_map(|one| one.0.as_ref()) {
            self.held(state, source).into_iter().flatten().for_each(|one| touched[one.0] = true);
        }
        for i in (0..used.len()).filter(|&i| !used[i]) {
            let Some(source) = state.sources[i].filter(|o| !self.plan.fixed[o.segment]) else { continue };
            let whole = !self.loose && self.whole(state, source.segment);
            state.sources[i] = None;
            // Without power to give it may still hold the glue of its segment together.
            if whole && !self.whole(state, source.segment) {
                state.sources[i] = Some(source);
            }
            for s in [source.segment, self.passer(&source)] {
                touched[s] = true;
            }
        }
        for s in state.leaders((0..self.n).filter(|&s| touched[s])) {
            self.prune(state, s);
        }
        (self.untie(state), Self::jobs(&fallen))
    }

    /// Puts a piston where it costs least: tries the `tries` places that look cheapest. Nothing if the energy would get above `most`.
    pub(super) fn insert(&mut self, state: &Weighed, job: Job, tries: usize, most: f64) -> Option<Weighed> {
        self.steps += 1;
        // It fell as it needed another piston, but it moves a segment that keeps its pistons where they are.
        if self.plan.fixed[self.plan.groups[job.0].victim] { return None; }
        self.settled = false;
        self.insert_near(state, job, tries, SHORT, most).or_else(|| if self.settled { None } else { self.insert_near(state, job, tries, FAR - 2, most) })
    }

    /// The same, with no new glue further than `deep` from what is there.
    fn insert_near(&mut self, old: &Weighed, job: Job, tries: usize, deep: u16, most: f64) -> Option<Weighed> {
        let (plan, prices, (state, weights)) = (self.plan, self.price.clone(), old);
        let atoms = self.atoms(state);
        let mut area = Area::new(&atoms);
        let group = &plan.groups[job.0];
        let column = self.column(state, job);
        let around = self.tables.around(plan, job);
        let options: Vec<(usize, usize, usize)> = self.spots(state, job, column).map(|(k, spot)| (spot, around.of[k], around.alike[k])).collect();
        let loads = self.felt(weights);
        let before = self.price.all(&loads);
        let images = state.count(job) as f64;
        let room = (most - before) / images;
        // So many blocks of a segment still fit in the energy that is left.
        let limit = deep;
        let deep: Vec<u16> = loads.iter().map(|&load| prices.fit(load, room, limit)).collect();
        self.settled |= deep.iter().any(|&d| d < limit);
        // It touches both segments, so it is close to the glue that they have.
        let far = options.iter().map(|o| around.needs[o.1].far).max()?;
        let there: Vec<Cow<[At]>> = (0..self.n).map(|s| self.there(state, s)).collect();
        let close = |area: &mut Area, s: usize| area.close(&there[s], i32::from(deep[s]) + 2, Some(i32::from(deep[s]) + far));
        if !close(&mut area, group.victim) {
            return None;
        }
        let source = plan.spots[options.first()?.0].source;
        if options.iter().all(|o| plan.spots[o.0].source == source) && !close(&mut area, source) {
            return None;
        }
        // All that a piston in there needs is close to it.
        let w = Window::new(&area, far + CLOSE);
        // What the spots ask of every segment.
        let mut asked = vec![[false; KINDS]; self.n];
        let wants = around.used(options.iter().map(|o| o.1));
        for want in wants.iter().map(|&i| &around.wants[i]) {
            asked[want.near.segment][want.what] = true;
            if let Some((link, _)) = want.link { asked[link.from][OBSERVER] = true; }
        }
        for &kind in &[BLOCK, OBSERVER, PLATE] { asked[group.victim][kind] |= options.iter().any(|o| plan.spots[o.0].plate > 0); }
        // All places where the blocks around its pistons may be.
        let mut news: Vec<Atom> = vec![];
        let wanted: Vec<usize> = (0..self.n).filter(|&s| asked[s].contains(&true) && close(&mut area.clone(), s)).collect();
        for &s in &wanted {
            let want = |of: &[usize]| of.iter().any(|&k| asked[s][k]);
            news.push(Atom::Glue(s));
            news.extend(want(&[BLOCK, OBSERVER]).then_some(Atom::Solid(s)));
            news.extend(want(&[BLOCK, ROD]).then_some(Atom::Power(s, On::Still)));
            news.extend(want(&[PULSE]).then_some(Atom::Power(s, On::Pulse)));
            news.extend(want(&[SLICK]).then_some(Atom::Slick(s)));
        }
        let mut places = std::mem::take(&mut self.free);
        self.free(state, &atoms, &news, &area, &w, &mut places);
        let free: Vec<&[u64]> = places.chunks(w.size()).collect();
        let none = w.board();
        let mut costs = std::mem::take(&mut self.costs);
        for c in &mut costs { c.clear(&w); }
        let mut boards = std::mem::take(&mut self.boards);
        for board in &mut boards { board.resize(board.len().max(w.size()), 0); }
        for &s in &wanted {
            let free = [Atom::Glue(s), Atom::Solid(s), Atom::Power(s, On::Still), Atom::Power(s, On::Pulse), Atom::Slick(s)]
                .map(|atom| news.iter().position(|&new| new == atom).map_or(&none[..], |i| free[i]));
            self.costs(state, s, &there[s], &area, &w, &mut boards, free, asked[s], deep[s], &mut costs[s]);
        }
        self.boards = boards;
        let stand = self.stand_ins(state, |at| w.find(at).is_some());
        Self::offer(&stand, &w, &mut costs, &asked);
        // Of a column the first piston pays for all.
        let mut riding: Vec<Vec<f64>> = vec![vec![]; around.kinds];
        for &(spot, needs, kind) in &options {
            if riding[kind].is_empty() {
                riding[kind] = if column.is_some() { vec![0.0; plan.spots[spot].covers.len()] } else { self.riding(spot, around, &around.needs[needs], weights, &loads) };
            }
        }
        let market = Market { around, wants: &wants, options: &options, riding: &riding, costs: &costs, loads: &loads, room, tries };
        let (best, filled) = self.cheapest(state, job, &atoms, &area, &w, &market);
        self.free = places;
        let looked = best.len();
        self.settled |= looked == 0 && filled;
        let (mut found, mut heavy): (Option<(f64, Weighed)>, bool) = (None, false);
        for (cost, o, at) in best {
            if found.as_ref().is_some_and(|f| f.0 - before <= cost * images) {
                break; // it cannot get better
            }
            for next in self.place(state, &atoms, job, options[o].0, at, (&costs, &stand), &loads, &riding[options[o].2]) {
                let next = self.weigh_from(old, next);
                let energy = self.energy(&next.1);
                heavy |= energy > most;
                if energy <= most && found.as_ref().is_none_or(|f| energy < f.0) {
                    found = Some((energy, next));
                }
            }
        }
        self.costs = costs;
        self.settled |= heavy || looked == tries;
        if found.is_none() {
            self.misses[if heavy || looked == 0 && self.settled { Miss::Heavy } else if looked == 0 { Miss::Place } else { self.why } as usize] += 1;
        }
        found.map(|f| f.1)
    }

    /// The column of a piston, if another one of it is there.
    pub(super) fn column(&self, state: &State, job: Job) -> Option<usize> {
        state.pistons.iter().find(|p| (p.job.0, p.job.1) == (job.0, job.1)).map(|p| self.plan.world.pistons[p.spot].column)
    }

    /// Does this spot work with what is known about the materials, and with what one stroke moves at once? Some pistons only have power through glue of another
    /// segment, and what faces that may only fit where one stroke moves both.
    pub(super) fn works(&self, state: &State, spot: usize) -> bool {
        let faced = |f: &Feed| f.relay.is_none_or(|r| f.passer().is_some_and(|block| !self.sides(state, self.plan.world.relays[r], block).is_empty()));
        self.plan.suits(spot, &state.ties.0) && (self.plan.spots[spot].feeds.is_empty() || self.plan.spots[spot].feeds.iter().any(faced))
    }

    /// The spots that a piston can have with what is known about the materials, with their numbers in the share. Pistons of one column have the
    /// same roles.
    pub(super) fn spots<'b>(&'b self, state: &'b State, job: Job, column: Option<usize>) -> impl Iterator<Item = (usize, usize)> + 'b {
        let plan = self.plan;
        let fits = move |s: usize| self.works(state, s) && state.symmetry.as_ref().is_none_or(|y| y.has(s)) && column.is_none_or(|c| plan.world.pistons[s].column == c);
        plan.groups[job.0].shares[job.1].spots.iter().copied().enumerate().filter(move |s| fits(s.1))
    }

    /// Puts a piston in this very place, with the cheapest glue around it, and with power from each of the cheapest segments: only once the glue is connected it shows which was best.
    #[allow(clippy::too_many_arguments)]
    fn place(&mut self, state: &State, atoms: &[(Atom, At)], job: Job, spot: usize, at: At, (costs, stand): (&[Costs], &[StandIn]), loads: &[usize], riding: &[f64]) -> Vec<State> {
        let (plan, prices) = (self.plan, self.price.clone());
        let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
        let mut next = state.clone();
        // Only what is close can be in the way of the blocks around it.
        let relays = plan.world.relays.iter().map(|r| r.ahead.abs()).max().unwrap_or(0);
        let (here, along) = (lane(at.0), want.far() + relays + CLOSE + self.tables.middle);
        let mut atoms: Vec<(Atom, At)> = atoms.iter().copied().filter(|&(_, (i, x))| {
            let to = lane(i);
            (to.0 - here.0).abs() + (to.1 - here.1).abs() <= 1 + CLOSE && (x - at.1).abs() <= along
        }).collect();
        atoms.push((Atom::Piston(spot), at));
        let places = |n: &Near| places(at, n);
        next.orbits += 1;
        next.pistons.push(Placed { job, orbit: next.orbits, spot, at, needs: Few::default(), source: None, blocks: Few::default(), leans: Few::default() });
        for k in 0..want.plate {
            let place = (at.0, at.1 + want.contact + k);
            let there = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.at == place));
            let i = if let Some(i) = there { i } else if let Some(other) = self.passes(stand, spot, place) {
                next.pistons.last_mut().unwrap().leans.push(other);
                continue;
            } else {
                let Some(block) = self.plate(&mut next, &mut atoms, victim, place) else { return vec![] };
                atoms.extend(Self::source_atoms(&block));
                Self::add(&mut next, block)
            };
            next.pistons.last_mut().unwrap().blocks.push(i);
        }
        // Glue around it: the cheapest sets first. With the block behind it that can be the redstone block that powers it, if any.
        let power = self.options(state, spot, at, costs, loads);
        let powered = self.fires(state, spot, at).is_some();
        let spared = if powered { 0.0 } else { power.first().map_or(0.0, |o| o.0) };
        let mut covers: Vec<(f64, &Vec<Near>, Option<&Near>)> = vec![];
        for (set, ride) in want.covers.iter().zip(riding) {
            let least = |n: &Near, kind: usize| {
                let c = places(n).map(|p| costs[n.segment].at(kind, p)).min().unwrap();
                prices.extra(loads, n.segment, c)
            };
            let cost: f64 = set.iter().map(|n| least(n, if n.behind() { ANY } else { GLUE })).sum::<f64>() + ride;
            covers.push((cost * (1.0 + self.mixer.below(16) as f64 / 1024.0), set, None));
            if let Some(n) = set.iter().find(|n| want.both(n)) {
                let cost = cost - least(n, ANY) + least(n, BLOCK) - spared;
                covers.push((cost * (1.0 + self.mixer.below(16) as f64 / 1024.0), set, Some(n)));
            }
        }
        covers.retain(|c| c.0 < f64::INFINITY);
        covers.sort_by(|a, b| a.0.total_cmp(&b.0));
        let front = Near { segment: victim, side: false, dx: want.contact + want.plate };
        self.why = Miss::Glue;
        // Every set twice: it is different blocks if there is a choice.
        let there = atoms.len();
        let ways = covers.iter().flat_map(|one| [one; 2]).find_map(|&(_, set, both)| {
            let mut next = next.clone();
            atoms.truncate(there);
            let mut touched = vec![];
            for (i, n) in [&front].into_iter().chain(set).enumerate() {
                let (s, back) = (n.segment, (at.0, at.1 + n.dx));
                if i > 0 && n.behind() && !next.glue[s].contains(&back) {
                    if let Some(other) = self.pushes(stand, spot, at, s, back) {
                        let new = next.pistons.last_mut().unwrap();
                        if !new.leans.contains(&other) { new.leans.push(other); }
                        continue;
                    }
                    let block = match self.block(&next, s, back) {
                        None if both == Some(n) => {
                            let block = self.source(&mut next, &mut atoms, Source { segment: s, kind: Kind::Redstone, at: back, through: None, relay: None, shared: None })?;
                            atoms.extend(Self::source_atoms(&block));
                            touched.push(s);
                            Some(Self::add(&mut next, block))
                        }
                        there => there,
                    };
                    if let Some(block) = block {
                        next.pistons.last_mut().unwrap().blocks.push(block);
                        continue;
                    }
                }
                // Every block on the cheapest side that still has room.
                let mut sides: Vec<_> = places(n).map(|p| (costs[s].at(GLUE, p), self.mixer.below(16), p)).collect();
                sides.sort_unstable();
                let &(_, _, p) = sides.iter().find(|&&(c, _, p)| next.glue[s].contains(&p) || (c != FAR && self.put(&mut next, &atoms, s, p)))?;
                atoms.push((Atom::Glue(s), p));
                touched.push(s);
                next.pistons.last_mut().unwrap().needs.push((s, p));
            }
            // Power: from what is there, else from the cheapest new source.
            let have = self.fires(&next, spot, at);
            let mut ways: Vec<(State, Vec<usize>, Option<usize>)> = vec![];
            if want.feeds.is_empty() || have.is_some() {
                ways.push((next, touched, if want.feeds.is_empty() { None } else { have }));
            } else {
                self.why = Miss::Power;
                let mut from: Vec<usize> = vec![];
                for (_, _, new) in &power {
                    if ways.len() == POWERS { break; }
                    if from.contains(&new.0.segment) { continue; }
                    let (mut next, mut atoms, mut touched) = (next.clone(), atoms.clone(), touched.clone());
                    let Some(source) = self.power(&mut next, &mut atoms, *new) else { continue };
                    from.push(new.0.segment);
                    touched.extend(next.sources[source].iter().flat_map(|o| [o.segment, self.passer(o)]));
                    ways.push((next, touched, Some(source)));
                }
            }
            (!ways.is_empty()).then_some(ways)
        });
        ways.into_iter().flatten().filter_map(|(mut next, mut touched, source)| {
            let wire = source.and_then(|source| self.wire(&next, &next.sources[source]?));
            let new = next.pistons.last_mut().unwrap();
            new.source = source;
            if let Some(wire) = wire { new.blocks.push(wire); }
            // Glue that was only pushed along is now hit itself.
            if !self.loose && !self.whole(&next, victim) { touched.push(victim); }
            touched.sort_unstable();
            touched.dedup();
            self.mixer.shuffle(&mut touched);
            self.why = Miss::Join;
            self.join(state, &mut next, &touched)?;
            for s in next.leaders(touched.into_iter()) { self.prune(&mut next, s); }
            Some(next)
        }).collect()
    }

    /// Puts new power there with what it goes through, and returns its number.
    pub(super) fn power(&mut self, state: &mut State, atoms: &mut Vec<(Atom, At)>, (source, wire): Fresh) -> Option<usize> {
        // If there is no room for the source in the end, what it goes through goes again.
        let before = source.relay.map(|_| (state.clone(), atoms.clone()));
        let mut put = |state: &mut State, atoms: &mut Vec<(Atom, At)>, source: Source| {
            let new = self.source(state, atoms, source)?;
            atoms.extend(new.through.filter(|_| new.relay.is_none()).map(|glue| (Atom::Glue(new.segment), glue)));
            atoms.extend(Self::source_atoms(&new));
            Some(Self::add(state, new))
        };
        let new = wire.is_none_or(|wire| put(state, atoms, wire).is_some()).then(|| put(state, atoms, source)).flatten();
        if let (None, Some(before)) = (new, before) { (*state, *atoms) = before; }
        new
    }

    /// The stone or terracotta that this source powers through, if that is what it faces.
    pub(super) fn wire(&self, state: &State, source: &Source) -> Option<usize> {
        let passes = |&i: &usize| matches!(state.sources[i], Some(Source { kind: Kind::Stone | Kind::Terracotta, .. }));
        self.block(state, self.passer(source), source.through?).filter(passes)
    }

    /// The source there that fires a piston in this place, if any. One that only stayed as it carries another piston may have lost what it powered through.
    pub(super) fn fires(&self, state: &State, spot: usize, at: At) -> Option<usize> {
        let whole = |o: &Source| o.relay.is_none() || o.through.is_some_and(|at| state.glue[self.passer(o)].contains(&at)) || self.wire(state, o).is_some();
        state.sources.iter().position(|o| o.as_ref().is_some_and(|o| Self::source_atoms(o).any(|a| self.plan.spots[spot].fed(at, a)) && whole(o)))
    }

    /// The segment of the block that a source powers through, or else its own.
    pub(super) fn passer(&self, source: &Source) -> usize {
        source.relay.map_or(source.segment, |r| self.plan.world.relays[r].to)
    }

    /// On which sides of the block that it faces an observer or a lightning rod can be: on the others that block gets in its way at some other moment.
    pub(super) fn sides(&self, state: &State, link: Link, block: Atom) -> Arc<[u8]> {
        let key = (self.joints(state).map(|j| j.number), link.from, link.ahead, block);
        if let Some(known) = self.faced.borrow().get(&key) {
            return Arc::clone(known);
        }
        let glue = (number((MIDDLE, MIDDLE)), MIDDLE);
        let fits = |&d: &u8| self.allowed(state, &[(block, glue)], Atom::Solid(link.from), beyond((glue.0, glue.1 + link.ahead), d));
        let sides: Arc<[u8]> = (0..6).filter(fits).collect();
        let mut known = self.faced.borrow_mut();
        if known.len() > MOST_SIDES {
            known.clear();
        }
        known.insert(key, Arc::clone(&sides));
        sides
    }

    /// The observers or lightning rods for this power of a piston in this place, on every side of the block that they face.
    pub(super) fn facing(&self, state: &State, at: At, feed: &Feed, relay: usize) -> Vec<Fresh> {
        let (link, block) = (self.plan.world.relays[relay], feed.passer().expect("a relay goes through something"));
        let sides = self.sides(state, link, block);
        let wire = |at: At| feed.through.filter(|&kind| kind != Kind::Glue).map(|kind| Source { segment: link.to, kind, at, through: None, relay: None, shared: None });
        places(at, &feed.near).flat_map(|glue| sides.iter().map(move |&d| {
            let kind = if link.on == On::Still { Kind::Rod(d ^ 1) } else { Kind::Observer(d ^ 1) };
            (Source { segment: link.from, kind, at: beyond((glue.0, glue.1 + link.ahead), d), through: Some(glue), relay: Some(relay), shared: None }, wire(glue))
        })).collect()
    }

    /// The source of segment s that is in this place, if any.
    pub(super) fn block(&self, state: &State, s: usize, at: At) -> Option<usize> {
        state.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.shared.is_none() && (o.segment, o.at) == (s, at)))
    }

    /// New sources that would fire a piston in this place, the cheapest first.
    fn options(&mut self, state: &State, spot: usize, at: At, costs: &[Costs], loads: &[usize]) -> Vec<(f64, usize, Fresh)> {
        let (plan, prices) = (self.plan, self.price.clone());
        let mut options: Vec<(f64, usize, Fresh)> = vec![];
        for f in &plan.spots[spot].feeds {
            let s = f.near.segment;
            let mut option = |c: u16, kind, at, through| if c != FAR {
                options.push((prices.extra(loads, s, c), self.mixer.below(1 << 20), (Source { segment: s, kind, at, through, relay: None, shared: None }, None)));
            };
            if let Some(r) = f.relay {
                // Mostly it costs too much already to have there what it goes through.
                if places(at, &f.near).all(|glue| costs[s].at(f.kind(), glue) == FAR) { continue; }
                options.extend(self.facing(state, at, f, r).into_iter().filter_map(|new| {
                    let o = &new.0;
                    let (glue, block) = (costs[s].at(f.kind(), o.through?), costs[o.segment].at(OBSERVER, o.at));
                    (glue != FAR && block != FAR).then(|| (prices.extra(loads, s, glue) + prices.extra(loads, o.segment, block), self.mixer.below(1 << 20), new))
                }));
                continue;
            }
            if f.direct {
                behind(at, f.near.dx, plan.world.pistons[spot].face).for_each(|(d, p)| option(costs[s].at(OBSERVER, p), Kind::Observer(d), p, None));
                continue;
            }
            for p in places(at, &f.near) {
                match (f.on, f.through.is_some()) {
                    (On::Still, false) => option(costs[s].at(BLOCK, p), Kind::Redstone, p, None),
                    (On::Still, true) => option(costs[s].at(ROD, p), Kind::Rod(0), p, Some(p)),
                    (On::Pulse, _) => option(costs[s].at(PULSE, p), Kind::Observer(0), p, Some(p)),
                }
            }
        }
        options.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        options
    }

    pub(super) fn add(state: &mut State, source: Source) -> usize {
        let slot = state.sources.iter().position(Option::is_none).unwrap_or(state.sources.len());
        if slot == state.sources.len() {
            state.sources.push(None);
        }
        state.sources[slot] = Some(source);
        slot
    }

    /// A block for a piston to push where glue would stick to it: redstone, or glass where the power of that is in the way.
    pub(super) fn plate(&mut self, state: &mut State, atoms: &mut Vec<(Atom, At)>, segment: usize, at: At) -> Option<Source> {
        [Kind::Redstone, Kind::Glass].into_iter().find_map(|kind| self.source(state, atoms, Source { segment, kind, at, through: None, relay: None, shared: None }))
    }

    /// Checks that a source may be where it is, among these atoms of the state; an observer also gets its glue and a place behind that.
    pub(super) fn source(&mut self, state: &mut State, atoms: &mut Vec<(Atom, At)>, mut source: Source) -> Option<Source> {
        let s = source.segment;
        let Some(glue) = source.through else {
            return Self::source_atoms(&source).all(|(a, at)| self.allowed(state, atoms, a, at)).then_some(source);
        };
        if source.relay.is_some() {
            let of = self.passer(&source);
            if self.wire(state, &source).is_none() { self.glue(state, atoms, of, glue)?; }
            return Self::source_atoms(&source).all(|(a, at)| self.allowed(state, atoms, a, at)).then_some(source);
        }
        let new = !state.glue[s].contains(&glue);
        let still = matches!(source.kind, Kind::Rod(_));
        let touched = if new { self.room(state, atoms, Atom::Glue(s), glue)? } else { vec![] };
        self.allowed(state, atoms, Atom::Power(s, if still { On::Still } else { On::Pulse }), glue).then_some(())?;
        let mut faces: Vec<u8> = (0..6).collect();
        self.mixer.shuffle(&mut faces);
        let face = faces.into_iter().find(|&d| {
            let at = beyond(glue, d);
            self.allowed(state, atoms, Atom::Solid(s), at) && (!still || self.allowed(state, atoms, Atom::Power(s, On::Still), at))
        })?;
        (source.at, source.kind) = (beyond(glue, face), if still { Kind::Rod(face ^ 1) } else { Kind::Observer(face ^ 1) });
        if new {
            Self::paste(state, s, glue, &touched);
        }
        Some(source)
    }
}
