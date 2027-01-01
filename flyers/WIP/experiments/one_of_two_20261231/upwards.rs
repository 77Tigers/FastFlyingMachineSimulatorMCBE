//! Flies a flyer that goes up: upwards [--here] FLYER.. : 768 seeds with the borders where they are in the file (--here), or for all 256 places of the chunk borders, 3 seeds each, 1200 ticks: how many lose no block and get as far as the slowest speed that any of them keeps, in blocks.
use fastflyer::Flyer;

fn solid(f: &Flyer) -> usize {
    f.blocks().iter().filter(|b| b.1.kind() != fastflyer::Kind::PistonArm).count()
}

fn main() {
    let here = std::env::args().any(|a| a == "--here");
    for file in std::env::args().skip(1).filter(|a| a != "--here") {
        let base = Flyer::load(&file).unwrap();
        let low = |f: &Flyer| f.blocks().iter().map(|(p, _)| p.y).min().unwrap();
        let (mut far, mut lost, mut failed) = (std::collections::BTreeMap::new(), 0, 0);
        for k in 0..768u64 {
            let mut f = (if here { Flyer::new(base.phase_x, base.phase_z, k, base.push_limit) } else { Flyer::new((k % 16) as u8, (k / 16 % 16) as u8, k, base.push_limit) }).unwrap();
            for (p, b) in base.blocks() { f.set(p, b); }
            for (p, _) in base.blocks() { let held = base.piston_blocks(p); if !held.is_empty() { f.set_piston_blocks(p, held.to_vec()).unwrap(); } }
            let (from, count) = (low(&f), solid(&f));
            for _ in 0..1200 { failed += f.tick().unwrap().extension_failures; }
            *far.entry(low(&f) - from).or_insert(0) += 1;
            lost += usize::from(solid(&f) != count);
        }
        println!("{file}: PL{}, {} blocks, blocks up in 1200 ticks: {far:?}, block count differs {lost}, failed pushes {failed}", base.push_limit, base.blocks().len());
    }
}
