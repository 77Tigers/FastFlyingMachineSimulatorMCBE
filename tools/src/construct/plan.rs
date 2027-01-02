//! The kinds of pistons that can carry out a timing. A move of it (Y moves at tick t, by a piston that X brought) becomes one or more `Spot`s:
//! a piston with exact blocks around it, see `column`. A timing that cannot be built gives no spots.
use super::bits::Bits;
use super::layout::Kind;
use super::physics::{Atom, Carry, Link, On, Piston, Role, Track, World};
use super::team::Racers;
use super::timing::{Timing, Without};
use super::{column, side_by_side};
use crate::default_jobs;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::hash::Hash;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock, RwLock};

/// A block of a segment, seen from the piston: in a lane beside it or in its own, `dx` further (at tick 0).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Near {
    pub segment: usize,
    pub side: bool,
    pub dx: i32,
}

impl Near {
    /// Is it behind the piston? There any block pushes it along, not only glue.
    pub fn behind(&self) -> bool {
        !self.side && self.dx < 0
    }
}

/// Power for a piston from beside it: from a redstone block, through a block that a lightning rod or an observer faces, or
/// from an observer that faces the piston.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Feed {
    pub on: On,
    pub direct: bool,
    /// What it goes through: glue, smooth stone or glazed terracotta.
    pub through: Option<Kind>,
    pub near: Near,
    /// That is not glue of the segment that has the power: which of `World::relays` it is.
    pub relay: Option<usize>,
}

impl Feed {
    /// How much further than the piston it is when that fires: beside it, behind it, or (an observer) facing it.
    pub fn gap(&self, face: i32) -> i32 {
        if self.near.side || self.direct { 0 } else { -face }
    }
    /// The block that it goes through.
    pub fn passer(&self) -> Option<Atom> {
        self.through.map(|kind| passer(kind, self.near.segment))
    }
    pub fn atom(&self) -> Atom {
        if let Some(r) = self.relay { Atom::Through(r) } else if self.direct { Atom::Point(self.near.segment, self.on) } else { Atom::Power(self.near.segment, self.on) }
    }
}

/// A block of this kind that passes power on.
pub fn passer(kind: Kind, segment: usize) -> Atom {
    match kind {
        Kind::Glue => Atom::Glue(segment),
        Kind::Terracotta => Atom::Slick(segment),
        _ => Atom::Solid(segment),
    }
}

/// A piston with everything it needs. `World::pistons` has the piston of every spot, with the same number.
#[derive(Clone, Debug)]
pub struct Spot {
    /// The segment that brings the piston.
    pub source: usize,
    /// The block of the victim that it pushes or pulls, in its own lane.
    pub contact: i32,
    /// Redstone blocks or glass from there on, before the glue that they push: the piston does not stick to its victim then.
    pub plate: i32,
    /// Sets of glue that carry it; one set is enough. Behind it any other block of that segment will do. Large graphs have millions of sets, and most spots the
    /// same ones as others: those share them.
    pub covers: Arc<Vec<Vec<Near>>>,
    /// Without any it is no piston: a block of the source pushes the victim itself.
    pub feeds: Arc<Vec<Feed>>,
    /// Which of `Plan::shared` can power it as well, and where.
    pub shared: Vec<(usize, Near)>,
    /// Also works if both segments are of the same material.
    pub same: bool,
    /// The same for spots that only differ in the numbers of their segments.
    pub kind: usize,
}


impl Spot {
    /// How many blocks it takes at least to hold the piston, with those between it and the glue that it pushes.
    pub fn blocks(&self) -> usize {
        self.covers.iter().map(Vec::len).min().unwrap_or(0) + self.plate as usize
    }

    /// The same on a clock that starts t ticks later, and its piston, between these segments.
    fn later(&self, piston: &Piston, words: &[Track], t: i32) -> (Self, Piston) {
        let made = |s: usize| words[s].made(t);
        // A block of the source in the place of a piston goes along with that.
        let (piston, first) = if piston.roles.is_empty() { (piston.clone(), made(self.source)) } else { piston.later(words[0].c, t) };
        let near = |n: &Near| Near { dx: n.dx + made(n.segment) - first, ..*n };
        let spot = Spot {
            contact: self.contact + made(piston.victim) - first,
            covers: Arc::new(self.covers.iter().map(|cover| cover.iter().map(near).collect()).collect()),
            feeds: Arc::new(self.feeds.iter().map(|feed| Feed { near: near(&feed.near), ..*feed }).collect()),
            ..self.clone()
        };
        (spot, piston)
    }

