//! How light can a segment be if every segment of an endless flyer is a copy of one and the same, and any copy may move any other?
//!
//! Copies differ in place and in time (and with `turns` they may be turned or mirrored around the x axis). A copy that brings a piston stands somewhere, seen from the
//! one that it moves, and so does its own helper, and so on: these steps make a lattice, which is the whole flyer. At a low push limit a segment has only a few blocks of its
//! own, so here all shapes are tried with all pistons and all steps: what is not found does not exist.
use super::build::Quick;
use super::layout::{step, Cell, Kind, Lane, Layout, SIDES};
use super::loads::Riders;
use super::physics::{middle, Atom, Carry, On, Piston, Track, World};
use super::plan::{Plan, Spot};
use super::timing::{Timing, Without};
use std::collections::{BTreeSet, HashMap, HashSet};
use std::hash::BuildHasherDefault;
use std::sync::{Arc, OnceLock};

type Fast<V> = HashMap<u64, V, BuildHasherDefault<Quick>>;

/// What is known about two pistons: the offsets that clash.
#[derive(Default)]
pub struct Pairs(Fast<u64>);

/// Where a copy is: turned, then so far to the side, so much further along, and it does everything `lag` steps of time later. Then its place at tick 0 follows from `Tiler::back`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Copy {
    pub turn: u8,
    pub to: Lane,
    pub x: i32,
    pub lag: usize,
    /// Of the other material.
    pub other: bool,
}

impl Copy {
    /// A number for it.
    fn key(self) -> u64 {
        let part = |n: i32| u64::from(n as u16);
        ((part(self.to.0) << 16 | part(self.to.1)) << 16 | part(self.x)) << 10 | (self.lag as u64) << 4 | u64::from(self.turn) << 1 | u64::from(self.other)
    }
}

const HERE: Copy = Copy { turn: 0, to: (0, 0), x: 0, lag: 0, other: false };

/// The turns and mirrors around the x axis: bit 0 mirrors y, bit 1 mirrors z, and then bit 2 swaps them.
fn turned(turn: u8, (y, z): Lane) -> Lane {
    let (y, z) = (if turn & 1 == 1 { -y } else { y }, if turn & 2 == 2 { -z } else { z });
    if turn & 4 == 4 { (z, y) } else { (y, z) }
}

/// First b, then a.
fn both(a: u8, b: u8) -> u8 {
    (0..8).find(|&c| [(1, 0), (0, 1)].iter().all(|&l| turned(c, l) == turned(a, turned(b, l)))).expect("they are a group")
}

fn add(a: Lane, b: Lane) -> Lane {
    (a.0 + b.0, a.1 + b.1)
}

/// The kinds of atoms that blocks have here, each with a number.
fn atom(kind: usize, s: usize) -> Atom {
    match kind {
        0 => Atom::Glue(s),
        1 => Atom::Solid(s),
        2 => Atom::Power(s, On::Still),
        3 => Atom::Power(s, On::Pulse),
        4 => Atom::Point(s, On::Still),
        _ => Atom::Point(s, On::Pulse),
    }
}
const KINDS: usize = 6;

/// The blocks of a segment: lane, x at tick 0.
#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Shape(pub Vec<(Lane, i32, Kind)>);

impl Shape {
    fn at(&self, lane: Lane, x: i32) -> Option<Kind> {
        self.0.iter().find(|c| (c.0, c.1) == (lane, x)).map(|c| c.2)
    }

    fn atoms(&self) -> Vec<(usize, Lane, i32)> {
        let mut out = vec![];
        for &(lane, x, kind) in &self.0 {
            match kind {
                Kind::Glue => out.push((0, lane, x)),
                Kind::Rod(d) | Kind::Observer(d) => {
                    let (still, (l, y)) = (matches!(kind, Kind::Rod(_)), step(lane, x, d));
                    out.push((1, lane, x));
                    if still { out.push((2, lane, x)); }
                    let own = self.at(l, y);
                    if own.is_none() || own == Some(Kind::Glue) { out.push((if own.is_some() { 2 } else { 4 } + usize::from(!still), l, y)); }
                }
                _ => out.extend([(1, lane, x), (2, lane, x)]),
            }
        }
        out
    }

    /// Of all ways to turn it the first one, around the middle of the axis.
    fn first(&self) -> Shape {
        (0..8).map(|turn| {
            let mut cells: Vec<_> = self.0.iter().map(|&(l, x, kind)| (turned(turn, l), x, kind.turned(turn))).collect();
            let low = |f: &dyn Fn(&(Lane, i32, Kind)) -> i32| cells.iter().map(f).min().unwrap_or(0);
            let high = |f: &dyn Fn(&(Lane, i32, Kind)) -> i32| cells.iter().map(f).max().unwrap_or(0);
            let (y, z, x) = ((low(&|c| c.0.0) + high(&|c| c.0.0)).div_euclid(2), (low(&|c| c.0.1) + high(&|c| c.0.1)).div_euclid(2), low(&|c| c.1));
            for c in &mut cells { *c = ((c.0.0 - y, c.0.1 - z), c.1 - x, c.2); }
            cells.sort_unstable();
            Shape(cells)
        }).min().expect("eight turns")
    }

