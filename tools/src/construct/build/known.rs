//! Reads a flyer that exists as a state, so that the builder can go on from there.
use super::{On, Plan, Layout, Bits, Mixer, HashSet, Tables, Builder, State, Lists, Job, Cell, Lane, number, MIDDLE, Kind, beyond, Source, Placed, glue, At, Few, Near, places, stand::StandIn};
use crate::construct::{physics::{Piston, Track}, timing::Timing};
use std::cmp::Reverse;

/// How often to choose another one where several segments look the same, to find out which segment is which. It stops when every piston has its arrow.
const TRIES: usize = 20;

/// What carries a piston.
enum Carrier {
    Glue((usize, At)),
    Block(usize),
    Piston((usize, At)),
}

/// The layout with the segments of the plan, if it has any in common. Its clock may have to start later: a flyer is written as it is when
/// the fewest blocks move.
pub(super) fn fit(plan: &Plan, layout: &Layout) -> Option<Layout> {
    if layout.world.c != plan.world.c {
        return None;
    }
    // A plan does not know glue that a segment only pushes along with a block of its own as a segment, see `Builder::bridges`.
    let joined = (layout.world.segments.len() > plan.world.segments.len()).then(|| layout.bridged());
    let layout = joined.as_ref().unwrap_or(layout);
    let same = |layout: &Layout| {
        let mut left: Vec<&Bits> = plan.world.segments.iter().map(|s| &s.moves).collect();
        layout.world.segments.iter().filter(|s| left.iter().position(|&w| *w == s.moves).map(|i| left.swap_remove(i)).is_some()).count()
    };
    // What stays as it is has the same number in both.
    let stays = |layout: &Layout| (0..plan.fixed.len()).filter(|&s| plan.fixed[s]).all(|s| layout.world.segments.get(s).is_some_and(|w| w.moves == plan.world.segments[s].moves));
    let turned: Vec<(usize, Layout)> = (0..plan.world.c).map(|t| layout.later(t)).filter(stays).map(|layout| (same(&layout), layout)).collect();
    let most = turned.iter().map(|t| t.0).max().filter(|&most| most > 0)?;
    let fits = turned.into_iter().filter(|t| t.0 == most).map(|(_, layout)| (names(plan, &layout), layout));
    let ((_, names), layout) = fits.reduce(|best, next| if next.0.0 > best.0.0 { next } else { best })?;
    Some(layout.onto(&plan.world.segments, &names))
}

/// Arrows between segments that move in some way, and what each segment looks like from there.
struct Graph<'a> {
    words: Vec<&'a Bits>,
    /// Per segment: the other end, and whether it is pushed, pulled, pushes or pulls.
    ends: Vec<Vec<(usize, u64)>>,
}

impl<'a> Graph<'a> {
    fn new(words: impl Iterator<Item = &'a Track>, arrows: impl Iterator<Item = (usize, usize, bool)>) -> Self {
        let words: Vec<&Bits> = words.map(|w| &w.moves).collect();
        let mut ends = vec![vec![]; words.len()];
        for (from, to, sticky) in arrows {
            ends[to].push((from, u64::from(sticky)));
            ends[from].push((to, 2 + u64::from(sticky)));
        }
        for e in &mut ends { e.sort_unstable(); e.dedup(); }
        Graph { words, ends }
    }

    /// Per segment a number for what it looks like from near by, then from further and further away. `named`: a number for those that are known.
    fn looks(&self, named: &[Option<usize>]) -> Vec<Vec<u64>> {
        let mix = |a: u64, b: u64| Mixer(a ^ b.rotate_left(32)).next();
        let mut looks: Vec<Vec<u64>> = self.words.iter().zip(named).map(|(word, name)| {
            let word = word.iter().fold(0, |all, t| mix(all, t as u64));
            vec![name.map_or(word, |name| mix(1 << 40, name as u64))]
        }).collect();
        let mut kinds = 0;
        for k in 0..self.words.len() {
            let next: Vec<u64> = self.ends.iter().enumerate().map(|(s, ends)| ends.iter().fold(looks[s][k], |all, &(other, how)| all.wrapping_add(mix(looks[other][k], how)))).collect();
            let seen = next.iter().collect::<HashSet<_>>().len();
            if seen == kinds {
                break;
            }
            kinds = seen;
            looks.iter_mut().zip(next).for_each(|(look, new)| look.push(new));
        }
        looks
    }
}

