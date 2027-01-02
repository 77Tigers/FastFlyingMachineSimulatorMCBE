//! What a team of pistons does together, whatever the order of updates: no roles, only the rules of a tick.
//!
//! Every member stands in a lane of its own, between segments of which only the moves are known. What touches a member (glue that takes it along, power) is not
//! given: the search tries all in which a piston can live if it is lucky with the order. From a first state it follows what can happen until no new state of the whole team turns up.
//! That may take many rounds, members may be left out in some of them, and the same tick may be decided by the order again and again. A team is good if the moves
//! that it has to make happen in every one of these states.
//!
//! The order within a tick: chunks have their turns one after the other in any order, and so have the pistons of a chunk. The flyer flies along x, so only a border along
//! z stays where it is. Borders along x come by, but not at any time: a chunk is 16 blocks, so if a cycle is 4 blocks they are always at the same places when some tick of
//! the cycle comes, 4 blocks apart or more. Two pistons that no border along x can part, on both sides of the border along z are always in two
//! chunks whose order decides for both: all that one half does there comes before all that the other half does, or after it. Between any other two anything is possible, as there
//! may be a border or none.
use super::bits::Bits;
use super::borders::Heading;
use super::physics::{Shot, Track};
use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::sync::{Arc, Mutex, OnceLock};

/// A piston of a team.
#[derive(Clone, Debug)]
pub struct Member {
    /// Which side of the border it is on.
    pub half: bool,
    /// A sticky one looks back and pulls its victim, any other one pushes it.
    pub sticky: bool,
    /// Members of the same class have the same around them, where `names` says which segment is which: the first name is their victim.
    pub class: usize,
    pub names: Vec<usize>,
}

/// Something about the surroundings that the search has to decide. Places are how far the piston is ahead of the segment: 0 is where the block of the victim is that it acts on.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Key {
    /// Does glue of the segment with this name take a member of this class along here?
    Carry(usize, usize, i32),
    /// Does it have power here from an observer, or from redstone or a rod?
    Pulse(usize, usize, i32),
    Still(usize, usize, i32),
    /// Others make this move of a victim, as the team does not always do that.
    Others(usize, i32),
    /// Where borders along x can be: at this place, and every `apart` blocks from there.
    Border,
    /// Who makes this move of a segment stands over the border from the member that asks, and no border along x is ever between them: this is where, ahead of the segment. Twins have theirs crosswise.
    Over(usize, i32),
}

/// What touches the pistons (`YES`), the moves that others make, and where that matters who moves a segment (a place, or `NO` if that can be anywhere) and where borders are.
pub type Answers = BTreeMap<Key, i32>;
pub const NO: i32 = i32::MIN;
pub const YES: i32 = 0;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Stage {
    Rest,
    /// It fired in the last tick, it is out, it came in in the last tick.
    Fired,
    Out,
    Back,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Piston {
    pub at: i32,
    pub stage: Stage,
    /// The segment that takes it along at the moment.
    pub by: Option<u8>,
    /// It moves its victim at the moment.
    pub moves: bool,
    /// Its last push failed: as long as it is on its way it keeps that, and can fire without power.
    pub angry: bool,
}

/// Why a search has to stop: it needs an answer, or this does not work.
enum Stop {
    Need(Key, Vec<i32>),
    Bad,
}

/// What is known, and what mattered of all that touches a piston or does not: what is not among the answers does not touch it.
struct Known<'a> {
    answers: &'a Answers,
    asked: RefCell<BTreeSet<Key>>,
    /// Orders that end badly are left out: is there any that does not?
    lucky: bool,
}

impl Known<'_> {
    fn touches(&self, key: Key) -> bool {
        self.asked.borrow_mut().insert(key);
        self.answers.contains_key(&key)
    }
}

#[derive(Clone, Copy, Debug)]
enum Event {
    Turn(usize),
    Move(usize),
    Finish(usize),
}

/// A moment within a tick.
#[derive(Clone, PartialEq, Eq, Hash)]
struct Moment {
    team: Vec<Piston>,
    /// The segments that started in this tick, and those that are still on their way since the last one.
    gone: u32,
    going: u32,
}

pub struct Team<'a> {
    pub words: &'a [Track],
    /// Two segments that a half turn maps onto each other.
    pub twins: &'a [usize],
    pub members: Vec<Member>,
    /// In this tick the first half is before the other one: only what comes of that, for a flyer that does the mirror image of it otherwise.
    pub first: Option<i32>,
    /// The flyer goes up: chunks have no end that way, so the halves stay apart wherever they are, and no border ever comes by.
    pub up: bool,
}

