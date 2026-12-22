//! Makes flyers: from a timing, or lighter ones from another flyer.
use super::{open, options::Options, timing};
use fastflyer_tools::construct::{build, layout::Layout, plan::Plan, timing::{Timing, Without}};
use std::sync::Mutex;
use std::time::Instant;

/// Whether it flies at its push limit, or else what it takes.
fn verdict(layout: &Layout) -> String {
    let (limit, flies) = (layout.limit(), |limit| layout.flies(limit, 8, 30));
    if flies(limit) { "flies".into() } else { format!("DOES NOT FLY, at PL {:?} it does", (limit + 1..limit + 9).find(|&l| flies(l))) }
}

pub fn build(options: &Options) {
    // A known flyer: go on from its layout, with its timing or another one with the same words.
    let known = options.get("--from").map(|file| open(file).unwrap());
    let timing = match (&known, options.get("--timing")) {
        (_, Some(file)) => timing(file),
        (Some(layout), None) => Timing::of(layout),
        _ => Timing::read(&std::io::read_to_string(std::io::stdin()).unwrap()),
    };
    let began = Instant::now();
    let plan = match timing.and_then(|t| Plan::new(&t)) {
        Ok(plan) => plan,
        Err(reason) => return println!("this timing cannot be built: {reason}"),
    };
    let (planned, steps) = (began.elapsed(), options.number("--steps"));
    if let Some(seeds) = options.number("--seeds") {
        return compare(&plan, steps.unwrap_or_else(|| build::usual_steps(&plan)), seeds, known.as_ref(), options.has("--why"));
    }
    let seed = options.number("--seed").unwrap_or(1);
    // Without --steps it stops by itself, as the page does.
    let layout = if let Some(steps) = steps { build::build(&plan, steps, seed, known.as_ref()) } else {
        let usual = build::Search::default();
        let search = build::Search { patience: options.number("--patience").unwrap_or(usual.patience), ..usual };
        search.run(&plan, seed, known.as_ref(), &|_, _| ()).map(|o| o.layout)
    };
    let took = began.elapsed();
    if options.has("--why") {
        plan.misses().into_iter().for_each(|(why, count)| println!("{count:8} {why}"));
    }
    let Some(layout) = layout else { return println!("nothing found") };
    let (loads, problems) = (layout.loads(), layout.problems());
    println!("built: PL {}, loads {loads:?}, {} ({} problems), {} ms, {} ms for the plan", layout.limit(), verdict(&layout), problems.len(), took.as_millis(), planned.as_millis());
    problems.iter().take(5).for_each(|p| println!("   {p}"));
    if let Some(out) = options.get("-o") {
        layout.flyer(layout.limit()).save(out).unwrap();
    }
}

/// To compare versions of the builder: what other random numbers give.
fn compare(plan: &Plan, steps: usize, seeds: u64, known: Option<&Layout>, why: bool) {
    let began = Instant::now();
    let mut all: Vec<(usize, f64)> = (1..=seeds).map(|seed| build::build(plan, steps, seed, known).map_or((99, 99.0), |l| (l.limit(), build::weight(&l.loads())))).collect();
    all.sort_by(|a, b| a.1.total_cmp(&b.1));
    if why {
        println!("{:?}", all.iter().map(|a| format!("{:.2}", a.1)).collect::<Vec<_>>());
    }
    let mean = |of: &dyn Fn(&(usize, f64)) -> f64| all.iter().map(of).sum::<f64>() / all.len() as f64;
    println!("mean {:.2} weight {:.3} {:?} {} ms each", mean(&|a| a.0 as f64), mean(&|a| a.1), all.iter().map(|a| a.0).collect::<Vec<_>>(), began.elapsed().as_millis() as usize / all.len());
}

pub fn explore(options: &Options) {
    let layout = open(options.word(0, "FLYER")).unwrap();
    let (seconds, seed) = (options.count(1, "SECONDS"), options.maybe(2).map_or(1, |_| options.count(2, "SEED")));
    let locked = options.get("--lock").map_or(vec![], |list| list.split(',').map(|s| s.parse().expect("SEGMENT,..")).collect());
    let rules = build::explore::Rules { keep: options.has("--keep"), same: options.has("--same"), locked };
    let without = options.get("--without").map_or(Without::default(), |blocks| Without::read(blocks.split(',')).unwrap());
    let (began, least) = (Instant::now(), Mutex::new(vec![usize::MAX]));
    let (best, did) = build::explore::explore(&layout, without, &rules, seconds, seed, &|loads, _| {
        let mut least = least.lock().unwrap();
        if loads < &least[..] {
            if loads[0] < least[0] { println!("{:6.2} s: PL {}, {} segments", began.elapsed().as_secs_f64(), loads[0], loads.len()); }
            *least = loads.to_vec();
        }
    });
    if options.has("--why") {
        print!("{did}");
    }
    let mut loads = best.loads();
    loads.sort_by(|a, b| b.cmp(a));
    let words: Vec<String> = best.world.segments.iter().map(|w| (0..w.c).map(|t| if w.goes(t) { '1' } else { '0' }).collect()).collect();
    println!("PL {} {} loads {loads:?} {} problems {words:?}", loads[0], verdict(&best), best.problems().len());
    if let Some(out) = options.maybe(3) { best.flyer(loads[0]).save(out).unwrap(); }
}