/// Which segment of the plan each segment of a layout becomes: one that moves the same and has the same arrows as far as possible, so that
/// as many pistons as possible still go between segments that have such an arrow, and then so that the heavy ones count as little as possible.
/// Also how many pistons those are.
fn names(plan: &Plan, layout: &Layout) -> (usize, Vec<Option<usize>>) {
    let (old, new) = (&layout.world, &plan.world);
    let pistons: Vec<&Piston> = old.pistons.iter().filter(|q| !q.is_shared()).collect();
    let arrows: HashSet<(usize, usize, bool)> = plan.spots.iter().zip(&new.pistons).filter(|one| !one.1.is_shared()).map(|(spot, q)| (spot.source, q.victim, q.sticky)).collect();
    // Per segment that is pushed or pulled: the segments that do so.
    let mut into: Vec<[Bits; 2]> = vec![Default::default(); new.segments.len()];
    for &(from, to, sticky) in &arrows { into[to][usize::from(sticky)].add(from); }
    let carry: Vec<Vec<usize>> = pistons.iter().map(|q| {
        let mut all: Vec<usize> = q.roles.iter().flat_map(|r| r.carry.iter()).flat_map(super::super::physics::Carry::iter).collect();
        all.sort_unstable();
        all.dedup();
        all
    }).collect();
    let loads = layout.loads();
    let heavy = |names: &[Option<usize>]| names.iter().zip(&loads).map(|(to, load)| to.map_or(0, |to| plan.extra[to] * load)).sum::<usize>();
    let good = |names: &[Option<usize>]| (pistons.iter().zip(&carry).filter(|(q, carry)| names[q.victim].is_some_and(|to| {
        carry.iter().any(|&s| names[s].is_some_and(|from| into[to][usize::from(q.sticky)].has(from)))
    })).count(), usize::MAX - heavy(names));
    let from = Graph::new(old.segments.iter(), pistons.iter().filter_map(|q| Some((q.roles[0].sources(q.victim, q.roles[0].shots[0])?.first()?, q.victim, q.sticky))));
    let to = Graph::new(new.segments.iter(), arrows.into_iter());
    let mut mixer = Mixer(0);
    let mut best: Option<((usize, usize), Vec<Option<usize>>)> = None;
    for k in 0..TRIES {
        let mut names: Vec<Option<usize>> = (0..from.words.len()).map(|s| (plan.fixed.get(s) == Some(&true)).then_some(s)).collect();
        loop {
            // The pair that looks the same from the furthest, of those one that can be mistaken for the fewest others.
            let there: Vec<Option<usize>> = (0..to.words.len()).map(|b| names.contains(&Some(b)).then_some(b)).collect();
            let (here, there) = (from.looks(&names), (to.looks(&there), there));
            let free: Vec<usize> = (0..to.words.len()).filter(|&b| there.1[b].is_none()).collect();
            let same = |a: usize, b: usize| here[a].iter().zip(&there.0[b]).take_while(|(x, y)| x == y).count();
            let pairs: Vec<(usize, usize, Vec<usize>)> = (0..names.len()).filter(|&a| names[a].is_none()).filter_map(|a| {
                let far = free.iter().map(|&b| same(a, b)).max().filter(|&far| far > 0)?;
                Some((far, a, free.iter().copied().filter(|&b| same(a, b) == far).collect()))
            }).collect();
            let Some((far, few)) = pairs.iter().map(|p| (p.0, Reverse(p.2.len()))).max().map(|m| (m.0, m.1.0)) else { break };
            let first: Vec<_> = pairs.iter().filter(|p| (p.0, p.2.len()) == (far, few)).collect();
            if few > 1 {
                let (_, a, all) = first[if k == 0 { 0 } else { mixer.below(first.len()) }];
                names[*a] = Some(if k == 0 && all.contains(a) { *a } else { all[mixer.below(all.len())] });
                continue;
            }
            for (_, a, all) in first {
                if !names.contains(&Some(all[0])) {
                    names[*a] = Some(all[0]);
                }
            }
        }
        let mut count = good(&names);
        // Swap two that move the same for as long as that helps.
        while count.0 < pistons.len() {
            let before = count;
            for (a, b) in (0..names.len()).flat_map(|a| (0..a).map(move |b| (a, b))).filter(|&(a, b)| old.segments[a].moves == old.segments[b].moves && ![a, b].iter().any(|&s| plan.fixed.get(s) == Some(&true))) {
                names.swap(a, b);
                let new = good(&names);
                if new > count { count = new } else { names.swap(a, b) }
            }
            if count == before {
                break;
            }
        }
        if best.as_ref().is_none_or(|b| count > b.0) {
            best = Some((count, names));
        }
        if best.as_ref().is_some_and(|b| b.0.0 == pistons.len()) {
            break;
        }
    }
    best.map(|((count, _), names)| (count, names)).unwrap_or_default()
}