    /// All segments of so many blocks: glue in one piece, and at least one block with power that sticks to it. `more`: also observers and lightning rods. `bare`: also without power.
    pub fn all(blocks: usize, more: bool, bare: bool) -> Vec<Shape> {
        let around = |cells: &[(Lane, i32, Kind)]| -> BTreeSet<(Lane, i32)> {
            let near = cells.iter().filter(|c| c.2 == Kind::Glue).flat_map(|c| (0..6).map(move |d| step(c.0, c.1, d)));
            near.filter(|at| !cells.iter().any(|c| (c.0, c.1) == *at)).collect()
        };
        let grown = |shapes: &HashSet<Shape>, kinds: &[Kind]| -> HashSet<Shape> {
            shapes.iter().flat_map(|s| around(&s.0).into_iter().flat_map(move |(l, x)| kinds.iter().map(move |&kind| {
                Shape([&s.0[..], &[(l, x, kind)]].concat()).first()
            }))).collect()
        };
        let mut kinds = vec![Kind::Redstone];
        if more { kinds.extend((0..6).flat_map(|d| [Kind::Rod(d), Kind::Observer(d)])); }
        let (mut glue, mut out) = (HashSet::from([Shape(vec![((0, 0), 0, Kind::Glue)])]), HashSet::new());
        for n in 1..blocks {
            out.extend((n..blocks).fold(glue.clone(), |some, _| grown(&some, &kinds)));
            glue = grown(&glue, &[Kind::Glue]);
        }
        if bare { out.extend(glue); }
        let mut out: Vec<_> = out.into_iter().collect();
        out.sort_unstable();
        out
    }
}

/// What a kind of piston does to blocks, all worked out before. Who has the block: another copy with this lag, the one that brings the piston (from `lags` on), or its victim.
struct Facts {
    /// Per kind of atom, side by side or not, and who: the offsets that clash.
    clash: Vec<u64>,
    /// Per lag, kind of power, side by side or not and offset: the shots that it powers.
    power: Vec<u64>,
    /// Per role, lag, glue or not, side by side or not and offset: the ticks at which it carries the piston.
    carry: Vec<u64>,
    shots: u64,
}

/// Some moves for some pistons of one column.
struct Share {
    moves: u64,
    pulls: usize,
    pistons: usize,
    column: usize,
}

/// A piston that is in place: its kind, the block that it moves, and who brings it. Where chance decides which segment takes it along, as in mv4, it hangs on more
/// than one, and `more` are the others.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Placed {
    pub kind: usize,
    pub lane: Lane,
    pub x: i32,
    pub by: Copy,
    pub more: [Option<Copy>; 2],
}

impl Placed {
    /// All copies that take it along, besides the one that it moves.
    pub fn bringers(&self) -> impl Iterator<Item = Copy> {
        [Some(self.by), self.more[0], self.more[1]].into_iter().flatten()
    }
}

/// How far the flyer goes on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reach {
    /// Any way.
    Space,
    /// To the sides, but not along x: a wall, of which every segment is at the very back and at the very front.
    Wall,
    /// Along one line: a chain, or some of them side by side that are turned and mirrored images of each other.
    Tube,
    /// Nowhere: at most eight copies, turned and mirrored around one axis.
    Ring,
    /// Just one segment. Who brings its pistons and what powers them is left open, and it brings none itself: so light it can be at least if it is moved like that.
    Alone,
}

pub struct Tiler {
    /// How far it goes on.
    pub over: Reach,
    /// If not left open: how much further along than the segment the copy is that pushes it (`Copy::x`). The further, the more the flyer has to bend back into itself, as a loop does.
    pub pusher: Option<i32>,
    c: i32,
    moves: i32,
    lags: usize,
    /// Ticks from one lag to the next.
    pub beat: i32,
    turns: u8,
    /// For every lag: how far a copy is at tick 0, compared with one that has none.
    back: Vec<i32>,
    reach: i32,
    /// Two kinds of blocks, side by side or not, the lag, and whether the material differs: the offsets that clash.
    blocks: Vec<u64>,
    /// All kinds of pistons, and the spots that have them.
    pub world: World,
    facts: Vec<OnceLock<Facts>>,
    spots: Vec<(usize, Spot)>,
    shares: Vec<Share>,
    /// Per column the spots.
    columns: Vec<Vec<usize>>,
}

/// A segment that works, and its surroundings.
#[derive(Clone, Debug)]
pub struct Tile {
    pub shape: Shape,
    pub load: usize,
    pub pulls: usize,
    pub pistons: Vec<Placed>,
    /// So many of them, one after the other, are of one column each.
    pub groups: Vec<usize>,
    pub steps: Vec<Copy>,
}

/// What is known by now while the pistons of a shape get their places.
#[derive(Clone)]
struct State {
    placed: Vec<Placed>,
    /// Which of them are of one column: how many each.
    groups: Vec<usize>,
    steps: Vec<Copy>,
    copies: Vec<Copy>,
    left: u64,
    pulls: usize,
}

