//! Reads the layout and the timing of a real flyer by running it.
use super::layout::{step, Cell, Kind, Lane, Layout};
use super::physics::{Piston, Role, Segments, Track, World, MOST};
use fastflyer::{Coord, Flyer, Kind as Block};
use std::collections::{BTreeMap, BTreeSet};

const WARM: usize = 240;
const CYCLES: usize = 60;

struct Seen {
    block: fastflyer::Block,
    lane: Lane,
    /// x at the start of every tick, and whether it starts a move then.
    x: Vec<i32>,
    moved: Vec<bool>,
    fired: Vec<bool>,
    /// Whether it is back in after this tick.
    back: Vec<bool>,
}

/// Follows every block, arms left out, for `ticks` ticks after a warm-up.
fn watch(flyer: &Flyer, ticks: usize) -> Result<Vec<Seen>, String> {
    let mut f = fastsim::clone_flyer(flyer);
    for _ in 0..WARM {
        f.tick().map_err(|e| e.to_string())?;
    }
    let mut seen = Vec::new();
    let mut at: BTreeMap<Coord, usize> = BTreeMap::new();
    for (p, block) in f.blocks() {
        if block.kind() != Block::PistonArm {
            at.insert(p, seen.len());
            seen.push(Seen { block, lane: (p.y as i32, p.z as i32), x: vec![p.x as i32], moved: vec![], fired: vec![], back: vec![] });
        }
    }
    for _ in 0..ticks {
        let report = f.tick().map_err(|e| e.to_string())?;
        if report.extension_failures > 0 {
            return Err("a piston fails to extend".into());
        }
        let (mut went, mut fired, mut back, mut from, mut to) = (BTreeSet::new(), BTreeSet::new(), BTreeSet::new(), vec![], vec![]);
        for (p, block) in f.blocks() {
            if block.kind() != Block::Piston || block.moving() || (block.state() != 1 && block.state() != 3) {
                continue;
            }
            if block.state() == 1 { &mut fired } else { &mut back }.insert(p);
            let face = match block.direction() {
                0 => 1,
                1 => -1,
                _ => return Err("a piston faces sideways".into()),
            };
            let step = if block.state() == 1 { face } else { -face };
            for &q in f.piston_blocks(p) {
                if step != 1 {
                    return Err("a block moves backwards".into());
                }
                from.push(Coord::new(q.x - step, q.y, q.z));
                to.push(q);
            }
        }
        let moved: Vec<_> = from.iter().map(|p| at.remove(p).ok_or("lost a block")).collect::<Result<_, _>>()?;
        for (&id, q) in moved.iter().zip(to) {
            at.insert(q, id);
            went.insert(id);
        }
        for (p, &id) in &at {
            let s = &mut seen[id];
            s.x.push(p.x as i32);
            s.moved.push(went.contains(&id));
            s.fired.push(fired.contains(p));
            s.back.push(back.contains(p));
        }
    }
    Ok(seen)
}

