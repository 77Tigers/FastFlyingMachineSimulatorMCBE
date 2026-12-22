//! What a piston can do between segments of which only the moves are known, whatever the order of updates within a tick.
//!
//! The search goes through the cycle tick by tick, from the one at which the piston fires. It does not choose blocks, only what the piston does: stay,
//! or go along with something. What that takes is kept as sets of glue: one of these has to be there, none of those may be. So it is quick, also where
//! many sets of glue would do, and `column` finds those later.
//!
//! Sometimes the order of updates decides: when it has just come in, or just made a move, something that wants to take it along may be too early. Then
//! it does either, and all of its ways from there have to work out. A `Behaviour` has all of these ways, nearly always just one.
//!
//! A shove: a pusher that is in, right behind its victim, goes along with another segment, and that stroke takes the victim along.
use super::bits::Bits;
use super::physics::{since, Track};
use super::plan::Near;
use super::timing::Without;
use std::collections::{BTreeSet, HashSet};
use std::rc::Rc;

/// A move of a segment that a piston has to make.
#[derive(Clone, Copy, Debug)]
pub struct Job {
    pub victim: usize,
    pub tick: i32,
    pub pull: bool,
}

/// What a piston does in a cycle.
#[derive(Clone, Debug)]
pub struct Behaviour {
    /// The tick at which it fires, and how many ticks longer than it has to it stays out.
    pub fire: i32,
    pub hold: i32,
    /// The ticks at which it moves: one set for every way in which it can go.
    pub courses: Vec<Bits>,
    /// The ticks at which it shoves its victim.
    pub shoves: Bits,
    /// The places of glue that may matter, from where it fires, and for each thing that has to be done the ones that do it. Those that would be in
    /// the way are not among them.
    pub places: Rc<Vec<Near>>,
    pub needs: Vec<Bits>,
}

/// How far it is, in blocks from where it fired, and whether it started a move in the last tick.
type State = (i32, bool);

#[derive(Clone, Copy, PartialEq)]
enum Choice {
    Stay,
    Go,
    Either,
}

/// What would take the piston along at some moment: glue of its victim, and of others.
#[derive(Clone, Default)]
struct Pull {
    own: Bits,
    others: Bits,
    /// Those of both that are right behind it: these would push it, also while it cannot move.
    behind: Bits,
}

struct Search<'a> {
    victim: &'a Track,
    pull: bool,
    fire: i32,
    hold: i32,
    /// The moves that it has to make in a cycle.
    all: i32,
    /// How much further the block of its victim is than the piston when it fires.
    contact: i32,
    /// Per tick and how far the piston is.
    pulls: Vec<Pull>,
    places: Rc<Vec<Near>>,
    out: Vec<Behaviour>,
}

/// What was decided so far.
#[derive(Clone)]
struct Trail {
    free: Bits,
    needs: Vec<Bits>,
    choices: Vec<Decision>,
}

/// At some tick, in some state: what it does, and whether that is a shove.
#[derive(Clone, Copy)]
struct Decision {
    tau: i32,
    state: State,
    choice: Choice,
    shove: bool,
}

impl Trail {
    /// None if there is no glue any more that can do all that has to be done.
    fn with(&self, need: Option<&Bits>, not: &Bits, choice: Decision) -> Option<Self> {
        let mut next = self.clone();
        next.free = next.free.minus(not);
        next.needs.extend(need.cloned());
        next.choices.push(choice);
        next.needs.iter().all(|need| need.meets(&next.free)).then_some(next)
    }
}

/// Everything that a piston can do that makes this move, between segments with these words.
pub fn behaviours(words: &[Track], job: Job) -> Vec<Behaviour> {
    let victim = &words[job.victim];
    let (c, all) = (victim.c, victim.made(victim.c));
    // It is out for two ticks at least and comes in for two, and every move takes two.
    (0..=c - 4 - 2 * all).flat_map(|hold| {
        let fire = job.tick - if job.pull { 2 + hold } else { 0 };
        let made = |s: usize, tau: i32| words[s].made(fire + tau) - words[s].made(fire);
        // Every place of glue that touches it at some time gets a number.
        let mut cells: Vec<Near> = vec![];
        let mut number = |cell| cells.iter().position(|&one| one == cell).unwrap_or_else(|| {
            cells.push(cell);
            cells.len() - 1
        });
        let pulls = (0..c).flat_map(|tau| (0..=all).map(move |p| (tau, p))).map(|(tau, p)| {
            let mut pull = Pull::default();
            for s in (0..words.len()).filter(|&s| words[s].goes(fire + tau)) {
                for (side, gap) in [(true, 0), (false, 1), (false, -1)] {
                    let cell = number(Near { segment: s, side, dx: p + gap - made(s, tau) });
                    if s == job.victim { pull.own.add(cell) } else { pull.others.add(cell) }
                    if gap == -1 { pull.behind.add(cell) }
                }
            }
            pull
        }).collect();
        let mut search = Search { pulls, places: Rc::new(cells), ..Search::new(victim, job, fire, hold) };
        search.tick(0, &[(0, false)], &Trail { free: Bits::all(search.places.len()), needs: vec![], choices: vec![] });
        search.out
    }).collect()
}

