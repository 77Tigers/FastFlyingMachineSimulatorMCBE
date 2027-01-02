//! Makes flyers: from a timing, or lighter ones from another flyer.
use super::{open, options::Options, show, timing};
use fastflyer_tools::construct::{build, layout::Layout, plan::{Memory, Plan}, timing::{Timing, Without}};
use std::sync::{mpsc::channel, Mutex};
use std::time::{Duration, Instant};

/// Whether it flies at its push limit, or else what it takes.
fn verdict(layout: &Layout) -> String {
    let (limit, flies) = (layout.limit(), |limit| layout.flies(limit, 8, 30));
    if flies(limit) { "flies".into() } else { format!("DOES NOT FLY, at PL {:?} it does", (limit + 1..limit + 9).find(|&l| flies(l))) }
}

/// Stays open and makes flyers, so many at a time, each with one builder. What the plans have in common is made only once: most of the time of a short build goes into its plan.
fn builds(jobs: usize) {
    std::thread::scope(|all| Memory::shared(jobs).into_iter().for_each(|mut memory| {
        all.spawn(move || loop {
            let mut line = String::new();
            if std::io::stdin().read_line(&mut line).expect("a line") == 0 { break; }
            let [steps, seed, file, out, from] = line.trim_end_matches(['\r', '\n']).split('\t').collect::<Vec<_>>()[..] else { panic!("STEPS, SEED, TIMING, OUT and FLYER or nothing, with tabs, not {line:?}") };
            let made = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let known = (!from.is_empty()).then(|| open(from).ok()).flatten();
                let plan = timing(file).and_then(|timing| Plan::ready(&timing, &mut memory)).ok()?;
                build::build(&plan, steps.parse().ok()?, seed.parse().ok()?, known.as_ref(), 1)
            })).ok().flatten().filter(|layout| layout.problems().is_empty());
            if let Some(layout) = &made { show::save(layout, layout.limit(), out); }
            println!("{out}\t{:?}", made.map_or(vec![], |layout| layout.loads()));
        });
    }));
}

pub fn build(options: &Options) {
    if let Some(jobs) = options.number("--many") {
        return builds(jobs);
    }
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
    if plan.fixed.contains(&true) && known.is_none() {
        return println!("fixed segments need a flyer that they are in: --from FLYER");
    }
    let (planned, steps, builders) = (began.elapsed(), options.number("--steps"), options.number("--builders").unwrap_or(build::BUILDERS));
    if let Some(seeds) = options.number("--seeds") {
        return compare(&plan, steps.unwrap_or_else(|| build::usual_steps(&plan)), seeds, known.as_ref(), builders, options.has("--why"));
    }
    let seed = options.number("--seed").unwrap_or(1);
    // Without --steps it stops by itself, as the page does.
    let layout = if let Some(steps) = steps { build::build(&plan, steps, seed, known.as_ref(), builders) } else {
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
        show::save(&layout, layout.limit(), out);
    }
}

/// To compare versions of the builder: what other random numbers give.
fn compare(plan: &Plan, steps: usize, seeds: u64, known: Option<&Layout>, builders: usize, why: bool) {
    let began = Instant::now();
    let mut all: Vec<(usize, f64)> = (1..=seeds).map(|seed| build::build(plan, steps, seed, known, builders).map_or((99, 99.0), |l| (l.limit(), build::weight(&l.loads())))).collect();
    all.sort_by(|a, b| a.1.total_cmp(&b.1));
    if why {
        println!("{:?}", all.iter().map(|a| format!("{:.2}", a.1)).collect::<Vec<_>>());
    }
    let mean = |of: &dyn Fn(&(usize, f64)) -> f64| all.iter().map(of).sum::<f64>() / all.len() as f64;
    println!("mean {:.2} weight {:.3} {:?} {} ms each", mean(&|a| a.0 as f64), mean(&|a| a.1), all.iter().map(|a| a.0).collect::<Vec<_>>(), began.elapsed().as_millis() as usize / all.len());
}

/// How long `explore` waits for its builders after its time, in seconds.
const LATE: f64 = 5.0;

pub fn explore(options: &Options) {
    let layout = open(options.word(0, "FLYER")).unwrap();
    let (seconds, seed): (f64, u64) = (options.count(1, "SECONDS"), options.maybe(2).map_or(1, |_| options.count(2, "SEED")));
    let locked = options.get("--lock").map_or(vec![], |list| list.split(',').map(|s| s.parse().expect("SEGMENT,..")).collect());
    let rules = build::explore::Rules { keep: options.has("--keep"), same: options.has("--same"), locked };
    let without = options.get("--without").map_or(Without::default(), |blocks| Without::read(blocks.split(',')).unwrap());
    // Planning one change of a large graph can take minutes, and nothing stops it. So the builders have threads of their own, and when
    // they are not done in time, this takes the lightest flyer that they have sent. They go when the program does.
    let (send, hear) = channel();
    let start = layout.clone();
    std::thread::spawn(move || {
        let (began, least) = (Instant::now(), Mutex::new(vec![usize::MAX]));
        let done = build::explore::explore(&start, without, &rules, seconds, seed, &|loads, layout| {
            let mut least = least.lock().unwrap();
            if loads < &least[..] {
                if loads[0] < least[0] { println!("{:6.2} s: PL {}, {} segments", began.elapsed().as_secs_f64(), loads[0], loads.len()); }
                *least = loads.to_vec();
                let _ = send.send((layout(), None));
            }
        });
        let _ = send.send((done.0, Some(done.1)));
    });
    let until = Instant::now() + Duration::from_secs_f64(seconds + LATE);
    // The flyer that it starts from may have the blocks that have to go.
    let allowed = |layout: Layout| without.allows(&layout).then_some(layout);
    let mut best = allowed(layout);
    let did = loop {
        let Ok((next, did)) = hear.recv_timeout(until.saturating_duration_since(Instant::now())) else { break None };
        best = allowed(next).or(best);
        if did.is_some() { break did; }
    };
    if options.has("--why") {
        print!("{}", did.as_deref().unwrap_or("the builders were not done in time\n"));
    }
    let Some(best) = best else { return println!("nothing found without those blocks") };
    let mut loads = best.loads();
    loads.sort_by(|a, b| b.cmp(a));
    let words: Vec<String> = best.world.segments.iter().map(|w| (0..w.c).map(|t| if w.goes(t) { '1' } else { '0' }).collect()).collect();
    println!("PL {} {} loads {loads:?} {} problems {words:?}", loads[0], verdict(&best), best.problems().len());
    if let Some(out) = options.maybe(3) { best.flyer(loads[0]).save(out).unwrap(); }
}