pub fn layout(flyer: &Flyer) -> Result<Layout, String> {
    // The cycle: the shortest after which all glue repeats its moves.
    let long = watch(flyer, 64 * 4)?;
    let glue = |s: &Seen| matches!(s.block.kind(), Block::Slime | Block::Honey);
    let word = |s: &Seen, c: usize| s.moved[..c].iter().enumerate().fold(0u64, |w, (t, &m)| w | (m as u64) << t);
    let c = (1..=64).find(|&c| long.iter().filter(|s| glue(s)).all(|s| (c..s.moved.len()).all(|t| s.moved[t] == s.moved[t - c]))).ok_or("no cycle")?;
    // A piston may fire once in several cycles.
    let fires = |c: usize| long.iter().filter(|s| s.block.kind() == Block::Piston)
        .all(|s| (0..c).any(|w| (0..long[0].moved.len() / c - 1).all(|k| s.fired[k * c + w..(k + 1) * c + w].iter().filter(|&&f| f).count() == 1)));
    let c = (1..=4).map(|k| k * c).find(|&c| c <= 64 && fires(c)).ok_or("a piston does not fire once per cycle")?;
    let seen = watch(flyer, c * CYCLES)?;

    // Segments: glue that hangs together.
    let mut segment = vec![usize::MAX; seen.len()];
    let place: BTreeMap<(Lane, i32), usize> = seen.iter().enumerate().map(|(i, s)| ((s.lane, s.x[0]), i)).collect();
    let (mut segments, mut slime) = (vec![], vec![]);
    for i in 0..seen.len() {
        if !glue(&seen[i]) || segment[i] != usize::MAX {
            continue;
        }
        segment[i] = segments.len();
        let mut front = vec![i];
        while let Some(j) = front.pop() {
            for d in 0..6 {
                if let Some(&k) = place.get(&step(seen[j].lane, seen[j].x[0], d)) {
                    if segment[k] == usize::MAX && seen[k].block.kind() == seen[i].block.kind() {
                        segment[k] = segments.len();
                        front.push(k);
                    }
                }
            }
        }
        segments.push(Track::new(c as i32, word(&seen[i], c)));
        slime.push(seen[i].block.kind() == Block::Slime);
    }
    if segments.len() > MOST {
        return Err(format!("more than {MOST} segments"));
    }
    let mut cells = vec![];
    for (i, s) in seen.iter().enumerate() {
        let kind = match s.block.kind() {
            Block::Slime | Block::Honey => Kind::Glue,
            Block::RedstoneBlock => Kind::Redstone,
            Block::Observer => Kind::Observer(s.block.direction()),
            Block::Rod => Kind::Rod(s.block.direction()),
            Block::Piston => continue,
            other => return Err(format!("has a {other:?}")),
        };
        if kind != Kind::Glue {
            segment[i] = (0..6).filter_map(|d| place.get(&step(s.lane, s.x[0], d)))
                .find(|&&j| glue(&seen[j]) && seen[j].moved == s.moved).map(|&j| segment[j]).ok_or("a power block changes segments")?;
        }
        cells.push(Cell { segment: segment[i], kind, lane: s.lane, x: s.x[0] });
    }

    let per = segments.first().map_or(0, |s: &Track| s.made(c as i32));
    let (mut pistons, mut places) = (vec![], vec![]);
    for (i, s) in seen.iter().enumerate().filter(|(_, s)| s.block.kind() == Block::Piston) {
        let (sticky, face) = (s.block.sticky(), if s.block.direction() == 0 { 1 } else { -1 });
        // Cut the run where the piston is always in the same place, so that every piece is one role.
        let cut = (0..c).filter(|&w| (0..CYCLES - 1).all(|k| s.x[k * c + w] == s.x[w] + k as i32 * per))
            .find(|&w| (0..CYCLES - 1).all(|k| (0..c - 3).any(|t| s.fired[k * c + w + t]))).ok_or("a piston changes its place between cycles")?;
        let mut roles: Vec<Role> = vec![];
        let mut victim = None;
        for k in 0..CYCLES - 1 {
            let from = k * c + cut;
            let fired = from + (0..c).find(|&t| s.fired[from + t]).unwrap();
            let back = (fired..fired + c).find(|&t| s.back[t]).ok_or("a piston stays out")?;
            let moves = (0..c).filter(|&t| s.moved[from + t]).fold(0u64, |w, t| w | 1 << ((from + t) % c));
            let track = Track::new(c as i32, moves);
            let x = s.x[cut] - track.made(cut as i32);
            let (fire, hold) = ((fired % c) as i32, (back - fired) as i32 - 2);
            if roles.iter().any(|r| r.fire == fire && r.hold == hold && r.track == track && r.x == x) {
                continue;
            }
            let (at, ahead) = if sticky { (back, 2 * face) } else { (fired, face) };
            let hit = seen.iter().position(|b| b.lane == s.lane && b.x[at] == s.x[at] + ahead).ok_or("a piston fires at nothing")?;
            if segment[hit] == usize::MAX {
                return Err("a piston moves another piston".into());
            }
            if victim.replace(segment[hit]).is_some_and(|v| v != segment[hit]) {
                return Err("a piston has several victims".into());
            }
            roles.push(Role { track, fire, hold, x, carry: vec![], wait: 0, ago: 0 });
        }
        let x = roles[0].x;
        for role in &mut roles {
            role.x -= x;
        }
        segment[i] = pistons.len();
        pistons.push(Piston { sticky, face, victim: victim.unwrap(), column: 0, roles });
        places.push((s.lane, x));
    }
    complete(&mut pistons);
    let mut out = Layout { world: World { c: c as i32, segments, slime, pistons }, cells, pistons: places };
    out.settle();
    Ok(out)
}

