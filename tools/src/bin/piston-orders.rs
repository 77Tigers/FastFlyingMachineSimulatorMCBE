//! piston-orders check FLYER...    does `construct::orders` say of the pistons of these flyers what they really do?
//! piston-orders all [--most N] WORD...    all pistons between segments with these words (1 for a tick at which it starts to move), against `construct::ways`
use fastflyer::Flyer;
use fastflyer_tools::construct::{bits::Bits, import, orders::{Orders, Spot}, physics::{Atom, Track}, plan::Near, timing::word, ways::{courses, Unusual}};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::{atomic::{AtomicUsize, Ordering::Relaxed}, Mutex};
use std::time::Instant;

fn check(file: &str) -> (usize, usize, String) {
    let layout = match Flyer::load(file).map_err(|e| e.to_string()).and_then(|f| import::layout(&f)) {
        Ok(layout) => layout,
        Err(e) => return (0, 0, format!("{file}: {e}\n")),
    };
    let (w, c) = (&layout.world, layout.world.c);
    let atoms = layout.atoms();
    let (mut good, mut bad, mut out) = (0, 0, String::new());
    for (i, (q, &(lane, x))) in w.pistons.iter().zip(&layout.pistons).enumerate() {
        let fires: BTreeSet<i32> = q.roles.iter().map(|r| r.fire).collect();
        for fire in fires {
            let roles: Vec<_> = q.roles.iter().filter(|r| r.fire == fire).collect();
            let r = roles[0];
            let contact = w.contact(q, r);
            let (mut glue, mut solid, mut plate) = (vec![], vec![], true);
            for &(atom, at, y) in &atoms {
                let far = (at.0 - lane.0).abs() + (at.1 - lane.1).abs();
                let (Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s)) = atom else { continue };
                if far > 1 { continue; }
                let is_glue = matches!(atom, Atom::Glue(_));
                let near = Near { segment: s, side: far == 1, dx: y - x + w.segments[s].made(fire) - r.at(fire) };
                if s == q.victim && far == 0 && y - x == contact { plate = !is_glue; }
                else if is_glue { glue.push(near); }
                else if near.behind() { solid.push(near); }
            }
            let shoves: Bits = (0..c).filter(|&t| q.face == 1 && t != fire && r.track.goes(t) && w.touches(q, r, t)
                && w.together.iter().any(|j| j.with == q.victim && j.tick == t as usize && j.blocks.is_none() && r.carry[t as usize].has(j.of))).map(|t| t as usize).collect();
            let tick = if q.sticky { r.back() } else { fire };
            let spot = Orders::new(&w.segments, q.victim, tick, q.sticky, r.hold, plate).with(&glue, &solid, &shoves);
            let real: BTreeSet<Bits> = roles.iter().map(|r| r.track.moves.clone()).collect();
            let said: Option<BTreeSet<Bits>> = spot.map(|s| s.courses.into_iter().collect());
            if said.as_ref() == Some(&real) { good += 1; } else {
                bad += 1;
                if bad < 4 { out += &format!("{file}: piston {i} fire {fire} sticky {} shoves {shoves:?}: really {real:?}, said {said:?}\n    glue {glue:?} solid {solid:?} plate {plate}\n", q.sticky); }
            }
        }
    }
    (good, bad, out)
}

