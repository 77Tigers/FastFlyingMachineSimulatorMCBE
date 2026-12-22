//! Which squeezers are worth their turns?
use super::{open, options::Options, plan};
use fastflyer_tools::construct::{build::{self, trial}, layout::Layout};
use std::sync::{atomic::{AtomicUsize, Ordering::Relaxed}, Mutex};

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

/// Compares squeezers.
pub fn squeeze(options: &Options) {
    let number = |name: &str, usual: usize| options.number(name).unwrap_or(usual);
    let full = options.has("--full");
    let (seconds, seeds) = (number("--ms", 100) as f64 / 1000.0, number("--seeds", if full { 4 } else { 2 }));
    let cores = std::thread::available_parallelism().map_or(1, usize::from);
    let usual = trial::squeezers();
    let mut mixes = vec![("usual".to_string(), usual.iter().map(|s| s.1).collect::<Vec<_>>())];
    for text in options.all("--mix") {
        let mut mix = mixes[0].1.clone();
        for (name, turns) in text.split(',').map(|part| part.split_once('=').expect("NAME=N")) {
            mix[usual.iter().position(|s| s.0 == name).expect("no such squeezer")] = turns.parse().expect("NAME=N");
        }
        mixes.push((text.to_string(), mix));
    }
    let only = options.get("--only").unwrap_or("");
    let mut files: Vec<_> = std::fs::read_dir(options.word(0, "DIR")).expect("DIR").map(|f| f.unwrap().path())
        .filter(|f| f.extension().is_some_and(|e| e == "txt") && f.to_str().unwrap().contains(only)).collect();
    files.sort();
    // The flyers that are not there yet are built first.
    let graphs: Vec<trial::Bench> = run(cores, &files, |file| {
        let plan = plan(file.to_str().unwrap());
        let flyers: Vec<Layout> = STAGES.iter().map(|&(stage, part)| {
            let saved = format!("target/squeeze/{}.{stage}.flyer", file.file_stem().unwrap().to_str().unwrap());
            if !std::path::Path::new(&saved).exists() {
                std::fs::create_dir_all("target/squeeze").unwrap();
                let layout = build::build(&plan, build::usual_steps(&plan) / part, 1, None).expect("no flyer found");
                layout.flyer(layout.limit()).save(&saved).unwrap();
            }
            open(&saved).unwrap()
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
