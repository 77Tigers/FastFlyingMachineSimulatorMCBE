//! What a piston can do between segments of which only the moves are known, whatever the order of updates within a tick.
//!
//! The search goes through the cycle tick by tick, from the one at which the piston first fires. It does not choose blocks, only what the piston does: stay,
//! or go along with something. What that takes is kept as sets of glue: one of these has to be there, none of those may be. So it is quick, also where
//! many sets of glue would do, and `column` finds those later.
//!
//! The same goes for what powers it: something has to do that when it fires, and must not at the wrong time later. Most ways fail there.
//!
//! Sometimes the order of updates decides: when it has just come in, or just made a move, something that wants to take it along may be too early. Then
//! it does either, and all of its ways from there have to work out. A `Behaviour` has all of these ways, nearly always just one.
//!
//! In a long cycle it can fire more than once. Then it comes back to the same block of its victim in between.
//!
//! A shove: a pusher that is in, right behind its victim, goes along with another segment, and that stroke takes the victim along.
use super::bits::Bits;
use super::physics::{since, Shot, Track, World};
use super::plan::{Feed, Near};
use super::timing::Without;
use std::collections::HashSet;
use std::sync::Arc;

/// A move of a segment that a piston has to make.
#[derive(Clone, Copy, Debug)]
pub struct Job {
    pub victim: usize,
    pub tick: i32,
    pub pull: bool,
}

impl Job {
    /// When a piston can fire to make this move, and how long it can stay out then. It is out for two ticks at least and comes in for two, and every move
    /// of its victim takes two.
    pub fn shots(self, victim: &Track) -> impl Iterator<Item = Shot> {
        (0..=victim.c - 4 - 2 * victim.made(victim.c)).map(move |hold| Shot { fire: self.tick - if self.pull { 2 + hold } else { 0 }, hold })
    }

    /// All that it can fire at in a cycle that starts with this move: only that, or others after it too.
    pub fn volleys(self, victim: &Track) -> Vec<Vec<Shot>> {
        let mut out: Vec<Vec<Shot>> = self.shots(victim).map(|shot| vec![shot]).collect();
        // Every shot takes 4 ticks, and in between it has to come along as far as its victim.
        let far = |shot: &Shot| victim.made(shot.hits(self.pull)) - victim.made(self.tick);
        let time = |one: &Shot, two: &Shot| two.fire - one.fire >= 4 + one.hold + 2 * (far(two) - far(one));
        let mut next = 0;
        while let Some(shots) = out.get(next).cloned() {
            let (first, last) = (shots[0], shots[shots.len() - 1]);
            let again = Shot { fire: first.fire + victim.c, ..first };
            for tick in (last.hits(self.pull) + 1..self.tick + victim.c).filter(|&t| victim.goes(t)) {
                let new = Job { tick, ..self }.shots(victim).filter(|shot| time(&last, shot) && time(shot, &again));
                out.extend(new.map(|shot| [&shots[..], &[shot]].concat()));
            }
            next += 1;
        }
        out
    }
}

/// What a piston does in a cycle.
#[derive(Clone, Debug)]
pub struct Behaviour {
    /// When it fires.
    pub shots: Vec<Shot>,
    /// The ticks at which it moves: one set for every way in which it can go.
    pub courses: Vec<Bits>,
    /// The ticks at which it shoves its victim.
    pub shoves: Bits,
    /// The places of glue that may matter, from where it fires, and for each thing that has to be done the ones that do it. Those that would be in
    /// the way are not among them.
    pub places: Arc<Vec<Near>>,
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
    /// The tick at which it first fires, and for every shot: how many ticks later that is, how far it is then, and how long it stays out.
    fire: i32,
    shots: Vec<(i32, i32, i32)>,
    /// The moves that it has to make in a cycle.
    all: i32,
    /// How much further the block of its victim is than the piston when it fires.
    contact: i32,
    /// Per tick and how far the piston is: what would take it along, and which of the feeds would make it fire.
    pulls: Vec<Pull>,
    wrong: Vec<Bits>,
    places: Arc<Vec<Near>>,
    /// What it can do per tick and state, see `number`.
    options: Vec<Vec<Step>>,
}

/// Something that it can do at some tick, in some state.
struct Step {
    choice: Choice,
    shove: bool,
    /// One of these has to be there for that, and none of those may be.
    need: Option<Bits>,
    not: Bits,
    /// The feeds that would make it fire then.
    wrong: Bits,
}

