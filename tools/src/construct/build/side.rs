//! Moves a whole side of a flyer by one block. In a long chain the stretches on both sides of a joint can be as light as possible and still not fit together, and to change
//! that with a few pistons at a time everything in front of the joint would have to be built anew. How it was found: `flyers/WIP/experiments/unstuck_20261227/NOTES.md`, 6c to 6j.
use super::{lane, number, squeeze::MOST_GONE, At, Builder, Job, Placed, State, Weighed};

/// So many placements for every piston between the two sides, to make them light again.
const REPAIR: usize = 4;

impl Builder<'_> {
    /// The segments that a piston holds together, with those that only power it.
    fn holds(&self, state: &State, p: &Placed) -> Vec<usize> {
        let powers = p.blocks.iter().chain(&p.source).filter_map(|&i| state.sources[i].as_ref()).flat_map(|o| [o.segment, self.passer(o)].into_iter().chain(self.held(state, o).into_iter().flatten().map(|one| one.0)));
        let leans = p.leans.iter().filter_map(|&(spot, at)| state.pistons.iter().find(|q| (q.spot, q.at) == (spot, at))).flat_map(|q| self.joint(q).into_iter().chain(q.needs.iter().map(|n| n.0)));
        self.joint(p).into_iter().chain(leans).chain(p.needs.iter().map(|n| n.0)).chain(powers).collect()
    }

    fn joint(&self, p: &Placed) -> [usize; 2] {
        [self.plan.world.pistons[p.spot].victim, self.plan.spots[p.spot].source]
    }

    /// The smaller side of a joint between two partners that can move: true for its segments. None if something else connects the two sides too.
    fn side(&self, state: &State, [a, b]: [usize; 2]) -> Option<Vec<bool>> {
        let others: Vec<Vec<usize>> = state.pistons.iter().map(|p| self.holds(state, p)).filter(|held| !(held.contains(&a) && held.contains(&b))).collect();
        let mut side = vec![false; self.n];
        side[a] = true;
        while let Some(more) = others.iter().find(|held| held.iter().any(|&s| side[s]) && !held.iter().all(|&s| side[s])) {
            for &s in more { side[s] = true; }
        }
        if side[b] {
            return None;
        }
        // A side with a segment that stays as it is cannot move.
        let stays = |moves: bool| side.iter().zip(&self.plan.fixed).any(|(&s, &fixed)| fixed && s == moves);
        let (here, there) = (stays(true), stays(false));
        if here || (!there && 2 * side.iter().filter(|&&s| s).count() > self.n) { for s in &mut side { *s = !*s; } }
        (!(here && there)).then_some(side)
    }

    /// The segments that arrows connect with this one, if there are others: true for those.
    fn connected(&self, s: usize) -> Option<Vec<bool>> {
        let mut part = vec![false; self.n];
        part[s] = true;
        while let Some(joint) = self.plan.spots.iter().zip(&self.plan.world.pistons).map(|(spot, q)| [q.victim, spot.source]).find(|&[a, b]| part[a] != part[b]) {
            for s in joint { part[s] = true; }
        }
        (part.contains(&false) && !part.iter().zip(&self.plan.fixed).any(|(&own, &fixed)| own && fixed)).then_some(part)
    }

    /// Moves the smaller side of a joint near this place by one block along any axis, or a whole part of the graph that no arrow connects with the rest. The pistons between the sides come out and go back in, and are then changed
    /// until the flyer is light enough. Where another squeezer can do the same, or where there is no such joint, that one gets the turn.
    pub(super) fn shift(&mut self, state: &State, at: At, most: f64) -> Option<Weighed> {
        let near = self.close(state, at);
        let joint = self.joint(near);
        let free = !self.loose && state.symmetry.is_none();
        let part = if free && self.mixer.below(2) == 0 { self.connected(joint[0]) } else { None };
        let side = || self.side(state, joint).filter(|side| state.pistons.iter().filter(|p| side[self.joint(p)[0]]).count() > MOST_GONE);
        let Some(side) = part.or_else(|| if free { side() } else { None }) else { return self.replace(state, at, most) };
        self.steps += 1;
        let mut between: Vec<Job> = state.pistons.iter().filter(|p| {
            let held = self.holds(state, p);
            held.iter().any(|&s| side[s]) && !held.iter().all(|&s| side[s])
        }).map(|p| p.job).collect();
        let mut next = state.clone();
        let (fits, lost) = self.remove(&mut next, |p| between.contains(&p.job));
        fits.then_some(())?;
        between.extend(lost);
        let (axis, by) = (self.mixer.below(3), if self.mixer.below(2) == 0 { 1 } else { -1 });
        let to = |(i, x): At| -> At {
            let (y, z) = lane(i);
            match axis { 0 => (number((y + by, z)), x), 1 => (number((y, z + by)), x), _ => (i, x + by) }
        };
        let victim = |p: &Placed| self.plan.world.pistons[p.spot].victim;
        // The two sides alone.
        let (mut still, mut moved) = (next.clone(), next);
        for (s, &moves) in side.iter().enumerate() {
            if moves { still.glue.set(s, &[]); } else { moved.glue.set(s, &[]); }
        }
        still.sources.iter_mut().for_each(|o| if o.as_ref().is_some_and(|o| side[o.segment]) { *o = None; });
        moved.sources.iter_mut().for_each(|o| if o.as_ref().is_some_and(|o| !side[o.segment]) { *o = None; });
        still.pistons.retain(|p| !side[victim(p)]);
        moved.pistons.retain(|p| side[victim(p)]);
        for s in (0..self.n).filter(|&s| side[s]) {
            let glue: Vec<At> = moved.glue[s].iter().map(|&at| to(at)).collect();
            moved.glue.set(s, &glue);
        }
        for o in moved.sources.iter_mut().flatten() { (o.at, o.through) = (to(o.at), o.through.map(to)); }
        for p in &mut moved.pistons {
            p.at = to(p.at);
            p.needs.iter_mut().for_each(|n| n.1 = to(n.1));
            p.leans.iter_mut().for_each(|by| by.1 = to(by.1));
        }
        let mut next = still.clone();
        for s in (0..self.n).filter(|&s| side[s]) { next.glue.set(s, &moved.glue[s]); }
        for (o, new) in next.sources.iter_mut().zip(&moved.sources) { if new.is_some() { o.clone_from(new); } }
        next.pistons.extend(moved.pistons.iter().cloned());
        // Do they get in each other's way?
        let others = self.atoms(&still);
        (self.atoms(&moved).into_iter().all(|(atom, at)| self.allowed(&next, &others, atom, at)) && self.untie(&mut next)).then_some(())?;
        let mut now = self.insert_all(next, between.clone(), f64::INFINITY)?;
        let (end, mut energy) = (self.steps + REPAIR * between.len(), self.energy(&now.1));
        while energy > most {
            if self.steps >= end {
                return None;
            }
            let own: Vec<At> = now.0.pistons.iter().filter(|p| between.contains(&p.job)).map(|p| p.at).collect();
            let at = own[self.mixer.below(own.len())];
            let from = self.steps;
            if let Some(new) = self.replace(&now.0, at, energy) {
                let less = self.energy(&new.1);
                if less <= energy { (now, energy) = (new, less); }
            }
            self.steps = self.steps.max(from + 1);
        }
        Some(now)
    }
}

