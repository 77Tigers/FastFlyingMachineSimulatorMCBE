use crate::Input;
use fastflyer::Flyer;
use fastflyer_tools::{kind_counts, min_x, track::Tracker, Result};
use std::collections::BTreeMap;

/// A flyer whose rear has not moved for so many ticks has stopped.
const STOPPED: usize = 60;

pub fn show(input: &Input) -> Result<()> {
    let (ticks, from, limit): (usize, usize, usize) = (input.number(0)?, input.number(1)?, input.number(2)?);
    println!("name,distance,failures,conserved,max_load,n_at_limit,n_at_limit_m1,hist");
    for file in &input.words[3..] {
        let mut flyer = match Flyer::load(file) {
            Ok(f) => f,
            Err(e) => { eprintln!("{file}: {e}"); continue }
        };
        flyer.push_limit = limit as u64;
        let (counts, x0) = (kind_counts(&flyer), min_x(&flyer));
        let mut t = Tracker::new(flyer);
        let (mut loads, mut failures) = (BTreeMap::<usize, usize>::new(), 0);
        let mut last = (x0, 0);
        for tick in 0..ticks {
            for a in t.step()? {
                if a.failure.is_some() {
                    failures += 1;
                } else if tick >= from && !a.sources.is_empty() {
                    *loads.entry(a.sources.len()).or_default() += 1;
                }
            }
            let x = min_x(&t.flyer);
            if x > last.0 {
                last = (x, tick);
            } else if tick - last.1 > STOPPED {
                break;
            }
        }
        let at = |n: usize| loads.get(&n).copied().unwrap_or(0);
        let all: Vec<String> = loads.iter().rev().map(|(l, n)| format!("{l}x{n}")).collect();
        println!("{file},{},{failures},{},{},{},{},{}", min_x(&t.flyer) - x0, kind_counts(&t.flyer) == counts,
            loads.keys().last().unwrap_or(&0), at(limit), at(limit.wrapping_sub(1)), all.join(" "));
    }
    Ok(())
}
