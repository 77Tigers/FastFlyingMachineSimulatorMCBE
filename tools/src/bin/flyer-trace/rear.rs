use crate::Input;
use fastflyer::Kind;
use fastflyer_tools::{min_x, track::{short_name, Tracker}, Result};

pub fn show(input: &Input) -> Result<()> {
    let (ticks, from): (usize, usize) = (input.number(1)?, input.number(2)?);
    let (limit, distance): (usize, i64) = (input.number_or(3, 7)?, input.number_or(4, 6)?);
    let mut t = Tracker::new(input.flyer(usize::MAX)?);
    let n = t.blocks.len();
    let (mut heaviest, mut nearest, mut failures) = (vec![0; n], vec![i64::MAX; n], 0);
    for tick in 0..ticks {
        if tick >= from {
            let rear = min_x(&t.flyer);
            for (c, &i) in &t.now {
                nearest[i] = nearest[i].min(c.x - rear);
            }
        }
        for a in t.step()?.into_iter().filter(|a| a.tick >= from) {
            failures += usize::from(a.failure.is_some());
            if let (Some(p), None) = (a.piston, a.failure) {
                heaviest[p] = heaviest[p].max(a.sources.len());
            }
        }
    }
    let mut pistons: Vec<usize> = (0..n).filter(|&i| t.blocks[i].kind() == Kind::Piston).collect();
    pistons.sort_by_key(|&i| (nearest[i], std::cmp::Reverse(heaviest[i])));
    let near = |i: usize| nearest[i] <= distance;
    let bad = |i: usize| near(i) && heaviest[i] >= limit;
    for &i in &pistons {
        let c = t.start[i];
        println!("piston{i} {} init({},{},{}) max_load={} min_dist_to_rear={}{}", short_name(t.blocks[i]), c.x, c.y, c.z, heaviest[i], nearest[i],
            if bad(i) { "  <-- VIOLATION" } else { "" });
    }
    println!("pass={} limit={limit} dist={distance} max_load_within_dist={} movement_failures={failures}",
        !pistons.iter().any(|&i| bad(i)), pistons.iter().filter(|&&i| near(i)).map(|&i| heaviest[i]).max().unwrap_or(0));
    Ok(())
}
