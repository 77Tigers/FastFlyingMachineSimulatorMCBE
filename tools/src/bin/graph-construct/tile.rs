//! `tile`: see `construct/tiles.rs`.
use super::{options::Options, show::{self, bits, tracks}};
use fastflyer_tools::construct::{side_by_side, physics::Track, tiles::{Copy, Pairs, Reach, Shape, Tile, Tiler}, timing::Without};
use fastflyer_tools::default_jobs;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::time::Instant;

pub fn tile(options: &Options) {
    let own = &tracks(options.from(0))[0];
    let moves = own.moves.count();
    let (blocks, most) = (options.number("--blocks").expect("--blocks N"), options.number("--pl").expect("--pl N"));
    let (began, turns) = (Instant::now(), if options.has("--turns") { 8 } else { 1 });
    let over = if options.has("--ring") { Reach::Ring } else if options.has("--wall") { Reach::Wall } else if options.has("--tube") { Reach::Tube } else if options.has("--alone") { Reach::Alone } else { Reach::Space };
    // What no segment can have does not have to be planned for.
    let without = Without::read(["stone", "terracotta"].into_iter().chain(["rod", "observer"].into_iter().filter(|_| !options.has("--more")))).expect("they are blocks");
    let mut tiler = Tiler::new(own, turns, over, without).unwrap_or_else(|e| panic!("{e}"));
    tiler.pusher = options.number("--pusher");
    let shapes = Shape::all(blocks, options.has("--more"), over == Reach::Alone);
    let (kinds, spots, shares) = tiler.size();
    eprintln!("{} shapes, {kinds} kinds of pistons, {spots} spots, {shares} shares, {:.1} s", shapes.len(), began.elapsed().as_secs_f64());
    // One bit per number of pulls that is still wanted.
    let want = AtomicU64::new(options.number::<u32>("--pulls").map_or((1 << (moves + 1)) - 1, |p| 1 << p));
    // With --best every one that is found has to be lighter than the last one.
    let (best, limit) = (options.has("--best"), AtomicUsize::new(most));
    let (next, asked, all) = (AtomicUsize::new(0), want.load(Ordering::Relaxed), options.has("--all"));
    let work = || {
        let mut pairs = Pairs::default();
        while let Some(shape) = shapes.get(next.fetch_add(1, Ordering::Relaxed)) {
            if want.load(Ordering::Relaxed) == 0 { return; }
            tiler.tiles(shape, &|| limit.load(Ordering::Relaxed), &|p| want.load(Ordering::Relaxed) >> p & 1 == 1, &mut |tile| {
                let new = if best { limit.fetch_min(tile.load - 1, Ordering::Relaxed) >= tile.load } else { all || want.fetch_and(!(1 << tile.pulls), Ordering::Relaxed) >> tile.pulls & 1 == 1 };
                if new {
                    println!("{}", write(&tiler, own, &tile));
                    if let Some(out) = options.get("-o") {
                        let piece = tiler.piece(&tile, options.number("--steps").unwrap_or(2));
                        let (name, end) = out.rsplit_once('.').unwrap_or((out, "flyer"));
                        show::save(&piece, tile.load, &format!("{name}_{}_pulls.{end}", tile.pulls));
                    }
                }
            }, &mut pairs);
        }
    };
    side_by_side(vec![&work; options.number("--jobs").unwrap_or_else(default_jobs)]);
    if best { return eprintln!("{:.1} s, nothing at {}", began.elapsed().as_secs_f64(), limit.into_inner()); }
    let none: Vec<_> = (0..=moves).filter(|p| !all && asked & want.load(Ordering::Relaxed) >> p & 1 == 1).collect();
    eprintln!("{:.1} s{}", began.elapsed().as_secs_f64(), if none.is_empty() { String::new() } else { format!(", nothing for so many pulls: {none:?}") });
}

fn write(tiler: &Tiler, own: &Track, tile: &Tile) -> String {
    let copy = |c: &Copy| format!(r#"{{"turn":{},"to":[{},{}],"x":{},"lag":{},"other":{}}}"#, c.turn, c.to.0, c.to.1, c.x, tiler.beat * c.lag as i32, c.other);
    let cells: Vec<_> = tile.shape.0.iter().map(|&((y, z), x, kind)| format!(r#"["{kind:?}",{y},{z},{x}]"#)).collect();
    let pistons: Vec<_> = tile.pistons.iter().map(|p| {
        let q = &tiler.world.pistons[p.kind];
        let fires: Vec<_> = q.roles.iter().flat_map(|r| r.shots.iter().map(|s| s.hits(q.sticky).rem_euclid(own.c))).collect();
        format!(r#"{{"pull":{},"at":[{},{},{}],"moves":{fires:?},"by":[{}]}}"#, q.sticky, p.lane.0, p.lane.1, p.x, p.bringers().map(|by| copy(&by)).collect::<Vec<_>>().join(","))
    }).collect();
    let steps: Vec<_> = tile.steps.iter().map(copy).collect();
    format!(r#"{{"moves":{},"cycle":{},"word":"{}","pl":{},"pulls":{},"cells":[{}],"pistons":[{}],"steps":[{}]}}"#, own.moves.count(), own.c, bits(&own.moves, own.c), tile.load, tile.pulls, cells.join(","), pistons.join(","), steps.join(","))
}
