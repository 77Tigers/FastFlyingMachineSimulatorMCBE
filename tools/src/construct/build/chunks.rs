//! Pairs of pistons in different chunks: each of both has to be in the chunk of what moves the carrier of the other one, see `Layout::borders`. The builder does not choose where the chunk borders are, only
//! that there is always a place left for them.
use super::{lane, At, Builder, Job, Lane, Lists, State};
use crate::construct::borders::Borders;

/// A piston that is there: its group, its share, its spot and its lane.
type There = (usize, usize, usize, Lane);

impl Builder<'_> {
    /// The spots of the other pistons that make the same share of the moves, as far as they are there.
    pub(super) fn mates(state: &State, job: Job) -> Vec<usize> {
        state.pistons.iter().filter(|p| (p.job.0, p.job.1) == (job.0, job.1)).map(|p| p.spot).collect()
    }

    /// Is there a place for the chunk borders, also with this new piston and its images?
    pub(super) fn parted(&self, state: &State, new: Option<(Job, usize, At)>) -> bool {
        if !self.tables.pairs { return true; }
        let mut pistons: Vec<There> = state.pistons.iter().map(|p| (p.job.0, p.job.1, p.spot, lane(p.at.0))).collect();
        if let Some((job, spot, at)) = new {
            let (Some(images), Some(jobs)) = (self.pistons(state, job, spot, at), self.copies(state, job)) else { return false };
            pistons.extend(images.into_iter().zip(jobs).map(|((_, (spot, at)), (group, share, _))| (group, share, spot, lane(at.0))));
        }
        let mut borders = Borders::default();
        for (i, &(group, share, spot, own)) in pistons.iter().enumerate() {
            let Some(race) = self.plan.groups[group].shares[share].race else { continue };
            let mover = |spot: usize| self.strokes(&state.choice, &pistons, self.plan.spots[spot].source, race.tick);
            for other in mover(spot) { borders.keep(own, other, false); }
            for mate in pistons.iter().enumerate().filter(|&(j, p)| j != i && (p.0, p.1) == (group, share)).map(|one| one.1) {
                borders.keep(own, mate.3, false);
                for other in mover(mate.2) { borders.keep(own, other, true); }
            }
        }
        !borders.is_empty()
    }

    /// The lanes of the pistons that make this move of a segment, as far as they are there, also if it is shoved along with the one that they push or pull.
    fn strokes(&self, choice: &Lists<usize>, pistons: &[There], mut segment: usize, tick: usize) -> Vec<Lane> {
        for _ in 0..self.n {
            let Some(group) = self.plan.groups.iter().position(|g| g.victim == segment) else { break };
            let shares = &self.plan.groups[group].shares;
            let Some(&share) = choice[group].iter().find(|&&share| shares[share].moves.has(tick)) else { break };
            match shares[share].by.filter(|_| shares[share].shoves.has(tick)) {
                Some(by) => segment = by,
                None => return pistons.iter().filter(|p| (p.0, p.1) == (group, share)).map(|p| p.3).collect(),
            }
        }
        vec![]
    }
}