fn all(args: &[String]) {
    let (mut most, mut texts) = (20_000_000, vec![]);
    let mut args = args.iter();
    while let Some(arg) = args.next() {
        if arg == "--most" { most = args.next().unwrap().parse().unwrap(); } else { texts.push(arg.clone()); }
    }
    let c = texts[0].len() as i32;
    let words: Vec<Track> = texts.iter().map(|t| Track::new(c, word(t))).collect();
    let moving = words.iter().fold(Bits::default(), |all, w| all.or(&w.moves));
    let m = words[0].moves.count() as i32;
    let begin = Instant::now();
    // Segments with the same word are the same to a piston, but for its victim.
    let distinct: BTreeSet<Bits> = words.iter().map(|w| w.moves.clone()).collect();
    let mut jobs = vec![];
    for victim in &distinct {
        let others = words.iter().filter(|w| w.moves == *victim).count() > 1;
        let list: Vec<Track> = [victim.clone()].into_iter().chain(distinct.iter().filter(|&w| w != victim || others).cloned()).map(|w| Track::new(c, w)).collect();
        for tick in victim.iter() {
            for pull in [false, true] {
                for hold in 0..=(c - 2 * m - 4).max(0) {
                    for plate in if pull { &[false][..] } else { &[false, true] } { jobs.push((list.clone(), tick as i32, pull, hold, *plate)); }
                }
            }
        }
    }
    let (next, results) = (AtomicUsize::new(0), Mutex::new(BTreeMap::new()));
    std::thread::scope(|scope| for _ in 0..8 {
        scope.spawn(|| loop {
            let i = next.fetch_add(1, Relaxed);
            let Some((list, tick, pull, hold, plate)) = jobs.get(i) else { break };
            let (start, mut orders) = (Instant::now(), Orders::new(list, 0, *tick, *pull, *hold, *plate));
            orders.most = most;
            let (spots, whole, steps) = orders.all();
            results.lock().unwrap().insert(i, (spots, whole, steps, start.elapsed()));
        });
    });
    let took = begin.elapsed();
    let results = results.into_inner().unwrap();
    let (mut kinds, mut lost) = (BTreeMap::<&str, usize>::new(), 0);
    let mut moves: BTreeMap<(Bits, i32, bool), (usize, Vec<Spot>)> = BTreeMap::new();
    for (i, (spots, ..)) in &results {
        let (list, tick, pull, _, _) = &jobs[*i];
        for spot in spots {
            *kinds.entry(match (spot.courses.len() > 1, spot.shoves.is_empty()) { (false, true) => "sure", (true, true) => "by chance", (false, false) => "shoves", _ => "shoves, by chance" }).or_default() += 1;
        }
        moves.entry((list[0].moves.clone(), *tick, *pull)).or_default().1.extend(spots.iter().cloned());
    }
    let begin = Instant::now();
    for ((victim, tick, pull), (old, spots)) in &mut moves {
        let turn = |w: &Bits| Track::later(c, w, *tick);
        let mut ticks = BTreeSet::new();
        for source in distinct.iter().filter(|&s| s != victim || words.iter().filter(|w| w.moves == *victim).count() > 1) {
            for way in courses(&turn(source), &turn(victim), &turn(&moving), c, *pull, Unusual::Carried, 0..=m - 1) {
                ticks.insert((way.hold, way.moves().iter().map(|t| (t + *tick as usize) % c as usize).collect::<Bits>()));
            }
        }
        *old = ticks.len();
        lost += ticks.iter().filter(|(hold, t)| !spots.iter().any(|s| s.hold == *hold && s.courses == [t.clone()])).count();
        println!("{} {tick:2} {}: {old:4} old courses; {:5} spots, {:4} different sets of courses", (0..c as usize).map(|t| if victim.has(t) { '1' } else { '0' }).collect::<String>(),
            if *pull { "pull" } else { "push" }, spots.len(), spots.iter().map(|s| (s.hold, s.shoves.clone(), s.courses.iter().cloned().collect::<BTreeSet<_>>())).collect::<BTreeSet<_>>().len());
    }
    println!("{kinds:?}; {lost} old courses not found; {} steps, {took:.2?} on 8 threads (the slowest alone {:.2?}), {} not finished; old way {:.2?} on one",
        results.values().map(|r| r.2).sum::<usize>(), results.values().map(|r| r.3).max().unwrap(), results.values().filter(|r| !r.1).count(), begin.elapsed());
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("check") => {
            let (next, files, results) = (AtomicUsize::new(1), &args, Mutex::new(vec![]));
            std::thread::scope(|scope| for _ in 0..10 {
                scope.spawn(|| while let Some(file) = files.get(next.fetch_add(1, Relaxed)) {
                    let one = check(file);
                    print!("{}", one.2);
                    results.lock().unwrap().push((one.0, one.1));
                });
            });
            let results = results.into_inner().unwrap();
            println!("{} flyers: {} pistons as they really are, {} not", results.len(), results.iter().map(|r| r.0).sum::<usize>(), results.iter().map(|r| r.1).sum::<usize>());
        }
        Some("all") => all(&args[1..]),
        _ => println!("piston-orders check FLYER... | all [--most N] WORD..."),
    }
}