    /// The same with new numbers for the segments. Power and glue that can come from several segments now do. `number`: of a link in the new plan.
    fn renamed(&self, names: &[Vec<usize>], kind: usize, old: &[Link], number: &mut impl FnMut(Link) -> usize) -> Self {
        let all = |n: &Near| names[n.segment].iter().map(|&segment| Near { segment, ..*n }).collect::<Vec<_>>();
        let sets = |cover: &Vec<Near>| cover.iter().fold(vec![vec![]], |sets: Vec<Vec<Near>>, n| {
            sets.iter().flat_map(|set| all(n).into_iter().map(move |n| [&set[..], &[n]].concat())).collect()
        });
        Spot {
            source: names[self.source][0],
            covers: Arc::new(self.covers.iter().flat_map(sets).collect()),
            feeds: Arc::new(self.feeds.iter().flat_map(|f| match f.relay.map(|r| old[r]) {
                None => all(&f.near).into_iter().map(|near| Feed { near, ..*f }).collect::<Vec<_>>(),
                Some(link) => names[link.from].iter().flat_map(|&from| {
                    // Where it goes through a block of the same segment it still does.
                    names[link.to].iter().map(move |&to| (from, to)).filter(move |(from, to)| link.from != link.to || from == to)
                }).map(|(from, to)| {
                    Feed { near: Near { segment: to, ..f.near }, relay: Some(number(Link { from, to, ..link })), ..*f }
                }).collect(),
            }).collect()),
            shared: vec![],
            kind,
            ..*self
        }
    }
}

/// The long lists of spots and their pistons, each once: thousands of spots have the same ones.
#[derive(Default)]
struct Lists {
    covers: HashSet<Arc<Vec<Vec<Near>>>>,
    feeds: HashSet<Arc<Vec<Feed>>>,
    carry: HashSet<Arc<Vec<Carry>>>,
}

impl Lists {
    /// Lets these share theirs with the ones before.
    fn share(&mut self, spot: &mut Spot, piston: &mut Piston) {
        fn once<T: Eq + Hash>(known: &mut HashSet<Arc<T>>, list: &mut Arc<T>) {
            if let Some(same) = known.get(list) { *list = Arc::clone(same); } else { known.insert(Arc::clone(list)); }
        }
        once(&mut self.covers, &mut spot.covers);
        once(&mut self.feeds, &mut spot.feeds);
        for role in &mut piston.roles { once(&mut self.carry, &mut role.carry); }
    }
}

/// Some moves of a segment for one piston, or for a column of pistons that fire in random order.
pub struct Share {
    /// The arrows that they belong to, one for each move, as numbers in the group and in that order. Only the pistons of a pair can belong to different ones.
    pub arrows: Vec<usize>,
    pub moves: Bits,
    /// Those of them that a piston makes by shoving, besides the one for which it fires.
    pub shoves: Bits,
    /// Who shoves then. Pistons of others make another share of the same moves, as it is another segment that gets heavier.
    pub by: Option<usize>,
    /// So many pistons it takes.
    pub pistons: usize,
    /// It is a pair: two pistons in different chunks, each brought by another segment.
    pub race: Option<Race>,
    /// The spots for its pistons. All of a column must be of the same `Piston::column`, and of a pair each has another source.
    pub spots: Vec<usize>,
}

/// What the order of the chunks decides: when both carriers of a pair go, one of its pistons has fired just before that and the other one goes along.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Race {
    pub tick: usize,
    /// The move that the one makes that fires then, and that of the other one.
    pub hits: [usize; 2],
}

/// What makes a share different from the others of its group.
pub type Key<'a> = (&'a [usize], &'a Bits, &'a Bits, Option<usize>, usize, Option<Race>);