/// All that a team can get into, and what can come of each state.
pub type Lives = HashMap<(i32, Vec<Piston>), Vec<Vec<Piston>>>;

pub struct Found {
    pub answers: Answers,
    pub lives: Lives,
}

impl Team<'_> {
    fn c(&self) -> i32 {
        self.words[0].c
    }

    /// Is there never a border along x between these places?
    fn together(&self, answers: &Answers, x: i32, y: i32) -> Result<bool, Stop> {
        if self.up { return Ok(true) }
        let apart = apart(self.words[0].made(self.c()));
        if x == y || (x - y).abs() >= apart { return Ok(x == y) }
        // The flyer can be built anywhere along x, so they are wherever that helps.
        let border = answers.get(&Key::Border).ok_or_else(|| Stop::Need(Key::Border, (0..apart).collect()))?;
        Ok((x - border).div_euclid(apart) == (y - border).div_euclid(apart))
    }

    /// May a member make this move? Not one that others make: they count on moving the segment themselves. (All that take turns with it by chance have to be members.)
    fn may(&self, known: &Known, s: usize, t: i32) -> bool {
        self.words[s].goes(t) && (known.lucky || !known.answers.contains_key(&Key::Others(s, t.rem_euclid(self.c()))))
    }

    /// Who makes a move that others make, and that some member has asked about: its half and where it stands.
    fn mover(&self, answers: &Answers, s: usize, t: i32) -> Option<(bool, i32)> {
        let first = s.min(self.twins[s]);
        let code = *answers.get(&Key::Over(first, t.rem_euclid(self.c())))?;
        (code != NO).then(|| ((code & 1 == 1) != (first != s), (code >> 1) + self.words[s].made(t)))
    }

    /// Does a member that stands still have power when a tick begins?
    fn has_power(&self, t: i32, i: usize, q: &Piston, touches: impl Fn(Key) -> bool) -> bool {
        let member = &self.members[i];
        q.by.is_none() && matches!(q.stage, Stage::Rest | Stage::Out) && member.names.iter().enumerate().any(|(n, &s)| {
            let place = q.at - self.words[s].made(t);
            self.words[s].goes(t - 2) && touches(Key::Pulse(member.class, n, place)) || !self.words[s].goes(t - 1) && touches(Key::Still(member.class, n, place))
        })
    }

    /// The same, for what a search has found.
    pub fn powered(&self, answers: &Answers, t: i32, i: usize, q: &Piston) -> bool {
        self.has_power(t, i, q, |key| answers.get(&key).is_some_and(|&answer| answer != NO))
    }

    /// Everything that can come of a state in one tick.
    fn tick(&self, known: &Known, t: i32, start: &[Piston]) -> Result<HashSet<Vec<Piston>>, Stop> {
        let answers = known.answers;
        let mut team = start.to_vec();
        let mut on = vec![false; team.len()];
        for (i, q) in team.iter_mut().enumerate() {
            on[i] = self.has_power(t, i, q, |key| known.touches(key));
            if q.by.is_none() && !on[i] {
                q.angry = false;
            }
        }
        // What happens in this tick, and in which half and at which x, where that is known.
        let mut events: Vec<(Event, Option<(bool, i32)>)> = vec![];
        for (i, q) in team.iter().enumerate() {
            if q.stage != Stage::Rest || on[i] || q.angry {
                events.push((Event::Turn(i), Some((self.members[i].half, q.at))));
            }
        }
        let mut going = 0;
        for s in 0..self.words.len() {
            if !self.members.iter().any(|m| m.names.contains(&s)) { continue }
            let owned = team.iter().zip(&self.members).any(|(q, m)| q.moves && m.names[0] == s);
            if self.words[s].goes(t - 1) {
                going |= 1 << s;
                if !owned { events.push((Event::Finish(s), self.mover(answers, s, t - 1))); }
            }
            if self.words[s].goes(t) {
                let victim = self.members.iter().any(|m| m.names[0] == s);
                if victim && !answers.contains_key(&Key::Others(s, t.rem_euclid(self.c()))) { continue }
                // Does the order decide anything? Then it matters where the one stands that makes this move.
                for (i, q) in team.iter().enumerate() {
                    let m = &self.members[i];
                    let Some(n) = m.names.iter().position(|&one| one == s) else { continue };
                    let place = q.at - self.words[s].made(t);
                    let key = Key::Over(s.min(self.twins[s]), t.rem_euclid(self.c()));
                    if q.stage == Stage::Rest && q.by.is_none() && on[i] && !answers.contains_key(&key) && known.touches(Key::Carry(m.class, n, place)) {
                        // Seen from the first of two twins.
                        let half = m.half == (s <= self.twins[s]);
                        return Err(Stop::Need(key, vec![NO, 2 * place + i32::from(!half)]));
                    }
                }
                events.push((Event::Move(s), self.mover(answers, s, t)));
            }
        }
        // For each of them those in the other half whose order with it is not free.
        let mut across = vec![0u32; events.len()];
        for (j, k) in (0..events.len()).flat_map(|k| (0..k).map(move |j| (j, k))) {
            if let (Some((half, x)), Some((other, y))) = (events[j].1, events[k].1) {
                if half != other && self.together(answers, x, y)? {
                    across[j] |= 1 << k;
                    across[k] |= 1 << j;
                }
            }
        }
        let mut out = HashSet::new();
        let mut seen = HashSet::new();
        let mut todo = vec![(0u32, Moment { team, gone: 0, going })];
        while let Some((done, now)) = todo.pop() {
            if done.count_ones() as usize == events.len() {
                for s in 0..self.words.len() {
                    if self.words[s].goes(t) && now.gone >> s & 1 == 0 && self.members.iter().any(|m| m.names.contains(&s)) {
                        return Err(Stop::Need(Key::Others(s, t.rem_euclid(self.c())), vec![YES]));
                    }
                }
                out.insert(now.team);
                continue;
            }
            for (k, &(event, _)) in events.iter().enumerate() {
                if done >> k & 1 == 1 { continue }
                // A half that has begun somewhere along x goes on until it is through there.
                if across[k] & done != 0 && across[k] & !done != 0 { continue }
                if self.first == Some(t) && across[k] & !done != 0 && events[k].1.is_some_and(|(half, _)| half) { continue }
                let nexts = match self.happens(known, t, event, &on, start, now.clone()) {
                    Err(Stop::Bad) if known.lucky => continue,
                    other => other?,
                };
                for next in nexts {
                    if seen.insert((done | 1 << k, next.clone())) { todo.push((done | 1 << k, next)); }
                }
            }
        }
        Ok(out)
    }

    fn happens(&self, known: &Known, t: i32, event: Event, on: &[bool], start: &[Piston], mut now: Moment) -> Result<Vec<Moment>, Stop> {
        match event {
            Event::Finish(s) => {
                finish(&mut now, s);
                Ok(vec![now])
            }
            Event::Move(s) => {
                if now.gone >> s & 1 == 0 { self.goes(known, t, s, None, &mut now)?; }
                Ok(vec![now])
            }
            Event::Turn(i) => {
                let (q, member) = (now.team[i], &self.members[i]);
                let s = member.names[0];
                let gap = self.words[s].made(t) + (now.gone >> s & 1) as i32 - q.at;
                let busy = (now.gone | now.going) >> s & 1 == 1;
                match q.stage {
                    Stage::Rest => {
                        if q.by.is_some() { return Ok(vec![now]) }
                        // It was on its way when the tick began: only an angry one can fire now, and only if its chunk had not begun yet.
                        let late = start[i].by.is_some();
                        let as_it_is = now.clone();
                        if !on[i] && !q.angry { return Ok(vec![now]) }
                        if gap == if member.sticky { -1 } else { 1 } {
                            if busy {
                                now.team[i].angry = true;
                                return Ok(if late { vec![as_it_is, now] } else { vec![now] });
                            }
                            if member.sticky || !self.may(known, s, t) { return Err(Stop::Bad) }
                            now.team[i].moves = true;
                            self.goes(known, t, s, Some(i), &mut now)?;
                        }
                        now.team[i].stage = Stage::Fired;
                        now.team[i].angry = false;
                        Ok(if late { vec![as_it_is, now] } else { vec![now] })
                    }
                    Stage::Fired | Stage::Back => {
                        if q.moves { finish(&mut now, s); }
                        now.team[i].moves = false;
                        now.team[i].stage = if q.stage == Stage::Fired { Stage::Out } else { Stage::Rest };
                        Ok(vec![now])
                    }
                    Stage::Out => {
                        if on[i] { return Ok(vec![now]) }
                        now.team[i].stage = Stage::Back;
                        if member.sticky && gap == -2 && !busy {
                            if !self.may(known, s, t) { return Err(Stop::Bad) }
                            now.team[i].moves = true;
                            self.goes(known, t, s, Some(i), &mut now)?;
                        }
                        Ok(vec![now])
                    }
                }
            }
        }
    }

    /// A segment starts a move, by a member or by others.
    fn goes(&self, known: &Known, t: i32, s: usize, by: Option<usize>, now: &mut Moment) -> Result<(), Stop> {
        for (i, member) in self.members.iter().enumerate().filter(|one| Some(one.0) != by) {
            let Some(n) = member.names.iter().position(|&one| one == s) else { continue };
            let q = now.team[i];
            let place = q.at - self.words[s].made(t);
            let free = q.stage == Stage::Rest && q.by.is_none();
            // Its victim: the block that it acts on may push it, or run into its arm.
            let pushed = n == 0 && place == 1;
            if pushed && !free || n == 0 && member.sticky && place == 2 && matches!(q.stage, Stage::Fired | Stage::Out) {
                return Err(Stop::Bad);
            }
            if !free { continue }
            if !pushed && !known.touches(Key::Carry(member.class, n, place)) { continue }
            let v = member.names[0];
            // It must not run into its victim.
            if s != v && self.words[v].made(t) + (now.gone >> v & 1) as i32 - q.at == 1 { return Err(Stop::Bad) }
            now.team[i].at += 1;
            now.team[i].by = Some(s as u8);
        }
        now.gone |= 1 << s;
        Ok(())
    }

    /// Is a piston too far from its victim to ever be of use again?
    fn lost(&self, t: i32, team: &[Piston]) -> bool {
        let all = self.words[0].made(self.c());
        team.iter().zip(&self.members).any(|(q, m)| (q.at - self.words[m.names[0]].made(t)).abs() > all + 3)
    }

    /// All states that can be reached from this one. The lucky one loses its way instead of being wrong.
    fn follow(&self, known: &Known, t: i32, start: &[Piston]) -> Result<Lives, Stop> {
        let (c, all) = (self.c(), self.words[0].made(self.c()));
        let mut lives = Lives::new();
        let mut todo = vec![(t, start.to_vec())];
        while let Some(state) = todo.pop() {
            if lives.contains_key(&state) { continue }
            let t = (state.0 + 1) % c;
            let mut next = vec![];
            for mut team in self.tick(known, state.0, &state.1)? {
                if t == 0 {
                    for q in &mut team { q.at -= all; }
                }
                if self.lost(t, &team) {
                    if known.lucky { continue }
                    return Err(Stop::Bad);
                }
                next.push(team.clone());
                todo.push((t, team));
            }
            lives.insert(state, next);
        }
        Ok(lives)
    }

    /// Everything around the pistons of a class in which one of them can live, with at most so much (see `weight`), and its states at rest then. What a team mate does is what others do here, at any time.
    pub fn homes(&self, class: usize, most: i32) -> Vec<Answers> {
        let member = self.members.iter().find(|m| m.class == class).expect("a class has members").clone();
        let (c, all, v) = (self.c(), self.words[0].made(self.c()), member.names[0]);
        let alone = Team { words: self.words, twins: self.twins, members: vec![member.clone()], first: self.first, up: self.up };
        let mut others: Answers = self.words[v].moves.iter().map(|t| (Key::Others(v, t as i32), YES)).collect();
        for s in 0..self.words.len() {
            others.extend((0..c).map(|t| (Key::Over(s, t), NO)));
        }
        let places = |n: usize| (-all - 3..=all + 3).filter(move |&x| n > 0 || if member.sticky { x > 0 } else { x < 0 });
        let all_of = |make: fn(usize, usize, i32) -> Key| (0..member.names.len()).flat_map(|n| places(n).map(move |x| make(class, n, x))).collect::<Vec<_>>();
        let (glue, power) = (all_of(Key::Carry), [all_of(Key::Pulse), all_of(Key::Still)].concat());
        // Without power it never fires. More glue is only tried where the piston can come along with that, so nothing is there for nothing.
        let (mut out, mut seen) = (vec![], HashSet::new());
        let mut todo: Vec<BTreeSet<Key>> = power.iter().map(|&key| BTreeSet::from([key])).collect();
        while let Some(home) = todo.pop() {
            if !seen.insert(home.clone()) { continue }
            let mut answers = others.clone();
            answers.extend(home.iter().map(|&key| (key, YES)));
            if weight(&answers) > most { continue }
            let known = Known { answers: &answers, asked: RefCell::default(), lucky: true };
            if alone.lives_alone(&known) { out.push(home.iter().map(|&key| (key, YES)).collect()); }
            for key in glue.iter().chain(&power) {
                if !home.contains(key) && known.asked.borrow().contains(key) { todo.push(home.iter().copied().chain([*key]).collect()); }
            }
        }
        out
    }

    /// Can a single piston go on forever here, and move its victim now and then, if the order is always right?
    fn lives_alone(&self, known: &Known) -> bool {
        let (v, all) = (&self.words[self.members[0].names[0]], self.words[0].made(self.c()));
        let mut lives = Lives::new();
        for (t, at) in (0..self.c()).flat_map(|t| (-all - 3..=all + 3).map(move |x| (t, x + v.made(t)))) {
            let rest = Piston { at, stage: Stage::Rest, by: None, moves: false, angry: false };
            if !lives.contains_key(&(t, vec![rest])) {
                if let Ok(more) = self.follow(known, t, &[rest]) { lives.extend(more); }
            }
        }
        // Without all that ends somewhere, and all that nothing comes before, only what comes back is left.
        loop {
            let count = lives.len();
            let c = self.c();
            let there: HashSet<_> = lives.keys().cloned().collect();
            for (state, next) in &mut lives { next.retain(|team| there.contains(&((state.0 + 1) % c, team.clone()))); }
            lives.retain(|_, next| !next.is_empty());
            if lives.len() == count { break }
        }
        lives.keys().any(|state| state.1[0].moves)
    }

    /// The lives of this team that go through this state, in these surroundings (one of `homes` for each class).
    pub fn search(&self, home: &Answers, t: i32, start: &[Piston]) -> Vec<Found> {
        let (mut out, mut todo) = (vec![], vec![home.clone()]);
        while let Some(mut answers) = todo.pop() {
            let known = Known { answers: &answers, asked: RefCell::default(), lucky: false };
            match self.follow(&known, t, start) {
                Ok(lives) => {
                    let lives = lasting(lives);
                    let fires = |i: usize| lives.keys().any(|state| state.1[i].stage == Stage::Fired);
                    let others = answers.keys().filter(|key| matches!(key, Key::Others(..))).count();
                    let victims: HashSet<usize> = self.members.iter().map(|m| m.names[0]).collect();
                    if (0..start.len()).all(fires) && others < victims.len() * self.words[0].moves.count() {
                        // What must not be there: only what matters in a state that comes back.
                        let known = Known { answers: &answers, asked: RefCell::default(), lucky: false };
                        for state in lives.keys() { let _ = self.tick(&known, state.0, &state.1); }
                        let asked = known.asked.into_inner();
                        if home.keys().all(|key| asked.contains(key)) {
                            answers.extend(asked.into_iter().filter(|key| !home.contains_key(key)).map(|key| (key, NO)));
                            out.push(Found { answers, lives });
                        }
                    }
                }
                Err(Stop::Bad) => {}
                Err(Stop::Need(key, options)) => {
                    todo.extend(options.into_iter().map(|answer| { let mut answers = answers.clone(); answers.insert(key, answer); answers }));
                }
            }
        }
        out
    }
}

