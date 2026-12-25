//! Does the physics of the constructor agree with the simulator?
use super::{open, options::Options};
use fastflyer_tools::construct::layout::{step, Cell, Kind, Lane, Layout};
use std::collections::BTreeMap;

/// splitmix64
struct Random(u64);
impl Random {
    fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let z = (self.0 ^ self.0 >> 30).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        let z = (z ^ z >> 27).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ z >> 31) % n as u64) as usize
    }
}

fn change(l: &mut Layout, random: &mut Random) -> &'static str {
    let i = random.below(l.cells.len());
    let near = |random: &mut Random, lane, x| step(lane, x, random.below(6) as u8);
    let name = match random.below(6) {
        0 => {
            let q = random.below(l.pistons.len());
            l.pistons[q] = near(random, l.pistons[q].0, l.pistons[q].1);
            "move piston"
        }
        1 | 2 => {
            let cell = l.cells[i];
            let (lane, x) = near(random, cell.lane, cell.x);
            l.cells.push(Cell { kind: Kind::Glue, lane, x, ..cell });
            "add glue"
        }
        3 => {
            l.cells.swap_remove(i);
            "remove block"
        }
        4 => {
            let cell = &mut l.cells[i];
            (cell.lane, cell.x) = near(random, cell.lane, cell.x);
            "move block"
        }
        _ => {
            let cell = l.cells[i];
            let (lane, x) = near(random, cell.lane, cell.x);
            let kind = [Kind::Redstone, Kind::Observer(random.below(6) as u8), Kind::Rod(random.below(6) as u8)][random.below(3)];
            l.cells.push(Cell { kind, lane, x, ..cell });
            "add power"
        }
    };
    // What was counted while it flew says nothing about the changed one.
    l.counted = None;
    l.settle();
    name
}

/// Changes flyers at random: does the physics agree with the simulator?
pub fn fuzz(options: &Options) {
    let (n, why): (usize, bool) = (options.count(0, "N"), options.has("--why"));
    let mut table: BTreeMap<(&str, bool, bool), usize> = BTreeMap::new();
    let mut reasons: BTreeMap<String, usize> = BTreeMap::new();
    for file in options.from(1) {
        let Ok(start) = open(file) else { continue };
        if !start.problems().is_empty() || start.cells.len() > 200 {
            continue;
        }
        let good = |l: &Layout| l.flies(l.limit(), 12, 15);
        if !good(&start) {
            println!("{file}: the export does not fly");
            continue;
        }
        let mut random = Random(1);
        for _ in 0..n {
            let mut l = start.clone();
            let name = change(&mut l, &mut random);
            // Two things in one place say nothing about the rules: one of them is lost.
            if l.cells.iter().any(|c| l.cells.iter().filter(|o| (o.lane, o.x) == (c.lane, c.x)).count() > 1
                || l.pistons.iter().zip(&l.world.pistons).any(|(&(lane, x), q)| lane == c.lane && l.world.inside(c.segment, q, c.x - x))) {
                continue;
            }
            let (problems, real) = (l.problems(), good(&l));
            *table.entry((name, problems.is_empty(), real)).or_default() += 1;
            if problems.is_empty() && !real {
                println!("{file}: {name}: accepted but does not fly, loads {:?}, {:?}", l.loads(), l.cells.last());
                if why {
                    let &Cell { lane, x, .. } = l.cells.last().unwrap();
                    let close = |at: Lane, y: i32| (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 && (y - x).abs() < 6;
                    l.world.segments.iter().enumerate().for_each(|(s, w)| println!("   {s}: {:?} {}", w.moves, l.world.slime[s]));
                    l.cells.iter().filter(|c| close(c.lane, c.x)).for_each(|c| println!("   {c:?}"));
                    for (q, &(at, y)) in l.pistons.iter().enumerate().filter(|(_, p)| close(p.0, p.1)) {
                        println!("   piston {at:?} {y} {:?}", l.world.pistons[q]);
                    }
                }
                l.flyer(1000).save("target/fuzz.flyer").unwrap();
            }
            if problems.len() == 1 && real && name == "add glue" && why {
                println!("{file} {}", problems[0]);
            }
            if problems.len() == 1 && real {
                let text: String = problems[0].chars().filter(|c| !c.is_ascii_digit() && *c != '-').collect();
                *reasons.entry(format!("{name}: {text}")).or_default() += 1;
            }
        }
    }
    for ((name, accepted, real), n) in table {
        println!("{n:6} {name:12} {} {}", if accepted { "accepted" } else { "rejected" }, if real { "flies" } else { "fails" });
    }
    println!("rejected for one reason, but flies:");
    let mut reasons: Vec<_> = reasons.into_iter().collect();
    reasons.sort_by_key(|r| std::cmp::Reverse(r.1));
    reasons.iter().take(15).for_each(|(reason, n)| println!("{n:6} {reason}"));
}