impl Share {
    fn key(&self) -> Key<'_> {
        (&self.arrows, &self.moves, &self.shoves, self.by, self.pistons, self.race)
    }

    /// Do its pistons belong to several arrows?
    fn is_mixed(&self) -> bool {
        self.arrows.first() != self.arrows.last()
    }

    /// How many moves are left for each arrow after this one. None if it makes too many.
    pub fn take(&self, counts: &[usize]) -> Option<Vec<usize>> {
        let mut counts = counts.to_vec();
        for &arrow in &self.arrows { counts[arrow] = counts[arrow].checked_sub(1)?; }
        Some(counts)
    }
}

/// The moves of one segment, to be shared out over the arrows.
pub struct Group {
    pub victim: usize,
    pub moves: Bits,
    /// How many moves each arrow makes. If the arrows are free, one for all.
    pub counts: Vec<usize>,
    /// Who may bring the pistons of each arrow, and whether it pulls. Empty if they are free.
    pub arrows: Vec<(Bits, bool)>,
    /// Every possible share, in the order of the arrows.
    pub shares: Vec<Share>,
}

impl Group {
    pub fn find(&self, key: Key) -> Option<usize> {
        self.shares.binary_search_by(|share| share.key().cmp(&key)).ok()
    }
}

/// A memory with more clashes or roles of pistons than this starts over: that takes about 100 MB, or 500.
const CLASHES: usize = 500_000;
const ROLES: usize = 500_000;

/// Moves that a group cannot make, with so many per arrow.
pub type Never = HashSet<(Bits, Vec<usize>)>;

pub struct Plan {
    pub world: World,
    pub spots: Vec<Spot>,
    pub groups: Vec<Group>,
    /// Per segment: its knot, the segments whose materials follow from each other, and which of both it has in there.
    pub knots: Vec<(usize, bool)>,
    /// Per segment: so much heavier does it count than it is.
    pub extra: Vec<usize>,
    pub without: Without,
    /// Does something outside move some of its segments?
    pub piece: bool,
    /// Per segment: does it keep its blocks and the pistons that move it?
    pub fixed: Vec<bool>,
    /// What the builders share, when there are any.
    pub(super) tables: OnceLock<super::build::Tables>,
    timing: Timing,
    parts: OnceLock<Vec<PlanPart>>,
}

/// Segments that no arrow connects with the others, and the plan for them alone: segment i in there is `segments[i]`.
pub struct PlanPart {
    pub segments: Vec<usize>,
    pub plan: Plan,
    /// The first part that is exactly the same.
    pub same: Option<usize>,
}

/// What plans have in common with the ones before: the pistons of every kind of arrow, and which blocks and pistons clash. With it the next
/// plan for almost the same graph takes little time.
#[derive(Default)]
pub struct Memory {
    parts: Arc<Parts>,
    /// For the tables of the builder: numbers for the kinds of blocks, and the offsets that clash per two kinds.
    pub(super) blocks: Arc<Mutex<super::build::Blocks>>,
    pub(super) clashes: Arc<RwLock<super::build::Clashing>>,
}

/// The plans of single arrows. Builders that are threads of one program share them.
#[derive(Default)]
struct Parts {
    known: Mutex<HashMap<Timing, Arc<Part>>>,
    /// So many spots there were in all of them, each at every time of its cycle.
    spots: AtomicUsize,
    /// So many others plan at the same time.
    others: usize,
    racers: Racers,
}

/// The plan for one kind of arrow and the number of its first spot, once some thread took it and is done.
#[derive(Default)]
struct Part {
    taken: AtomicBool,
    plan: OnceLock<(usize, Plan)>,
}

impl Memory {
    /// One for each of so many builders that are threads of one program.
    pub fn shared(builders: usize) -> Vec<Self> {
        let parts = Arc::new(Parts { others: builders - 1, ..Parts::default() });
        (0..builders).map(|_| Memory { parts: Arc::clone(&parts), ..Memory::default() }).collect()
    }

    /// Forgets everything when it gets large.
    pub fn tidy(&mut self) {
        let mut known = self.parts.known.lock().unwrap();
        let roles = known.values().filter_map(|part| part.plan.get()).flat_map(|plan| &plan.1.world.pistons).map(|q| q.roles.len()).sum::<usize>();
        if self.clashes.read().unwrap().count() > CLASHES || roles > ROLES {
            known.clear();
            drop(known);
            *self = Memory { parts: Arc::clone(&self.parts), ..Memory::default() };
        }
    }
}