/// Without the states that only come before the others: the flyer starts in one that comes back.
fn lasting(mut lives: Lives) -> Lives {
    let mut before: HashMap<(i32, Vec<Piston>), usize> = lives.keys().map(|state| (state.clone(), 0)).collect();
    let c = lives.keys().map(|state| state.0).max().unwrap_or(0) + 1;
    let after = |state: &(i32, Vec<Piston>), next: &[Vec<Piston>]| next.iter().map(|team| ((state.0 + 1) % c, team.clone())).collect::<Vec<_>>();
    for (state, next) in &lives {
        for to in after(state, next) { *before.get_mut(&to).expect("all that follows is there") += 1; }
    }
    let mut todo: Vec<_> = before.iter().filter(|one| *one.1 == 0).map(|one| one.0.clone()).collect();
    while let Some(state) = todo.pop() {
        let next = lives.remove(&state).unwrap_or_default();
        for to in after(&state, &next) {
            let count = before.get_mut(&to).expect("all that follows is there");
            *count -= 1;
            if *count == 0 { todo.push(to); }
        }
    }
    lives
}

/// How far borders along x are apart at least, whenever some tick of the cycle comes, if a cycle is so many blocks.
pub fn apart(blocks: i32) -> i32 {
    let (mut a, mut b) = (16, blocks);
    while b != 0 { (a, b) = (b, a % b); }
    a
}

