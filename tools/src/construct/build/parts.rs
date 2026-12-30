//! Parts of a graph that no arrow connects can fly without each other. So a new build may first make each of them alone and put them side by side: then the whole is at least as light as
//! they are, and what is left to find is what they can do for each other, like giving power.
use super::{crew::Crew, search::{pistons, work}, Plan};
use crate::construct::layout::Layout;

/// The steps of a build that go into the parts alone.
pub(super) fn alone(steps: usize) -> usize {
    steps / 2
}

/// All parts side by side. None if there is only one, or if one of them cannot be built. Every builder of the crew gets the same.
pub(super) async fn side_by_side(plan: &Plan, steps: usize, seed: u64, mix: &[usize], crew: &Crew<'_>) -> Option<Layout> {
    let parts = plan.parts();
    let kinds: Vec<&Plan> = parts.iter().filter(|part| part.same.is_none()).map(|part| &part.plan).collect();
    let all: usize = kinds.iter().map(|plan| pistons(plan)).sum();
    let mut done: Vec<Option<Layout>> = vec![];
    for part in parts {
        let new = match part.same {
            Some(first) => done[first].clone(),
            None => Box::pin(work(&part.plan, alone(steps) * pistons(&part.plan) / all, seed, None, mix, crew, None)).await,
        };
        done.push(new);
    }
    // Those that are there already, with their segments numbered one after the other.
    let (mut all, mut names): (Option<Layout>, Vec<usize>) = (None, vec![]);
    for (part, one) in parts.iter().zip(done) {
        let first = names.len();
        names.extend(&part.segments);
        let words: Vec<_> = names.iter().map(|&s| plan.world.segments[s].clone()).collect();
        let from = |first: usize, count: usize| (first..first + count).map(Some).collect::<Vec<_>>();
        let one = one?.onto(&words, &from(first, part.segments.len()));
        all = Some(match all { None => one, Some(all) => all.onto(&words, &from(0, first)).beside(&one)? });
    }
    Some(all?.onto(&plan.world.segments, &names.into_iter().map(Some).collect::<Vec<_>>()))
}

#[cfg(test)]
mod tests {
    use super::super::build;
    use super::*;
    use crate::construct::{import, timing::Timing};

    fn best(text: &str) -> Layout {
        let plan = Plan::new(&Timing::read(text).unwrap()).unwrap();
        (0..8).filter_map(|seed| build(&plan, 4000, seed, None, 1)).min_by_key(Layout::limit).unwrap()
    }
    fn words(all: &[&str]) -> String {
        all.iter().map(|word| format!("word {word}\n")).collect()
    }

    #[test]
    fn parts_side_by_side_are_no_heavier_than_alone() {
        let pair = |a: usize| format!("arrow {a} pull {b} 1\narrow {b} push {a} 1\n", b = a + 1);
        let word = ["000010", "100000"];
        let (one, three) = (best(&(words(&word) + &pair(0))), best(&(words(&[word; 3].concat()) + &pair(0) + &pair(2) + &pair(4))));
        assert!(three.problems().is_empty() && three.limit() <= one.limit());
    }

    #[test]
    fn a_power_block_can_hold_glue_together() {
        // With all glue in one piece no build got below PL7.
        let light = best(&(words(&["100000", "001000", "000010"]) + "arrow 0 pull 1 1\narrow 1 pull 2 1\narrow 2 pull 0 1\n"));
        assert!(light.problems().is_empty() && light.limit() == 6);
        // It flies, and it is read back as the same three segments.
        assert!(light.flies(6, 4, 30));
        let again = import::layout(&light.flyer(6)).unwrap();
        assert_eq!((again.problems(), again.bridged().problems(), again.bridged().world.segments.len(), again.bridged().limit()), (vec![], vec![], 3, 6));
    }

    #[test]
    fn a_ring_of_three_is_as_light_as_it_can_be() {
        // tools/exact_layout.py found nothing for PL5. Whether PL6 is found is a matter of where the power goes.
        assert_eq!(best(&(words(&["001000", "100000", "000010"]) + "arrow 0 push 1 1\narrow 1 push 2 1\narrow 2 push 0 1\n")).limit(), 6);
    }
}
