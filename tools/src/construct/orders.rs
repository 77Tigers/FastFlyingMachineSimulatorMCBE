//! What a piston can do between segments of which only the moves are known, when nothing about the order of updates is taken for granted. Glue is put
//! around it only where it needs some, every order is followed, and what is left is glue with which it is home in time in all of them, having
//! moved nothing that should not move. This has pistons that two segments carry, that go along by chance, and that shove what they push.
//!
//! A shove: a pusher that is in, right behind its victim, goes along with another segment, and the victim is taken along by that stroke.
use super::bits::Bits;
use super::physics::{Atom, Carry, Piston, Role, Track, World};
use super::plan::Near;
use std::collections::BTreeSet;

/// Glue near a piston: `dx` further than that when it fires.
type Cell = Near;

/// A piston with the glue that it needs.
#[derive(Clone, Debug)]
pub struct Spot {
    pub pull: bool,
    pub hold: i32,
    /// Is a block that is not glue between it and the glue that it pushes?
    pub plate: bool,
    /// Glue that has to be there, besides the block that it pushes or pulls.
    pub glue: Vec<Cell>,
    /// The ticks at which it shoves its victim.
    pub shoves: Bits,
    /// The ticks at which it moves, one for every way in which it can go.
    pub courses: Vec<Bits>,
}

/// What it does while the glue is chosen: how far it is, and whether it started a move in the last tick.
type State = (i32, bool);

/// The search for one move of a segment.
pub struct Orders<'a> {
    words: &'a [Track],
    c: i32,
    m: i32,
    victim: usize,
    pull: bool,
    hold: i32,
    plate: bool,
    /// The tick at which it fires, and where the block is then that it pushes or pulls.
    fire: i32,
    contact: i32,
    /// Is all glue known? Then what is not there is not there.
    closed: bool,
    known: Vec<(Cell, bool)>,
    /// Per tick after it fired whether it shoves then, as far as that is known.
    shoves: Vec<Option<bool>>,
    /// Blocks behind it that are not glue: they push it along, nothing else.
    solid: Vec<Cell>,
    found: BTreeSet<(Vec<(usize, bool, i32)>, Bits)>,
    out: Vec<Spot>,
    pub steps: usize,
    pub most: usize,
}

impl<'a> Orders<'a> {
    pub fn new(words: &'a [Track], victim: usize, tick: i32, pull: bool, hold: i32, plate: bool) -> Self {
        let c = words[victim].c;
        let fire = tick - if pull { 2 + hold } else { 0 };
        let contact = if pull { -2 - (words[victim].made(tick) - words[victim].made(fire)) } else { 1 };
        Orders {
            words, c, m: words[victim].made(c), victim, pull, hold, plate, fire, contact, closed: false, known: vec![], shoves: vec![None; c as usize], solid: vec![],
            found: BTreeSet::new(), out: vec![], steps: 0, most: usize::MAX,
        }
    }

    /// All spots for it, unless that takes more than `most` steps. Then the second one is false.
    pub fn all(&mut self) -> (Vec<Spot>, bool, usize) {
        self.go(0, &[(0, false)], 0, &mut vec![]);
        // Of spots with the same shoves only those without glue too many.
        let all = std::mem::take(&mut self.out);
        let has = |a: &Spot, b: &Spot| a.shoves == b.shoves && a.courses == b.courses && b.glue.len() < a.glue.len() && b.glue.iter().all(|cell| a.glue.contains(cell));
        let out = all.iter().filter(|a| !all.iter().any(|b| has(a, b))).cloned().collect();
        (out, self.steps < self.most, self.steps)
    }

    /// Does it always get home with exactly this glue, and other blocks behind it? `shoves`: the ticks at which it shoves its victim.
    pub fn with(mut self, glue: &[Cell], solid: &[Cell], shoves: &Bits) -> Option<Spot> {
        self.closed = true;
        self.known = glue.iter().map(|&cell| (cell, true)).collect();
        self.solid = solid.to_vec();
        self.shoves = (0..self.c).map(|tau| Some(shoves.has((self.fire + tau).rem_euclid(self.c) as usize))).collect();
        self.go(0, &[(0, false)], 0, &mut vec![]);
        self.out.pop()
    }

