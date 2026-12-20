//! Segments that play the same part in the graph: they move the same, maybe later, and have the same arrows towards them. If they share
//! out their moves the same way, that is good for all of them or bad for all of them, so more flyers are very good and more are very bad.
//! Only the good ones count in the end.
use super::symmetry::later;
use super::*;

/// A group whose segment does `tick` earlier what this one does. `arrows`: which arrow here stands for each one there.
struct Mate {
    group: usize,
    tick: i32,
    arrows: Vec<usize>,
}

/// Per group its mates, for every way to pair the arrows.
pub(super) struct Mates(Vec<Vec<Mate>>);

/// So many ways to pair the arrows of two segments are enough.
const PAIRINGS: usize = 24;

impl Mates {
    pub fn new(plan: &Plan) -> Self {
        let c = plan.world.c;
        let later = |s: usize, tick: i32| later(plan.world.segments[s].moves, tick, c);
        Mates(plan.groups.iter().map(|to| {
            let mut out = vec![];
            for (group, from) in plan.groups.iter().enumerate().filter(|g| g.1.victim != to.victim && !to.arrows.is_empty() && g.1.arrows.len() == to.arrows.len()) {
                for tick in (0..c).filter(|&tick| later(from.victim, tick) == later(to.victim, 0)) {
                    let mut pairings: Vec<Vec<usize>> = vec![vec![]];
                    for (&(source, pull), &count) in from.arrows.iter().zip(&from.counts) {
                        let same = |j: usize| to.arrows[j].1 == pull && to.counts[j] == count && later(source, tick) == later(to.arrows[j].0, 0);
                        pairings = pairings.iter().flat_map(|some| (0..to.arrows.len()).filter(|&j| !some.contains(&j) && same(j)).map(|j| [&some[..], &[j]].concat())).collect();
                        pairings.truncate(PAIRINGS);
                    }
                    out.extend(pairings.into_iter().map(|arrows| Mate { group, tick, arrows }));
                }
            }
            out
        }).collect())
    }
}

impl Builder<'_> {
    /// How one of the mates of a group shares out its moves, if any does so already.
    pub(super) fn wish(&mut self, state: &State, group: usize) -> Vec<Share> {
        let mates = self.tables.mates.get_or_init(|| Mates::new(self.plan));
        let ready: Vec<&Mate> = mates.0[group].iter().filter(|m| !state.choice[m.group].is_empty()).collect();
        let Some(m) = ready.get(self.mixer.below(ready.len())) else { return vec![] };
        state.choice[m.group].iter().map(|&(arrow, set)| (m.arrows[arrow], later(set, m.tick, self.plan.world.c))).collect()
    }
}