impl Tiler {
    /// For segments that move at these ticks. Copies begin any number of ticks later, or an even one where all moves are at even ticks. `turns`: 1 for copies that are not turned, 8 for all turns and mirrors.
    pub fn new(own: &Track, turns: u8, over: Reach, without: Without) -> Result<Self, String> {
        let (cycle, moves) = (own.c as usize, own.made(own.c));
        let beat = if cycle % 2 == 0 && own.moves.iter().all(|t| t % 2 == 0) { 2 } else { 1 };
        let (c, lags) = (own.c, cycle / beat);
        if cycle > 64 { return Err("the cycle can be up to 64".into()); }
        let word = |lag: usize| Track::new(c, own.moves.iter().map(|t| (t + beat * lag) % cycle).collect());
        let plan = Plan::new(&Timing::free((0..lags).map(word).collect(), without, |_, _| true))?;
        let group = plan.groups.iter().find(|g| g.victim == 0).ok_or("nothing moves it")?;
        // Other copies, the ones that bring pistons, and the victim.
        let mut world = World::new(c, (0..lags).chain(0..lags).chain([0]).map(word).collect());
        let (mut spots, mut columns, mut shares, mut kinds) = (vec![], vec![], vec![], HashMap::new());
        let mut numbers: HashMap<Vec<usize>, usize> = HashMap::new();
        for share in group.shares.iter().filter(|s| s.shoves.is_empty()) {
            let mut by: HashMap<usize, Vec<usize>> = HashMap::new();
            for &s in &share.spots { by.entry(plan.world.pistons[s].column).or_default().push(s); }
            for (_, some) in by {
                let column = *numbers.entry(some.clone()).or_insert_with(|| {
                    columns.push(some.iter().map(|&s| {
                        let q = &plan.world.pistons[s];
                        let kind = *kinds.entry(format!("{q:?}")).or_insert_with(|| {
                            let name = |s: usize| Some(if s == 0 { 2 * lags } else { lags + s });
                            let mut q = Piston { victim: 2 * lags, ..q.clone() };
                            q.roles.iter_mut().flat_map(|r| Arc::make_mut(&mut r.carry)).for_each(|c: &mut Carry| *c = c.renamed(name));
                            world.pistons.push(q);
                            world.pistons.len() - 1
                        });
                        spots.push((kind, plan.spots[s].clone()));
                        spots.len() - 1
                    }).collect());
                    columns.len() - 1
                });
                shares.push(Share { moves: share.moves.word(0), pulls: if plan.world.pistons[some[0]].sticky { share.moves.count() } else { 0 }, pistons: share.pistons, column });
            }
        }
        let beat = beat as i32;
        let back = (0..lags as i32).map(|lag| world.segments[0].made(-beat * lag)).collect();
        let mut blocks = vec![0; KINDS * KINDS * 2 * lags * 2];
        for other in [false, true] {
            let mut pairs = World::new(c, [0].into_iter().chain(0..lags).map(word).collect());
            pairs.slime[1..].fill(!other);
            for (a, b, side, lag) in (0..KINDS).flat_map(|a| (0..KINDS).flat_map(move |b| [false, true].into_iter().flat_map(move |s| (0..lags).map(move |l| (a, b, s, l))))) {
                let mut bad = [0];
                pairs.clash(atom(a, 0), atom(b, lag + 1), side, &mut bad);
                blocks[(((a * KINDS + b) * 2 + usize::from(side)) * lags + lag) * 2 + usize::from(other)] = bad[0];
            }
        }
        let facts = world.pistons.iter().map(|_| OnceLock::new()).collect();
        Ok(Tiler { over, pusher: None, c, moves, lags, beat, turns, back, reach: world.reach(), blocks, world, facts, spots, shares, columns })
    }

    /// How many kinds of pistons, spots and shares there are.
    pub fn size(&self) -> (usize, usize, usize) {
        (self.world.pistons.len(), self.spots.len(), self.shares.len())
    }

    /// First b, then a.
    fn after(&self, a: Copy, b: Copy) -> Copy {
        let (lag, x) = (a.lag + b.lag, a.x + b.x);
        let (lag, x) = if lag < self.lags { (lag, x) } else { (lag - self.lags, x - self.moves) };
        Copy { turn: both(a.turn, b.turn), to: add(a.to, turned(a.turn, b.to)), x, lag, other: a.other != b.other }
    }

    fn undo(&self, a: Copy) -> Copy {
        let turn = (0..8).find(|&t| both(t, a.turn) == 0).expect("a group");
        let to = turned(turn, a.to);
        let (lag, x) = if a.lag == 0 { (0, -a.x) } else { (self.lags - a.lag, self.moves - a.x) };
        Copy { turn, to: (-to.0, -to.1), x, lag, other: a.other }
    }

    fn bit(d: i32) -> u64 {
        1 << (d + middle(1))
    }

    fn facts(&self, kind: usize) -> &Facts {
        self.facts[kind].get_or_init(|| {
            let (w, q, reach) = (&self.world, &self.world.pistons[kind], self.reach);
            let mut clash = vec![];
            for (k, side, who) in (0..KINDS).flat_map(|k| [false, true].into_iter().flat_map(move |s| (0..=2 * self.lags).map(move |w| (k, s, w)))) {
                let mut bad = [0];
                w.clash(Atom::Piston(kind), atom(k, who), side, &mut bad);
                clash.push(bad[0]);
            }
            let shots: Vec<_> = q.roles.iter().flat_map(|r| r.shots.iter().map(move |s| (r, *s))).collect();
            let (mut power, mut carry) = (vec![], vec![]);
            for (lag, k, side, d) in (0..self.lags).flat_map(|l| (2..KINDS).flat_map(move |k| [false, true].into_iter().flat_map(move |s| (-reach..=reach).map(move |d| (l, k, s, d))))) {
                power.push(shots.iter().enumerate().filter(|(_, (r, shot))| w.fires_for(*shot, atom(k, lag), q, r, side, d)).map(|s| 1 << s.0).sum());
            }
            for (r, lag, k, side, d) in q.roles.iter().flat_map(|r| (0..self.lags).flat_map(move |l| (0..2).flat_map(move |k| [false, true].into_iter().flat_map(move |s| (-reach..=reach).map(move |d| (r, l, k, s, d)))))) {
                carry.push(w.carried(atom(k, lag), r, side, d).word(0));
            }
            Facts { clash, power, carry, shots: (1 << shots.len()) - 1 }
        })
    }