impl Step {
    /// The states in which it can be a tick later.
    fn next(&self, p: i32) -> impl Iterator<Item = State> + use<'_> {
        [(Choice::Go, (p, false)), (Choice::Stay, (p + 1, true))].into_iter().filter(|one| one.0 != self.choice).map(|one| one.1)
    }
}

/// What was decided so far, and what was found.
#[derive(Default)]
struct Trail<'s> {
    needs: Vec<&'s Bits>,
    steps: Vec<(i32, State, &'s Step)>,
    out: Vec<Behaviour>,
}

/// The glue that may still be there, and what can still power it.
type Left = (Bits, Bits);

/// Everything that a piston can do that makes this move, between these segments, if these are its shots. `feeds`: one of these has to power it. None:
/// something will.
pub fn behaviours(world: &World, job: Job, volleys: &[Vec<Shot>], feeds: Option<&[Feed]>) -> Vec<Behaviour> {
    let (words, victim) = (&world.segments, &world.segments[job.victim]);
    let (c, all) = (victim.c, victim.made(victim.c));
    volleys.iter().flat_map(|shots| {
        let mut search = Search::new(victim, job, shots);
        let fire = search.fire;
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
        // Those that power it for as long as it has to be out. Without a list: one that never does harm.
        let face = if job.pull { -1 } else { 1 };
        let at = |feed: &Feed, tau: i32, p: i32| (feed.atom(), face, feed.near.side, feed.gap(face) + made(feed.near.segment, tau) - p, fire + tau);
        let good: Vec<&Feed> = feeds.unwrap_or_default().iter().filter(|feed| search.shots.iter().all(|&(start, p, hold)| [0].into_iter().chain(2..2 + hold).all(|tau| {
            let (atom, face, side, gap, t) = at(feed, start + tau, p);
            world.feeds(atom, face, side, gap, t)
        }))).collect();
        let wrong = (0..c).flat_map(|tau| (0..=all).map(move |p| (tau, p))).map(|(tau, p)| good.iter().enumerate().filter(|(_, feed)| {
            let (atom, face, side, gap, t) = at(feed, tau, p);
            world.wakes(atom, face, side, gap, t)
        }).map(|one| one.0).collect()).collect();
        let feeds = Bits::all(if feeds.is_some() { good.len() } else { 1 });
        if feeds.is_empty() {
            return vec![];
        }
        search = Search { pulls, wrong, places: Arc::new(cells), ..search };
        let (left, mut trail) = ((Bits::all(search.places.len()), feeds), Trail::default());
        search.options = (0..c).flat_map(|tau| (0..=all).flat_map(move |p| [(tau, (p, false)), (tau, (p, true))])).map(|(tau, state)| if search.fits(tau, state) { search.steps(tau, state) } else { vec![] }).collect();
        search.tick(0, &[(0, false)], &left, &mut trail);
        trail.out
    }).collect()
}

