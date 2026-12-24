use crate::Input;
use fastflyer::Kind;
use fastflyer_tools::{track::{components, is_glue, Tracker, FACINGS}, Result};
use std::collections::BTreeSet;

pub fn show(input: &Input) -> Result<()> {
    let cycle: usize = input.number(1)?;
    let warm = input.number_or(2, 100)? & !1;
    let cycles = input.number_or(3, 1)?;
    let mut flyer = input.flyer(usize::MAX)?;
    for _ in 0..warm {
        flyer.tick()?;
    }
    let mut t = Tracker::new(flyer);
    let glue: Vec<usize> = (0..t.blocks.len()).filter(|&i| is_glue(t.blocks[i])).collect();
    let mut bodies = components(&t.start, &glue, |i, j| t.blocks[i].kind() == t.blocks[j].kind());
    for b in &mut bodies {
        b.sort_by_key(|&i| t.start[i]);
    }
    bodies.sort_by_key(|b| (std::cmp::Reverse(b.len()), t.start[b[0]]));
    let mut body = vec![None; t.blocks.len()];
    for (n, b) in bodies.iter().enumerate() {
        let c = t.start[b[0]];
        println!("b{n}: {} {} cells, e.g. ({},{},{})", b.len(), if t.blocks[b[0]].kind() == Kind::Slime { "slime" } else { "honey" }, c.x, c.y, c.z);
        for &i in b {
            body[i] = Some(n);
        }
    }
    let names = |blocks: &mut dyn Iterator<Item = usize>, between: &str| {
        let all: BTreeSet<usize> = blocks.filter_map(|i| body[i]).collect();
        all.iter().map(|b| format!("b{b}")).collect::<Vec<_>>().join(between)
    };
    for tick in 0..cycle * cycles {
        for a in t.step()?.into_iter().filter(|a| a.failure.is_none()) {
            let by = a.piston.map_or("?".into(), |p| {
                let b = t.blocks[p];
                let on = names(&mut a.around.iter().copied(), "+");
                format!("{}piston #{p} {} now at ({},{},{}) on {}", if b.sticky() { "sticky " } else { "" }, FACINGS[b.direction() as usize].to_uppercase(),
                    a.at.x, a.at.y, a.at.z, if on.is_empty() { "-" } else { &on })
            });
            println!("tick {tick:>3} slot {} {:<7} load {:>2}  moves {:<12} (+{} other)  by {by}", (tick % cycle) / 2, if a.retracts { "retract" } else { "extend" },
                a.sources.len(), names(&mut a.moved.iter().copied(), ","), a.moved.iter().filter(|&&i| body[i].is_none()).count());
        }
    }
    Ok(())
}
