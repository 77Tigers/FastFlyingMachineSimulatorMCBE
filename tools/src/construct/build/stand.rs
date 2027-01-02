//! A block that moves pushes what is right in front of it, also if it is a piston. So for as long as a segment carries a piston that is in, the piston stands in
//! for a block of that segment: right behind another piston it pushes that along, and right before a pusher that fires it passes the push on. Neither takes any glue.
use super::{Arc, At, Atom, Bits, Builder, Job, Placed, State, PLATE, ANY, Costs, Window};
use std::collections::BTreeMap;

/// A piston where a block of a segment could be.
pub(super) struct StandIn {
    pub segment: usize,
    pub at: At,
    /// The ticks at which that segment carries it, and those of them at which no other one does: only then the push of another piston goes to that one.
    pub ticks: Bits,
    pub alone: Bits,
    /// Its spot and its own place.
    pub piston: (usize, At),
}

/// So many pairs of pistons are kept with when one pushes the other along.
const MOST_PAIRS: usize = 100_000;

/// So many answers to when a block carries a piston are kept.
const MOST_BLOCKS: usize = 200_000;

/// Which segments carry a piston: per role and tick.
type Carriers = Vec<Vec<Bits>>;

impl State {
    fn piston(&self, piston: (usize, At)) -> Option<&Placed> {
        self.pistons.iter().find(|p| (p.spot, p.at) == piston)
    }
    /// Are all pistons there that this one needs?
    fn leans(&self, p: &Placed) -> bool {
        p.leans.iter().all(|&piston| self.piston(piston).is_some())
    }
}

