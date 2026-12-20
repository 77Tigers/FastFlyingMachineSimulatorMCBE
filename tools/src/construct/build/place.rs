//! Puts a piston where it costs least, with its glue and power, and takes pistons out.
use super::*;

/// A piston is first looked a place for with no longer path of new glue than this, which is nearly always enough, and then with any.
const SHORT: u16 = 6;

impl Spot {
    /// Can one redstone block here push it along and give it power?
    pub(super) fn both(&self, n: &Near) -> bool {
        n.behind() && self.feeds.iter().any(|f| !f.direct && !f.glue && f.near == *n)
    }
    /// How far along x the blocks that it needs can be.
    fn far(&self) -> i32 {
        let blocks = self.covers.iter().flatten().chain(self.feeds.iter().map(|f| &f.near));
        blocks.map(|n| n.dx).chain([self.contact, self.contact + self.plate]).map(i32::abs).max().unwrap_or(0) + 1
    }
    /// Does this block fire the piston if that is at `at`?
    pub(super) fn fed(&self, at: At, (atom, (i, x)): (Atom, At)) -> bool {
        self.feeds.iter().any(|f| atom == f.atom() && x == at.1 + f.near.dx
            && if f.near.side { SIDE.iter().any(|&d| at.0.wrapping_add(d) == i) } else { i == at.0 })
    }
}

impl Feed {
    fn kind(&self) -> usize {
        match (self.direct, self.on, self.glue) {
            (true, ..) => OBSERVER,
            (_, On::Still, false) => BLOCK,
            (_, On::Still, true) => ROD,
            (_, On::Pulse, _) => PULSE,
        }
    }
}