    fn spot(&self, lag: usize, k: usize, side: bool, d: i32) -> usize {
        ((lag * k + usize::from(side)) * (2 * self.reach as usize + 1)) + (d + self.reach) as usize
    }

    /// The ticks at which these blocks of a copy carry the piston, per role.
    fn carried(&self, atoms: &[(usize, Lane, i32)], p: &Placed, by: Copy) -> Vec<u64> {
        let (facts, roles, wide) = (self.facts(p.kind), self.world.pistons[p.kind].roles.len(), 2 * self.reach as usize + 1);
        let mut out = vec![0; roles];
        for &(k, lane, x) in atoms.iter().filter(|a| a.0 < 2) {
            let (lane, d) = (add(by.to, turned(by.turn, lane)), x + by.x + self.back[by.lag] - p.x);
            let apart = (lane.0 - p.lane.0).abs() + (lane.1 - p.lane.1).abs();
            if apart < 2 && d.abs() <= self.reach {
                let at = ((by.lag * 2 + k) * 2 + apart as usize) * wide + (d + self.reach) as usize;
                for (r, out) in out.iter_mut().enumerate() { *out |= facts.carry[r * self.lags * 4 * wide + at]; }
            }
        }
        out
    }

    /// The shots that these blocks of a copy power.
    fn powered(&self, atoms: &[(usize, Lane, i32)], p: &Placed, by: Copy) -> u64 {
        let (facts, mut out) = (self.facts(p.kind), 0);
        for &(k, lane, x) in atoms.iter().filter(|a| a.0 > 1) {
            let (lane, d) = (add(by.to, turned(by.turn, lane)), x + by.x + self.back[by.lag] - p.x);
            let apart = (lane.0 - p.lane.0).abs() + (lane.1 - p.lane.1).abs();
            if apart < 2 && d.abs() <= self.reach {
                out |= facts.power[self.spot(by.lag * (KINDS - 2) + k - 2, 2, apart == 1, d)];
            }
        }
        out
    }

    /// Do blocks of a copy get in the way of the piston?
    fn hits(&self, atoms: &[(usize, Lane, i32)], p: &Placed, by: Copy) -> bool {
        let facts = self.facts(p.kind);
        let who = if by == HERE { 2 * self.lags } else if p.bringers().any(|b| b == by) { self.lags + by.lag } else { by.lag };
        atoms.iter().any(|&(k, lane, x)| {
            let (lane, d) = (add(by.to, turned(by.turn, lane)), x + by.x + self.back[by.lag] - p.x);
            let apart = (lane.0 - p.lane.0).abs() + (lane.1 - p.lane.1).abs();
            apart < 2 && d.abs() <= self.reach && facts.clash[(k * 2 + apart as usize) * (2 * self.lags + 1) + who] & Self::bit(d) != 0
        })
    }
}

/// The search for one shape.
struct Search<'a> {
    tiler: &'a Tiler,
    shape: &'a Shape,
    atoms: Vec<(usize, Lane, i32)>,
    /// The push limit. It may go down while the search goes on.
    most: &'a dyn Fn() -> usize,
    /// Which numbers of pulls are still wanted.
    want: &'a dyn Fn(usize) -> bool,
    found: &'a mut dyn FnMut(Tile),
    apart: Fast<bool>,
    /// Could it go on like that, if this were the only step?
    alone: Fast<bool>,
    pairs: &'a mut Pairs,
    /// Per column: all places for its pistons.
    places: Vec<Option<std::rc::Rc<Vec<Placed>>>>,
    /// The moves, the one that is the hardest to make first, and how many pistons some moves take at least.
    order: Vec<u64>,
    fewest: HashMap<u64, usize>,
    wide: i32,
    long: i32,
}