impl Builder<'_> {
    /// Which segments carry this piston, by these blocks around it and by these pistons that push it along. `of`: which segments carry one of those.
    fn carried_by<'s>(&self, p: &Placed, blocks: impl Iterator<Item = (Atom, usize, At)>, behind: impl Iterator<Item = &'s Placed>, of: &dyn Fn(&Placed) -> Carriers) -> Carriers {
        let world = &self.plan.world;
        let roles = &world.pistons[p.spot].roles;
        let mut out = vec![vec![Bits::default(); world.c as usize]; roles.len()];
        for (atom, s, (lane, x)) in blocks {
            for &(role, t) in self.carried(p.spot, atom, lane != p.at.0, x - p.at.1).iter() { out[role][t].add(s); }
        }
        for by in behind.filter(|by| by.at.0 == p.at.0 && by.at != p.at) {
            // A piston can push it along if that starts further behind, or gets there later.
            let pushed = self.shoved(p.spot, by.spot, by.at.1 - p.at.1);
            if pushed.is_empty() { continue; }
            let carriers = of(by);
            for &(role, behind, ref ticks) in pushed.iter() {
                ticks.iter().for_each(|t| out[role][t] = std::mem::take(&mut out[role][t]).or(&carriers[behind][t]));
            }
        }
        out
    }

    /// The roles and ticks at which this block, so much further than a piston of this spot, carries that.
    fn carried(&self, spot: usize, atom: Atom, side: bool, d: i32) -> Arc<[(usize, usize)]> {
        let mut known = self.carried.borrow_mut();
        if known.len() > MOST_BLOCKS {
            known.clear();
        }
        Arc::clone(known.entry((spot, atom, side, d)).or_insert_with(|| {
            let roles = self.plan.world.pistons[spot].roles.iter().enumerate();
            roles.flat_map(|(i, role)| self.plan.world.carried(atom, role, side, d).iter().map(|t| (i, t)).collect::<Vec<_>>()).collect()
        }))
    }

    /// The same by what it needs only: that stays there for as long as it does.
    fn sure(&self, state: &State, p: &Placed) -> Carriers {
        let blocks = p.blocks.iter().filter_map(|&i| state.sources[i].as_ref()).map(|o| (Atom::Solid(o.segment), o.segment, o.at));
        self.carried_by(p, p.needs.iter().map(|&(s, at)| (Atom::Glue(s), s, at)).chain(blocks), p.leans.iter().filter_map(|&by| state.piston(by)), &|by| self.sure(state, by))
    }

    /// The same by all that is there.
    pub(super) fn all_carriers(&self, state: &State, p: &Placed) -> Carriers {
        let near = |at: At| (at.1 - p.at.1).abs() <= self.tables.near && (at.0 == p.at.0 || super::SIDE.iter().any(|&d| p.at.0.wrapping_add(d) == at.0));
        let glue = state.glue.every().map(|(s, at)| (Atom::Glue(s), s, at));
        let blocks = state.own().map(|o| (Atom::Solid(o.segment), o.segment, o.at));
        let shared: Vec<Placed> = state.shared().collect();
        self.carried_by(p, glue.chain(blocks).filter(|one| near(one.2)), state.pistons.iter().chain(&shared), &|by| self.all_carriers(state, by))
    }

    /// When the second of these pistons pushes the first one along, if it is so much further: per role of both the ticks, where there are any.
    pub(super) fn shoved(&self, spot: usize, by: usize, d: i32) -> Arc<Vec<(usize, usize, Bits)>> {
        let mut known = self.shoved.borrow_mut();
        if known.len() > MOST_PAIRS {
            known.clear();
        }
        Arc::clone(known.entry((spot, by, d)).or_insert_with(|| {
            let [one, behind] = [spot, by].map(|spot| self.plan.world.pistons[spot].roles.iter().enumerate());
            let pairs = one.flat_map(|(i, role)| behind.clone().map(move |(j, other)| (i, j, role.shoved(other, d))));
            Arc::new(pairs.filter(|pair| !pair.2.is_empty()).collect())
        }))
    }

    /// What this piston stands in for, whichever of its roles it has.
    fn stands(&self, state: &State, p: &Placed, out: &mut Vec<StandIn>) {
        let (world, roles) = (&self.plan.world, &self.plan.world.pistons[p.spot].roles);
        let sure = self.sure(state, p);
        if sure.iter().any(|role| role.iter().all(Bits::is_empty)) { return; }
        let all = self.all_carriers(state, p);
        let mut found: BTreeMap<(usize, i32), Vec<(Bits, Bits)>> = BTreeMap::new();
        for (r, role) in roles.iter().enumerate() {
            for t in role.track.moves.iter() {
                for s in sure[r][t].iter() {
                    let x = p.at.1 + role.at(t as i32) - world.segments[s].made(t as i32);
                    let ticks = &mut found.entry((s, x)).or_insert_with(|| vec![Default::default(); roles.len()])[r];
                    ticks.0.add(t);
                    if all[r][t].count() == 1 { ticks.1.add(t); }
                }
            }
        }
        out.extend(found.into_iter().filter_map(|((segment, x), ticks)| {
            let (ticks, alone) = ticks.into_iter().reduce(|a, b| (a.0.and(&b.0), a.1.and(&b.1)))?;
            (!ticks.is_empty()).then_some(StandIn { segment, at: (p.at.0, x), ticks, alone, piston: (p.spot, p.at) })
        }));
    }

    /// The pistons of a state in these places that stand in for a block.
    pub(super) fn stand_ins(&self, state: &State, near: impl Fn(At) -> bool) -> Vec<StandIn> {
        let mut out = vec![];
        state.pistons.iter().filter(|p| near(p.at)).for_each(|p| self.stands(state, p, &mut out));
        out
    }

    /// Where they are, as places that cost nothing.
    pub(super) fn offer(stand: &[StandIn], w: &Window, costs: &mut [Costs], asked: &[[bool; super::KINDS]]) {
        for one in stand {
            let costs = &mut costs[one.segment];
            if asked[one.segment][ANY] {
                costs.put(ANY, one.at, 0);
                w.set(&mut costs.any, one.at);
            }
            if asked[one.segment][PLATE] && !one.alone.is_empty() { costs.put(PLATE, one.at, 0); }
        }
    }

    /// The piston there that pushes one of this spot along whenever a block of that segment would.
    pub(super) fn pushes(&self, stand: &[StandIn], spot: usize, at: At, s: usize, place: At) -> Option<(usize, At)> {
        let world = &self.plan.world;
        if world.pistons[spot].roles.is_empty() { return None; }
        let need = world.pistons[spot].roles.iter().map(|role| world.carried(Atom::Solid(s), role, false, place.1 - at.1)).fold(Bits::default(), |all, one| all.or(&one));
        stand.iter().find(|one| (one.segment, one.at) == (s, place) && need.within(&one.ticks)).map(|one| one.piston)
    }

    /// The piston there through which one of this spot can push its victim, all the times that it fires.
    pub(super) fn passes(&self, stand: &[StandIn], spot: usize, place: At) -> Option<(usize, At)> {
        let q = &self.plan.world.pistons[spot];
        if q.roles.is_empty() { return None; }
        let fires = |one: &StandIn| q.roles.iter().flat_map(|role| &role.shots).all(|shot| one.alone.has(shot.fire.rem_euclid(self.plan.world.c) as usize));
        stand.iter().find(|one| (one.segment, one.at) == (q.victim, place) && fires(one)).map(|one| one.piston)
    }

    /// Does everything still stand in for what other pistons need? New glue may carry a piston too that passes a push on.
    pub(super) fn stands_still(&self, state: &State) -> bool {
        state.pistons.iter().filter(|p| !p.leans.is_empty()).all(|p| {
            let (want, victim, mut stand) = (&self.plan.spots[p.spot], self.plan.world.pistons[p.spot].victim, vec![]);
            state.leans(p) && {
                p.leans.iter().filter(|by| by.1.1 > p.at.1).filter_map(|&by| state.piston(by)).for_each(|by| self.stands(state, by, &mut stand));
                (0..want.plate).map(|k| (p.at.0, p.at.1 + want.contact + k)).all(|place| self.block(state, victim, place).is_some() || self.passes(&stand, p.spot, place).is_some())
            }
        })
    }

    /// Takes out the pistons that need one which is gone, and returns them.
    pub(super) fn fallen(state: &mut State) -> Vec<Placed> {
        let mut out = vec![];
        while let Some(i) = state.pistons.iter().position(|p| !state.leans(p)) {
            out.push(state.pistons.remove(i));
        }
        out
    }

    /// The jobs of these pistons, one per orbit.
    pub(super) fn jobs(pistons: &[Placed]) -> Vec<Job> {
        Self::some(pistons.iter(), usize::MAX).into_iter().map(|one| one.1).collect()
    }
}