impl Builder<'_> {
    /// Takes pistons out, with the glue and power that only they need. False if two materials are not enough for what is left: only a new
    /// choice can do that.
    pub(super) fn remove(&mut self, state: &mut State, gone: impl Fn(&Placed) -> bool) -> bool {
        let mut touched = vec![false; self.n];
        state.pistons.retain(|p| {
            let gone = gone(p);
            if gone {
                p.needs.iter().for_each(|n| touched[n.0] = true);
            }
            !gone
        });
        for i in 0..state.sources.len() {
            if !state.pistons.iter().any(|p| p.source == i || p.blocks.contains(&i)) {
                state.sources[i].take().iter().for_each(|o| touched[o.segment] = true);
            }
        }
        for s in (0..self.n).filter(|&s| touched[s] && state.leads(s)).collect::<Vec<_>>() {
            self.prune(state, s);
        }
        self.untie(state)
    }

    /// Puts a piston where it costs least: tries the `tries` places that look cheapest. Nothing if the energy would get above `most`.
    pub(super) fn insert(&mut self, state: &State, job: Job, tries: usize, most: f64) -> Option<State> {
        self.steps += 1;
        self.full = false;
        self.insert_near(state, job, tries, SHORT, most).or_else(|| if self.full { None } else { self.insert_near(state, job, tries, FAR - 2, most) })
    }

    /// The same, with no new glue further than `deep` from what is there.
    fn insert_near(&mut self, state: &State, job: Job, tries: usize, deep: u16, most: f64) -> Option<State> {
        let (plan, prices) = (self.plan, self.price.clone());
        let atoms = self.atoms(state);
        let mut area = Area::new(&atoms);
        let w = Window::new(&area);
        let group = &plan.groups[job.0];
        let column = self.column(state, job);
        let options = self.spots(state, job, column);
        let weights = self.weights(state);
        let loads = self.heavy(&weights);
        let before = self.energy(&loads);
        let room = (most - before) / state.order() as f64;
        // So many blocks of a segment still fit in the energy that is left.
        let limit = deep;
        let deep: Vec<u16> = loads.iter().map(|&load| prices.fit(load, room, limit)).collect();
        self.full |= deep.iter().any(|&d| d < limit);
        // It touches both segments, so it is close to the glue that they have.
        let far = options.iter().map(|&s| plan.spots[s].far()).max()?;
        let there: Vec<Vec<At>> = (0..self.n).map(|s| [&state.glue[s][..], &self.ghosts(state, s)].concat()).collect();
        let close = |area: &mut Area, s: usize| area.close(&there[s], deep[s] as i32 + 2, Some(deep[s] as i32 + far));
        if !close(&mut area, group.victim) {
            return None;
        }
        let source = plan.spots[*options.first()?].source;
        if options.iter().all(|&s| plan.spots[s].source == source) {
            if !close(&mut area, source) {
                return None;
            }
        }
        // What the spots ask of every segment.
        let mut wants = vec![[false; KINDS]; self.n];
        for &spot in &options {
            let want = &plan.spots[spot];
            wants[plan.world.pistons[spot].victim][GLUE] = true;
            wants[plan.world.pistons[spot].victim][BLOCK] |= want.plate > 0;
            want.covers.iter().flatten().for_each(|n| wants[n.segment][if n.behind() { ANY } else { GLUE }] = true);
        }
        for f in options.iter().flat_map(|&spot| &plan.spots[spot].feeds) {
            wants[f.near.segment][f.kind()] = true;
        }
        // All places where its pistons and the blocks around them may be.
        let mut news: Vec<Atom> = options.iter().map(|&s| Atom::Piston(s)).collect();
        let wanted: Vec<usize> = (0..self.n).filter(|&s| wants[s].contains(&true) && close(&mut area.clone(), s)).collect();
        for &s in &wanted {
            let want = |of: &[usize]| of.iter().any(|&k| wants[s][k]);
            news.push(Atom::Glue(s));
            news.extend(want(&[BLOCK, OBSERVER]).then_some(Atom::Solid(s)));
            news.extend(want(&[BLOCK, ROD]).then_some(Atom::Power(s, On::Still)));
            news.extend(want(&[PULSE]).then_some(Atom::Power(s, On::Pulse)));
        }
        let mut boards = std::mem::take(&mut self.free);
        self.free(state, &atoms, &news, &area, &w, &mut boards);
        let free: Vec<&[u64]> = boards.chunks(w.size()).collect();
        let none = w.board();
        let mut costs = std::mem::take(&mut self.costs);
        costs.iter_mut().for_each(|c| c.clear(&w));
        for &s in &wanted {
            let free = [Atom::Glue(s), Atom::Solid(s), Atom::Power(s, On::Still), Atom::Power(s, On::Pulse)]
                .map(|atom| news.iter().position(|&new| new == atom).map_or(&none[..], |i| free[i]));
            self.costs(state, s, &area, &w, free, wants[s], deep[s], &mut costs[s]);
        }
        // Of a column the first piston pays for all.
        let riding: Vec<Vec<f64>> = options.iter().map(|&s| if column.is_some() { vec![0.0; plan.spots[s].covers.len()] } else { self.riding(s, &weights) }).collect();
        // `lane`: where the lane begins on a board, `x`: how far along it.
        let near = |lane: usize, x: i32, n: &Near, what: usize| prices.extra(&loads, n.segment, costs[n.segment].least(what, lane, x + n.dx, n.side));
        let (words, sides) = (w.words, w.sides());
        let mut best: Vec<(f64, usize, At)> = vec![];
        for (o, &spot) in options.iter().enumerate() {
            let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
            let contact = Near { segment: victim, side: false, dx: want.contact + want.plate };
            let face = plan.world.pistons[spot].face;
            let free = free[o];
            let powered = self.powered(&atoms, spot, &w);
            // A redstone block behind it can push it along and give it power.
            let both: Vec<(usize, &Near)> = want.covers.iter().enumerate().filter_map(|(k, set)| Some((k, set.iter().find(|n| want.both(n))?))).collect();
            let mut noise = Mixer(self.mixer.below(1 << 30) as u64);
            // Where the glue that a piston at any x of a lane needs can be.
            let there = |lane: usize, k: usize, n: &Near, any: bool| {
                let glue = if any { &costs[n.segment].any } else { &costs[n.segment].glue };
                moved(|k| if n.side { sides.iter().fold(0, |set, &d| set | glue[(lane + k).wrapping_add(d)]) } else { glue[lane + k] }, k, words, -n.dx)
            };
            area.lanes(&w, |lane, i| for k in 0..words {
                let mut places = free[lane + k] & there(lane, k, &contact, false);
                if places != 0 {
                    places &= want.covers.iter().fold(0, |any, set| any | set.iter().fold(u64::MAX, |all, n| all & there(lane, k, n, n.behind())));
                }
                if atoms.is_empty() {
                    places &= w.find((number((MIDDLE, MIDDLE)), MIDDLE)).filter(|f| f.0 == lane + k).map_or(0, |f| 1 << f.1);
                }
                while places != 0 {
                    let x = (64 * k) as i32 + places.trailing_zeros() as i32;
                    let at = (i, w.x(x));
                    places &= places - 1;
                    let limit = if best.len() == tries { best[tries - 1].0 } else { f64::MAX };
                    let mut cost = near(lane, x, &contact, GLUE);
                    for k in 0..want.plate {
                        let block = costs[victim].least(BLOCK, lane, x + want.contact + k, false);
                        // In a longer row the first ones hang on the last.
                        cost += if block == 0 { 0.0 } else if block == FAR && want.plate == 1 { f64::INFINITY } else { prices.extra(&loads, victim, 1) };
                    }
                    if cost >= limit {
                        continue;
                    }
                    let kind = |n: &Near| if n.behind() { ANY } else { GLUE };
                    let alone = both.iter().map(|&(k, n)| riding[o][k] + want.covers[k].iter().map(|m| near(lane, x, m, if m == n { BLOCK } else { kind(m) })).sum::<f64>())
                        .fold(f64::INFINITY, f64::min);
                    let sets = want.covers.iter().zip(&riding[o]).map(|(set, ride)| ride + set.iter().map(|n| near(lane, x, n, kind(n))).sum::<f64>())
                        .fold(f64::INFINITY, f64::min);
                    if cost + sets.min(alone) >= limit {
                        continue;
                    }
                    let mut power = 0.0;
                    if powered[lane + k] >> (x % 64) & 1 == 0 {
                        power = want.feeds.iter().map(|f| {
                            if !f.direct {
                                return near(lane, x, &f.near, f.kind());
                            }
                            let c = behind(at, f.near.dx, face).map(|(_, p)| costs[f.near.segment].at(OBSERVER, p)).min().unwrap();
                            prices.extra(&loads, f.near.segment, c)
                        }).fold(f64::INFINITY, f64::min);
                    }
                    cost += alone.min(sets + power);
                    if cost > room {
                        self.full = true;
                        continue;
                    }
                    cost *= 1.0 + noise.below(64) as f64 / 256.0;
                    if cost < limit && self.repeats(state, job, spot, at) {
                        let place = best.partition_point(|b| b.0 <= cost);
                        best.insert(place, (cost, o, at));
                        best.truncate(tries);
                    }
                }
            });
        }
        self.free = boards;
        let looked = best.len();
        let (mut found, mut heavy): (Option<(f64, State)>, bool) = (None, false);
        for (cost, o, at) in best {
            if found.as_ref().is_some_and(|f| f.0 - before <= cost * state.order() as f64) {
                break; // it cannot get better
            }
            if let Some(next) = self.place(state, job, options[o], at, &costs, &loads, &riding[o]) {
                let energy = self.energy(&self.loads(&next));
                heavy |= energy > most;
                if energy <= most && found.as_ref().is_none_or(|f| energy < f.0) {
                    found = Some((energy, next));
                }
            }
        }
        self.costs = costs;
        self.full |= heavy;
        if found.is_none() {
            self.misses[if heavy || looked == 0 && self.full { Miss::Heavy } else if looked == 0 { Miss::Place } else { self.why } as usize] += 1;
        }
        found.map(|f| f.1)
    }

    /// The column of a piston, if another one of it is there.
    pub(super) fn column(&self, state: &State, job: Job) -> Option<usize> {
        state.pistons.iter().find(|p| (p.job.0, p.job.1) == (job.0, job.1)).map(|p| self.plan.world.pistons[p.spot].column)
    }

    /// The spots that a piston can have with what is known about the materials. Pistons of one column have the same roles.
    pub(super) fn spots(&self, state: &State, job: Job, column: Option<usize>) -> Vec<usize> {
        let plan = self.plan;
        let fits = |s: &usize| plan.suits(*s, &state.ties.0) && state.symmetry.as_ref().is_none_or(|y| y.has(*s)) && column.is_none_or(|c| plan.world.pistons[*s].column == c);
        plan.groups[job.0].shares[job.1].spots.iter().copied().filter(fits).collect()
    }

    /// Where the sources that are there would fire a piston.
    fn powered(&self, atoms: &[(Atom, At)], spot: usize, w: &Window) -> Vec<u64> {
        let mut out = w.board();
        for feed in &self.plan.spots[spot].feeds {
            for &(_, (i, x)) in atoms.iter().filter(|a| a.0 == feed.atom()) {
                if let Some((i, bit)) = w.find((i, x - feed.near.dx)) {
                    if feed.near.side { w.sides().iter().for_each(|&d| out[i.wrapping_add(d)] |= 1 << bit) } else { out[i] |= 1 << bit }
                }
            }
        }
        out
    }

    /// Puts a piston in this very place, with the cheapest glue and power around it.
    fn place(&mut self, state: &State, job: Job, spot: usize, at: At, costs: &[Costs], loads: &[usize], riding: &[f64]) -> Option<State> {
        let (plan, prices) = (self.plan, self.price.clone());
        let (want, victim) = (&plan.spots[spot], plan.world.pistons[spot].victim);
        let mut next = state.clone();
        let places = |n: &Near| places(at, n);
        next.orbits += 1;
        next.pistons.push(Placed { job, orbit: next.orbits, spot, at, needs: Few::default(), source: usize::MAX, blocks: Few::default() });
        for k in 0..want.plate {
            let block = Source { segment: victim, kind: Kind::Redstone, at: (at.0, at.1 + want.contact + k), through: None };
            let there = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| o.at == block.at));
            let i = match there {
                Some(i) => i,
                None => {
                    let block = self.source(&mut next, block)?;
                    Self::add(&mut next, block)
                }
            };
            next.pistons.last_mut().unwrap().blocks.push(i);
        }
        // Glue around it: the cheapest sets first. With the block behind it that can be the redstone block that powers it, if any.
        let power = self.options(spot, at, costs, loads);
        let powered = state.sources.iter().flatten().any(|o| Self::source_atoms(o).any(|a| want.fed(at, a)));
        let spared = if powered { 0.0 } else { power.first().map_or(0.0, |o| o.0) };
        let mut covers: Vec<(f64, &Vec<Near>, Option<&Near>)> = vec![];
        for (set, ride) in want.covers.iter().zip(riding) {
            let least = |n: &Near, kind: usize| {
                let c = places(n).into_iter().map(|p| costs[n.segment].at(kind, p)).min().unwrap();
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
        let (mut next, mut touched) = covers.iter().flat_map(|one| [one; 2]).find_map(|&(_, set, both)| {
            let mut next = next.clone();
            let mut atoms = self.atoms(&next);
            let mut touched = vec![];
            for (i, n) in [&front].into_iter().chain(set).enumerate() {
                let s = n.segment;
                if i > 0 && n.behind() && !next.glue[s].contains(&places(n)[0]) {
                    let block = match self.block(&next, s, places(n)[0]) {
                        None if both == Some(n) => {
                            let block = self.source(&mut next, Source { segment: s, kind: Kind::Redstone, at: places(n)[0], through: None })?;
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
                let mut sides: Vec<_> = places(n).into_iter().map(|p| (costs[s].at(GLUE, p), self.mixer.below(16), p)).collect();
                sides.sort();
                let &(_, _, p) = sides.iter().find(|&&(c, _, p)| next.glue[s].contains(&p) || (c != FAR && self.put(&mut next, &atoms, s, p)))?;
                atoms.push((Atom::Glue(s), p));
                touched.push(s);
                next.pistons.last_mut().unwrap().needs.push((s, p));
            }
            // Power: from what is there, else from the cheapest new source.
            let have = next.sources.iter().position(|o| o.as_ref().is_some_and(|o| Self::source_atoms(o).any(|a| want.fed(at, a))));
            let source = match have {
                Some(i) => i,
                None => {
                    self.why = Miss::Power;
                    let source = power.iter().find_map(|o| self.source(&mut next, o.2.clone()))?;
                    touched.push(source.segment);
                    Self::add(&mut next, source)
                }
            };
            next.pistons.last_mut().unwrap().source = source;
            Some((next, touched))
        })?;
        touched.sort();
        touched.dedup();
        self.mixer.shuffle(&mut touched);
        self.why = Miss::Join;
        self.join(state, &mut next, &touched)?;
        let mut touched: Vec<usize> = touched.iter().map(|&s| *next.segments(s).iter().min().unwrap()).collect();
        touched.sort();
        touched.dedup();
        touched.iter().for_each(|&s| self.prune(&mut next, s));
        Some(next)
    }

    /// The source of segment s that is in this place, if any.
    pub(super) fn block(&self, state: &State, s: usize, at: At) -> Option<usize> {
        state.sources.iter().position(|o| o.as_ref().is_some_and(|o| (o.segment, o.at) == (s, at)))
    }

    /// New sources that would fire a piston in this place, the cheapest first.
    fn options(&mut self, spot: usize, at: At, costs: &[Costs], loads: &[usize]) -> Vec<(f64, usize, Source)> {
        let (plan, prices) = (self.plan, self.price.clone());
        let mut options: Vec<(f64, usize, Source)> = vec![];
        for f in &plan.spots[spot].feeds {
            let s = f.near.segment;
            let mut option = |c: u16, kind, at, through| if c != FAR {
                options.push((prices.extra(loads, s, c), self.mixer.below(1 << 20), Source { segment: s, kind, at, through }));
            };
            if f.direct {
                behind(at, f.near.dx, plan.world.pistons[spot].face).for_each(|(d, p)| option(costs[s].at(OBSERVER, p), Kind::Observer(d), p, None));
                continue;
            }
            for p in places(at, &f.near) {
                match (f.on, f.glue) {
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

    /// Checks that a source may be where it is; an observer also gets its glue and a place behind that.
    pub(super) fn source(&mut self, state: &mut State, mut source: Source) -> Option<Source> {
        let (s, atoms) = (source.segment, self.atoms(state));
        let Some(glue) = source.through else {
            return Self::source_atoms(&source).all(|(a, at)| self.allowed(state, &atoms, a, at)).then_some(source);
        };
        let new = !state.glue[s].contains(&glue);
        let still = matches!(source.kind, Kind::Rod(_));
        let touched = if new { self.room(state, &atoms, Atom::Glue(s), glue)? } else { vec![] };
        self.allowed(state, &atoms, Atom::Power(s, if still { On::Still } else { On::Pulse }), glue).then_some(())?;
        let mut faces: Vec<u8> = (0..6).collect();
        self.mixer.shuffle(&mut faces);
        let face = faces.into_iter().find(|&d| {
            let at = beyond(glue, d);
            self.allowed(state, &atoms, Atom::Solid(s), at) && (!still || self.allowed(state, &atoms, Atom::Power(s, On::Still), at))
        })?;
        (source.at, source.kind) = (beyond(glue, face), if still { Kind::Rod(face ^ 1) } else { Kind::Observer(face ^ 1) });
        if new {
            Self::paste(state, s, glue, &touched);
        }
        Some(source)
    }
}