/// What touches the pistons: glue counts 1, power 2 as it is held by glue. The most of any class.
pub fn weight(answers: &Answers) -> i32 {
    let mut of = BTreeMap::new();
    for (key, &answer) in answers {
        let (class, n) = match *key {
            // Right behind its victim: the glue that a pusher pushes takes it along too.
            Key::Carry(class, 0, -1) => (class, 0),
            Key::Carry(class, ..) => (class, 1),
            Key::Pulse(class, ..) | Key::Still(class, ..) => (class, 2),
            _ => continue,
        };
        if answer != NO { *of.entry(class).or_insert(0) += n; }
    }
    of.into_values().max().unwrap_or(0)
}

/// What one of two pistons does that stand in different chunks, each with a carrier of its own, where whoever moves the carrier of one is in the chunk of the other. When the carriers go, either of both
/// fires before that, and the other one goes along and fires later.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Racer {
    /// When the carriers go.
    pub tick: i32,
    /// What it does in a cycle: when it moves, and its shot. First if it fires then, and after that if it goes along.
    pub first: (Bits, Shot),
    pub second: (Bits, Shot),
}

impl Racer {
    /// The moves of the victim that both make together, the one of the first of them first.
    pub fn hits(&self, c: i32, pull: bool) -> [usize; 2] {
        [&self.first, &self.second].map(|one| one.1.hits(pull).rem_euclid(c) as usize)
    }
}