    fn made(&self, s: usize, tau: i32) -> i32 {
        self.words[s].made(self.fire + tau) - self.words[s].made(self.fire)
    }
    fn since(&self, tau: i32) -> i32 {
        if tau < 2 { tau } else { (tau - self.hold).max(1) }
    }
    fn is(&self, cell: Cell) -> Option<bool> {
        if cell == (Near { segment: self.victim, side: false, dx: self.contact }) {
            return Some(true);
        }
        self.known.iter().find(|k| k.0 == cell).map(|k| k.1).or(self.closed.then_some(false))
    }

    /// Goes on with glue that is not there, if none of it is known to be. Afterwards nothing is known of it again.
    fn without(&mut self, cells: &[Cell], then: impl FnOnce(&mut Self)) {
        if cells.iter().any(|&cell| self.is(cell) == Some(true)) {
            return;
        }
        let before = self.known.len();
        for &cell in cells {
            if self.is(cell).is_none() { self.known.push((cell, false)); }
        }
        then(self);
        self.known.truncate(before);
    }

    /// Can one that never goes along when it can stay still get home from here?
    fn hopeless(&self, tau: i32, (p, moved): State) -> bool {
        let start = tau.max(4 + self.hold) + i32::from(moved && tau >= 4 + self.hold);
        // It rides at most every other tick then, the last time two ticks before it fires again.
        let rides = ((self.c - 2 - start).div_euclid(2) + 1).max(0);
        p > self.m || p + rides < self.m
    }

