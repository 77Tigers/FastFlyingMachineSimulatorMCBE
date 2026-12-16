//! graph-construct check FLYER...     does the constructor's physics accept these flyers?
//! graph-construct fuzz N FLYER...    change each flyer N times at random: does the physics agree with the simulator?
use fastflyer::Flyer;
use fastflyer_tools::construct::{build, export::flies, import, layout::*, physics::Atom, timing::{Plan, Timing}};
use std::collections::BTreeMap;

/// splitmix64
struct Random(u64);
impl Random {
    fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let z = (self.0 ^ self.0 >> 30).wrapping_mul(0xbf58476d1ce4e5b9);
        let z = (z ^ z >> 27).wrapping_mul(0x94d049bb133111eb);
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

fn fuzz(n: usize, files: &[String]) {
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
            let (problems, real) = (l.problems(), good(&l));
            *table.entry((name, problems.is_empty(), real)).or_default() += 1;
            if problems.is_empty() && !real {
                println!("{file}: {name}: accepted but does not fly, loads {:?}, {:?}", l.loads(), l.cells.last());
                if std::env::var("SHOW").is_ok() {
                    let &Cell { lane, x, .. } = l.cells.last().unwrap();
                    let close = |at: Lane, y: i32| (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 && (y - x).abs() < 6;
                    l.world.segments.iter().enumerate().for_each(|(s, w)| println!("   {s}: {:b} {}", w.moves, l.world.slime[s]));
                    l.cells.iter().filter(|c| close(c.lane, c.x)).for_each(|c| println!("   {c:?}"));
                    for (q, &(at, y)) in l.pistons.iter().enumerate().filter(|(_, p)| close(p.0, p.1)) {
                        println!("   piston {at:?} {y} {:?}", l.world.pistons[q]);
                    }
                }
                l.flyer(1000).save("target/fuzz.flyer").unwrap();
            }
            if problems.len() == 1 && real && name == "add glue" && std::env::var("SHOW").is_ok() {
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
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
            let steps = option("--steps").map_or_else(|| build::usual_steps(&plan), |s| s.parse().unwrap());
            if let Some(seeds) = option("--seeds") {
                // To compare versions of the builder: what other random numbers give.
                // The weight is a PL with fractions: it counts the lighter segments a little.
                let one = |seed| build::build(&plan, steps, seed, known.as_ref()).map_or((99, 99.0), |layout| {
                    let loads = layout.loads();
                    (loads.iter().copied().max().unwrap(), loads.iter().map(|&l| 1.6f64.powi(l as i32)).sum::<f64>().log(1.6))
                });
                let mut all: Vec<(usize, f64)> = (1..=seeds.parse().unwrap()).map(one).collect();
                all.sort_by(|a, b| a.1.total_cmp(&b.1));
                let mean = |of: &dyn Fn(&(usize, f64)) -> f64| all.iter().map(of).sum::<f64>() / all.len() as f64;
                return println!("mean {:.2} weight {:.3} {:?} {} ms each", mean(&|a| a.0 as f64), mean(&|a| a.1),
                    all.iter().map(|a| a.0).collect::<Vec<_>>(), began.elapsed().as_millis() as usize / all.len());
            }
            let Some(layout) = build::build(&plan, steps, option("--seed").map_or(1, |s| s.parse().unwrap()), known.as_ref()) else { return println!("nothing found") };
            let took = began.elapsed();
            let (loads, problems) = (layout.loads(), layout.problems());
            let limit = loads.iter().copied().max().unwrap();
            let flyer = layout.flyer(limit);
            let per = layout.world.segments[0].made(layout.world.c);
            let good = (0..8).all(|s| flies(&flyer, layout.world.c, per, 30, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8)));
            println!("built: PL {limit}, loads {loads:?}, {} ({} problems), {} ms, {} ms for the plan", if good { "flies" } else { "DOES NOT FLY" },
                problems.len(), took.as_millis(), planned.as_millis());
            problems.iter().take(5).for_each(|p| println!("   {p}"));
            if let Some(out) = option("-o") {
                flyer.save(out).unwrap();
            }
        }
        Some("timing") => match import::layout(&Flyer::load(&args[1]).expect("FLYER")).and_then(|l| Ok((Timing::of(&l)?, l.loads()))) {
            Ok((timing, loads)) => print!("loads {loads:?}\n{}", timing.write()),
            Err(reason) => {
                eprintln!("{reason}");
                std::process::exit(1)
            }
        },
        Some("pistons") => {
            let l = import::layout(&Flyer::load(&args[1]).unwrap()).unwrap();
            for (s, load) in l.loads().into_iter().enumerate() {
                let own = |glue: bool| l.cells.iter().filter(|c| c.segment == s && (c.kind == Kind::Glue) == glue).count();
                println!("segment {s}: load {load} = {} glue + {} power + {} pistons", own(true), own(false), load - own(true) - own(false));
            }
            for (q, &(lane, x)) in l.world.pistons.iter().zip(&l.pistons) {
                println!("{} {} at {lane:?} x {x}", if q.sticky { "pull" } else { "push" }, q.victim);
                for r in &q.roles {
                    println!("   fire {} contact {} carry {:?} wait {:b}", r.fire, l.world.contact(q, r), r.carry, r.wait);
                }
                for (a, at, y) in l.atoms() {
                    if (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 && (y - x).abs() < 4 && !matches!(a, Atom::Piston(_)) {
                        println!("      {a:?} {} {} carries {:b} fires {}", at == lane, y - x, l.world.carried(a, &q.roles[0], at != lane, y - x), l.world.fires(a, q, &q.roles[0], at != lane, y - x));
                    }
                }
            }
        }
        Some("spots") => {
            let text = std::io::read_to_string(std::io::stdin()).unwrap();
            let plan = Plan::new(&Timing::read(&text).unwrap()).unwrap();
            for group in &plan.groups {
                println!("segment {}, moves {:b}", group.victim, group.moves);
                for (set, spots) in &group.sets {
                    println!("  {} {:b}: {spots:?}", set.0, set.1);
                }
            }
            for (i, spot) in plan.spots.iter().enumerate() {
                let q = &plan.world.pistons[i];
                println!("{i}: {} {} at {:?}, contact {}, covers {:?}", if q.sticky { "pull" } else { "push" }, q.victim,
                    q.roles.iter().map(|r| r.fire).collect::<Vec<_>>(), spot.contact, spot.covers);
                println!("     {:?}", spot.feeds);
            }
        }
        Some("fuzz") => fuzz(args[1].parse().expect("N"), &args[2..]),
        _ => eprintln!("usage: graph-construct check FLYER... | fuzz N FLYER..."),
    }
}