/// What `racers` found so far. It is the same at whatever time of the cycle, and takes seconds: so it is worked out once per two words and whether the victim is pulled.
#[derive(Default)]
pub struct Racers(Mutex<HashMap<(bool, Bits, Bits, i32), Arc<OnceLock<Vec<Racer>>>>>);

impl Racers {
    pub fn get(&self, heading: Heading, victim: &Track, carrier: &Track, pull: bool) -> Vec<Racer> {
        if !heading.has_borders() { return vec![]; }
        let c = victim.c;
        let later = |t: i32| [victim, carrier].map(|one| Track::later(c, &one.moves, t));
        let (words, t) = (0..c).map(|t| (later(t), t)).min().expect("a cycle has ticks");
        let [one, two] = words.clone().map(|moves| Track::new(c, moves));
        let found = Arc::clone(self.0.lock().unwrap().entry((pull, words[0].clone(), words[1].clone(), c)).or_default());
        let back = |(moves, shot): &(Bits, Shot)| (Track::later(c, moves, -t), shot.later(c, -t));
        found.get_or_init(|| racers(heading, &one, &two, pull)).iter().map(|one| Racer { tick: (one.tick + t) % c, first: back(&one.first), second: back(&one.second) }).collect()
    }
}

/// All that such pistons can do between a victim and a carrier that move like this, with power from some third segment (which may move like one of them). The other one of both may have a carrier that moves in
/// another way, as all that either has to know of it is who was first.
fn racers(heading: Heading, victim: &Track, carrier: &Track, pull: bool) -> Vec<Racer> {
    if !heading.has_borders() { return vec![]; }
    let c = victim.c;
    let powers: Vec<Track> = super::schedule::words(c as usize, victim.moves.count(), usize::MAX / 4).into_iter().map(|moves| Track::new(c, moves)).collect();
    let mut out: Vec<Racer> = rounds(victim, carrier, pull).iter().filter_map(|(tick, at, glue)| {
        let rest = Piston { at: *at, stage: Stage::Rest, by: None, moves: false, angry: false };
        powers.iter().flat_map(|power| [Key::Pulse, Key::Still].map(|kind| (power, kind))).find_map(|(power, kind)| {
            let words = [victim.clone(), carrier.clone(), carrier.clone(), power.clone()];
            let member = |half: bool| Member { half, sticky: pull, class: 0, names: vec![0, 1 + usize::from(half), 3] };
            let team = Team { words: &words, twins: &[0, 2, 1, 3], members: vec![member(false), member(true)], first: None, up: true };
            let home = glue.iter().copied().chain([kind(0, 2, at - power.made(*tick))]).map(|key| (key, YES)).collect();
            team.search(&home, *tick, &[rest, rest]).iter().find_map(|found| racer(&team, found, *tick, rest))
        })
    }).collect();
    out.sort();
    out.dedup();
    out
}