impl Plan {
    /// The parts of the graph, if there are several and all of them can fly alone.
    pub fn parts(&self) -> &[PlanPart] {
        self.parts.get_or_init(|| {
            let mut timings: Vec<Timing> = vec![];
            self.timing.parts().into_iter().map(|(segments, timing)| {
                let same = timings.iter().position(|one| *one == timing);
                timings.push(timing);
                Ok(PlanPart { segments, plan: Plan::new(&timings[timings.len() - 1])?, same })
            }).collect::<Result<_, String>>().unwrap_or_default()
        })
    }

    pub fn new(timing: &Timing) -> Result<Self, String> {
        Self::with(timing, &mut Memory::default())
    }

    pub fn with(timing: &Timing, memory: &mut Memory) -> Result<Self, String> {
        if timing.words.is_empty() {
            return Err("there are no segments".into());
        }
        if let Some(s) = (0..timing.words.len()).find(|&s| !timing.given.contains(&s) && timing.arrows.keys().all(|a| a.0 != s)) {
            return Err(format!("nothing can move segment {s}"));
        }
        // Arrows between segments that move alike have the same pistons, so every kind of arrow is planned once, by any of some
        // threads. Then they are put together.
        let arrows: Vec<(_, Option<usize>, Vec<_>)> = timing.arrows.iter().map(|(&arrow, &count)| {
            (arrow, count, timing.bringers(arrow).iter().map(|source| timing.alone(arrow, source)).collect())
        }).collect();
        let parts: HashMap<&Timing, Arc<Part>> = {
            let mut known = memory.parts.known.lock().unwrap();
            arrows.iter().flat_map(|a| &a.2).map(|(_, kind, _)| (kind, Arc::clone(known.entry(kind.clone()).or_default()))).collect()
        };
        // In any order, so that builders that need the same ones do not all start with the same one.
        let todo: Vec<(&Timing, &Part)> = parts.iter().filter(|part| part.1.plan.get().is_none()).map(|(&kind, part)| (kind, &**part)).collect();
        let (next, known) = (AtomicUsize::new(0), column::Known::new(&memory.parts.racers));
        let make = |(kind, part): (&Timing, &Part)| {
            part.plan.get_or_init(|| {
                let mut plan = Plan::empty(kind);
                column::arrow(&mut plan, kind, &known);
                let mut lists = Lists::default();
                plan.spots.iter_mut().zip(&mut plan.world.pistons).for_each(|(spot, piston)| lists.share(spot, piston));
                (memory.parts.spots.fetch_add(plan.spots.len() * plan.world.c as usize, Ordering::Relaxed), plan)
            });
        };
        let work = || while let Some(one) = todo.get(next.fetch_add(1, Ordering::Relaxed)) {
            if !one.1.taken.swap(true, Ordering::Relaxed) { make(*one); }
        };
        side_by_side(vec![&work; (default_jobs() / (memory.parts.others + 1)).max(1).min(todo.len())]);
        // Then waits for those that other builders took.
        for one in &todo { make(*one); }
        let (mut plan, mut relays, mut halves) = (Plan::empty(timing), HashMap::new(), vec![]);
        let mut lists = Lists::default();
        for &(arrow, count, ref sources) in &arrows {
            let g = if let Some(g) = plan.groups.iter().position(|g| g.victim == arrow.0) { g } else {
                plan.groups.push(Group { victim: arrow.0, moves: timing.words[arrow.0].moves.clone(), counts: vec![], arrows: vec![], shares: vec![] });
                plan.groups.len() - 1
            };
            let to = &mut plan.groups[g];
            match count {
                Some(count) => {
                    to.counts.push(count);
                    to.arrows.push((timing.bringers(arrow), arrow.2));
                }
                None => to.counts = vec![to.moves.count()],
            }
            for &(ref names, ref kind, later) in sources {
                let ((first, part), from) = (parts[kind].plan.get().expect("all are done"), plan.spots.len());
                let mut number = |link| *relays.entry(link).or_insert_with(|| {
                    plan.world.relays.push(link);
                    plan.world.relays.len() - 1
                });
                let (c, words) = (timing.c, &part.world.segments);
                let links: Vec<Link> = part.world.relays.iter().map(|link| Link { ahead: link.ahead + words[link.from].made(later) - words[link.to].made(later), ..*link }).collect();
                for (i, (spot, piston)) in part.spots.iter().zip(&part.world.pistons).enumerate() {
                    let (spot, p) = spot.later(piston, words, later);
                    let mut spot = spot.renamed(names, first + i * c as usize + later as usize, &links, &mut number);
                    let mut piston = Piston { column: p.column + from, victim: names[p.victim][0], roles: p.roles.iter().map(|r| r.renamed(|s| Some(names[s][0]))).collect(), ..p };
                    lists.share(&mut spot, &mut piston);
                    plan.spots.push(spot);
                    plan.world.pistons.push(piston);
                }
                let tick = |t: usize| (t as i32 - later).rem_euclid(c) as usize;
                for share in &part.groups[0].shares {
                    let new = Share { arrows: vec![to.counts.len() - 1; share.arrows.len()], moves: Track::later(c, &share.moves, later), race: share.race.map(|race| Race { tick: tick(race.tick), hits: race.hits.map(tick) }), by: share.by.map(|s| names[s][0]), spots: share.spots.iter().map(|s| s + from).collect(), shoves: Track::later(c, &share.shoves, later), ..*share };
                    // What something outside takes along with its own strokes, nobody would count.
                    if new.by.is_some_and(|by| timing.given.contains(&by)) { continue; }
                    if new.race.is_some() { halves.push((g, arrow.2, names[1][0], new)); } else { to.shares.push(new); }
                }
            }
        }
        // Where the arrows are free or come from a dot, there may be more pistons for the same share.
        for (g, group) in plan.groups.iter_mut().enumerate() {
            group.shares.sort_by(|a, b| a.key().cmp(&b.key()));
            group.shares.dedup_by(|b, a| a.key() == b.key() && { a.spots.append(&mut b.spots); true });
            // Then pistons that different segments bring can take turns, if they move the same.
            let mut columns = HashMap::new();
            let several = |share: &&Share| group.arrows.get(share.arrows[0]).is_none_or(|arrow| arrow.0.count() > 1);
            for spot in group.shares.iter().filter(several).flat_map(|share| &share.spots) {
                let q = &mut plan.world.pistons[*spot];
                let roles: Vec<_> = q.roles.iter().map(|r| (r.shots.clone(), r.x, r.track.moves.clone(), r.wait.clone(), r.shoves.clone())).collect();
                q.column = *columns.entry((q.sticky, q.face, roles)).or_insert(q.column);
            }
            // Both halves of a pair do the same with another carrier. Something has to move those, or nobody knows in which chunk that is.
            let own: Vec<_> = halves.iter().filter(|half| half.0 == g && !timing.given.contains(&half.2)).collect();
            for (i, (_, pull, source, one)) in own.iter().enumerate() {
                for (_, _, _, two) in own[..i].iter().filter(|two| (two.1, two.3.race) == (*pull, one.race) && two.2 != *source) {
                    let mut arrows = [&one.arrows[..], &two.arrows].concat();
                    arrows.sort_unstable();
                    group.shares.push(Share { arrows, moves: one.moves.clone(), shoves: one.shoves.clone(), spots: [&one.spots[..], &two.spots].concat(), ..*one });
                }
            }
            let more = mixed(group);
            group.shares.extend(more);
            // Arrows of the same kind can have several of them.
            group.shares.sort_by(|a, b| a.key().cmp(&b.key()));
            group.shares.dedup_by(|b, a| a.key() == b.key() && { a.spots.append(&mut b.spots); a.spots.sort_unstable(); a.spots.dedup(); true });
        }
        if let Some(g) = plan.groups.iter().find(|g| !plan.covers(g, &g.moves, &g.counts, &|_| true, &mut Never::new())) {
            return Err(format!("these pistons cannot make all moves of segment {}", g.victim));
        }
        // Shares that leave moves which no others can make are of no use.
        let useful: Vec<Vec<bool>> = plan.groups.iter().map(|g| {
            let mut never = Never::new();
            g.shares.iter().map(|share| share.take(&g.counts).is_some_and(|counts| plan.covers(g, &g.moves.clone().minus(&share.moves), &counts, &|_| true, &mut never))).collect()
        }).collect();
        for (group, useful) in plan.groups.iter_mut().zip(useful) {
            let mut useful = useful.into_iter();
            group.shares.retain(|_| useful.next().unwrap());
        }
        plan.knots = plan.tie()?;
        // Numbers the spots so that those which are looked at together are stored together.
        let order: Vec<usize> = plan.groups.iter().flat_map(|g| g.shares.iter().flat_map(|s| &s.spots).copied()).collect();
        plan.spots = order.iter().map(|&s| plan.spots[s].clone()).collect();
        plan.world.pistons = order.iter().map(|&s| plan.world.pistons[s].clone()).collect();
        for (next, spot) in plan.groups.iter_mut().flat_map(|g| g.shares.iter_mut().flat_map(|s| &mut s.spots)).enumerate() {
            *spot = next;
        }
        // A column has the number of its first spot. What a piston does is not all that counts: those of a pair only take turns with each other.
        let mut columns = HashMap::new();
        for (k, share) in plan.groups.iter().flat_map(|g| &g.shares).enumerate() {
            for &s in &share.spots {
                let q = &mut plan.world.pistons[s];
                let own = (share.race.is_some() || share.is_mixed()).then_some(k);
                // Those of several arrows were not compared yet.
                let roles = share.is_mixed().then(|| q.roles.iter().map(|r| (r.shots.clone(), r.x, r.track.moves.clone(), r.wait.clone(), r.shoves.clone())).collect::<Vec<_>>());
                q.column = *columns.entry((own, roles.filter(|_| share.race.is_none()), if own.is_some() { 0 } else { q.column })).or_insert(s);
            }
        }
        plan.share_power();
        Ok(plan)
    }