/// Could a piston make this move if there were something to carry it at any tick, and the source does so at least once? Much quicker than all it can do.
pub fn reachable(victim: &Track, source: &Track, job: Job) -> bool {
    let (c, all) = (victim.c, victim.made(victim.c));
    job.shots(victim).any(|shot| {
        let search = Search::new(victim, job, &[shot]);
        // From the end: the states from which all works out, and those from which the source carries it in one of the ways.
        let (mut good, mut carried) = (HashSet::from([(all, false)]), HashSet::new());
        for tau in (0..c).rev() {
            let (mut good_now, mut carried_now) = (HashSet::new(), HashSet::new());
            for state in (0..=all).flat_map(|p| [(p, false), (p, true)]).filter(|&state| search.fits(tau, state)) {
                let (stay, go) = ((state.0, false), (state.0 + 1, true));
                let choices: &[Choice] = if since(tau, shot.hold) < 3 || !job.pull && search.gap(tau, state.0) == 1 && !victim.goes(shot.fire + tau) {
                    &[Choice::Stay]
                } else if since(tau, shot.hold) == 3 || state.1 {
                    &[Choice::Stay, Choice::Either]
                } else {
                    &[Choice::Stay, Choice::Go]
                };
                for choice in choices {
                    let next: Vec<State> = [(Choice::Go, stay), (Choice::Stay, go)].iter().filter(|one| one.0 != *choice).map(|one| one.1).collect();
                    if next.iter().all(|one| good.contains(one)) {
                        good_now.insert(state);
                        if next.iter().any(|one| carried.contains(one)) || *choice != Choice::Stay && source.goes(shot.fire + tau) {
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
        let world = World::new(c, tracks.iter().cloned().chain(twin).collect());
        let mut made = Bits::default();
        for tick in kinds[victim].iter() {
            for pull in [false, true].into_iter().filter(|&pull| !without.piston(pull)) {
                if made.has(tick) { break; }
                let job = Job { victim, tick: tick as i32, pull };
                for does in behaviours(&world, job, &job.volleys(&world.segments[victim]), None) {
                    made.add(tick);
                    made = made.or(&does.shoves);
                }
            }
        }
        kinds[victim].within(&made)
    })
}

/// What is left after a step. None if nothing can power it any more.
fn after(left: &Left, step: &Step) -> Option<Left> {
    let feeds = left.1.clone().minus(&step.wrong);
    (!feeds.is_empty()).then(|| (left.0.clone().minus(&step.not), feeds))
}

impl<'a> Search<'a> {
    /// Without anything around it.
    fn new(victim: &'a Track, job: Job, shots: &[Shot]) -> Self {
        let (fire, made) = (shots[0].fire, victim.made(job.tick));
        let contact = if job.pull { -2 - made + victim.made(fire) } else { 1 };
        let shots = shots.iter().map(|shot| (shot.fire - fire, victim.made(shot.hits(job.pull)) - made, shot.hold)).collect();
        Search { victim, pull: job.pull, fire, shots, all: victim.made(victim.c), contact, pulls: vec![], wrong: vec![], places: Arc::default(), options: vec![] }
    }

    /// See `since`.
    fn since(&self, tau: i32) -> i32 {
        let &(start, _, hold) = self.shots.iter().rfind(|shot| shot.0 <= tau).expect("it starts with one");
        since(tau - start, hold)
    }

    /// How much further than the piston the block of its victim is.
    fn gap(&self, tau: i32, p: i32) -> i32 {
        self.contact + self.victim.made(self.fire + tau) - self.victim.made(self.fire) - p
    }

    /// Can it be there at the start of this tick, and still make all moves that are left?
    fn fits(&self, tau: i32, (p, moved): State) -> bool {
        let ahead = if self.pull { -self.gap(tau, p) } else { self.gap(tau, p) };
        let free = self.shots.iter().rfind(|shot| shot.0 < tau).map_or(0, |shot| shot.0 + 4 + shot.2);
        let (until, there) = self.shots.iter().find(|shot| shot.0 >= tau).map_or((self.victim.c, self.all), |shot| (shot.0, shot.1));
        // From now on a move every other tick, and the last one is over when it fires again.
        ahead >= 1 && p <= there && p + (until - tau.max(free) - i32::from(moved)).max(0) / 2 >= there && !(moved && until == tau)
    }

    /// The number of a state, and of one at some tick.
    fn state(&self, (p, moved): State) -> usize {
        (2 * p + i32::from(moved)) as usize
    }
    fn number(&self, tau: i32, state: State) -> usize {
        (2 * tau * (self.all + 1)) as usize + self.state(state)
    }

    /// The states at the start of a tick from which it can still get to the end with this glue, each on its own. Without this the search tries far
    /// too much, as most of its trails end where glue that has to go is needed later.
    fn hope(&self, from: i32, free: &Bits) -> Vec<bool> {
        let size = self.number(1, (0, false));
        let mut good = vec![false; size + 2]; // one move too many is never good
        good[self.state((self.all, false))] = true;
        for tau in (from..self.victim.c).rev() {
            let now: Vec<bool> = (0..size).map(|k| self.options[self.number(tau, (0, false)) + k].iter().any(|step| {
                step.next(k as i32 / 2).all(|next| good[self.state(next)]) && step.need.as_ref().is_none_or(|need| need.meets_without(free, &step.not))
            })).collect();
            good[..size].copy_from_slice(&now);
        }
        good
    }

    /// Goes on from the start of a tick, at which it can be in any of these states.
    fn tick<'s>(&'s self, tau: i32, states: &[State], left: &Left, trail: &mut Trail<'s>) {
        if tau == self.victim.c { self.found(left, trail); } else { self.choose(tau, states, &self.hope(tau + 1, &left.0), left, trail, &[]); }
    }

    /// Chooses what it does in the first of these states, and then in the others. `good`: the states in which it may be a tick later, `next`: those in
    /// which it can be by now.
    fn choose<'s>(&'s self, tau: i32, states: &[State], good: &[bool], left: &Left, trail: &mut Trail<'s>, next: &[State]) {
        let Some((&state, rest)) = states.split_first() else {
            let mut next = next.to_vec();
            next.sort_unstable();
            next.dedup();
            return self.tick(tau + 1, &next, left, trail);
        };
        for step in self.options[self.number(tau, state)].iter().filter(|step| step.next(state.0).all(|next| good[self.state(next)])) {
            let Some(left) = after(left, step) else { continue };
            let count = trail.needs.len();
            trail.needs.extend(&step.need);
            if trail.needs.iter().all(|need| need.meets(&left.0)) {
                trail.steps.push((tau, state, step));
                self.choose(tau, rest, good, &left, trail, &next.iter().copied().chain(step.next(state.0)).collect::<Vec<_>>());
                trail.steps.pop();
            }
            trail.needs.truncate(count);
        }
    }

    /// What it can do at this tick in this state.
    fn steps(&self, tau: i32, (p, moved): State) -> Vec<Step> {
        let place = (tau * (self.all + 1) + p) as usize;
        let Pull { own, others, behind } = &self.pulls[place];
        let (both, since, push) = (own.clone().or(others), self.since(tau), !self.pull && self.gap(tau, p) == 1);
        // Power matters when it starts to retract, and while it waits. But if it pushes its victim along when that goes anyway, another one of its
        // column may fire then.
        let step = |choice: Choice, need: Option<&Bits>, not: Bits, shove: bool| {
            let matters = (since == 2 || since > 3 && !moved) && (choice != Choice::Go || shove || !push);
            Step { choice, shove, need: need.cloned(), not, wrong: if matters { self.wrong[place].clone() } else { Bits::default() } }
        };
        if since < 3 {
            // It cannot move now. When it starts to fire it still could, so only what it pushes may touch it then.
            let not = match since {
                0 if self.pull => both,
                0 => others.clone().or(behind),
                _ => behind.clone(),
            };
            return vec![step(Choice::Stay, None, not, false)];
        }
        // Right behind its victim it can only go when that does, and with nothing else: that would be a shove.
        if push && own.is_empty() {
            return vec![step(Choice::Stay, None, others.clone(), false)];
        }
        let late = since == 3 || moved;
        let go = if late { Choice::Either } else { Choice::Go };
        let early = if since == 3 { behind.clone() } else { Bits::default() };
        let mut out = vec![step(Choice::Stay, None, both.clone(), false)];
        out.push(if push { step(go, Some(own), others.clone().or(&early), false) } else { step(go, Some(&both), early, false) });
        if push && !late {
            out.push(step(Choice::Go, Some(others), Bits::default(), true));
        }
        out
    }

    fn found(&self, left: &Left, trail: &mut Trail) {
        let mut ways = vec![((0, false), Bits::default(), Bits::default())];
        for tau in 0..self.victim.c {
            let tick = (self.fire + tau).rem_euclid(self.victim.c) as usize;
            ways = ways.into_iter().flat_map(|(state, moves, shoves)| {
                let Step { choice, shove, .. } = trail.steps.iter().find(|one| (one.0, one.1) == (tau, state)).expect("every state has a step").2;
                let now = |yes: bool| if yes { Bits::one(tick) } else { Bits::default() };
                let on = ((state.0 + 1, true), moves.clone().or(&now(true)), shoves.clone().or(&now(*shove)));
                [(*choice != Choice::Go).then_some(((state.0, false), moves, shoves)), (*choice != Choice::Stay).then_some(on)].into_iter().flatten()
            }).collect();
        }
        // The victim cannot count on a shove that only happens now and then.
        let shoves = ways[0].2.clone();
        if ways.iter().any(|way| way.2 != shoves) {
            return;
        }
        let mut courses: Vec<Bits> = ways.into_iter().map(|way| way.1).collect();
        courses.sort();
        let shots = self.shots.iter().map(|&(start, _, hold)| Shot { fire: self.fire + start, hold }).collect::<Vec<_>>();
        trail.out.push(Behaviour { shots: Shot::all_later(self.victim.c, &shots, 0), courses, shoves, places: Arc::clone(&self.places), needs: trail.needs.iter().map(|need| (*need).clone().and(&left.0)).collect() });
    }
}