impl Search<'_> {
    /// Does a copy get in the way of the first one?
    fn blocked(&mut self, by: Copy) -> bool {
        if by == HERE { return false; }
        if let Some(&known) = self.apart.get(&by.key()) { return known; }
        let t = self.tiler;
        let bad = self.atoms.iter().any(|&(b, lane, x)| {
            let (lane, x) = (add(by.to, turned(by.turn, lane)), x + by.x + t.back[by.lag]);
            self.atoms.iter().any(|&(a, l, y)| {
                let (apart, d) = ((lane.0 - l.0).abs() + (lane.1 - l.1).abs(), x - y);
                apart < 2 && d.abs() <= t.reach && t.blocks[(((a * KINDS + b) * 2 + apart as usize) * t.lags + by.lag) * 2 + usize::from(by.other)] & Tiler::bit(d) != 0
            })
        });
        self.apart.insert(by.key(), bad);
        bad
    }

    /// Piston q of a copy and piston p of the first one. `one`: both are of one column.
    fn collide(&mut self, p: &Placed, q: &Placed, by: Copy, one: bool) -> bool {
        let t = self.tiler;
        if add(by.to, turned(by.turn, q.lane)) != p.lane { return false; }
        let (moved, first) = t.later(q.kind, by.lag);
        let d = q.x + by.x + first - p.x;
        if d.abs() > t.reach { return false; }
        let bad = *self.pairs.0.entry((p.kind as u64) << 32 | (q.kind as u64) << 8 | (by.lag as u64) << 1 | u64::from(one)).or_insert_with(|| {
            let mut world = World::new(t.c, t.world.segments.clone());
            world.pistons = vec![Piston { column: 0, ..t.world.pistons[p.kind].clone() }, Piston { column: usize::from(!one), ..moved }];
            let mut bad = [0];
            world.clash(Atom::Piston(0), Atom::Piston(1), false, &mut bad);
            bad[0]
        });
        bad & Tiler::bit(d) != 0
    }

    fn goes_on(&mut self, by: Copy) -> bool {
        if let Some(&known) = self.alone.get(&by.key()) { return known; }
        let goes = self.spread(&[by], 1).is_some();
        self.alone.insert(by.key(), goes);
        goes
    }

    /// Everything that these steps lead to and that is not too far away, unless copies get in each other's way.
    fn spread(&mut self, steps: &[Copy], more: i32) -> Option<Vec<Copy>> {
        let t = self.tiler;
        let far = |c: &Copy| c.to.0.abs().max(c.to.1.abs());
        let (side, along) = (self.wide + more * steps.iter().map(far).max().unwrap_or(0), self.long + more * steps.iter().map(|c| c.x.abs()).max().unwrap_or(0));
        let ways: Vec<Copy> = steps.iter().flat_map(|&s| [s, t.undo(s)]).collect();
        let mut seen: HashSet<u64, BuildHasherDefault<Quick>> = HashSet::default();
        seen.insert(HERE.key());
        // The first copy that is not turned: how far it is on the average, times `lags`.
        let mut line: Option<[i32; 3]> = None;
        let (mut out, mut next) = (vec![HERE], 0);
        while next < out.len() {
            for &way in &ways {
                let new = t.after(out[next], way);
                if far(&new) > side || new.x.abs() > along || !seen.insert(new.key()) { continue; }
                if new.turn == 0 {
                    let way = [new.to.0 * t.lags as i32, new.to.1 * t.lags as i32, new.x * t.lags as i32 - t.moves * new.lag as i32];
                    let bends = match line {
                        Some([y, z, x]) => way[0] * z != way[1] * y || way[0] * x != way[2] * y || way[1] * x != way[2] * z,
                        None => { line = Some(way); false }
                    };
                    if match t.over { Reach::Ring => true, Reach::Tube => bends, Reach::Wall => new.to == (0, 0), _ => false } { return None; }
                }
                if far(&new) <= self.wide && new.x.abs() <= self.long && self.blocked(new) { return None; }
                out.push(new);
            }
            next += 1;
        }
        out.retain(|c| far(c) <= self.wide && c.x.abs() <= self.long);
        Some(out)
    }

    /// Do its pistons get in the way of anything?
    fn clear(&mut self, state: &State) -> bool {
        let column = |i: usize| { let mut k = i; state.groups.iter().position(|&n| if k < n { true } else { k -= n; false }) };
        for (i, p) in state.placed.iter().enumerate() {
            if state.copies.iter().any(|&by| self.tiler.hits(&self.atoms, p, by)) { return false; }
            for &by in &state.copies {
                for (j, q) in state.placed.iter().enumerate() {
                    if (by != HERE || j > i) && self.collide(p, q, by, by == HERE && column(i) == column(j)) { return false; }
                }
            }
        }
        true
    }

    /// How heavy it is at least, with the pistons that are there by now, `rest` more of the last column and `more` others. `sure`: exactly.
    fn load(&self, state: &State, (rest, more): (usize, usize), sure: bool) -> usize {
        let t = self.tiler;
        // Some copy has to take a piston along at each of its moves. So that is what all copies together have to carry, and all do the same.
        let (mut total, mut from, mut rides) = (vec![0; t.c as usize], 0, (rest + more) * t.moves as usize);
        for (g, &n) in state.groups.iter().enumerate() {
            let pistons = &state.placed[from..from + n];
            from += n;
            let mut known = 0;
            let mut some: Vec<Copy> = if sure { state.copies.clone() } else { [HERE].into_iter().chain(pistons.iter().flat_map(Placed::bringers)).collect() };
            some.sort_unstable();
            some.dedup();
            for by in some {
                let mut riders = Riders::new(1, t.c as usize);
                riders.column(pistons.iter().map(|p| t.world.pistons[p.kind].firings().count()).max().unwrap_or(0), n, 0);
                for (i, p) in pistons.iter().enumerate() {
                    let ticks = t.carried(&self.atoms, p, by);
                    let mut r = 0;
                    for (j, roles) in t.world.pistons[p.kind].firings().enumerate() {
                        for _ in roles { riders.add(i, j, 0, 0, ticks[r]); r += 1; }
                    }
                }
                riders.done();
                for (k, n) in riders.most().into_iter().enumerate() {
                    total[(k as i32 - t.beat * by.lag as i32).rem_euclid(t.c) as usize] += n as usize;
                    known += n as usize;
                }
            }
            // What a column carries at most says little before all of it is there: the others take turns with these.
            let all = rest == 0 || g + 1 < state.groups.len();
            rides += if all { known } else { 0 }.max(n * t.moves as usize);
        }
        let share = if t.over == Reach::Alone { 0 } else { rides.div_ceil(t.moves as usize) };
        self.shape.0.len() + total.into_iter().max().unwrap_or(0).max(share)
    }

    /// Looks where pistons can go at all. Then it is clear which moves are the hardest to make, and which shapes are of no use.
    fn start(&mut self) -> bool {
        let t = self.tiler;
        let room: Vec<usize> = t.shares.iter().map(|share| self.places(share.column).len()).collect();
        let count = |tick: u64| t.shares.iter().zip(&room).filter(|(share, _)| share.moves & tick != 0).map(|one| one.1).sum::<usize>();
        let moves = t.world.segments[0].moves.word(0);
        let mut ticks: Vec<(usize, u64)> = (0..t.c).map(|k| 1 << k).filter(|tick| moves & tick != 0).map(|tick| (count(tick), tick)).collect();
        ticks.sort_unstable();
        self.order = ticks.iter().map(|one| one.1).collect();
        ticks[0].0 > 0 && self.fewest(moves) < usize::MAX
    }

    /// How many pistons it takes at least to make these moves.
    fn fewest(&mut self, left: u64) -> usize {
        if left == 0 { return 0; }
        if let Some(&known) = self.fewest.get(&left) { return known; }
        let (t, first) = (self.tiler, left.isolate_lowest_one());
        let best = t.shares.iter().filter(|share| share.moves & first != 0 && share.moves & !left == 0).filter_map(|share| {
            let some = self.places[share.column].as_ref().is_some_and(|places| !places.is_empty());
            (if some { self.fewest(left & !share.moves) } else { usize::MAX }).checked_add(share.pistons)
        }).min().unwrap_or(usize::MAX);
        self.fewest.insert(left, best);
        best
    }

    /// All ways to have a piston of this column somewhere, each with a copy that brings it.
    fn places(&mut self, column: usize) -> std::rc::Rc<Vec<Placed>> {
        if let Some(known) = &self.places[column] { return known.clone(); }
        let (t, mut out) = (self.tiler, HashSet::<Placed>::new());
        let shape = self.shape;
        let cells = &shape.0;
        for &(kind, ref spot) in t.columns[column].iter().map(|&s| &t.spots[s]) {
            for &(lane, x, _) in cells {
                // Redstone blocks or glass, and then the glue.
                if !(0..=spot.plate).all(|k| self.shape.at(lane, x + k).is_some_and(|b| (b == Kind::Glue) == (k == spot.plate))) { continue; }
                let here = Placed { kind, lane, x: x - spot.contact, by: HERE, more: [None; 2] };
                if t.hits(&self.atoms, &here, HERE) { continue; }
                let lanes = |side: bool| if side { SIDES.iter().map(|&s| add(lane, s)).collect() } else { vec![lane] };
                for cover in spot.covers.iter() {
                    let there = |n: &super::plan::Near, by: Copy| lanes(n.side).into_iter().any(|l| cells.iter().any(|&(cl, cx, k)| {
                        (k == Kind::Glue || n.behind()) && add(by.to, turned(by.turn, cl)) == l && cx + by.x + t.back[by.lag] == here.x + n.dx
                    }));
                    let (own, its): (Vec<_>, Vec<_>) = cover.iter().partition(|n| n.segment == 0);
                    if !own.iter().all(|n| there(n, HERE)) { continue; }
                    if t.over == Reach::Alone { out.insert(here); continue; }
                    // The one that brings it comes first.
                    let mut lags: Vec<usize> = its.iter().map(|n| n.segment).collect();
                    lags.sort_unstable_by_key(|&lag| (lag != spot.source, lag));
                    lags.dedup();
                    if lags.is_empty() || lags.len() > 3 { continue; }
                    // No copy may be in the way of the first one, and no two of them in each other's: most are, so that comes before they are put together.
                    let sets = lags.iter().fold(vec![vec![]], |sets: Vec<Vec<Copy>>, &lag| {
                        if sets.is_empty() { return sets; }
                        let own: Vec<_> = its.iter().filter(|n| n.segment == lag).collect();
                        let mut ways = vec![];
                        for (to, turn, &(cl, cx, _)) in lanes(own[0].side).into_iter().flat_map(|to| (0..t.turns).flat_map(move |turn| cells.iter().map(move |cell| (to, turn, cell)))) {
                            let from = turned(turn, cl);
                            let place = Copy { turn, to: (to.0 - from.0, to.1 - from.1), x: here.x + own[0].dx - cx - t.back[lag], lag, other: false };
                            if own.iter().all(|n| there(n, place)) { ways.extend([true, false].iter().filter(|&&other| other || spot.same).map(|&other| Copy { other, ..place })); }
                        }
                        ways.retain(|&by| !self.blocked(by) && !self.blocked(t.undo(by)) && self.goes_on(by));
                        let mut out = vec![];
                        for (set, &way) in sets.iter().flat_map(|set| ways.iter().map(move |way| (set, way))) {
                            if set.iter().all(|&one| !self.blocked(t.after(t.undo(one), way)) && !self.blocked(t.after(t.undo(way), one))) { out.push([&set[..], &[way]].concat()); }
                        }
                        out
                    });
                    out.extend(sets.iter().map(|set| Placed { by: set[0], more: [set.get(1).copied(), set.get(2).copied()], ..here }));
                }
            }
        }
        let mut good = vec![];
        for p in out {
            if t.over == Reach::Alone { good.push(p); continue; }
            if !t.world.pistons[p.kind].sticky && t.pusher.is_some_and(|x| x != p.by.x) { continue; }
            if p.bringers().any(|by| {
                let back = t.undo(by);
                t.hits(&self.atoms, &p, by) || t.hits(&self.atoms, &p, back) || self.collide(&p, &p, by, false)
            }) { continue; }
            good.push(p);
        }
        good.sort_unstable_by_key(|p| (p.lane, p.x, p.kind, p.by, p.more));
        let good = std::rc::Rc::new(good);
        self.places[column] = Some(good.clone());
        good
    }

    fn go(&mut self, state: &State) {
        let t = self.tiler;
        if state.left == 0 {
            if (self.want)(state.pulls) { self.finish(state, 0); }
            return;
        }
        let first = *self.order.iter().find(|&&tick| state.left & tick != 0).expect("some are left");
        for share in &t.shares {
            let rest = state.left & !share.moves;
            if share.moves & first == 0 || share.moves & !state.left != 0 { continue; }
            let pulls = state.pulls + share.pulls;
            if !(pulls..=pulls + rest.count_ones() as usize).any(|p| (self.want)(p)) { continue; }
            let places = self.places(share.column);
            if places.is_empty() { continue; }
            self.pick(state, share, &places, 0, share.pistons, &State { left: rest, pulls, groups: [&state.groups[..], &[share.pistons]].concat(), ..state.clone() });
        }
    }

    /// Chooses places for `n` more pistons of a share, from the one with this number on.
    fn pick(&mut self, before: &State, share: &Share, places: &[Placed], from: usize, n: usize, state: &State) {
        let t = self.tiler;
        if n == 0 { return self.go(state); }
        let more = self.fewest(state.left);
        if more == usize::MAX { return; }
        for (i, &p) in places.iter().enumerate().skip(from) {
            if state.placed.iter().any(|q| (q.lane, q.x) == (p.lane, p.x) && share.pistons > 1) { continue; }
            // What is quick to see, first.
            let ways = || state.steps.iter().flat_map(|&s| [s, t.undo(s)]);
            if ways().any(|s| p.bringers().any(|by| self.blocked(t.after(s, by)) || self.blocked(t.after(by, s)))) { continue; }
            if ways().any(|s| t.hits(&self.atoms, &p, s)) || state.placed.iter().any(|q| p.bringers().any(|by| t.hits(&self.atoms, q, by))) { continue; }
            let mut next = state.clone();
            next.placed.push(p);
            let mut light = next.clone();
            light.groups[before.groups.len()] = share.pistons - n + 1;
            if self.load(&light, (n - 1, more), false) > (self.most)() { continue; }
            let new: Vec<Copy> = p.bringers().filter(|by| !next.copies.contains(by)).collect();
            if !new.is_empty() {
                next.steps.extend(new);
                let Some(copies) = self.spread(&next.steps, 1) else { continue };
                next.copies = copies;
            }
            if self.clear(&next) { self.pick(before, share, places, i + 1, n - 1, &next); }
        }
    }

    /// All pistons are there. The ones that no copy powers need another step, to a copy that does.
    fn finish(&mut self, state: &State, from: usize) {
        let t = self.tiler;
        for (i, p) in state.placed.iter().enumerate().skip(from) {
            let on = state.copies.iter().fold(0, |on, &by| on | t.powered(&self.atoms, p, by));
            if on == t.facts(p.kind).shots || t.over == Reach::Alone { continue; }
            let mut tried = HashSet::new();
            for (k, cl, cx) in self.atoms.clone().into_iter().filter(|a| a.0 > 1) {
                for (lag, side) in (0..t.lags).flat_map(|l| [(l, false), (l, true)]) {
                    let ds: Vec<i32> = (-t.reach..=t.reach).filter(|&d| t.facts(p.kind).power[t.spot(lag * (KINDS - 2) + k - 2, 2, side, d)] & !on != 0).collect();
                    for (d, to) in ds.into_iter().flat_map(|d| if side { SIDES.iter().map(|&s| (d, add(p.lane, s))).collect() } else { vec![(d, p.lane)] }) {
                        for (turn, other) in (0..t.turns).flat_map(|turn| [(turn, false), (turn, true)]) {
                            let l = turned(turn, cl);
                            let by = Copy { turn, to: (to.0 - l.0, to.1 - l.1), x: p.x + d - cx - t.back[lag], lag, other };
                            if by == HERE || !tried.insert(by) || self.blocked(by) || t.hits(&self.atoms, p, by) { continue; }
                            let mut next = state.clone();
                            next.steps.push(by);
                            let Some(copies) = self.spread(&next.steps, 1) else { continue };
                            next.copies = copies;
                            if self.clear(&next) { self.finish(&next, i); }
                            if !(self.want)(state.pulls) { return; }
                        }
                    }
                }
            }
            return;
        }
        // Once more, with a look further around.
        let Some(copies) = self.spread(&state.steps, 4) else { return };
        let sure = State { copies, ..state.clone() };
        let load = self.load(&sure, (0, 0), true);
        if load <= (self.most)() && self.clear(&sure) {
            (self.found)(Tile { shape: self.shape.clone(), load, pulls: state.pulls, pistons: sure.placed, groups: sure.groups, steps: sure.steps });
        }
    }
}