/// Could a piston make this move if there were something to carry it at any tick, and the source does so at least once? Much quicker than all it can do.
pub fn reachable(victim: &Track, source: &Track, job: Job) -> bool {
    let (c, all) = (victim.c, victim.made(victim.c));
    (0..=c - 4 - 2 * all).any(|hold| {
        let fire = job.tick - if job.pull { 2 + hold } else { 0 };
        let search = Search::new(victim, job, fire, hold);
        // From the end: the states from which all works out, and those from which the source carries it in one of the ways.
        let (mut good, mut carried) = (HashSet::from([(all, false)]), HashSet::new());
        for tau in (0..c).rev() {
            let (mut good_now, mut carried_now) = (HashSet::new(), HashSet::new());
            for state in (0..=all).flat_map(|p| [(p, false), (p, true)]).filter(|&state| search.fits(tau, state)) {
                let (stay, go) = ((state.0, false), (state.0 + 1, true));
                let choices: &[Choice] = if since(tau, hold) < 3 || !job.pull && search.gap(tau, state.0) == 1 && !victim.goes(fire + tau) {
                    &[Choice::Stay]
                } else if since(tau, hold) == 3 || state.1 {
                    &[Choice::Stay, Choice::Either]
                } else {
                    &[Choice::Stay, Choice::Go]
                };
                for choice in choices {
                    let next: Vec<State> = [(Choice::Go, stay), (Choice::Stay, go)].iter().filter(|one| one.0 != *choice).map(|one| one.1).collect();
                    if next.iter().all(|one| good.contains(one)) {
                        good_now.insert(state);
                        if next.iter().any(|one| carried.contains(one)) || *choice != Choice::Stay && source.goes(fire + tau) {
                            carried_now.insert(state);
                        }
                    }
                }
            }
            (good, carried) = (good_now, carried_now);
        }
        carried.contains(&(0, false))
    })
}

/// Can the others together make all moves of every segment?
pub fn possible(words: &[Bits], c: i32, without: Without) -> bool {
    // To a piston, segments that move the same are the same.
    let mut kinds: Vec<&Bits> = words.iter().collect();
    kinds.sort();
    kinds.dedup();
    let tracks: Vec<Track> = kinds.iter().map(|&w| Track::new(c, w.clone())).collect();
    (0..kinds.len()).all(|victim| {
        // Another one that moves the same may carry the pistons for this one.
        let twin = (words.iter().filter(|w| *w == kinds[victim]).count() > 1).then(|| tracks[victim].clone());
        let tracks: Vec<Track> = tracks.iter().cloned().chain(twin).collect();
        let mut made = Bits::default();
        for tick in kinds[victim].iter() {
            for pull in [false, true].into_iter().filter(|&pull| !without.piston(pull)) {
                if made.has(tick) { break; }
                for does in behaviours(&tracks, Job { victim, tick: tick as i32, pull }) {
                    made.add(tick);
                    made = made.or(&does.shoves);
                }
            }
        }
        kinds[victim].within(&made)
    })
}

impl<'a> Search<'a> {
    /// Without anything around it.
    fn new(victim: &'a Track, job: Job, fire: i32, hold: i32) -> Self {
        let contact = if job.pull { -2 - victim.made(fire + 2 + hold) + victim.made(fire) } else { 1 };
        Search { victim, pull: job.pull, fire, hold, all: victim.made(victim.c), contact, pulls: vec![], places: Rc::default(), out: vec![] }
    }

    /// How much further than the piston the block of its victim is.
    fn gap(&self, tau: i32, p: i32) -> i32 {
        self.contact + self.victim.made(self.fire + tau) - self.victim.made(self.fire) - p
    }