/// Where two pistons can be when their carriers go, and the glue around them, so that one of them can fire then and the other one go along, and both are back at the same place after a cycle.
/// Only what follows from when everything moves: `racers` finds out if it works whatever the order is.
fn rounds(victim: &Track, carrier: &Track, pull: bool) -> BTreeSet<(i32, i32, BTreeSet<Key>)> {
    let (c, all) = (victim.c, victim.made(victim.c));
    // How far the piston is behind the glue that it acts on.
    let gap = |t: i32, at: i32| victim.made(t) - at;
    let near = if pull { -2 } else { 1 };
    /// What is known of the glue so far.
    type Glue = BTreeMap<Key, bool>;
    // The ways from tick t on, at rest: whether it has fired, and the glue that all of that needs.
    struct Way { t: i32, at: i32, fired: bool, glue: Glue }
    let go = |tick: i32, start: i32, first: bool, glue: &Glue| {
        let (mut out, mut todo) = (vec![], vec![Way { t: tick, at: start, fired: false, glue: glue.clone() }]);
        while let Some(Way { t, at, fired, glue }) = todo.pop() {
            if t >= tick + c {
                if t == tick + c && at == start + all && fired { out.push(glue); }
                continue;
            }
            // It fires in this tick, before anyone goes.
            if !fired && (t == tick) == first {
                let hits: Vec<i32> = if pull { (t + 2..tick + c - 1).collect() } else { vec![t] };
                todo.extend(hits.into_iter().filter(|&hit| victim.goes(hit) && gap(hit, at) == near).map(|hit| Way { t: if pull { hit + 2 } else { t + 4 }, at, fired: true, glue: glue.clone() }));
            }
            if t == tick && first { continue; }
            // Or it goes with one that touches it, or none does.
            let pushed = victim.goes(t) && gap(t, at) == if pull { -1 } else { 1 };
            if pushed && !pull { continue; }
            let keys: Vec<Key> = [(0, victim), (1, carrier)].into_iter().filter(|one| one.1.goes(t) && !(one.0 == 0 && pushed)).map(|(n, word)| Key::Carry(0, n, at - word.made(t))).collect();
            for some in 0..1 << keys.len() {
                let mut glue = glue.clone();
                let touches = |k: usize| some >> k & 1 == 1;
                if (0..keys.len()).any(|k| *glue.entry(keys[k]).or_insert(touches(k)) != touches(k)) { continue; }
                let goes = pushed || some > 0;
                if t == tick && !goes { continue; }
                todo.push(Way { t: t + if goes { 2 } else { 1 }, at: at + i32::from(goes), fired, glue });
            }
        }
        out
    };
    (0..c).filter(|&t| carrier.goes(t)).flat_map(|tick| (victim.made(tick) - all - 2..=victim.made(tick) + all + 2).map(move |at| (tick, at))).flat_map(|(tick, at)| {
        // The one that goes along is taken by its carrier.
        let glue = Glue::from([(Key::Carry(0, 1, at - carrier.made(tick)), true)]);
        go(tick, at, false, &glue).iter().flat_map(|glue| go(tick, at, true, glue)).map(|glue| (tick, at, glue.into_iter().filter(|one| one.1).map(|one| one.0).collect())).collect::<Vec<_>>()
    }).collect()
}