impl Tiler {
    /// All tiles of this shape that need no more than this push limit, for the numbers of pulls that are wanted. `pairs`: what is known about two pistons.
    pub fn tiles(&self, shape: &Shape, most: &dyn Fn() -> usize, want: &dyn Fn(usize) -> bool, found: &mut dyn FnMut(Tile), pairs: &mut Pairs) {
        let wide = 2 * shape.0.iter().map(|c| c.0.0.abs().max(c.0.1.abs())).max().unwrap_or(0) + 1;
        let long = shape.0.iter().map(|c| c.1).max().unwrap_or(0) + self.reach + self.moves;
        let mut search = Search { tiler: self, shape, atoms: shape.atoms(), most, want, found, apart: Fast::default(), alone: Fast::default(), pairs, places: vec![None; self.columns.len()], order: vec![], fewest: HashMap::new(), wide, long };
        if !search.start() { return; }
        search.go(&State { placed: vec![], groups: vec![], steps: vec![], copies: vec![HERE], left: self.world.segments[0].moves.word(0), pulls: 0 });
    }

    /// A piece of the endless flyer: the copies that at most so many steps lead to, the first one is number 0, with every piston that one of them brings to another one.
    pub fn piece(&self, tile: &Tile, steps: usize) -> Layout {
        let ways: Vec<Copy> = tile.steps.iter().flat_map(|&s| [s, self.undo(s)]).collect();
        let (mut copies, mut last) = (vec![HERE], 0);
        for _ in 0..steps {
            let new: Vec<Copy> = copies[last..].iter().flat_map(|&c| ways.iter().map(move |&w| self.after(c, w))).collect();
            last = copies.len();
            for c in new { if !copies.contains(&c) { copies.push(c); } }
        }
        let mut world = World::new(self.c, copies.iter().map(|c| self.world.segments[c.lag].clone()).collect());
        world.slime = copies.iter().map(|c| !c.other).collect();
        let cells = copies.iter().enumerate().flat_map(|(segment, &by)| tile.shape.0.iter().map(move |&(lane, x, kind)| {
            let (lane, x) = (add(by.to, turned(by.turn, lane)), x + by.x + self.back[by.lag]);
            Cell { segment, kind: kind.turned(by.turn), lane, x }
        })).collect();
        let (mut pistons, mut column) = (vec![], 0);
        for (i, &by) in copies.iter().enumerate() {
            let mut from = 0;
            for &n in &tile.groups {
                column += 1;
                for p in &tile.pistons[from..from + n] {
                    // Its segments by their numbers here. The bringers have different start times.
                    let Some(names) = p.bringers().map(|b| Some((self.lags + b.lag, copies.iter().position(|&c| c == self.after(by, b))?))).collect::<Option<HashMap<_, _>>>() else { continue };
                    let (mut q, first) = self.later(p.kind, by.lag);
                    (q.victim, q.column) = (i, column);
                    q.roles.iter_mut().flat_map(|r| Arc::make_mut(&mut r.carry)).for_each(|c| *c = c.renamed(|s| if s == 2 * self.lags { Some(i) } else { names.get(&s).copied() }));
                    world.pistons.push(q);
                    pistons.push((add(by.to, turned(by.turn, p.lane)), p.x + by.x + first));
                }
                from += n;
            }
        }
        let mut layout = Layout { world, cells, pistons, counted: None };
        layout.carriers();
        layout
    }