    /// Adds the redstone blocks that can go along with two segments in turn, if a piston connects those: with one from some tick on, and with the other from a
    /// later one. Their spots come after all others and are in no share.
    fn share_power(&mut self) {
        if self.without.has("redstone") { return; }
        let c = self.world.c as usize;
        let mut pairs: Vec<(usize, usize)> = self.pairs().into_iter().filter(|(a, b)| self.world.segments[*a].moves != self.world.segments[*b].moves).collect();
        let mut words = HashMap::new();
        // Those that move the same as others give the same.
        pairs.sort_unstable();
        let mut known = HashSet::new();
        pairs.retain(|&(a, b)| known.insert([a, b].map(|s| self.world.segments[s].moves.clone())));
        for (a, b) in pairs {
            let [one, two] = [a, b].map(|s| &self.world.segments[s]);
            for (from, to) in (0..c).flat_map(|from| (0..c).map(move |to| (from, to))).filter(|(from, to)| from != to) {
                let first = |t: usize| (t + c - from) % c < (to + c - from) % c;
                let moves: Bits = (0..c).filter(|&t| if first(t) { one } else { two }.moves.has(t)).collect();
                let track = Track::new(self.world.c, moves);
                // As far as the others, never two moves right after each other, and not just what one of them does.
                if ![one, two].contains(&&track) && track.made(self.world.c) == self.world.steps() && track.moves.iter().all(|t| !track.goes(t as i32 + 1)) && !words.contains_key(&track.moves) {
                    words.insert(track.moves.clone(), self.spots.len());
                    self.world.pistons.push(Piston::shared(track, a, self.spots.len()));
                    self.spots.push(Spot { source: a, contact: 0, plate: 0, covers: Arc::default(), feeds: Arc::default(), shared: vec![], same: true, kind: 0 });
                }
            }
        }
        // Beside a piston or behind it when it fires, whichever of its roles it has.
        let shared: Vec<usize> = self.shared().collect();
        // Whether they power it when they have to, and only then, depends on how it moves, whoever carries it. Who does matters to what is in the way, and the glue of its spot to neither.
        let (mut power, mut known): (HashMap<Piston, Vec<(usize, Near)>>, HashMap<Piston, Vec<(usize, Near)>>) = Default::default();
        for (spot, piston) in self.world.pistons.iter().enumerate().filter(|one| !one.1.roles.is_empty() && !one.1.is_shared()) {
            let near = |&q: &usize| {
                let (first, own) = (&piston.roles[0], &self.world.pistons[q].roles[0]);
                [(true, 0), (false, -piston.face)].map(|(side, gap)| (q, Near { segment: self.spots[q].source, side, dx: gap + first.at(first.fire()) - own.at(first.fire()) }))
            };
            let clear = |atom: Atom, n: &Near| !self.world.clashes(Atom::Piston(spot), atom, n.side, n.dx);
            let fires = |(q, n): &(usize, Near)| piston.roles.iter().all(|role| self.world.fires(Atom::Shared(*q), piston, role, n.side, n.dx)) && clear(Atom::Shared(*q), n);
            let fits = |(q, n): &&(usize, Near)| clear(Atom::Piston(*q), n);
            let all = known.entry(Piston { column: 0, ..piston.clone() }).or_insert_with_key(|own| {
                let moves = Piston { roles: own.roles.iter().map(|role| Role { carry: Arc::default(), ..role.clone() }).collect(), ..own.clone() };
                power.entry(moves).or_insert_with(|| shared.iter().flat_map(near).filter(fires).collect()).iter().filter(fits).copied().collect()
            });
            self.spots[spot].shared.clone_from(all);
        }
    }

