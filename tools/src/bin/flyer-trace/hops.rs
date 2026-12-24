use crate::Input;
use fastflyer::{Coord, Kind};
use fastflyer_tools::{min_x, track::{components, is_glue, short_name, Tracker}, Result};
use std::collections::{BTreeMap, BTreeSet};

/// A to Z and on to z, then U+0100 and up.
fn letter(rank: usize) -> char {
    if rank < 58 { (b'A' + rank as u8) as char } else { char::from_u32(0x100 + rank as u32).unwrap_or('?') }
}

/// The slots of a row, cycle by cycle.
fn by_cycle(row: &[String], cycle: usize) -> String {
    row.chunks(cycle).map(|c| c.join(" ")).collect::<Vec<_>>().join(" | ")
}

pub fn show(input: &Input) -> Result<()> {
    let (ticks, from, cycle, slot): (usize, usize, usize, usize) = (input.number(1)?, input.number(2)?, input.number(3)?, input.slot()?);
    if ticks < from || cycle < slot {
        return Err("TICKS must be FROM or more, and CYCLE a slot or more".into());
    }
    let mut t = Tracker::new(input.flyer(4)?);
    let (n, x0, slots, per_cycle) = (t.blocks.len(), min_x(&t.flyer), (ticks - from) / slot, cycle / slot);
    let glue: Vec<usize> = (0..n).filter(|&i| is_glue(t.blocks[i])).collect();
    let mut bodies = components(&t.start, &glue, |i, j| t.blocks[i].kind() == t.blocks[j].kind());
    let mean = |b: &[usize], of: fn(&Coord) -> i64| b.iter().map(|&i| of(&t.start[i])).sum::<i64>() as f64 / b.len() as f64;
    bodies.sort_by(|a, b| mean(a, |c| c.x).total_cmp(&mean(b, |c| c.x)));
    let mut body = vec![None; n];
    for (k, b) in bodies.iter().enumerate() {
        println!("body {} = {} {} cells", letter(k), b.len(), if t.blocks[b[0]].kind() == Kind::Slime { "slime" } else { "honey" });
        for &i in b {
            body[i] = Some(k);
        }
    }
    if input.has("--centres") {
        for (k, b) in bodies.iter().enumerate() {
            println!("centre {} {:.2} {:.2} {:.2}", letter(k), mean(b, |c| c.x), mean(b, |c| c.y), mean(b, |c| c.z));
        }
    }
    let mut rows = vec![vec!["..".to_string(); slots]; n];
    let mut words = vec![vec!['w'; slots]; bodies.len()];
    let mut power = vec![vec!['.'; slots]; n];
    let mut places: Vec<BTreeMap<usize, Coord>> = vec![];
    let mut failures = 0;
    for tick in 0..ticks {
        // Ticks after the last whole slot are run, but not shown.
        let s = tick.checked_sub(from).map(|since| since / slot).filter(|&s| s < slots);
        if let Some(s) = s {
            let first = (tick - from).is_multiple_of(slot);
            if first {
                places.push(t.places());
            }
            for p in t.powered().into_keys() {
                let mark = &mut power[p][s];
                *mark = if first { 'P' } else if matches!(*mark, 'P' | 'B') { 'B' } else { 'p' };
            }
        }
        for a in t.step()? {
            failures += usize::from(a.failure.is_some());
            let Some(s) = s else { continue };
            let with: BTreeSet<usize> = a.moved.iter().filter_map(|&i| body[i]).collect();
            let with: String = with.into_iter().map(letter).collect();
            let or = |none: &str| if with.is_empty() { none.to_string() } else { with.clone() };
            if let Some(p) = a.piston {
                rows[p][s] = if a.retracts { format!("R{}", or(" ")) } else { format!("F{}", or("-")) };
            }
            for &i in &a.moved {
                match body[i] {
                    Some(k) => words[k][s] = 'm',
                    None => rows[i][s] = format!("r{}", or("?")),
                }
            }
        }
    }
    println!("distance {} ticks {ticks} failures {failures}", min_x(&t.flyer) - x0);
    for (k, word) in words.iter().enumerate() {
        println!("word {} {}", letter(k), word.chunks(per_cycle).map(|c| c.iter().collect::<String>()).collect::<Vec<_>>().join(" "));
    }
    for i in (0..n).filter(|&i| body[i].is_none()) {
        println!("{i:>3} {:<4} {}", short_name(t.blocks[i]), by_cycle(&rows[i], per_cycle));
        if input.has("--places") {
            let c = places.first().ok_or("--places needs a whole slot")?[&i];
            println!("    at   {} {} {}", c.x, c.y, c.z);
        }
        if t.blocks[i].kind() == Kind::Piston {
            let marks: Vec<String> = power[i].iter().map(|c| format!("{c} ")).collect();
            println!("    pow  {}", by_cycle(&marks, per_cycle));
        }
    }
    if let Some(name) = input.option("--relative") {
        let k = (0..bodies.len()).find(|&k| letter(k).to_string() == name).ok_or_else(|| format!("there is no body {name}"))?;
        let reference = *bodies[k].iter().min_by_key(|&&i| t.start[i]).unwrap();
        println!("positions relative to body {name} reference block (start of each slot), dx:y:z");
        for i in (0..n).filter(|&i| body[i] != Some(k) && (body[i].is_none() || input.has("--glue"))) {
            let row: Vec<String> = places.iter().map(|at| format!("{}:{}:{}", at[&i].x - at[&reference].x, at[&i].y, at[&i].z)).collect();
            println!("{i:>3} {}", by_cycle(&row, per_cycle));
        }
    }
    Ok(())
}
