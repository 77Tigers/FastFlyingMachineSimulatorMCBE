//! Where new blocks may go: for a whole area at once, or for one place.
use super::joints::Joints;
use super::{Builder, Atom, cell, State, At, Area, Window, code, stamp, lane};

/// So many lists of new atoms are kept with what clashes with them.
const MOST_LISTS: usize = 300;

/// So many clashes a builder keeps at hand, as a power of two: more would not fit in the cache of a processor.
pub(super) const AT_HAND: u32 = 14;

/// For a list of new atoms: the offsets at which they clash with other atoms.
#[derive(Default)]
pub(super) struct Clashes {
    /// Per seat of an atom (`Builder::seats`): which row of `sets` it has, counted from 1, and whether anything beside it clashes.
    rows: Vec<(u32, bool)>,
    /// A row: the sets of all new atoms for the same lane, then those for the lanes beside it.
    sets: Vec<u64>,
}

impl Builder<'_> {
    /// The offsets that clash, in the same lane and beside it, see `Tables::key`. Those that were asked for lately are at hand.
    fn table(&self, joints: Option<&Joints>, a: Atom, b: Atom, same: bool) -> (&[cell::Cell<u64>], &[cell::Cell<u64>]) {
        let look = self.tables.key(self.plan, joints, a, b, same);
        let (key, apart) = (look.key, look.apart);
        let long = 1 + 2 * self.tables.words;
        let place = (key.wrapping_mul(0x9e37_79b9_7f4a_7c15) >> (64 - AT_HAND)) as usize * long;
        let place = &self.at_hand[place..place + long];
        if place[0].get() != key {
            let mut sets = [0; 8];
            let mut more = vec![];
            let sets = if long <= sets.len() { &mut sets[1..long] } else { more.resize(long - 1, 0); &mut more[..] };
            self.tables.clash(&look, sets);
            place[0].set(key);
            place[1..].iter().zip(sets).for_each(|(to, set)| to.set(*set));
        }
        let (here, beside) = place[1..].split_at(self.tables.words);
        (here, if apart { &[] } else { beside })
    }

    /// Where each of `news` may go within the area: a board each, in `out`. What it says outside of the area means nothing.
    pub(super) fn free(&mut self, state: &State, atoms: &[(Atom, At)], news: &[Atom], area: &Area, w: &Window, out: &mut Vec<u64>) {
        // Nearly always one number is enough for a lane, and one for a set of offsets: that goes faster.
        if w.words == 1 && self.tables.words == 1 {
            self.free_in::<true>(state, atoms, news, area, w, out);
        } else {
            self.free_in::<false>(state, atoms, news, area, w, out);
        }
    }

    fn free_in<const SMALL: bool>(&mut self, state: &State, atoms: &[(Atom, At)], news: &[Atom], area: &Area, w: &Window, out: &mut Vec<u64>) {
        let (words, long) = if SMALL { (1, 1) } else { (w.words, self.tables.words) };
        // For every lane and each of `news`: what is wrong there.
        let (count, (high, wide)) = (news.len(), area.size());
        let one = count * words;
        let line = (wide + 2) * one;
        // With room at both ends, so that what is beside a lane at the edge is in there too.
        let first = line + one;
        let mut bad = std::mem::take(&mut self.bad);
        bad.clear();
        bad.resize((high + 4) * line + 2 * one, 0u64);
        // The same lists of `news` come back again and again.
        let joints = self.joints(state);
        let key = (news.iter().map(|&new| code(self.n, self.plan.spots.len(), new)).collect(), joints.map(|j| j.number));
        if self.clashes.len() > MOST_LISTS {
            self.clashes.clear();
        }
        let Clashes { mut rows, mut sets } = self.clashes.remove(&key).unwrap_or_default();
        // Half of a row of `sets`.
        let half = count * long;
        // Glue that must have the same material sticks together too: those rows are made anew every time.
        let glue: Vec<(usize, usize)> = news.iter().enumerate().filter_map(|(k, &new)| if let Atom::Glue(s) = new { Some((k, s)) } else { None }).collect();
        let mut stuck: Vec<Option<Vec<u64>>> = vec![None; self.n];
        for &(atom, (i, x)) in atoms {
            let Some((a, b)) = area.spot(i) else { continue };
            let seat = &mut self.seats[code(self.n, self.plan.spots.len(), atom)];
            if *seat == 0 {
                self.seated += 1;
                *seat = self.seated;
            }
            let seat = *seat as usize - 1;
            if seat >= rows.len() { rows.resize(self.seated as usize, (0, false)); }
            let row = &mut rows[seat];
            if row.0 == 0 {
                let from = sets.len();
                sets.resize(from + 2 * half, 0);
                for (k, &new) in news.iter().enumerate() {
                    let (here, beside) = self.table(joints, atom, new, matches!((atom, new), (Atom::Glue(s), Atom::Glue(t)) if s == t));
                    sets[from + k * long..].iter_mut().zip(here).for_each(|(to, set)| *to = set.get());
                    sets[from + half + k * long..].iter_mut().zip(beside).for_each(|(to, set)| *to = set.get());
                }
                *row = ((sets.len() / 2 / half) as u32, sets[from + half..].iter().any(|&s| s != 0));
            }
            let mut row = *row;
            let mut sets = &sets[(row.0 as usize - 1) * 2 * half..row.0 as usize * 2 * half];
            if let Atom::Glue(t) = atom {
                if glue.iter().any(|&(_, s)| s != t && state.ties.alike(s, t)) {
                    row.1 = true;
                    sets = stuck[t].get_or_insert_with(|| {
                        let mut sets = sets.to_vec();
                        for &(k, s) in glue.iter().filter(|g| g.1 != t && state.ties.alike(g.1, t)) {
                            let touch = self.tables.touch(joints, t, s);
                            for j in 0..long {
                                sets[k * long + j] |= touch[j];
                                sets[half + k * long + j] |= touch[long + j];
                            }
                        }
                        sets
                    });
                }
            }
            let by = w.along(x) - self.tables.middle;
            let mut add = |at: usize, sets: &[u64]| {
                let bad = &mut bad[at..at + one];
                if SMALL {
                    let (up, down) = (by.max(0), (-by).max(0));
                    bad.iter_mut().zip(sets).for_each(|(bad, set)| *bad |= set << up >> down);
                } else {
                    bad.chunks_exact_mut(words).zip(sets.chunks_exact(long)).for_each(|(bad, set)| stamp(bad, set, by));
                }
            };
            let (at, (here, beside)) = (first + a * line + b * one, sets.split_at(half));
            add(at, here);
            if row.1 {
                for at in [at - one, at + one, at - line, at + line] { add(at, beside); }
            }
        }
        self.clashes.insert(key, Clashes { rows, sets });
        out.resize(out.len().max(count * w.size()), 0);
        let inside: Vec<u64> = (0..words).map(|k| area.bits(w, k)).collect();
        for (a, lanes) in area.rows(w).enumerate() {
            let bad = &bad[first + (a + 1) * line + one..];
            for (k, out) in out.chunks_exact_mut(w.size()).take(count).enumerate() {
                if self.stays(news[k]) {
                    out[lanes.clone()].fill(0);
                    continue;
                }
                if SMALL {
                    out[lanes.clone()].iter_mut().zip(bad[k..].iter().step_by(count)).for_each(|(out, bad)| *out = !bad & inside[0]);
                } else {
                    for (b, out) in out[lanes.clone()].chunks_exact_mut(words).enumerate() {
                        let bad = &bad[(b * count + k) * words..];
                        (0..words).for_each(|j| out[j] = !bad[j] & inside[j]);
                    }
                }
            }
        }
        self.bad = bad;
    }

    /// Would this be one more block for a segment that keeps the ones that it has?
    fn stays(&self, new: Atom) -> bool {
        matches!(new, Atom::Glue(s) | Atom::Solid(s) | Atom::Slick(s) if self.plan.fixed[s])
    }

    pub(super) fn allowed(&self, state: &State, atoms: &[(Atom, At)], new: Atom, at: At) -> bool {
        self.room(state, atoms, new, at).is_some()
    }

    /// May it go there? For glue also says which other segments it would stick to if they were of the same material.
    pub(super) fn room(&self, state: &State, atoms: &[(Atom, At)], new: Atom, at: At) -> Option<Vec<u32>> {
        if self.stays(new) {
            return None;
        }
        let (here, middle) = (lane(at.0), self.tables.middle);
        let (joints, mut touched) = (self.joints(state), vec![]);
        for &(atom, (i, x)) in atoms {
            let to = lane(i);
            let apart = (here.0 - to.0).abs() + (here.1 - to.1).abs();
            if apart > 1 || (at.1 - x).abs() > middle {
                continue;
            }
            let bit = (at.1 - x + middle) as usize;
            let bad = |same: bool| {
                let (here, beside) = self.table(joints, atom, new, same);
                (if apart == 0 { here } else { beside }).get(bit / 64).is_some_and(|set| set.get() >> (bit % 64) & 1 == 1)
            };
            match (atom, new) {
                (Atom::Glue(t), Atom::Glue(s)) if s != t => {
                    if bad(false) {
                        return None;
                    }
                    let touch = self.tables.touch(joints, t, s)[apart as usize * self.tables.words + bit / 64];
                    if touch >> (bit % 64) & 1 == 1 && !touched.contains(&(t as u32)) {
                        touched.push(t as u32);
                    }
                }
                _ if bad(true) => return None,
                _ => (),
            }
        }
        let Atom::Glue(s) = new else { return Some(touched) };
        state.ties.fits(s, &touched).then_some(touched)
    }
}