#[cfg(test)]
mod tests {
    use super::super::{Plan, Tables, SQUEEZERS};
    use super::*;
    use crate::construct::timing::Timing;

    /// Whichever side moves, what comes out is a flyer, and not heavier than it may be.
    #[test]
    fn a_moved_side_still_fits() {
        // A ring of five that push each other, and a chain of eleven in front of it. Who pushes starts 4 ticks later.
        let start = |i: i32| if i < 5 { 4 * i } else { 4 * (4 - i) };
        let words: String = (0..16).map(|i| format!("word {}\n", (0..10).map(|t| if [0, 2, 4].contains(&(t - start(i)).rem_euclid(10)) { '1' } else { '0' }).collect::<String>())).collect();
        let arrows: String = (0..16).map(|i| format!("arrow {i} push {} 3\n", match i { 0..=3 => i + 1, 4 | 5 => 0, _ => i - 1 })).collect();
        let plan = Plan::new(&Timing::read(&(words + &arrows)).unwrap()).unwrap();
        let mut moved = 0;
        // Where the power ends up is luck, and other computers have other luck.
        for seed in 1..=12 {
            if seed > 2 && moved > 0 { break; }
            let mut b = Builder::new(&plan, plan.tables.get_or_init(|| Tables::new(&plan)), &SQUEEZERS.map(|s| s.1), seed);
            b.symmetric = false;
            let mut found = b.first(2000, None).unwrap();
            // At first segments get their power from anywhere: that holds everything together.
            for _ in 0..300 {
                let Some(next) = b.turn(&found, 0.0) else { continue };
                b.accept(&mut found, next, f64::INFINITY);
            }
            // Nothing moves alone in the ring. The chain can be cut wherever no segment gives power across.
            assert_eq!(b.side(&found.state, [0, 1]), None);
            let n = (6..16).filter(|&s| b.side(&found.state, [s, s - 1]).is_some_and(|side| (0..16).all(|k| side[k] == (k >= s)))).count();
            moved += n;
            for _ in 0..100 {
                let at = found.state.pistons[b.mixer.below(found.state.pistons.len())].at;
                let Some((state, weights)) = b.shift(&found.state, at, 1.5 * found.energy) else { continue };
                assert!(b.energy(&weights) <= 1.5 * found.energy);
                assert_eq!(b.layout(&state).problems(), Vec::<String>::new());
            }
        }
        assert!(moved > 0);
    }
}