    /// The spots of the redstone blocks that can go along with several segments in turn.
    pub fn shared(&self) -> impl Iterator<Item = usize> + '_ {
        (0..self.spots.len()).rev().take_while(|&q| self.world.pistons[q].is_shared())
    }

    /// May the piston of this spot change? Not if it moves a segment that stays as it is.
    pub fn may_change(&self, spot: usize) -> bool {
        !self.fixed[self.world.pistons[spot].victim]
    }

    fn empty(timing: &Timing) -> Self {
        let world = World { heading: timing.heading, ..World::new(timing.c, timing.words.clone()) };
        let extra = (0..timing.words.len()).map(|s| timing.extra.get(&s).copied().unwrap_or(0)).collect();
        Plan { world, spots: vec![], groups: vec![], knots: vec![], extra, without: timing.without, piece: !timing.given.is_empty(), fixed: (0..timing.words.len()).map(|s| timing.fixed.contains(&s)).collect(), tables: OnceLock::new(), timing: timing.clone(), parts: OnceLock::new() }
    }

    /// Does this spot work? `same`: per segment a number, those with the same number have the same material.
    pub fn suits(&self, spot: usize, same: &[u32]) -> bool {
        let (a, b) = (self.spots[spot].source, self.world.pistons[spot].victim);
        self.spots[spot].same || same[a] != same[b]
    }

    /// Can a piston in this spot make a share of a group with these `mates`, the spots of those that are there? Pistons of a column have the same roles. Those of a pair come with different segments, and where
    /// the share belongs to several arrows each of those brings its part.
    pub fn goes_with(&self, group: &Group, share: usize, mates: &[usize], spot: usize) -> bool {
        let share = &group.shares[share];
        let source = |spot: usize| self.spots[spot].source;
        mates.iter().all(|&mate| self.world.pistons[spot].column == self.world.pistons[mate].column && !(share.race.is_some() && source(mate) == source(spot))) && (!share.is_mixed() || {
            let arrow = |spot: usize| share.arrows.iter().copied().find(|&a| group.arrows[a].0.has(source(spot)));
            let own = arrow(spot);
            mates.iter().filter(|&&mate| arrow(mate) == own).count() * share.moves.count() < share.arrows.iter().filter(|a| Some(**a) == own).count() * share.pistons
        })
    }

    /// Can a group make these moves, so many per arrow, with the shares that `fits` says? `never`: what is known to be impossible.
    pub fn covers(&self, group: &Group, moves: &Bits, counts: &[usize], fits: &dyn Fn(&Share) -> bool, never: &mut Never) -> bool {
        if moves.is_empty() {
            return true;
        }
        if never.contains(&(moves.clone(), counts.to_vec())) {
            return false;
        }
        let can = self.next(group, moves, counts, fits).any(|(_, moves, counts)| self.covers(group, &moves, &counts, fits, never));
        if !can {
            never.insert((moves.clone(), counts.to_vec()));
        }
        can
    }

    /// The shares that make the first of these moves, with what is left to do after each.
    pub fn next<'a>(&'a self, group: &'a Group, moves: &'a Bits, counts: &'a [usize], fits: &'a dyn Fn(&Share) -> bool) -> impl Iterator<Item = (usize, Bits, Vec<usize>)> + 'a {
        let first = moves.first().unwrap_or(0);
        group.shares.iter().enumerate().filter(move |(_, share)| share.moves.has(first) && share.moves.within(moves)).filter_map(move |(i, share)| {
            let counts = share.take(counts).filter(|_| fits(share))?;
            Some((i, moves.clone().minus(&share.moves), counts))
        })
    }

    /// The segments that bring pistons to a group.
    fn bringers(&self, group: &Group) -> Vec<usize> {
        let mut all: Vec<usize> = group.shares.iter().flat_map(|s| &s.spots).map(|&s| self.spots[s].source).collect();
        all.sort_unstable();
        all.dedup();
        all
    }

    /// Pairs of segments that share pistons.
    pub fn pairs(&self) -> Vec<(usize, usize)> {
        self.groups.iter().flat_map(|g| self.bringers(g).into_iter().map(|s| (s, g.victim))).collect()
    }

    fn tie(&self) -> Result<Vec<(usize, bool)>, String> {
        let n = self.world.segments.len();
        // Pairs that cannot be of the same material, even if all others differ from them.
        let apart: Vec<(usize, usize)> = self.groups.iter().flat_map(|g| {
            let differ = move |&s: &usize| {
                let mut same: Vec<u32> = (0..n as u32).collect();
                same[s] = same[g.victim];
                !self.covers(g, &g.moves, &g.counts, &|share| share.spots.iter().any(|&s| self.suits(s, &same)), &mut Never::new())
            };
            self.bringers(g).into_iter().filter(differ).map(|s| (s, g.victim))
        }).collect();
        parity(n, &apart.into_iter().map(|(s, v)| (s, v, true)).collect::<Vec<_>>()).ok_or("it needs a third material".into())
    }
}

