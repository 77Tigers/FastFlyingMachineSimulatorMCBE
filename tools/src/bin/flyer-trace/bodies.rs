use crate::Input;
use fastflyer::Kind;
use fastflyer_tools::{min_x, track::{components, is_glue, short_name, Tracker, KINDS}, Result};
use std::collections::{BTreeMap, BTreeSet};

pub fn show(input: &Input) -> Result<()> {
    let (ticks, from, cycle, slot): (usize, usize, usize, usize) = (input.number(1)?, input.number(2)?, input.number(3)?, input.slot()?);
    let mut t = Tracker::new(input.flyer(4)?);
    let (n, x0) = (t.blocks.len(), min_x(&t.flyer));
    let mut moves = vec![BTreeSet::new(); n];
    let mut actions = vec![];
    for tick in 0..ticks {
        for a in t.step()? {
            if tick >= from {
                for &i in &a.moved {
                    moves[i].insert(tick);
                }
            }
            // A sticky piston that pulls nothing back is not worth a line.
            if !(a.retracts && a.sources.is_empty() && a.failure.is_none()) {
                actions.push(a);
            }
        }
    }
    // A body: blocks that hang together at the start and always move at the same time.
    let mut together: BTreeMap<&BTreeSet<usize>, Vec<usize>> = BTreeMap::new();
    for (i, m) in moves.iter().enumerate() {
        together.entry(m).or_default().push(i);
    }
    let mut bodies: Vec<Vec<usize>> = together.values().flat_map(|members| components(&t.start, members, |_, _| true)).collect();
    let places = t.places();
    bodies.sort_by_key(|b| (b.iter().map(|i| places.get(i).map_or(0, |c| c.x)).sum::<i64>() * 1000 / b.len() as i64, b.iter().map(|&i| t.start[i]).min()));
    let mut body = vec![0; n];
    println!("distance {} over {ticks} ticks; bodies (rear->front by mean x):", min_x(&t.flyer) - x0);
    for (k, members) in bodies.iter().enumerate() {
        let mut counts = [0; 11];
        let mut pistons = [0, 0];
        for &i in members {
            body[i] = k;
            counts[t.blocks[i].kind() as usize] += 1;
            if t.blocks[i].kind() == Kind::Piston {
                pistons[usize::from(t.blocks[i].sticky())] += 1;
            }
        }
        let materials: Vec<String> = (1..9).filter(|&m| counts[m] > 0).map(|m| format!("{}{}", KINDS[m], counts[m])).collect();
        let mut word = vec!['w'; cycle.div_ceil(slot)];
        for tick in &moves[members[0]] {
            word[(tick % cycle) / slot] = 'm';
        }
        let cells: Vec<_> = members.iter().map(|&i| t.start[i]).collect();
        let first = t.blocks[members[0]];
        let place = if members.len() == 1 {
            format!("at({},{},{}){}", cells[0].x, cells[0].y, cells[0].z,
                if first.kind() != Kind::Piston { "" } else if first.sticky() { " [sticky piston]" } else { " [normal piston]" })
        } else {
            let range = |of: fn(&fastflyer::Coord) -> i64| format!("{}-{}", cells.iter().map(of).min().unwrap(), cells.iter().map(of).max().unwrap());
            format!("box x{} y{} z{}", range(|c| c.x), range(|c| c.y), range(|c| c.z))
        };
        println!("  B{k}: n={} {} P={} S={} word={} {place}", members.len(), materials.join(" "), pistons[0], pistons[1], word.iter().collect::<String>());
        if input.has("--cells") && members.len() > 1 {
            let mut all: Vec<String> = members.iter().map(|&i| format!("({},{},{}){}", t.start[i].x, t.start[i].y, t.start[i].z, short_name(t.blocks[i]))).collect();
            all.sort();
            println!("      cells: {}", all.join(" "));
        }
    }
    let names = |blocks: &[usize]| blocks.iter().map(|&i| body[i]).collect::<BTreeSet<_>>().iter().map(|b| format!("B{b}")).collect::<Vec<_>>().join("/");
    println!("events in one period from tick {from} (slot actor(carriers|power) action load -> moved):");
    for a in actions.iter().filter(|a| (from..from + cycle).contains(&a.tick)) {
        let mut parts: BTreeMap<usize, usize> = BTreeMap::new();
        for &i in &a.moved {
            *parts.entry(body[i]).or_default() += 1;
        }
        let parts: Vec<String> = parts.iter().map(|(b, count)| format!("B{b}x{count}")).collect();
        let action = if a.retracts { "pull" } else if a.moved.is_empty() && a.failure.is_none() { "ext0" } else { "push" };
        println!("  s{} {}({}|{}) {action} {:<3} -> {} {}", (a.tick % cycle) / slot, a.piston.map_or("?".into(), |p| format!("B{}", body[p])),
            names(&a.carriers), names(&a.power), a.moved.len(), parts.join(","),
            a.failure.map_or(String::new(), |(c, why)| format!("FAIL {why}@({},{},{})", c.x, c.y, c.z)));
    }
    let mut times = vec![[0, 0]; n];
    for a in &actions {
        for &i in &a.moved {
            times[i][usize::from(a.retracts)] += 1;
        }
    }
    for (k, members) in bodies.iter().enumerate() {
        let glue: Vec<usize> = members.iter().copied().filter(|&i| is_glue(t.blocks[i])).collect();
        let Some(&first) = glue.first() else { continue };
        let only = |way: usize| glue.iter().all(|&i| times[i][way] > 0 && times[i][1 - way] == 0);
        let role = if only(0) { "PUSH_ONLY" } else if only(1) { "PULL_ONLY" } else { "MIXED" };
        let c = t.start[first];
        println!("ROLE B{k} {role} glue={} witness=({},{},{}) pushes={} pulls={}", glue.len(), c.x, c.y, c.z, times[first][0], times[first][1]);
    }
    Ok(())
}