/// What the first of two twins does in these lives, if each round begins with both at rest here, and the order only decides which of them fires now.
fn racer(team: &Team, found: &Found, tick: i32, rest: Piston) -> Option<Racer> {
    let (c, all) = (team.c(), team.words[0].made(team.c()));
    // The one thing that has to be known about others is that the mover of its carrier is in the other chunk.
    let mut over = found.answers.iter().filter(|one| matches!(one.0, Key::Over(..)) && *one.1 != NO);
    if !over.all(|(key, code)| *key == Key::Over(1, tick) && code & 1 == 1) { return None; }
    let mut ways = BTreeSet::new();
    // Per course so far: where it is now, when it moved, and when it fired and came back.
    let start = vec![rest, rest];
    let mut todo = vec![(0, start.clone(), Bits::default(), vec![], vec![])];
    while let Some((k, now, moves, fired, back)) = todo.pop() {
        let t = (tick + k) % c;
        if k == c {
            let (&[fire], &[back]) = (&fired[..], &back[..]) else { return None };
            if now != start { return None; }
            ways.insert((fire != tick, moves, Shot { fire: fire % c, hold: back - fire - 2 }));
            continue;
        }
        for next in found.lives.get(&(t, now.clone()))? {
            let (q, old) = (next[0], now[0]);
            let went = q.at + if t + 1 == c { all } else { 0 } > old.at;
            let more = |list: &[i32], stage: Stage| -> Vec<i32> { list.iter().copied().chain((q.stage == stage && old.stage != stage).then_some(tick + k)).collect() };
            todo.push((k + 1, next.clone(), if went { moves.clone().or(&Bits::one(t as usize)) } else { moves.clone() }, more(&fired, Stage::Fired), more(&back, Stage::Back)));
        }
    }
    let ways: Vec<_> = ways.into_iter().collect();
    let [(false, one, first), (true, two, second)] = &ways[..] else { return None };
    Some(Racer { tick, first: (one.clone(), *first), second: (two.clone(), *second) })
}

fn finish(now: &mut Moment, s: usize) {
    now.going &= !(1 << s);
    for q in &mut now.team {
        if q.by == Some(s as u8) { q.by = None; }
    }
}