    /// Can it be there at the start of this tick, and still make all moves that are left?
    fn fits(&self, tau: i32, (p, moved): State) -> bool {
        let ahead = if self.pull { -self.gap(tau, p) } else { self.gap(tau, p) };
        let start = tau.max(4 + self.hold) + i32::from(moved);
        // From now on a move every other tick, and the last one is over when it fires again.
        ahead >= 1 && p <= self.all && p + (self.victim.c - start).max(0) / 2 >= self.all
    }

    /// Goes on from the start of a tick, at which it can be in any of these states.
    fn tick(&mut self, tau: i32, states: &[State], trail: &Trail) {
        if tau == self.victim.c {
            if states == [(self.all, false)] { self.found(trail); }
        } else {
            self.choose(tau, states, trail, &BTreeSet::new());
        }
    }

    /// Chooses what it does in the first of these states, and then in the others. `next`: the states in which it can be a tick later.
    fn choose(&mut self, tau: i32, states: &[State], trail: &Trail, next: &BTreeSet<State>) {
        let Some((&state, rest)) = states.split_first() else {
            return self.tick(tau + 1, &next.iter().copied().collect::<Vec<_>>(), trail);
        };
        let (p, moved) = state;
        for (choice, trail) in self.options(tau, state, trail) {
            let mut next = next.clone();
            if choice != Choice::Go { next.insert((p, false)); }
            if choice != Choice::Stay { next.insert((p + 1, true)); }
            debug_assert!(!moved || choice != Choice::Go);
            if next.iter().all(|&state| self.fits(tau + 1, state)) {
                self.choose(tau, rest, &trail, &next);
            }
        }
    }

    /// What it can do at this tick in this state.
    fn options(&self, tau: i32, state: State, trail: &Trail) -> Vec<(Choice, Trail)> {
        let (p, moved) = state;
        let Pull { own, others, behind } = &self.pulls[(tau * (self.all + 1) + p) as usize];
        let both = own.clone().or(others);
        let decide = |choice, need: Option<&Bits>, not: &Bits, shove| Some((choice, trail.with(need, not, Decision { tau, state, choice, shove })?));
        let with = |choice, need, not: &Bits| decide(choice, need, not, false);
        let since = since(tau, self.hold);
        if since < 3 {
            // It cannot move now. When it starts to fire it still could, so only what it pushes may touch it then.
            let not = match since {
                0 if self.pull => both,
                0 => others.clone().or(behind),
                _ => behind.clone(),
            };
            return with(Choice::Stay, None, &not).into_iter().collect();
        }
        let late = since == 3 || moved;
        let go = if late { Choice::Either } else { Choice::Go };
        let early = if since == 3 { behind.clone() } else { Bits::default() };
        let stay = with(Choice::Stay, None, &both);
        if self.pull || self.gap(tau, p) != 1 {
            return stay.into_iter().chain(with(go, Some(&both), &early)).collect();
        }
        // Right behind its victim it can only go when that does, and with nothing else: that would be a shove.
        if own.is_empty() {
            return with(Choice::Stay, None, others).into_iter().collect();
        }
        let shove = if late { None } else {
            decide(Choice::Go, Some(others), &Bits::default(), true)
        };
        stay.into_iter().chain(with(go, Some(own), &others.clone().or(&early))).chain(shove).collect()
    }

    fn found(&mut self, trail: &Trail) {
        let mut ways = vec![((0, false), Bits::default(), Bits::default())];
        for tau in 0..self.victim.c {
            let tick = (self.fire + tau).rem_euclid(self.victim.c) as usize;
            ways = ways.into_iter().flat_map(|(state, moves, shoves)| {
                let &Decision { choice, shove, .. } = trail.choices.iter().find(|one| (one.tau, one.state) == (tau, state)).expect("every state has a choice");
                let now = |yes: bool| if yes { Bits::one(tick) } else { Bits::default() };
                let on = ((state.0 + 1, true), moves.clone().or(&now(true)), shoves.clone().or(&now(shove)));
                [(choice != Choice::Go).then_some(((state.0, false), moves, shoves)), (choice != Choice::Stay).then_some(on)].into_iter().flatten()
            }).collect();
        }
        // The victim cannot count on a shove that only happens now and then.
        let shoves = ways[0].2.clone();
        if ways.iter().any(|way| way.2 != shoves) {
            return;
        }
        let mut courses: Vec<Bits> = ways.into_iter().map(|way| way.1).collect();
        courses.sort();
        self.out.push(Behaviour { fire: self.fire.rem_euclid(self.victim.c), hold: self.hold, courses, shoves, places: Rc::clone(&self.places), needs: trail.needs.iter().map(|need| need.clone().and(&trail.free)).collect() });
    }
}