/// The shares of pistons that take turns although they belong to different arrows: each makes as many moves as any other one. They are made of the columns that each of the arrows has alone.
fn mixed(group: &Group) -> Vec<Share> {
    let mut alike: BTreeMap<(bool, &Bits, usize), Vec<&Share>> = BTreeMap::new();
    for share in group.shares.iter().filter(|one| one.pistons > 1 && one.race.is_none() && one.by.is_none() && one.moves.count().is_multiple_of(one.pistons)) {
        let Some(arrow) = group.arrows.get(share.arrows[0]) else { continue };
        alike.entry((arrow.1, &share.moves, share.pistons)).or_default().push(share);
    }
    let mut out = vec![];
    for ((_, moves, pistons), all) in alike {
        // Who brings each of the pistons, in the order of the arrows.
        let mut ways: Vec<Vec<usize>> = vec![vec![]];
        for _ in 0..pistons {
            ways = ways.iter().flat_map(|way| (way.last().copied().unwrap_or(0)..all.len()).map(move |next| [&way[..], &[next]].concat())).collect();
        }
        for way in ways.iter().filter(|way| way.first() != way.last()) {
            let arrows = way.iter().flat_map(|&i| vec![all[i].arrows[0]; moves.count() / pistons]).collect();
            let mut from = way.clone();
            from.dedup();
            let new = Share { arrows, moves: moves.clone(), shoves: Bits::default(), by: None, pistons, race: None, spots: from.iter().flat_map(|&i| &all[i].spots).copied().collect() };
            if new.take(&group.counts).is_some() { out.push(new); }
        }
    }
    out
}

/// Splits things into knots: per thing the first of its knot, and whether it differs from that. `ties`: two things, and
/// whether they differ. None if they contradict each other.
pub fn parity(n: usize, ties: &[(usize, usize, bool)]) -> Option<Vec<(usize, bool)>> {
    let mut knots: Vec<(usize, bool)> = (0..n).map(|i| (i, false)).collect();
    for &(a, b, differ) in ties {
        let ((first, one), (second, two)) = (knots[a], knots[b]);
        if first == second {
            if one ^ two != differ {
                return None;
            }
            continue;
        }
        let (to, from) = (first.min(second), first.max(second));
        knots.iter_mut().filter(|k| k.0 == from).for_each(|k| *k = (to, k.1 ^ one ^ two ^ differ));
    }
    Some(knots)
}