    /// A piston that does everything `lag` steps of time later, and how much further it is at tick 0.
    fn later(&self, kind: usize, lag: usize) -> (Piston, i32) {
        if lag == 0 { return (self.world.pistons[kind].clone(), 0); }
        let (q, first) = self.world.pistons[kind].later(self.c, self.c - self.beat * lag as i32);
        (q, first - self.moves)
    }
}

impl Kind {
    /// The same block when all is turned.
    fn turned(self, turn: u8) -> Kind {
        let facing = |d: u8| {
            let (lane, x) = step((0, 0), 0, d);
            (0..6).find(|&e| step((0, 0), 0, e) == (turned(turn, lane), x)).expect("a direction")
        };
        match self {
            Kind::Rod(d) => Kind::Rod(facing(d)),
            Kind::Observer(d) => Kind::Observer(facing(d)),
            kind => kind,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The checks of the constructor know nothing about tiles: they look at a piece of it, and there nothing may be wrong with the segment in the middle.
    #[test]
    fn the_middle_of_a_piece_works() {
        for (moves, cycle, blocks, most, turns) in [(2, 8, 2, 4, 1), (2, 8, 3, 5, 8), (3, 10, 4, 7, 1)] {
            let tiler = Tiler::new(&Track::new(cycle, (0..moves).map(|k| 2 * k).collect()), turns, Reach::Space, Without::default()).unwrap();
            let mut found = vec![];
            for shape in Shape::all(blocks, false, false) { tiler.tiles(&shape, &|| most, &|_| true, &mut |tile| found.push(tile), &mut Pairs::default()); }
            assert!(!found.is_empty());
            for tile in found.iter().step_by(1 + found.len() / 20) {
                let layout = tiler.piece(tile, 4);
                let n = tile.pistons.len();
                let wrong: Vec<_> = layout.problems().into_iter().filter(|p| {
                    p.contains("(0)") || p.contains("(0,") && !p.contains(" (0,") || p.contains("segment 0 ") || (0..n).any(|q| p.contains(&format!("piston {q} ")) || p.contains(&format!("Piston({q})")))
                }).collect();
                assert_eq!(wrong, Vec::<String>::new(), "{tile:?}");
                assert_eq!(layout.loads()[0], tile.load, "{tile:?}");
            }
        }
    }
}
