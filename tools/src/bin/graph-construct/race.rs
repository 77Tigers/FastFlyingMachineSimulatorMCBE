//! How long does it take until a flyer with a known PL is there?
use super::{options::Options, plan};
use fastflyer_tools::construct::{build, layout::Layout};
use std::collections::BTreeMap;

/// The time to known PLs.
pub fn race(options: &Options) {
    let (seeds, cap) = (options.number("--seeds").unwrap_or(3), options.number("--cap").unwrap_or(60.0));
    // With --patience a search stops by itself, and the PL is what counts too.
    let free = options.has("--patience");
    let only = options.get("--only").unwrap_or("");
    let files: Vec<&String> = options.from(1).iter().filter(|a| std::path::Path::new(a)
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("txt")) && a.contains(only)).collect();
    let name = |file: &str| std::path::Path::new(file).file_stem().unwrap().to_str().unwrap().to_string();
    let pl = |layout: Option<Layout>| layout.map_or(usize::MAX, |l| l.limit());
    if options.has("--targets") {
        for file in files {
            let plan = plan(file);
            let steps = build::usual_steps(&plan);
            let mut usual: Vec<usize> = (1..=5).map(|seed| pl(build::build(&plan, steps, seed, None, build::BUILDERS))).collect();
            usual.sort_unstable();
            let long = (1..=2).map(|seed| pl(build::build(&plan, steps * 14, seed, None, build::BUILDERS))).min().unwrap();
            println!("{} {} {}", name(file), usual[2], long.min(usual[0]));
        }
        return;
    }
    let targets: BTreeMap<String, usize> = std::fs::read_to_string(options.word(0, "TARGETS")).expect("TARGETS").lines().map(|line| {
        let part: Vec<&str> = line.split_whitespace().collect();
        (part[0].to_string(), part[if options.has("--hard") { 2 } else { 1 }].parse().unwrap())
    }).collect();
    println!("{:34} {:>2}  {:>3}  {:>9} {:>9}  missed", "graph", "N", "PL", "seconds", "steps");
    let (mut seconds, mut steps, mut missed) = (0.0, 0.0, 0);
    for file in &files {
        let (plan, target) = (plan(file), targets[&name(file)]);
        let search = build::Search { patience: options.number("--patience").unwrap_or(f64::INFINITY), target: if free { 0 } else { target }, cap, ..Default::default() };
        let all: Vec<_> = (1..=seeds).map(|seed| search.run(&plan, seed, None, &|_, _| ()).map_or((usize::MAX, usize::MAX, f64::MAX), |o| {
            let (steps, time) = if free { (o.steps.0, o.seconds.0) } else { (o.steps.1, o.seconds.1) };
            (o.layout.limit(), steps, time)
        })).collect();
        // The mean of the logarithms: twice as fast counts the same for every graph.
        let mean = |of: &dyn Fn(&(usize, usize, f64)) -> f64| all.iter().map(|r| of(r).ln()).sum::<f64>() / all.len() as f64;
        let (time, work, late) = (mean(&|r| r.2), mean(&|r| r.1 as f64), all.iter().filter(|r| r.0 > target).count());
        println!("{:34} {:2}  {target:3}  {:9.3} {:9.0}  {}", name(file), plan.world.segments.len(), time.exp(), work.exp(), if free { all.iter().map(|r| r.0.to_string()).collect::<Vec<_>>().join(" ") } else if late > 0 { format!("{late} of {seeds}") } else { String::new() });
        (seconds, steps, missed) = (seconds + time, steps + work, missed + late);
    }
    let count = files.len() as f64;
    println!("{:34}          {:9.3} {:9.0}  {missed}", "all (geometric mean)", (seconds / count).exp(), (steps / count).exp());
}
