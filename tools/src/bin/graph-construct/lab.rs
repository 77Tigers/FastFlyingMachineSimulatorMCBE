//! Experiments with one builder and one flyer, see `construct/build/lab.rs`.
use super::{open, options::Options, plan};
use fastflyer_tools::construct::build::lab::{experiment, needed, stiffness, Phase, Setup};

/// A phase is STEPS:HEAT:HEAT[:PART,PART..] (~HEAT: a rule, so much heavier than the lightest flyer may it be), groups are SEGMENT-SEGMENT,SEGMENT-SEGMENT-SEGMENT..
pub fn lab(options: &Options) {
    let (plan, n) = (plan(options.word(0, "TIMING")), |x: &str| x.parse::<f64>().expect("a number"));
    let from = open(options.word(1, "FLYER")).unwrap();
    let phases = options.get("--phases").unwrap_or("1:0:0").split(' ').map(|p| {
        let part: Vec<&str> = p.split(':').collect();
        let field = part.get(3).map_or_else(|| vec![1.0; plan.world.segments.len()], |f| f.split(',').map(n).collect());
        Phase { steps: part[0].parse().unwrap(), rule: part[1].starts_with('~'), heat: (n(part[1].trim_start_matches('~')), n(part[2])), field }
    }).collect();
    let groups = options.get("--groups").map_or(vec![], |g| g.split(',').map(|g| g.split('-').map(|s| s.parse().unwrap()).collect()).collect());
    let growth = options.get("--growth").map(|g| { let (a, b) = g.split_once(',').unwrap(); (n(a), n(b)) });
    let plant = options.get("--plant").map(|p| { let v: Vec<&str> = p.split(':').collect(); (v[0].split('-').map(|s| s.parse().unwrap()).collect(), v[1].parse().unwrap(), v[2].parse().unwrap()) });
    let setup = Setup { plant, phases, groups, growth, shift: options.number("--shift").unwrap_or(0), repair: options.number("--repair").unwrap_or(4), every: options.number("--every").unwrap_or(0), press: options.has("--press"), aim: options.has("--aim"), turns: options.has("--turns"), over: options.has("--over"), hold: options.number("--hold"), pull: options.get("--pull").map_or(0.0, n), back: options.has("--back") };
    if options.has("--needed") { return println!("{}", needed(&plan, &setup, options.number("--relax").unwrap_or(0), options.number("--seed").unwrap_or(1), &from).unwrap_or("null".into())); }
    if let Some(far) = options.get("--far") {
        let far: Vec<i32> = far.split(',').map(|x| x.parse().unwrap()).collect();
        for line in stiffness(&plan, &setup, &far, options.number("--relax").unwrap_or(0), options.number("--seed").unwrap_or(1), &from).unwrap_or_default() { println!("{line}"); }
        return;
    }
    let Some((said, best, last)) = experiment(&plan, &setup, options.number("--seed").unwrap_or(1), &from) else { return println!("null") };
    println!("{said}");
    if let Some(out) = options.get("-o") { best.flyer(best.limit()).save(out).unwrap(); }
    if let Some(out) = options.get("--last") { last.flyer(last.limit()).save(out).unwrap(); }
}
