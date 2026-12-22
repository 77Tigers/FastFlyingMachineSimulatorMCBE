//! What the constructor knows about a flyer, a timing or a graph.
use super::{open, options::Options, plan};
use fastflyer_tools::construct::{build::{known, trial::Bench}, estimate::{self, Graph}, layout::Kind, physics::Atom, schedule, timing::{word, Timing, Without}, ways::Ways};

/// Stops with a reason when there is no answer.
fn answer<T>(result: Result<T, String>) -> T {
    result.unwrap_or_else(|reason| {
        eprintln!("{reason}");
        std::process::exit(1)
    })
}

pub fn free(options: &Options) {
    let words: Vec<_> = options.from(0).iter().map(|w| word(w)).collect();
    print!("{}", Ways::new(options.word(0, "WORD").len() as i32, Without::default()).timing(&words, &|_, _| true).write());
}

pub fn estimate(_: &Options) {
    let (graph, wish) = answer(Graph::read(&std::io::read_to_string(std::io::stdin()).expect("a graph")));
    println!("{}", estimate::estimate(&graph, &wish).json(&graph));
}

pub fn options(options: &Options) {
    println!("{}", schedule::options(options.count(0, "MOVES"), options.count(1, "CYCLE"), options.count(2, "RESTS"), options.maybe(3) == Some("even")));
}

pub fn timing(options: &Options) {
    let layout = answer(open(options.word(0, "FLYER")));
    print!("loads {:?}\n{}", layout.loads(), answer(Timing::of(&layout)).write());
}

pub fn check(options: &Options) {
    let (mut good, mut bad, mut skipped) = (0, 0, 0);
    for file in options.from(0) {
        let layout = match open(file) {
            Ok(layout) => layout,
            Err(reason) => {
                skipped += 1;
                println!("skip {reason}");
                continue;
            }
        };
        let problems = layout.problems();
        if problems.is_empty() { good += 1 } else { bad += 1 }
        println!("{} {file}: {} segments, {} pistons, cycle {}, load {}", if problems.is_empty() { "ok  " } else { "BAD " },
            layout.world.segments.len(), layout.pistons.len(), layout.world.c, layout.limit());
        problems.iter().take(6).for_each(|p| println!("      {p}"));
    }
    println!("{good} accepted, {bad} rejected, {skipped} skipped");
}

pub fn read(options: &Options) {
    for file in options.from(0) {
        match open(file).and_then(|layout| known::missing(&layout)) {
            Ok(missing) if missing.is_empty() => println!("whole {file}"),
            Ok(missing) => {
                println!("PART  {file}: {} pistons", missing.len());
                for why in &missing { println!("      {why}"); }
            }
            Err(reason) => println!("NOT   {file}: {reason}"),
        }
    }
}

pub fn parts(options: &Options) {
    for file in options.from(1) {
        let bench = Bench::new(plan(options.word(0, "TIMING")), &[open(file).unwrap()]).expect("a flyer with this timing");
        println!("{:?}", bench.parts(0).expect("a flyer that can be read"));
    }
}

pub fn pistons(options: &Options) {
    let l = answer(open(options.word(0, "FLYER")));
    let (riders, c) = (l.riders(), l.world.c as usize);
    for (s, load) in l.loads().into_iter().enumerate() {
        let own = |glue: bool| l.cells.iter().filter(|c| c.segment == s && (c.kind == Kind::Glue) == glue).count();
        println!("segment {s}: load {load} = {} glue + {} power + {} pistons, per move {:?}", own(true), own(false), load - own(true) - own(false),
            l.world.segments[s].moves.iter().map(|t| riders[s * c + t]).collect::<Vec<_>>());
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

pub fn spots(options: &Options) {
    let plan = plan(options.word(0, "TIMING"));
    for group in &plan.groups {
        println!("segment {}, moves {:?}", group.victim, group.moves);
        for share in &group.shares {
            println!("  {} {:?}: {:?}", share.arrow, share.moves, share.spots);
        }
    }
    for (i, (spot, q)) in plan.spots.iter().zip(&plan.world.pistons).enumerate() {
        println!("{i}: {} {} at {:?}, contact {}, covers {:?}", if q.sticky { "pull" } else { "push" }, q.victim, q.roles.iter().map(|r| r.fire).collect::<Vec<_>>(), spot.contact, spot.covers);
        println!("     {:?}", spot.feeds);
    }
}
