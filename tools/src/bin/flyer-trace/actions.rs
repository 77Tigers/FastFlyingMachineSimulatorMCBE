use crate::Input;
use fastflyer_tools::{track::{Tracker, FACINGS, KINDS}, Result};

pub fn show(input: &Input) -> Result<()> {
    let (start, end): (usize, usize) = (input.number(1)?, input.number(2)?);
    let mut t = Tracker::new(input.flyer(3)?);
    for tick in 0..end {
        for a in t.step()? {
            if tick < start {
                continue;
            }
            let (kind, facing) = a.piston.map_or(("?", FACINGS[0]), |p| {
                let b = t.blocks[p];
                (if b.sticky() { "S" } else { "P" }, FACINGS[b.direction() as usize])
            });
            let materials: Vec<String> = (1..11).filter(|&k| a.kinds[k] > 0).map(|k| format!("{}{}", KINDS[k], a.kinds[k])).collect();
            let (x0, x1) = (a.sources.iter().map(|c| c.x).min().unwrap_or(0), a.sources.iter().map(|c| c.x).max().unwrap_or(0));
            let failure = a.failure.map_or(String::new(), |(c, why)| format!("FAIL {why} at ({},{},{})", c.x, c.y, c.z));
            println!("t={tick:<4} {kind}{facing} @({},{},{}) {:<7} load={:<3} x[{x0}..{x1}] {} {failure}",
                a.at.x, a.at.y, a.at.z, if a.retracts { "retract" } else { "extend" }, a.sources.len(), materials.join(" "));
        }
    }
    Ok(())
}
