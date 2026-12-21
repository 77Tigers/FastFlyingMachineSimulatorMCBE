//! graph-construct build [--from FLYER] [--timing TIMING] [--steps N] [--seed N] [-o OUT] [--patience N] [--seeds N]    makes a flyer for a timing
//!     (from standard input if there is no --timing). With --why, here and for explore and fuzz, it also says what came to nothing, and why
//! graph-construct explore FLYER SECONDS [SEED] [OUT] [--without BLOCK,BLOCK] [--same | --keep] [--lock SEGMENT,SEGMENT]    looks for a lighter flyer of the same
//!     speed, whose graph changes a little at a time: not at all with --same, no segment goes with --keep, and the segments that --lock names (as `timing` numbers them) stay as they are. The blocks to leave out: slime honey piston sticky redstone observer rod (a timing has a line "without rod sticky" for that)
//! graph-construct free WORD...    the timing in which any segment may make the moves of any other
//! graph-construct estimate    the push limit that a graph should need and a timing for it, as JSON (the graph on standard input: see construct/estimate.rs)
//! graph-construct options MOVES CYCLE RESTS [even]    all words, and the pushes and pulls that are possible between any two of them, as JSON
//! graph-construct timing FLYER    the timing of a flyer, as `build` reads it
//! graph-construct check FLYER...     does the constructor's physics accept these flyers?
//! graph-construct read FLYER...    can the builder go on from these flyers? If not, what it would have to build anew, and why
//! graph-construct parts TIMING FLYER...    per segment: glue that a piston or power block needs, other glue, power, pistons
//! graph-construct squeeze DIR [--full] [--seeds N] [--ms N] [--only TEXT] [--mix NAME=N,NAME=N]...
//!     compares squeezers: the usual mix and each other one (how many turns each squeezer gets) do a small build of every timing DIR/*.txt
//!     and go on from saved flyers (target/squeeze, built when missing) for a short time, or with --full do the usual builds; then a mix that is clearly worse is dropped early
//! graph-construct race TARGETS FILE... [--seeds N] [--cap SECONDS] [--only TEXT] [--hard] [--patience N]
//!     how long it takes until a flyer for a timing FILE has a known PL. TARGETS has lines "name PL PL": what a usual build gets, and a long one (--hard).
//!     With --patience it stops by itself instead, after N times the work that the lowest PL took, and shows the PLs. With --targets it measures those two instead (5 usual builds, the middle one; the best of 2 with 14 times the steps)
//! graph-construct fuzz N FLYER...    change each flyer N times at random: does the physics agree with the simulator?
use fastflyer::Flyer;
use fastflyer_tools::construct::{build::{self, trial}, estimate::{estimate, Graph}, export::flies, import, layout::{Layout, step, Cell, Kind, Lane}, physics::Atom, plan::Plan, schedule::options, timing::{word, Timing, Without}, ways::Ways};
use std::collections::BTreeMap;
use std::sync::{atomic::{AtomicUsize, Ordering::Relaxed}, Mutex};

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
    l.settle();
    name
}