    /// Goes on from tick `tau` with the states from the i-th on. `next`: those of the next tick.
    fn go(&mut self, tau: i32, states: &[State], i: usize, next: &mut [State]) {
        self.steps += 1;
        if self.steps >= self.most {
            return;
        }
        if i == states.len() {
            let mut now = next.to_vec();
            now.sort_unstable();
            now.dedup();
            if now.iter().any(|&state| self.hopeless(tau + 1, state) || self.hit(tau + 1, state.0)) {
                return;
            }
            if tau + 1 == self.c {
                if now == [(self.m, false)] { self.add(); }
                return;
            }
            return self.go(tau + 1, &now, 0, &mut vec![]);
        }
        let (p, moved) = states[i];
        let (since, y) = (self.since(tau), self.victim);
        let on = |s: &mut Self, news: &[State]| {
            let mut next = next.to_vec();
            next.extend(news);
            s.go(tau, states, i + 1, &mut next);
        };
        let (stay, ride) = ((p, false), (p + 1, true));
        // Every place where glue would take it along now.
        let moving: Vec<usize> = (0..self.words.len()).filter(|&s| self.words[s].goes(self.fire + tau)).collect();
        let near = |me: &Self, s: usize, gap: Option<i32>| Near { segment: s, side: gap.is_none(), dx: p + gap.unwrap_or(0) - me.made(s, tau) };
        let behind: Vec<Cell> = moving.iter().map(|&s| near(self, s, Some(-1))).collect();
        let front: Vec<Cell> = moving.iter().map(|&s| near(self, s, Some(1))).collect();
        let beside: Vec<Cell> = moving.iter().map(|&s| near(self, s, None)).collect();
        let touches = !self.pull && self.contact + self.made(y, tau) - p == 1;
        let is_contact = |cell: &Cell, contact: i32| cell.segment == y && !cell.side && cell.dx == contact;
        let pushed = self.solid.iter().any(|cell| behind.contains(cell));
        if since < 3 {
            // While it fires it stays. When it starts to, nothing may try to take it but what it pushes.
            let own = |cell: &Cell| !self.pull && cell.segment == y;
            let not: Vec<Cell> = if since == 0 { behind.iter().chain(&front).chain(&beside).filter(|cell| !own(cell)).copied().collect() } else { behind };
            if !pushed { self.without(&not, |s| on(s, &[stay])); }
            return;
        }
        let late = since == 3 || moved;
        if since == 3 && (pushed || behind.iter().any(|&cell| self.is(cell) == Some(true))) {
            return;
        }
        let behind = if since == 3 { vec![] } else { behind };
        let goes: &[State] = if late { &[ride, stay] } else { &[ride] };
        let all: Vec<Cell> = behind.iter().chain(&beside).chain(&front).copied().collect();
        if touches {
            let others: Vec<Cell> = all.iter().filter(|cell| cell.segment != y).copied().collect();
            if !self.words[y].goes(self.fire + tau) {
                // It cannot go anywhere.
                if !pushed { self.without(&others, |s| on(s, &[stay])); }
                return;
            }
            let shove = self.shoves[tau as usize];
            if shove != Some(true) && !pushed {
                // It goes with what it pushes.
                let side = beside.iter().find(|cell| cell.segment == y).copied().unwrap();
                self.shoves[tau as usize] = Some(false);
                self.without(&others, |s| {
                    if !s.plate || s.is(side) == Some(true) { return on(s, goes); }
                    if s.is(side).is_none() { s.also(side, |s| on(s, goes)); }
                    s.without(&[side], |s| on(s, &[stay]));
                });
            }
            if shove != Some(false) && !late {
                self.shoves[tau as usize] = Some(true);
                if pushed || others.iter().any(|&cell| self.is(cell) == Some(true)) {
                    on(self, &[ride]);
                } else {
                    let beside: Vec<Cell> = others.iter().filter(|cell| !front.contains(cell)).copied().collect();
                    self.each(&beside, &|s, _| on(s, &[ride]));
                }
            }
            self.shoves[tau as usize] = shove;
            return;
        }
        // Glue in front of it that takes it along: nothing else may, that would shove it into that.
        let carries = |s: &mut Self, cell: Cell, on: &dyn Fn(&mut Self)| {
            let others: Vec<Cell> = all.iter().filter(|other| other.segment != cell.segment && (front.contains(&cell) || front.contains(other))).copied().collect();
            s.without(&others, |s| on(s));
        };
        let there: Vec<Cell> = all.iter().filter(|&&cell| self.is(cell) == Some(true) && !(self.plate && is_contact(&cell, self.contact))).copied().collect();
        let then = |s: &mut Self| on(s, goes);
        if let Some(&cell) = there.iter().find(|cell| front.contains(cell)).or(there.first()) {
            if !(pushed && front.contains(&cell)) { carries(self, cell, &then); }
            return;
        }
        if pushed {
            return self.without(&front, then);
        }
        self.each(&all, &|s, cell| carries(s, cell, &then));
        self.without(&all, |s| on(s, &[stay]));
    }

    /// Goes on with each of these cells in turn, those before it left out: they had their turn, also with all of the others.
    fn each(&mut self, cells: &[Cell], then: &dyn Fn(&mut Self, Cell)) {
        let before = self.known.len();
        for &cell in cells {
            if self.is(cell).is_none() {
                self.also(cell, |s| then(s, cell));
                self.known.push((cell, false));
            }
        }
        self.known.truncate(before);
    }

    fn also(&mut self, cell: Cell, then: impl FnOnce(&mut Self)) {
        self.known.push((cell, true));
        then(self);
        self.known.pop();
    }

    /// Is a block that is known to be there in the same place?
    fn hit(&self, tau: i32, p: i32) -> bool {
        let there = |cell: &Cell| !cell.side && cell.dx + self.made(cell.segment, tau) == p;
        self.contact + self.made(self.victim, tau) == p || self.known.iter().any(|(cell, yes)| *yes && there(cell)) || self.solid.iter().any(there)
    }

