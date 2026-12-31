//! A 2.5 bps flyer (2 blocks per 8 ticks) around the pair of stickies.  flyer OUT.flyer PUSH_LIMIT TICKS
//! All pistons stand in one plane x=0 at the start; the back segment T is behind them, the front segments A and B are before them.
//! tick 0: N pushes A and B (they carry S and P).  tick 2: P pushes A and B again; one S extends, the other is dragged along.
//! tick 4: that S pulls T, the other extends.  tick 6: the other pulls T, which takes along all that stayed behind.
use fastflyer::{Block, Coord, Flyer, Kind};
use std::collections::BTreeMap;

fn build(phase_x: u8, phase_z: u8, seed: u64, limit: u64) -> Flyer {
    let mut f = Flyer::new(phase_x, phase_z, seed, limit).unwrap();
    let plain = |k| Block::plain(k, false).unwrap();
    let piston = |d, sticky| Block::piston(d, sticky, false, 0, false).unwrap();
    // (y, z, block) for A; B is A turned by half a turn. The chunk border is between z=0 and z=1.
    let half = [
        (0, 0, 'S'), (0, 1, 'P'), (0, -1, '>'), (0, 2, '<'), (-1, 0, 'N'), (-1, -1, 'R'),
    ];
    for turned in [false, true] {
        for (y, z, what) in half {
            let (y, z) = if turned { (1 - y, 1 - z) } else { (y, z) };
            let at = |x| Coord::new(x, y, z + 15);
            f.set(at(1), plain(if turned { Kind::Honey } else { Kind::Slime }));
            f.set(at(0), match what {
                'S' => piston(1, true),
                'P' | 'N' => piston(0, false),
                'R' => plain(Kind::RedstoneBlock),
                _ => Block::observer(if (what == '>') != turned { 4 } else { 5 }, false, false).unwrap(),
            });
            if matches!(what, 'S' | 'P' | 'N') { f.set(at(-1), plain(Kind::Slime)); }
        }
    }
    f
}

fn cells(f: &Flyer) -> BTreeMap<(i64, i64, i64), u16> { f.blocks().into_iter().map(|(p, b)| ((p.x, p.y, p.z), b.cell())).collect() }

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (limit, ticks) = (a[2].parse().unwrap(), a[3].parse::<i64>().unwrap());
    build(0, 0, 0, limit).save(&a[1]).unwrap();
    for phase_z in 0..16 {
        let (mut good, mut first) = (0, None);
        for phase_x in 0..16 {
            for seed in 0..5 {
                let mut f = build(phase_x, phase_z, seed, limit);
                let start = cells(&f);
                let mut ok = true;
                for tick in 1..=ticks {
                    f.tick().unwrap();
                    if tick % 8 == 0 {
                        let d = tick / 4;
                        let now = cells(&f);
                        if now.len() != start.len() || start.iter().any(|(p, c)| now.get(&(p.0 + d, p.1, p.2)) != Some(c)) {
                            ok = false;
                            first = Some(first.unwrap_or(tick).min(tick));
                            break;
                        }
                    }
                }
                good += i32::from(ok);
            }
        }
        println!("z {phase_z:2}: {good} of 80 runs of {ticks} ticks back in the same shape every 8 ticks, 2 blocks further; first fault {first:?}");
    }
    println!("{} blocks", build(0, 0, 0, limit).occupied_count());
}