/// What of a real flyer the builder cannot go on from: the reason why there is no plan for it, or one per piston that it would have to place anew.
pub fn missing(layout: &Layout) -> Result<Vec<String>, String> {
    let plan = Plan::new(&Timing::of(layout)?)?;
    let tables = Tables::new(&plan);
    let mut builder = Builder::new(&plan, &tables, &[1], 0);
    let layout = fit(&plan, layout).ok_or("no segment fits")?;
    let mut missing = vec![];
    builder.read_with(&layout, Bits::default(), &mut |q, why| missing.push(format!("piston {q}: {why}"))).ok_or("the other pistons cannot make all moves")?;
    Ok(missing)
}

impl Builder<'_> {
    /// The layout as a state of this plan, whose segments are the same, and the pistons that do not fit it: those still have to be placed. None if
    /// those cannot make all moves.
    pub(super) fn read(&mut self, layout: &Layout) -> Option<(State, Vec<Job>)> {
        self.read_part(layout, Bits::default())
    }

    /// The same, but the glue of the segments `loose` is only a hint: what is in the way of others goes, and their power too.
    pub(super) fn read_part(&mut self, layout: &Layout, loose: Bits) -> Option<(State, Vec<Job>)> {
        self.read_with(layout, loose, &mut |_, _| ())
    }

    /// `missed` gets every piston of the layout that has to be placed anew, and why.
    fn read_with(&mut self, layout: &Layout, loose: Bits, missed: &mut dyn FnMut(usize, &str)) -> Option<(State, Vec<Job>)> {
        let plan = self.plan;
        // It gets to the middle.
        let middle = |of: &dyn Fn(&Cell) -> i32| {
            let (low, high) = layout.cells.iter().map(of).fold((i32::MAX, i32::MIN), |r, v| (r.0.min(v), r.1.max(v)));
            low + (high - low) / 2
        };
        let (y, z, x) = if layout.cells.is_empty() { (0, 0, 0) } else { (middle(&|c| c.lane.0), middle(&|c| c.lane.1), middle(&|c| c.x)) };
        let place = |to: Lane, at: i32| (number((to.0 - y + MIDDLE, to.1 - z + MIDDLE)), at - x + MIDDLE);
        // Where two materials are not enough for all segments, the glue of some is put in again.
        let mut loose = loose;
        let mut state = self.empty(None);
        let mut glue = Lists::new(self.n);
        layout.cells.iter().filter(|c| c.kind == Kind::Glue).for_each(|c| glue.push(c.segment, place(c.lane, c.x)));
        state.joined = self.joined_in(layout);
        let touching = self.touching(&state.joined, &glue);
        let mut order: Vec<usize> = (0..self.n).filter(|&s| !loose.has(s)).collect();
        self.mixer.shuffle(&mut order);
        order.sort_by_key(|&s| !plan.fixed[s]);
        for (k, &s) in order.iter().enumerate() {
            let touch = |t: usize| touching[s.min(t)].contains(&(s.max(t) as u32));
            let before: Vec<u32> = order[..k].iter().filter(|&&t| !loose.has(t) && touch(t)).map(|&t| t as u32).collect();
            if !state.ties.tie(s, &before) {
                loose.add(s);
            }
        }
        if (0..self.n).any(|s| plan.fixed[s] && loose.has(s)) {
            return None;
        }
        let known = |c: &&Cell| !loose.has(c.segment);
        for c in layout.cells.iter().filter(known) {
            if c.kind == Kind::Glue {
                state.glue.push(c.segment, place(c.lane, c.x));
            }
        }
        let wires: Vec<(usize, At)> = layout.cells.iter().filter(known).filter(|c| matches!(c.kind, Kind::Stone | Kind::Terracotta)).map(|c| (c.segment, place(c.lane, c.x))).collect();
        for c in layout.cells.iter().filter(known) {
            let at = place(c.lane, c.x);
            let through = if let Kind::Observer(d) | Kind::Rod(d) = c.kind { Some(beyond(at, d)).filter(|g| state.glue[c.segment].contains(g)) } else { None };
            // Or something else that passes it on, if the plan knows that.
            let far = if let (Kind::Observer(d) | Kind::Rod(d), None) = (c.kind, through) {
                plan.world.relays.iter().enumerate().filter(|(_, l)| l.from == c.segment && (l.on == On::Pulse) == matches!(c.kind, Kind::Observer(_)))
                    .map(|(r, l)| (r, l.to, { let to = beyond(at, d); (to.0, to.1 - l.ahead) })).find(|(_, to, at)| state.glue[*to].contains(at) || wires.contains(&(*to, *at)))
            } else { None };
            if c.kind != Kind::Glue && !plan.without.bars(c.kind, true) {
                state.sources.push(Some(Source { segment: c.segment, kind: c.kind, at, through: through.or(far.map(|f| f.2)), relay: far.map(|f| f.0), shared: None }));
            }
        }
        let mut taken: Vec<bool> = layout.world.pistons.iter().map(Piston::is_shared).collect();
        for (real, &(lane, x)) in layout.world.pistons.iter().zip(&layout.pistons).filter(|one| one.0.is_shared()) {
            let alike = |&q: &usize| plan.world.pistons[q].roles[0].track == real.roles[0].track;
            state.sources.extend(plan.shared().find(alike).map(|q| Some(self.shared(q, place(lane, x + real.roles[0].x)))));
        }
        // Some can only be there when others are.
        loop {
            let (before, stand) = (state.pistons.len(), self.stand_ins(&state, |_| true));
            for (g, group) in plan.groups.iter().enumerate() {
                for (k, share) in group.shares.iter().enumerate() {
                    let found: Vec<(usize, Placed)> = (0..taken.len()).filter(|&q| !taken[q])
                        .filter_map(|q| Some((q, self.same(&state, &stand, layout, q, &share.spots, &place).ok()?))).collect();
                    // Whole columns only.
                    let mut mates: Vec<usize> = vec![];
                    let found: Vec<_> = found.into_iter().filter(|f| {
                        let fits = mates.len() < share.pistons && plan.goes_with(group, k, &mates, f.1.spot);
                        if fits { mates.push(f.1.spot); }
                        fits
                    }).collect();
                    let with = [&state.choice[g][..], &[k]].concat();
                    if found.len() < share.pistons || Self::left(group, &with).is_none() {
                        continue;
                    }
                    state.choice.set(g, &with);
                    for (i, (q, placed)) in found.into_iter().enumerate() {
                        taken[q] = true;
                        state.pistons.push(Placed { job: (g, k, i), orbit: state.orbits, ..placed });
                        state.orbits += 1;
                    }
                }
            }
            if state.pistons.len() == before {
                break;
            }
        }
        // What no piston does blocks of other segments do.
        for (g, group) in plan.groups.iter().enumerate() {
            for (k, share) in group.shares.iter().enumerate().filter(|(_, share)| share.spots.iter().any(|&s| plan.world.pistons[s].roles.is_empty())) {
                let with = [&state.choice[g][..], &[k]].concat();
                if Self::left(group, &with).is_none() { continue; }
                let Some(placed) = share.spots.iter().find_map(|&spot| self.bump(&state, spot)) else { continue };
                state.choice.set(g, &with);
                state.pistons.push(Placed { job: (g, k, 0), orbit: state.orbits, ..placed });
                state.orbits += 1;
            }
        }
        let stand = self.stand_ins(&state, |_| true);
        for q in (0..taken.len()).filter(|&q| !taken[q]) {
            let groups = plan.groups.iter().filter(|g| g.victim == layout.world.pistons[q].victim);
            let why = groups.flat_map(|g| &g.shares).map(|share| self.same(&state, &stand, layout, q, &share.spots, &place).err()).min();
            missed(q, match why {
                None => "its segment is not pushed or pulled",
                Some(None) => "the others of its column are missing",
                Some(Some(Reverse(far))) => far.1,
            });
        }
        let before = std::mem::replace(&mut state.joined, self.joined(&state.choice));
        let mut atoms = self.atoms(&state);
        for c in layout.cells.iter().filter(|c| !known(c) && c.kind == Kind::Glue) {
            let _ = self.glue(&mut state, &mut atoms, c.segment, place(c.lane, c.x));
        }
        // Of those only the largest piece stays.
        for s in (0..self.n).filter(|&s| loose.has(s)) {
            let pieces = glue::pieces(&state.glue[s]);
            let count = |k: usize| pieces.iter().filter(|&&piece| piece == k).count();
            let Some(largest) = pieces.iter().copied().max_by_key(|&k| (count(k), Reverse(k))) else { continue };
            let stay: Vec<At> = state.glue[s].iter().zip(&pieces).filter(|p| *p.1 == largest).map(|p| *p.0).collect();
            state.glue.set(s, &stay);
        }
        let mut todo = vec![];
        for g in 0..plan.groups.len() {
            let new = self.share(&mut state, g).or_else(|| {
                state.choice.set(g, &[]);
                state.pistons.retain(|p| p.job.0 != g);
                self.share(&mut state, g)
            })?;
            todo.extend(new);
        }
        if todo.iter().any(|job| plan.fixed[plan.groups[job.0].victim]) {
            return None;
        }
        todo.extend(self.remove(&mut state, |_| false).1);
        state.joined = before;
        if let Err(s) = self.rejoin(&mut state) {
            // It only fits where both are moved at once, and this plan does not do that.
            return if loose.has(s) { None } else {
                loose.add(s);
                self.read_part(layout, loose)
            };
        }
        self.parted(&state, None).then_some((state, todo))
    }

    /// Where a block of the source of this spot pushes the victim itself, if there is such a place.
    fn bump(&self, state: &State, spot: usize) -> Option<Placed> {
        let (want, victim) = (&self.plan.spots[spot], self.plan.world.pistons[spot].victim);
        let blocks = state.own().filter(|o| o.segment == want.source).map(|o| o.at);
        state.glue[want.source].iter().copied().chain(blocks).find_map(|behind| {
            let at = (behind.0, behind.1 + 1);
            let front = (at.0, at.1 + want.contact + want.plate);
            let mut placed = Placed { job: (0, 0, 0), orbit: 0, spot, at, needs: Few::default(), source: None, blocks: Few::default(), leans: Few::default() };
            if !state.glue[victim].contains(&front) { return None; }
            placed.needs.push((victim, front));
            for k in 0..want.plate { placed.blocks.push(self.block(state, victim, (at.0, at.1 + want.contact + k))?); }
            match self.block(state, want.source, behind) { Some(block) => placed.blocks.push(block), None => placed.needs.push((want.source, behind)) }
            Some(placed)
        })
    }

    /// Piston q of the layout, if it is one of these spots. Otherwise what is missing, with a number that is higher the more is there.
    fn same(&self, state: &State, stand: &[StandIn], layout: &Layout, q: usize, spots: &[usize], place: &dyn Fn(Lane, i32) -> At) -> Result<Placed, Reverse<(usize, &'static str)>> {
        let (plan, real) = (self.plan, &layout.world.pistons[q]);
        let lives = |p: &Piston| {
            let mut all: Vec<_> = p.roles.iter().map(|r| (r.shots.clone(), r.track.moves.clone(), r.shoves.clone())).collect();
            all.sort();
            all
        };
        let hit = place(layout.pistons[q].0, layout.pistons[q].1 + layout.world.contact(real, &real.roles[0]));
        let one = |spot: usize| {
            let (want, piston) = (&plan.spots[spot], &plan.world.pistons[spot]);
            if (piston.victim, piston.sticky) != (real.victim, real.sticky) || lives(piston) != lives(real) {
                return Err((0, "no piston of the plan spends the cycle like it"));
            }
            let at = (hit.0, hit.1 - want.contact);
            let mut placed = Placed { job: (0, 0, 0), orbit: 0, spot, at, needs: Few::default(), source: None, blocks: Few::default(), leans: Few::default() };
            for k in 0..want.plate {
                let at = (hit.0, hit.1 + k);
                match self.block(state, real.victim, at) {
                    Some(block) => placed.blocks.push(block),
                    None => placed.leans.push(self.passes(stand, spot, at).ok_or((1, "it pushes something else"))?),
                }
            }
            let there = |n: &Near| places(at, n).find(|p| state.glue[n.segment].contains(p)).map(|p| (n.segment, p));
            let here = |n: &Near| (at.0, at.1 + n.dx);
            placed.needs.push(there(&Near { segment: real.victim, side: false, dx: want.contact + want.plate }).ok_or((1, "it pushes something else"))?);
            let cover = want.covers.iter().find_map(|set| set.iter().map(|n| match there(n) {
                None if n.behind() => self.block(state, n.segment, here(n)).map(Carrier::Block)
                    .or_else(|| self.pushes(stand, spot, at, n.segment, here(n)).map(Carrier::Piston)),
                glue => glue.map(Carrier::Glue),
            }).collect::<Option<Vec<_>>>());
            for block in cover.ok_or((2, "other glue carries it"))? {
                match block {
                    Carrier::Glue(glue) => placed.needs.push(glue),
                    Carrier::Block(other) => placed.blocks.push(other),
                    Carrier::Piston(other) => placed.leans.push(other),
                }
            }
            let source = self.fires(state, spot, at).ok_or((3, "something else powers it"))?;
            placed.source = Some(source);
            state.sources[source].and_then(|o| self.wire(state, &o)).into_iter().for_each(|wire| placed.blocks.push(wire));
            Ok(placed)
        };
        let mut far = (0, "no piston of the plan spends the cycle like it");
        for &spot in spots {
            match one(spot) {
                Ok(placed) => return Ok(placed),
                Err(why) => far = far.max(why),
            }
        }
        Err(Reverse(far))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::import;

    /// Builds a timing with a tenth of the usual steps, and flies the result.
    fn built(timing: &str, seed: u64) -> Layout {
        let plan = Plan::new(&Timing::read(timing).unwrap()).unwrap();
        let layout = crate::construct::build::build(&plan, crate::construct::build::usual_steps(&plan) / 10, seed, None, crate::construct::build::BUILDERS).unwrap();
        assert_eq!(layout.problems(), Vec::<String>::new());
        assert!(layout.flies(layout.limit(), 4, 30));
        layout
    }

    #[test]
    fn a_piston_shoves_what_it_pushes_when_its_source_takes_it() {
        // Three pistons push once and shove once, and what one stroke moves may touch.
        let layout = built("word 00101000\nword 10100000\nword 10000010\nword 00001010\narrow 0 push 1 2\narrow 1 push 2 2\narrow 2 push 3 2\narrow 3 pull 1 1\narrow 3 pull 2 1\n", 1);
        assert!(layout.world.pistons.iter().any(|q| !q.roles[0].shoves.is_empty()));
        assert!(layout.limit() <= 9);
    }

    #[test]
    fn segments_that_move_alike_push_each_other_along() {
        // A ring of four, and two more that nothing but the blocks of another segment pushes.
        let layout = built("word 10100000\nword 00101000\nword 00001010\nword 10000010\nword 10100000\nword 10100000\narrow 0 push 3 2\narrow 1 push 0 2\narrow 2 push 1 2\narrow 3 push 2 2\narrow 4 push 0 2\narrow 5 push 4 2\n", 1);
        assert!(layout.world.pistons.iter().all(|q| q.victim < 4));
        assert_eq!(missing(&layout).unwrap(), Vec::<String>::new());
    }

    /// Two chains that push and pull each other, with one segment at the back and one in front for both. Either chain moves the one at the back first, as the order of their chunks says.
    const LADDER: &str = "up\nword 10100000\nword 00001010\nword 00001010\nword 10100000\nword 10100000\nword 00001010\narrow 0 pull 1 1\narrow 0 pull 2 1\narrow 1 push 0 1\narrow 1 pull 3 1\n\
        arrow 2 push 0 1\narrow 2 pull 4 1\narrow 3 push 1 2\narrow 4 push 2 2\narrow 5 push 3 1\narrow 5 push 4 1\n";

    #[test]
    fn a_pair_of_pistons_counts_on_the_chunk_border_between_them() {
        let layout = built(LADDER, 1);
        let pair = |layout: &Layout| layout.world.pistons.iter().filter(|q| q.roles.iter().any(|role| role.leaves.is_some())).count();
        assert!(pair(&layout) >= 2);
        assert!(!layout.flyer(layout.limit()).blocks().is_empty() && layout.borders().is_ok());
        // It is read back as it is, and it needs its border.
        let again = import::layout(&layout.flyer(layout.limit())).unwrap();
        assert_eq!((again.problems(), pair(&again)), (vec![], pair(&layout)));
        assert_eq!(missing(&again).unwrap(), Vec::<String>::new());
        let other = Layout { pistons: layout.pistons.iter().map(|&(lane, x)| ((0, lane.1), x)).collect(), ..layout.clone() };
        assert!(!other.problems().is_empty());
    }

    #[test]
    fn the_pistons_of_a_pair_can_be_images_of_each_other() {
        let plan = Plan::new(&Timing::read(LADDER).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        let mut made = 0;
        for seed in 0..40 {
            let mut b = Builder::new(&plan, &tables, &[1], 8 * seed);
            b.symmetric = true;
            let Some(state) = b.start(3, 200).filter(|state| state.order() == 2) else { continue };
            let race = |p: &Placed| plan.groups[p.job.0].shares[p.job.1].race.is_some();
            let pair: Vec<&Placed> = state.pistons.iter().filter(|p| race(p)).collect();
            made += usize::from(pair.len() >= 2 && pair[0].orbit == pair[1].orbit && pair[0].job.2 != pair[1].job.2);
            assert_eq!(b.layout(&state).problems(), Vec::<String>::new());
        }
        assert!(made > 0);
    }

    #[test]
    fn a_piston_fires_twice_in_a_cycle_of_two_rounds() {
        // Two moves, a rest, one move and a rest: three moves for two pistons.
        let ring: String = (0..7).map(|i| format!("word {}\n", (0..14).map(|t| if [0, 2, 8].contains(&((t + 14 * 2 - 4 * i) % 14)) { '1' } else { '0' }).collect::<String>())).collect();
        let arrows: String = (0..7).map(|i| format!("arrow {i} push {} 2\narrow {i} pull {} 1\n", (i + 1) % 7, (i + 6) % 7)).collect();
        let layout = built(&(ring + &arrows), 1);
        let twice = |layout: &Layout| layout.world.pistons.iter().filter(|q| q.roles.iter().any(|role| role.shots.len() == 2)).count();
        assert!(twice(&layout) > 0 && layout.pistons.len() < 21);
        // They are read back as they are.
        let again = import::layout(&layout.flyer(layout.limit())).unwrap();
        assert_eq!((again.problems(), again.loads().len(), again.pistons.len()), (vec![], 7, layout.pistons.len()));
        assert_eq!(twice(&again), twice(&layout));
        assert_eq!(missing(&again).unwrap(), Vec::<String>::new());
    }

    #[test]
    fn pistons_that_go_along_by_chance_take_turns() {
        let layout = built("word 010010010010\nword 100100100100\nword 001001001001\n", 1);
        assert_eq!(layout.pistons.len(), 12);
        assert!(layout.world.pistons.iter().all(|q| q.firings().count() == 4 && q.firings().all(|ways| ways.len() > 1)));
        // And the builder can go on from it.
        let again = import::layout(&layout.flyer(layout.limit())).unwrap();
        assert_eq!(missing(&again).unwrap(), Vec::<String>::new());
    }

    #[test]
    fn glue_that_power_goes_through_stays_as_long_as_the_power() {
        // Observers here power pistons through glue of another segment, and other pistons push those observers.
        for seed in 1..=2 {
            built("word 10000010\nword 10100000\nword 10001000\nword 00001010\nword 10100000\nword 00001010\narrow 0 pull 1 1\narrow 0 push 2 1\narrow 1 push 0 2\narrow 2 pull 0 1\narrow 2 push 3 1\narrow 3 pull 2 1\narrow 3 pull 4 1\narrow 4 push 3 2\narrow 5 push 1 2\n", seed);
        }
    }

    #[test]
    fn it_can_start_while_a_stroke_moves_several_segments() {
        // Three segments move at even ticks and three at odd ones, so some block is always on its way.
        let layout = built("word 001010001010\nword 100010100010\nword 101000101000\nword 000101000101\nword 010100010100\nword 010001010001\narrow 0 push 2 4\narrow 1 push 0 4\narrow 2 push 1 4\narrow 3 push 4 4\narrow 4 push 5 4\narrow 5 push 3 4\n", 1);
        assert!(layout.world.pistons.iter().any(|q| !q.roles[0].shoves.is_empty()));
    }

    #[test]
    fn a_shove_weighs_on_the_segment_that_shoves() {
        // With free arrows two segments that move the same can shove the same one, and only one of them gets heavier.
        built("word 1010000010\nword 0010101000\nword 1000001010\nword 1010100000\nword 0010101000\nword 1000001010\n", 1);
    }

    #[test]
    fn a_flyer_is_read_whole_whenever_its_clock_starts() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl16/six_segments_3p33.flyer");
        let layout = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        for t in 0..layout.world.c {
            let turned = layout.later(t);
            assert_eq!(turned.problems(), Vec::<String>::new());
            let mut builder = Builder::new(&plan, &tables, &[1], 0);
            let (state, todo) = builder.read(&fit(&plan, &turned).unwrap()).unwrap();
            assert_eq!((todo.len(), state.pistons.len()), (0, layout.pistons.len()));
        }
    }

    #[test]
    fn unusual_flyers_are_accepted_and_the_builder_can_go_on_from_them() {
        let read = |name: &str| {
            let file = format!("{}/../flyers/bank/{name}.flyer", env!("CARGO_MANIFEST_DIR"));
            let layout = import::layout(&fastflyer::Flyer::load(&file).unwrap()).unwrap_or_else(|e| panic!("{name}: {e}"));
            assert_eq!(layout.problems(), Vec::<String>::new(), "{name}");
            layout
        };
        // Blocks that the constructor does not use itself, glue next to a piston that others carry, power through terracotta with pistons that push others along,
        // a stroke that moves two segments, and pistons that go along by chance.
        for name in ["pl12/human_3bps_original", "pl17/mixed_screw_pl17", "pl7/tm_7pl_2.5bps", "pl34/ab_push_pull_7body", "pl43/mv4_symmetric_easy"] {
            assert_eq!(missing(&read(name)).unwrap(), Vec::<String>::new(), "{name}");
        }
    }

    #[test]
    fn a_layout_of_points_around_a_flyer_leaves_it_as_it_is() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl14/twenty_one_segments_333.flyer");
        let layout = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        let mut builder = Builder::new(&plan, &tables, &[1], 0);
        let (mut state, _) = builder.read(&fit(&plan, &layout).unwrap()).unwrap();
        // Half of the segments have to come back.
        let gone = |p: &Placed| [plan.spots[p.spot].source, plan.world.pistons[p.spot].victim].iter().any(|&s| s >= 10);
        let todo: Vec<Job> = state.pistons.iter().filter(|p| gone(p)).map(|p| p.job).collect();
        assert!(builder.remove(&mut state, gone).0);
        let (next, left) = builder.planned(Some((&state, &todo))).unwrap();
        assert!(!state.pistons.is_empty() && left.len() < todo.len() / 4);
        assert_eq!(next.pistons.len() + left.len(), layout.pistons.len());
        assert!(state.pistons.iter().all(|p| next.pistons.iter().any(|q| (p.job, p.spot, p.at) == (q.job, q.spot, q.at))));
    }

    #[test]
    fn a_flyer_keeps_its_symmetry() {
        let file = concat!(env!("CARGO_MANIFEST_DIR"), "/../flyers/bank/pl18/nk_lat_n4.flyer");
        let layout = import::layout(&fastflyer::Flyer::load(file).unwrap()).unwrap();
        let plan = Plan::new(&Timing::of(&layout).unwrap()).unwrap();
        let tables = Tables::new(&plan);
        let mut builder = Builder::new(&plan, &tables, &[1], 0);
        let (state, _) = builder.read(&fit(&plan, &layout).unwrap()).unwrap();
        let again = builder.again(&state).unwrap();
        assert_eq!((again.order(), again.pistons.len()), (4, state.pistons.len()));
        assert_eq!(builder.layout(&again).problems(), Vec::<String>::new());
    }
}
