//! Two stickies S1, S2, each carried by its own segment; all four pistons get power in the same tick.
//! Chunk 1 has S1 and the pusher of the segment that carries S2, chunk 2 has S2 and the pusher of the segment that carries S1.
//! demo OUT.flyer: how often does exactly one sticky extend, for every place of the chunk borders?
use fastflyer::{Block, Coord, Flyer, Kind};

/// `level`: pushers at the same x as the stickies; else one block behind them.
fn build(level: bool, phase_x: u8, phase_z: u8, seed: u64) -> Flyer {
    let c = Coord::new;
    let plain = |k| Block::plain(k, false).unwrap();
    let mut f = Flyer::new(phase_x, phase_z, seed, 12).unwrap();
    let front = i64::from(level);
    for (z, dy, glue) in [(14, 1, Kind::Slime), (17, -1, Kind::Honey)] {
        // sticky at (0,0,z) facing back; its glue above or below it reaches over the border to the other chunk
        let to = |n: i64| if z == 14 { z + n } else { z - n };
        f.set(c(0, 0, z), Block::piston(1, true, false, 0, false).unwrap());
        f.set(c(0, 0, to(-1)), plain(Kind::RedstoneBlock));
        f.set(c(0, dy, z), plain(glue));
        for n in 0..3 {
            f.set(c(front, dy, to(n)), plain(glue));
        }
        f.set(c(front - 1, dy, to(2)), Block::piston(0, false, false, 0, false).unwrap());
        f.set(c(front - 1, dy, to(3)), plain(Kind::RedstoneBlock));
    }
    f
}

fn main() {
    build(true, 4, 0, 0).save(std::env::args().nth(1).unwrap()).unwrap();
    let c = Coord::new;
    for level in [true, false] {
        println!("pushers {} the stickies", if level { "at the same x as" } else { "one block behind" });
        for phase_z in 0..16 {
            let row: Vec<String> = (0..16)
                .map(|phase_x| {
                    let one = (0..1000)
                        .filter(|&seed| {
                            let mut f = build(level, phase_x, phase_z, seed);
                            f.tick().unwrap();
                            let piston = |x, z, state| f.get(c(x, 0, z)).is_some_and(|b| b.kind() == Kind::Piston && b.state() == state);
                            let front = i64::from(level);
                            assert!(f.get(c(front + 1, 1, 14)).is_some() && f.get(c(front + 1, -1, 17)).is_some(), "a segment stayed");
                            assert!([14, 17].iter().all(|&z| piston(0, z, 1) != piston(1, z, 0)), "neither extended nor dragged");
                            piston(0, 14, 1) != piston(0, 17, 1)
                        })
                        .count();
                    format!("{:4}", one / 10)
                })
                .collect();
            println!("  z {phase_z:2}: {} %", row.join(""));
        }
    }
}
