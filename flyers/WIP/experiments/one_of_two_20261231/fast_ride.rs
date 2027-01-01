//! Can a piston go along with one segment at tick 0 and with another one at tick 1 already (10 bps)? Q is dragged by X at tick 0; Y moves at tick 1 and touches Q where it is then.
//! Two copies: the pusher of X in chunk 1 and that of Y in chunk 2, and the other way round. Prints how often each Q got both rides, and how often exactly one of them did. Then the same with a border that is somewhere else.
use fastflyer::{Block, Coord, Flyer, Kind};
fn main() {
    let c = Coord::new;
    let plain = |k| Block::plain(k, false).unwrap();
    let pusher = || Block::piston(0, false, false, 0, false).unwrap();
    for (phase_x, phase_z, what) in [(4, 0, "border between the pushers"), (4, 8, "all in one chunk"), (0, 0, "a border along x between them too")] {
        let (mut one, mut two, mut exactly, mut stuck) = (0, 0, 0, 0);
        for seed in 0..1000 {
            let mut f = Flyer::new(phase_x, phase_z, seed, 12).unwrap();
            let copies = [(0, 15, 16), (10, 16, 15)];
            for (y, z, over) in copies {
                f.set(c(0, y, z), pusher());
                f.set(c(0, y + 1, z), plain(Kind::Slime));
                f.set(c(-1, y + 1, z), pusher());
                f.set(c(-2, y + 1, z), plain(Kind::RedstoneBlock));
                f.set(c(1, y - 1, z), plain(Kind::Honey));
                f.set(c(1, y - 1, over), plain(Kind::Honey));
                f.set(c(0, y - 1, over), pusher());
            }
            f.tick().unwrap();
            for (y, _, over) in copies { f.set(c(-1, y - 1, over), plain(Kind::RedstoneBlock)); }
            f.tick().unwrap();
            let far = copies.map(|(y, z, _)| (0..4).find(|&x| f.get(c(x, y, z)).is_some_and(|b| b.kind() == Kind::Piston)).unwrap());
            stuck += copies.iter().filter(|&&(y, _, over)| f.get(c(2, y - 1, over)).is_none_or(|b| b.kind() != Kind::Honey)).count();
            one += usize::from(far[0] == 2);
            two += usize::from(far[1] == 2);
            exactly += usize::from((far[0] == 2) != (far[1] == 2));
        }
        println!("{what}: 2 blocks in 2 ticks: first Q {one}, second Q {two}, exactly one of them {exactly} of 1000; Y did not move {stuck} of 2000");
    }
}