fn fuzz(n: usize, files: &[String], why: bool) {
    let mut table: BTreeMap<(&str, bool, bool), usize> = BTreeMap::new();
    let mut reasons: BTreeMap<String, usize> = BTreeMap::new();
    for file in files {
        let Ok(start) = import::layout(&Flyer::load(file).expect(file)) else { continue };
        if !start.problems().is_empty() || start.cells.len() > 200 {
            continue;
        }
        let per = start.world.segments[0].made(start.world.c);
        let good = |l: &Layout| {
            let f = l.flyer(l.loads().into_iter().max().unwrap());
            (0..12).all(|s| flies(&f, l.world.c, per, 15, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8)))
        };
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

/// The stages of the flyers to go on from: the part of the usual steps that they are built with.
const STAGES: [(&str, usize); 3] = [("early", 16), ("halfway", 4), ("finished", 1)];

/// Does this for all items, so many at a time. Gives the results in the order of the items.
fn run<T: Sync, R: Send>(jobs: usize, items: &[T], each: impl Fn(&T) -> R + Sync) -> Vec<R> {
    let next = AtomicUsize::new(0);
    let done: Vec<Mutex<Option<R>>> = items.iter().map(|_| Mutex::new(None)).collect();
    std::thread::scope(|scope| {
        for _ in 0..jobs {
            scope.spawn(|| loop {
                let i = next.fetch_add(1, Relaxed);
                let Some(item) = items.get(i) else { break };
                let result = each(item);
                *done[i].lock().unwrap() = Some(result);
            });
        }
    });
    done.into_iter().map(|r| r.into_inner().unwrap().unwrap()).collect()
}

fn squeeze(args: &[String]) {
    let options = |name: &str| args.iter().enumerate().filter(|a| a.1 == name).map(|(i, _)| args[i + 1].as_str()).collect::<Vec<_>>();
    let number = |name: &str, usual: usize| options(name).first().map_or(usual, |n| n.parse().expect(name));
    let full = args.iter().any(|a| a == "--full");
    let (seconds, seeds) = (number("--ms", 100) as f64 / 1000.0, number("--seeds", if full { 4 } else { 2 }));
    let cores = std::thread::available_parallelism().map_or(1, usize::from);
    let usual = trial::squeezers();
    let mut mixes = vec![("usual".to_string(), usual.iter().map(|s| s.1).collect::<Vec<_>>())];
    for text in options("--mix") {
        let mut mix = mixes[0].1.clone();
        for (name, turns) in text.split(',').map(|part| part.split_once('=').expect("NAME=N")) {
            mix[usual.iter().position(|s| s.0 == name).expect("no such squeezer")] = turns.parse().expect("NAME=N");
        }
        mixes.push((text.to_string(), mix));
    }
    let only = options("--only").first().copied().unwrap_or("");
    let mut files: Vec<_> = std::fs::read_dir(&args[0]).expect("DIR").map(|f| f.unwrap().path())
        .filter(|f| f.extension().is_some_and(|e| e == "txt") && f.to_str().unwrap().contains(only)).collect();
    files.sort();
    // The flyers that are not there yet are built first.
    let graphs: Vec<trial::Bench> = run(cores, &files, |file| {
        let plan = Plan::new(&Timing::read(&std::fs::read_to_string(file).unwrap()).unwrap()).unwrap();
        let flyers: Vec<Layout> = STAGES.iter().map(|&(stage, part)| {
            let saved = format!("target/squeeze/{}.{stage}.flyer", file.file_stem().unwrap().to_str().unwrap());
            if !std::path::Path::new(&saved).exists() {
                std::fs::create_dir_all("target/squeeze").unwrap();
                let layout = build::build(&plan, build::usual_steps(&plan) / part, 1, None).expect("no flyer found");
                layout.flyer(layout.loads().into_iter().max().unwrap()).save(&saved).unwrap();
            }
            import::layout(&Flyer::load(&saved).unwrap()).unwrap()
        }).collect();
        trial::Bench::new(plan, &flyers).unwrap_or_else(|| panic!("{} does not fit its plan", file.display()))
    });
    // Before the saved flyers comes a build from scratch.
    let stages = if full { 1 } else { 1 + STAGES.len() };
    // Per mix the weights, in the same order for all; and what the squeezers did.
    let mut weights: Vec<Vec<f64>> = vec![vec![]; mixes.len()];
    let mut used = vec![vec![trial::Used::default(); usual.len()]; mixes.len()];
    let mut left: Vec<usize> = (0..mixes.len()).collect();
    // How much lighter than with the usual mix: the mean and its error.
    let lighter = |weights: &[Vec<f64>], m: usize| {
        let more: Vec<f64> = weights[0].iter().zip(&weights[m]).map(|(a, b)| a - b).collect();
        let mean = more.iter().sum::<f64>() / more.len() as f64;
        (mean, more.iter().map(|d| (d - mean).powi(2)).sum::<f64>().sqrt() / more.len() as f64)
    };
    for seed in 0..seeds as u64 {
        let todo: Vec<(usize, usize, usize)> = (0..stages * graphs.len()).flat_map(|i| left.iter().map(move |&m| (i % stages, i / stages, m))).collect();
        // A whole build keeps eight cores busy for most of the time.
        let results = run(if full { (cores / 6).max(1) } else { cores }, &todo, |&(stage, g, m)| if stage == 0 {
            (graphs[g].build(&mixes[m].1, seed + 1, !full).expect("a flyer"), vec![])
        } else {
            graphs[g].trial(stage - 1, &mixes[m].1, seconds, seed).expect("a flyer that can be read")
        });
        for ((weight, did), &(_, _, m)) in results.into_iter().zip(&todo) {
            weights[m].push(weight);
            used[m].iter_mut().zip(&did).for_each(|(sum, did)| sum.add(did));
        }
        left.retain(|&m| {
            let (mean, error) = lighter(&weights, m);
            !full || seed == 0 || mean + 2.0 * error >= 0.0
        });
    }
    let mean = |list: Vec<f64>| list.iter().sum::<f64>() / list.len() as f64;
    println!("{} graphs, {seeds} seeds. Weight: PL with fractions, per flyer{}.", graphs.len(), if full { String::new() } else { format!("; for saved flyers how much lighter they get in {seconds} s") });
    println!("{:30} {}  lighter than usual", "mix", ["weight"].into_iter().chain(STAGES.map(|s| s.0)).take(stages).map(|s| format!("{s:>9}")).collect::<Vec<_>>().join(" "));
    for (m, (name, _)) in mixes.iter().enumerate() {
        let of = |stage: usize| mean(weights[m].iter().skip(stage).step_by(stages).copied().collect());
        let columns: Vec<String> = (0..stages).map(|stage| format!("{:9.3}", if stage == 0 { of(0) } else { mean(graphs.iter().map(|g| g.weight(stage - 1)).collect()) - of(stage) })).collect();
        // Builds and saved flyers apart: the one differs much more from seed to seed than the other.
        let part = |from: bool| weights.iter().map(|w| w.iter().enumerate().filter(|(i, _)| (i % stages == 0) == from).map(|(_, w)| *w).collect()).collect::<Vec<_>>();
        let more: Vec<String> = [true, false][..stages.min(2)].iter().map(|&from| lighter(&part(from), m)).map(|(mean, error)| format!("{mean:+.3} +- {error:.3}")).collect();
        println!("{name:30} {}  {}{}", columns.join(" "), more.join(", "), if left.contains(&m) { "" } else { "  dropped" });
    }
    if full {
        println!("{:30} {:>9}  lighter than usual, per mix", "graph", "usual");
        for (g, file) in files.iter().enumerate() {
            let of = |m: usize| mean(weights[m].iter().skip(g).step_by(graphs.len()).copied().collect());
            // A mix that was dropped has fewer seeds: compare the same ones.
            let more = |m: usize| mean(weights[0].iter().zip(&weights[m]).skip(g).step_by(graphs.len()).map(|(a, b)| a - b).collect());
            println!("{:30} {:9.2}  {}", file.file_stem().unwrap().to_str().unwrap(), of(0), (1..mixes.len()).map(|m| format!("{:+6.2}", more(m))).collect::<Vec<_>>().join(" "));
        }
    }
    for (m, (name, _)) in mixes.iter().enumerate().filter(|_| !full) {
        println!("{name}:");
        for (squeezer, u) in usual.iter().zip(&used[m]).filter(|(_, u)| u.turns > 0) {
            let part = |n: usize| 100.0 * n as f64 / u.turns as f64;
            println!("   {:12} {:7} turns {:5.2} ms each, {:5.2}% kept, {:5.2}% lighter, {:6.2} lighter per second", squeezer.0, u.turns, 1000.0 * u.seconds / u.turns as f64,
                part(u.kept), part(u.lighter), u.lighter as f64 / u.seconds);
        }
    }
}

/// The time to known PLs.
fn race(args: &[String]) {
    let option = |name: &str| args.iter().position(|a| a == name).map(|i| args[i + 1].as_str());
    let flag = |name: &str| args.iter().any(|a| a == name);
    let (seeds, cap) = (option("--seeds").map_or(3, |n| n.parse().expect("N")), option("--cap").map_or(60.0, |n| n.parse().expect("SECONDS")));
    let number = |name: &str, usual: f64| option(name).map_or(usual, |n| n.parse().expect(name));
    // With --patience a search stops by itself, and the PL is what counts too.
    let free = option("--patience").is_some();
    let only = option("--only").unwrap_or("");
    let files: Vec<&String> = args[1..].iter().filter(|a| std::path::Path::new(a)
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("txt")) && a.contains(only)).collect();
    let name = |file: &str| std::path::Path::new(file).file_stem().unwrap().to_str().unwrap().to_string();
    let plan = |file: &str| Plan::new(&Timing::read(&std::fs::read_to_string(file).expect(file)).unwrap()).unwrap();
    let pl = |layout: Option<Layout>| layout.map_or(usize::MAX, |l| l.loads().into_iter().max().unwrap());
    if flag("--targets") {
        for file in files {
            let (plan, steps) = { let p = plan(file); let s = build::usual_steps(&p); (p, s) };
            let mut usual: Vec<usize> = (1..=5).map(|seed| pl(build::build(&plan, steps, seed, None))).collect();
            usual.sort_unstable();
            let long = (1..=2).map(|seed| pl(build::build(&plan, steps * 14, seed, None))).min().unwrap();
            println!("{} {} {}", name(file), usual[2], long.min(usual[0]));
        }
        return;
    }
    let targets: BTreeMap<String, usize> = std::fs::read_to_string(&args[0]).expect("TARGETS").lines().map(|line| {
        let part: Vec<&str> = line.split_whitespace().collect();
        (part[0].to_string(), part[if flag("--hard") { 2 } else { 1 }].parse().unwrap())
    }).collect();
    println!("{:34} {:>2}  {:>3}  {:>9} {:>9}  missed", "graph", "N", "PL", "seconds", "steps");
    let (mut seconds, mut steps, mut missed) = (0.0, 0.0, 0);
    for file in &files {
        let (plan, target) = (plan(file), targets[&name(file)]);
        let search = build::Search { patience: number("--patience", f64::INFINITY), target: if free { 0 } else { target }, cap, ..Default::default() };
        let all: Vec<_> = (1..=seeds).map(|seed| search.run(&plan, seed, None, &|_, _| ()).map_or((usize::MAX, usize::MAX, f64::MAX), |o| {
            let (steps, time) = if free { (o.steps.0, o.seconds.0) } else { (o.steps.1, o.seconds.1) };
            (o.layout.loads().into_iter().max().unwrap(), steps, time)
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

fn main() {
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    // More about what went on.
    let why = args.iter().any(|a| a == "--why");
    args.retain(|a| a != "--why");
    match args.first().map(String::as_str) {
        Some("check") => {
            let (mut good, mut bad, mut skipped) = (0, 0, 0);
            for file in &args[1..] {
                let flyer = Flyer::load(file).expect(file);
                match import::layout(&flyer) {
                    Err(reason) => {
                        skipped += 1;
                        println!("skip {file}: {reason}");
                    }
                    Ok(layout) => {
                        let problems = layout.problems();
                        let load = layout.loads().into_iter().max().unwrap_or(0);
                        if problems.is_empty() { good += 1 } else { bad += 1 }
                        println!("{} {file}: {} segments, {} pistons, cycle {}, load {load} of {}", if problems.is_empty() { "ok  " } else { "BAD " },
                            layout.world.segments.len(), layout.pistons.len(), layout.world.c, flyer.push_limit);
                        problems.iter().take(6).for_each(|p| println!("      {p}"));
                    }
                }
            }
            println!("{good} accepted, {bad} rejected, {skipped} skipped");
        }
        Some("read") => for file in &args[1..] {
            match import::layout(&Flyer::load(file).expect(file)).and_then(|layout| build::known::missing(&layout)) {
                Ok(missing) if missing.is_empty() => println!("whole {file}"),
                Ok(missing) => {
                    println!("PART  {file}: {} pistons", missing.len());
                    for why in &missing { println!("      {why}"); }
                }
                Err(reason) => println!("NOT   {file}: {reason}"),
            }
        },
        Some("build") => {
            let option = |name: &str| args.iter().position(|a| a == name).map(|i| args[i + 1].clone());
            // A known flyer: go on from its layout, with its timing or another one with the same words.
            let known = option("--from").map(|file| import::layout(&Flyer::load(&file).expect("FLYER")).unwrap_or_else(|e| panic!("{file}: {e}")));
            let timing = match (&known, option("--timing")) {
                (_, Some(file)) => Timing::read(&std::fs::read_to_string(&file).expect("TIMING")),
                (Some(layout), None) => Timing::of(layout),
                _ => Timing::read(&std::io::read_to_string(std::io::stdin()).unwrap()),
            };
            let began = std::time::Instant::now();
            let plan = match timing.and_then(|t| Plan::new(&t)) {
                Ok(plan) => plan,
                Err(reason) => return println!("this timing cannot be built: {reason}"),
            };
            let planned = began.elapsed();
            // Without --steps it stops by itself, as the page does.
            let free = option("--steps").is_none();
            let steps = option("--steps").map_or_else(|| build::usual_steps(&plan), |s| s.parse().unwrap());
            if let Some(seeds) = option("--seeds") {
                // To compare versions of the builder: what other random numbers give.
                let one = |seed| build::build(&plan, steps, seed, known.as_ref()).map_or((99, 99.0), |layout| {
                    let loads = layout.loads();
                    (loads.iter().copied().max().unwrap(), build::weight(&loads))
                });
                let mut all: Vec<(usize, f64)> = (1..=seeds.parse().unwrap()).map(one).collect();
                all.sort_by(|a, b| a.1.total_cmp(&b.1));
                if why {
                    println!("{:?}", all.iter().map(|a| format!("{:.2}", a.1)).collect::<Vec<_>>());
                }
                let mean = |of: &dyn Fn(&(usize, f64)) -> f64| all.iter().map(of).sum::<f64>() / all.len() as f64;
                return println!("mean {:.2} weight {:.3} {:?} {} ms each", mean(&|a| a.0 as f64), mean(&|a| a.1),
                    all.iter().map(|a| a.0).collect::<Vec<_>>(), began.elapsed().as_millis() as usize / all.len());
            }
            let seed = option("--seed").map_or(1, |s| s.parse().unwrap());
            let layout = if free {
                let search = build::Search { patience: option("--patience").map_or(3.0, |p| p.parse().expect("--patience N")), ..Default::default() };
                search.run(&plan, seed, known.as_ref(), &|_, _| ()).map(|o| o.layout)
            } else {
                build::build(&plan, steps, seed, known.as_ref())
            };
            let took = began.elapsed();
            if why {
                plan.misses().into_iter().for_each(|(why, count)| println!("{count:8} {why}"));
            }
            let Some(layout) = layout else { return println!("nothing found") };
            let (loads, problems) = (layout.loads(), layout.problems());
            let limit = loads.iter().copied().max().unwrap();
            let flyer = layout.flyer(limit);
            let per = layout.world.segments[0].made(layout.world.c);
            let good = |limit| { let flyer = layout.flyer(limit);  (0..8).all(|s| flies(&flyer, layout.world.c, per, 30, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8))) };
            let verdict = if good(limit) { "flies".into() } else { format!("DOES NOT FLY, at PL {:?} it does", (limit + 1..limit + 9).find(|&l| good(l))) };
            println!("built: PL {limit}, loads {loads:?}, {verdict} ({} problems), {} ms, {} ms for the plan",
                problems.len(), took.as_millis(), planned.as_millis());
            problems.iter().take(5).for_each(|p| println!("   {p}"));
            if let Some(out) = option("-o") {
                flyer.save(out).unwrap();
            }
        }
        Some("options") => {
            let number = |i: usize| args.get(i).and_then(|n| n.parse().ok()).expect("MOVES CYCLE RESTS");
            println!("{}", options(number(1), number(2) as i32, number(3), args.get(4).is_some_and(|a| a == "even")));
        }
        Some("estimate") => match Graph::read(&std::io::read_to_string(std::io::stdin()).expect("a graph")) {
            Ok((graph, wish)) => println!("{}", estimate(&graph, &wish).json(&graph)),
            Err(reason) => {
                eprintln!("{reason}");
                std::process::exit(1)
            }
        },
        Some("timing") => match import::layout(&Flyer::load(&args[1]).expect("FLYER")).and_then(|l| Ok((Timing::of(&l)?, l.loads()))) {
            Ok((timing, loads)) => print!("loads {loads:?}\n{}", timing.write()),
            Err(reason) => {
                eprintln!("{reason}");
                std::process::exit(1)
            }
        },
        Some("pistons") => {
            let l = import::layout(&Flyer::load(&args[1]).unwrap()).unwrap();
            let riders = l.riders();
            for (s, load) in l.loads().into_iter().enumerate() {
                let own = |glue: bool| l.cells.iter().filter(|c| c.segment == s && (c.kind == Kind::Glue) == glue).count();
                println!("segment {s}: load {load} = {} glue + {} power + {} pistons, per move {:?}", own(true), own(false), load - own(true) - own(false), (0..l.world.c).filter(|&t| l.world.segments[s].goes(t)).map(|t| riders[s * l.world.c as usize + t as usize]).collect::<Vec<_>>());
            }
            for (q, &(lane, x)) in l.world.pistons.iter().zip(&l.pistons) {
                println!("{} {} at {lane:?} x {x}", if q.sticky { "pull" } else { "push" }, q.victim);
                for r in &q.roles {
                    println!("   fire {} contact {} carry {:?} wait {:?}", r.fire, l.world.contact(q, r), r.carry, r.wait);
                }
                for (a, at, y) in l.atoms() {
                    if (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 && (y - x).abs() < 4 && !matches!(a, Atom::Piston(_)) {
                        println!("      {a:?} {} {} carries {:?} fires {}", at == lane, y - x, l.world.carried(a, &q.roles[0], at != lane, y - x), l.world.fires(a, q, &q.roles[0], at != lane, y - x));
                    }
                }
            }
        }
        Some("spots") => {
            let text = std::io::read_to_string(std::io::stdin()).unwrap();
            let plan = Plan::new(&Timing::read(&text).unwrap()).unwrap();
            for group in &plan.groups {
                println!("segment {}, moves {:?}", group.victim, group.moves);
                for share in &group.shares {
                    println!("  {} {:?}: {:?}", share.arrow, share.moves, share.spots);
                }
            }
            for (i, spot) in plan.spots.iter().enumerate() {
                let q = &plan.world.pistons[i];
                println!("{i}: {} {} at {:?}, contact {}, covers {:?}", if q.sticky { "pull" } else { "push" }, q.victim,
                    q.roles.iter().map(|r| r.fire).collect::<Vec<_>>(), spot.contact, spot.covers);
                println!("     {:?}", spot.feeds);
            }
        }
        Some("parts") => for file in &args[2..] {
            let plan = Plan::new(&Timing::read(&std::fs::read_to_string(&args[1]).expect("TIMING")).unwrap()).unwrap();
            let bench = trial::Bench::new(plan, &[import::layout(&Flyer::load(file).expect(file)).unwrap()]).expect("a flyer with this timing");
            println!("{:?}", bench.parts(0).expect("a flyer that can be read"));
        },
        Some("free") => {
            let words: Vec<_> = args[1..].iter().map(|w| word(w)).collect();
            print!("{}", Ways::new(args[1].len() as i32, Without::default()).timing(&words, &|_, _| true).write());
        }
        Some("explore") => {
            let relief = args.iter().position(|a| a == "--relief").map(|i| args.remove(i)).is_some();
            let layout = import::layout(&Flyer::load(&args[1]).expect("FLYER")).unwrap();
            let mut has = |name: &str| args.iter().position(|a| a == name).map(|i| args.remove(i)).is_some();
            let mut rules = build::explore::Rules { keep: has("--keep"), same: has("--same"), locked: vec![] };
            if let Some(i) = args.iter().position(|a| a == "--lock") {
                rules.locked = args.remove(i + 1).split(',').map(|s| s.parse().expect("SEGMENT,..")).collect();
                args.remove(i);
            }
            let without = args.iter().position(|a| a == "--without").map_or(Ok(Without::default()), |i| Without::read(args.remove(i + 1).split(',')).inspect(|_w| { args.remove(i); })).unwrap();
            let (began, seconds, seed) = (std::time::Instant::now(), args[2].parse().expect("SECONDS"), args.get(3).map_or(1, |s| s.parse().expect("SEED")));
            let least = Mutex::new(vec![usize::MAX]);
            let (best, did) = build::explore::explore(&layout, without, &rules, seconds, seed, relief, &|loads, _| {
                let mut least = least.lock().unwrap();
                if loads < &least[..] {
                    if loads[0] < least[0] { println!("{:6.2} s: PL {}, {} segments", began.elapsed().as_secs_f64(), loads[0], loads.len()); }
                    *least = loads.to_vec();
                }
            });
            if why {
                print!("{did}");
            }
            let mut loads = best.loads();
            loads.sort_by(|a, b| b.cmp(a));
            let flyer = best.flyer(loads[0]);
            let per = best.world.segments[0].made(best.world.c);
            let good = (0..8).all(|s| flies(&flyer, best.world.c, per, 30, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8)));
            println!("PL {} {} loads {loads:?} {} problems {:?}", loads[0], if good { "flies" } else { "DOES NOT FLY" }, best.problems().len(), best.world.segments.iter().map(|w| (0..w.c).map(|t| if w.goes(t) { '1' } else { '0' }).collect::<String>()).collect::<Vec<_>>());
            if let Some(out) = args.get(4) { flyer.save(out).unwrap(); }
        }
        Some("squeeze") => squeeze(&args[1..]),
        Some("race") => race(&args[1..]),
        Some("fuzz") => fuzz(args[1].parse().expect("N"), &args[2..], why),
        _ => eprintln!("usage: graph-construct build | timing FLYER | check FLYER... | parts TIMING FLYER... | squeeze DIR | race TARGETS FILE... | fuzz N FLYER..."),
    }
}