/// Only one piston makes each move of a segment, so pistons with the same victim that were both seen to fire at some tick stand in for each
/// other, and what one of them did the other may do too. With many of them it takes very long before each has done everything.
fn complete(pistons: &mut [Piston]) {
    loop {
        let mut done = true;
        for q in 0..pistons.len() {
            for p in 0..pistons.len() {
                let (one, two) = (&pistons[q], &pistons[p]);
                if (one.victim, one.sticky, one.face) != (two.victim, two.sticky, two.face) || one.roles.len().min(two.roles.len()) < 2 {
                    continue;
                }
                let pairs = one.roles.iter().flat_map(|r| two.roles.iter().map(move |o| (r, o)));
                let Some(far) = pairs.into_iter().find(|(r, o)| r.fire == o.fire && r.track == o.track).map(|(r, o)| r.x - o.x) else { continue };
                let new: Vec<Role> = two.roles.iter().filter(|o| one.roles.iter().all(|r| r.fire != o.fire)).map(|o| Role { x: o.x + far, ..o.clone() }).collect();
                done &= new.is_empty();
                pistons[q].roles.extend(new);
            }
        }
        if done {
            return;
        }
    }
}

impl Layout {
    /// Work out again who carries which piston, after blocks were placed or moved.
    pub fn settle(&mut self) {
        self.carriers();
        self.columns();
    }

    /// Who carries each piston when: every segment that touches it and moves when it does.
    pub fn carriers(&mut self) {
        let (atoms, c) = (self.atoms(), self.world.c);
        for q in 0..self.pistons.len() {
            let (lane, x) = self.pistons[q];
            for r in 0..self.world.pistons[q].roles.len() {
                let role = &self.world.pistons[q].roles[r];
                let mut carry: Vec<Segments> = vec![0; c as usize];
                for &(a, at, ax) in &atoms {
                    let (super::physics::Atom::Glue(s) | super::physics::Atom::Solid(s)) = a else { continue };
                    if (at.0 - lane.0).abs() + (at.1 - lane.1).abs() <= 1 {
                        let ticks = self.world.carried(a, role, at != lane, ax - x);
                        (0..c).filter(|t| ticks >> t & 1 == 1).for_each(|t| carry[t as usize] |= 1 << s);
                    }
                }
                self.world.pistons[q].roles[r].carry = carry;
            }
        }
    }

    /// Pistons that push the same segment and have the same choice of firing ticks are a column. The others of
    /// a column may have power when one of them fires, as long as they ride away with their victim.
    fn columns(&mut self) {
        let keys: Vec<_> = self.world.pistons.iter().enumerate().map(|(q, p)| {
            let mut fires: Vec<_> = p.roles.iter().map(|r| r.fire).collect();
            fires.sort();
            (p.victim, p.sticky, if fires.len() > 1 { fires } else { vec![-1 - q as i32] })
        }).collect();
        for q in 0..keys.len() {
            let column = keys.iter().position(|k| *k == keys[q]).unwrap();
            self.world.pistons[q].column = column;
            self.world.pistons[q].roles.sort_by_key(|r| r.fire);
            let piston = &self.world.pistons[q];
            let waits: Vec<u64> = piston.roles.iter().map(|role| {
                let waiting = |t: i32| t >= 0 && t != role.fire && !piston.sticky && self.world.touches(piston, role, t)
                    && role.track.goes(t) && role.carry[t as usize] == 1 << piston.victim;
                keys[q].2.iter().filter(|&&t| waiting(t)).fold(0, |set, t| set | 1 << t)
            }).collect();
            for (role, wait) in self.world.pistons[q].roles.iter_mut().zip(waits) {
                role.wait = wait;
            }
        }
    }
}