    /// Every way in which it can go with the glue that is known now: the ticks at which it moves.
    fn courses(&self) -> Vec<Bits> {
        let mut ways: Vec<(i32, bool, Bits)> = vec![(0, false, Bits::default())];
        for tau in 0..self.c {
            let since = self.since(tau);
            ways = ways.into_iter().flat_map(|(p, moved, by)| {
                let takes = |cell: &Cell, glue: bool| {
                    let gap = cell.dx + self.made(cell.segment, tau) - p;
                    self.words[cell.segment].goes(self.fire + tau) && if cell.side { gap == 0 } else { gap == -1 || glue && gap == 1 }
                };
                let contact = Near { segment: self.victim, side: false, dx: self.contact };
                let taken = since > 2 && (takes(&contact, !self.plate) || self.known.iter().any(|(cell, yes)| *yes && takes(cell, true)) || self.solid.iter().any(|cell| takes(cell, false)));
                let late = since == 3 || moved;
                let on = (p + 1, true, by.clone().or(&Bits::one((self.fire + tau).rem_euclid(self.c) as usize)));
                taken.then_some(on).into_iter().chain((!taken || late).then_some((p, false, by)))
            }).collect();
        }
        ways.into_iter().map(|way| way.2).collect()
    }

    /// One more, if the rules for pistons say so too.
    fn add(&mut self) {
        let mut glue: Vec<Cell> = self.known.iter().filter(|k| k.1).map(|k| k.0).collect();
        glue.sort_unstable();
        let shoves: Bits = (0..self.c).filter(|&tau| self.shoves[tau as usize] == Some(true)).map(|tau| (self.fire + tau).rem_euclid(self.c) as usize).collect();
        if !self.found.insert((glue.iter().map(|g| (g.segment, g.side, g.dx)).collect(), shoves.clone())) {
            return;
        }
        let courses = self.courses();
        if !self.closed && !self.right(&glue, &shoves, &courses) {
            return;
        }
        self.out.push(Spot { pull: self.pull, hold: self.hold, plate: self.plate, glue, shoves, courses });
    }

    /// Does nothing of this get in the way of the piston?
    fn right(&self, glue: &[Cell], shoves: &Bits, courses: &[Bits]) -> bool {
        let (world, q, cells) = self.real(glue, shoves, courses);
        cells.iter().all(|&(atom, side, d)| world.trouble(atom, &q, side, d).next().is_none())
    }

    /// This spot as a piston of a world, with the glue around it: whether that is beside it, and how far along x. All of it at tick 0, from where the
    /// block is that it pushes or pulls.
    pub fn piston(&self, spot: &Spot) -> (Piston, Vec<Near>) {
        let (_, mut q, cells) = self.real(&spot.glue, &spot.shoves, &spot.courses);
        let (_, _, origin) = cells[cells.len() - 1];
        q.roles.iter_mut().for_each(|role| role.x -= origin);
        let glue = spot.glue.iter().zip(&cells).map(|(g, cell)| Near { dx: cell.2 - origin, ..*g }).collect();
        (q, glue)
    }

    fn real(&self, glue: &[Cell], shoves: &Bits, courses: &[Bits]) -> (World, Piston, Vec<(Atom, bool, i32)>) {
        let (c, fire) = (self.c, self.fire.rem_euclid(self.c));
        // At tick 0 everything is so much further back.
        let at_zero = |s: usize, dx: i32| dx - self.words[s].made(fire);
        let mut cells: Vec<(Atom, bool, i32)> = glue.iter().map(|g| (Atom::Glue(g.segment), g.side, at_zero(g.segment, g.dx))).collect();
        cells.push((if self.plate { Atom::Solid(self.victim) } else { Atom::Glue(self.victim) }, false, at_zero(self.victim, self.contact)));
        let world = World { c, segments: self.words.to_vec(), slime: vec![true; self.words.len()], pistons: vec![], together: vec![], relays: vec![], strict: false };
        let roles = courses.iter().map(|moves| {
            let track = Track::new(c, moves.clone());
            let mut role = Role { x: -track.made(fire), track, fire, hold: self.hold, carry: vec![Carry::default(); c as usize], wait: Bits::default(), ago: 0, shoves: shoves.clone() };
            for &(atom, side, d) in &cells {
                let Atom::Glue(s) = atom else { continue };
                for t in world.carried(atom, &role, side, d).iter() { role.carry[t].add(s); }
            }
            role
        }).collect();
        let q = Piston { sticky: self.pull, face: if self.pull { -1 } else { 1 }, victim: self.victim, column: 0, roles };
        (world, q, cells)
    }
}