/// What a team does that a pair with two roles cannot.
#[derive(Debug, PartialEq, Eq)]
pub struct Traits {
    /// The ticks at which the order decides what comes next.
    pub races: Vec<i32>,
    /// The most members that can sit out a whole round, each on its own.
    pub spare: usize,
    /// In how many states the team can be when it is in the fewest: 1 if every round starts the same.
    pub states: usize,
}

pub fn traits(c: i32, lives: &Lives) -> Traits {
    // Members of a team that change places are the same.
    let like = |team: &Vec<Piston>| { let mut team = team.clone(); team.sort(); team };
    let races = (0..c).filter(|&t| lives.iter().any(|(state, next)| state.0 == t && next.len() > 1)).collect();
    let states = (0..c).map(|t| lives.keys().filter(|state| state.0 == t).map(|state| like(&state.1)).collect::<HashSet<_>>().len()).min().unwrap_or(0);
    let n = lives.keys().next().map_or(0, |state| state.1.len());
    let idle = |i: usize| {
        lives.keys().filter(|state| state.0 == 0).any(|first| {
            let mut now: HashSet<Vec<Piston>> = HashSet::from([first.1.clone()]);
            for t in 0..c {
                now = now.into_iter().flat_map(|team| lives[&(t, team)].clone()).filter(|team| team[i].stage != Stage::Fired).collect();
            }
            !now.is_empty()
        })
    };
    Traits { races, spare: (0..n).filter(|&i| idle(i)).count(), states }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::construct::timing::word;

    /// The moves that others make, the least that a team needs, and what is special about it, for all its lives that start with everybody at the same place.
    fn lives(words: &[&str], twins: &[usize], members: &[Member], t: i32, at: i32) -> Vec<(Vec<i32>, Traits)> {
        let words: Vec<Track> = words.iter().map(|w| Track::new(w.len() as i32, word(w))).collect();
        let team = Team { words: &words, twins, members: members.to_vec(), first: None, up: false };
        let start = vec![Piston { at, stage: Stage::Rest, by: None, moves: false, angry: false }; members.len()];
        team.homes(0, 3).iter().flat_map(|home| team.search(home, t, &start)).map(|one| {
            let others = one.answers.keys().filter_map(|key| if let Key::Others(_, t) = key { Some(*t) } else { None }).collect();
            (others, traits(words[0].c, &one.lives))
        }).collect()
    }

    #[test]
    fn of_two_stickies_over_a_border_one_fires_and_the_other_goes_along() {
        let sticky = |half, front| Member { half, sticky: true, class: 0, names: vec![2, front] };
        let words = ["10000010", "10000010", "00101000"];
        let found = lives(&words, &[1, 0, 2], &[sticky(false, 0), sticky(true, 1)], 0, 2);
        assert!(!found.is_empty() && found.iter().all(|one| *one == (vec![], Traits { races: vec![0], spare: 0, states: 1 })), "{found:?}");
        // Without the border between them they sometimes both fire.
        assert!(lives(&words, &[1, 0, 2], &[sticky(false, 0), sticky(false, 1)], 0, 2).iter().all(|one| !one.0.is_empty()));
    }

    #[test]
    fn of_two_racers_either_one_fires_when_the_carriers_go() {
        let track = |text: &str| Track::new(text.len() as i32, word(text));
        let found = racers(Heading::Up, &track("10100000"), &track("00001010"), true);
        assert_eq!(found.iter().map(|one| (one.tick, one.hits(8, true))).collect::<Vec<_>>(), [(6, [0, 2])]);
        let Racer { first, second, .. } = &found[0];
        assert!(!first.0.has(6) && second.0.has(6) && first.1 == Shot { fire: 6, hold: 0 } && second.1 == Shot { fire: 0, hold: 0 });
        // With power from a segment that moves in another way there are more.
        assert_eq!(racers(Heading::Up, &track("101000101000"), &track("000010101010"), true).iter().map(|one| one.hits(12, true)).collect::<Vec<_>>(), [[0, 2]]);
        assert!(racers(Heading::Sideways, &track("10100000"), &track("00001010"), true).is_empty());
    }

    #[test]
    fn pushers_in_a_row_take_turns_by_chance() {
        for n in 2..=3 {
            let pusher = Member { half: false, sticky: false, class: 0, names: vec![0, 1] };
            let found = lives(&["101010100000", "000010101010"], &[0, 1], &vec![pusher; n], 0, -1);
            assert!(found.iter().any(|one| one.0.len() == 4 - n), "{n}");
        }
    }
}
