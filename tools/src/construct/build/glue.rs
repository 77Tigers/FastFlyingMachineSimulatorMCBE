//! The glue of one segment: what joins its pieces, and what it can do without.
use super::{Bits, At, ROW, State, Kind, around, holders, Builder, Area, Window, Atom, spread};

/// So many times another path is looked for, if two materials are not enough for the first one.
const AGAIN: usize = 3;
/// A path is first looked for with at most so many blocks.
const PATH: i32 = 4;

/// Some of the blocks of a segment. Nearly all segments have so few that a number is enough for that, which is much faster.
trait Set: Clone + Default + PartialEq {
    fn add(&mut self, i: usize);
    fn has(&self, i: usize) -> bool;
    fn first(&self) -> Option<usize>;
    fn count(&self) -> usize;
    fn or(self, other: &Self) -> Self;
    fn and(self, other: &Self) -> Self;
    fn minus(self, other: &Self) -> Self;
}

macro_rules! numbers {
    ($($t:ty)*) => {$(impl Set for $t {
        #[inline]
        fn add(&mut self, i: usize) {
            *self |= 1 << i;
        }
        #[inline]
        fn has(&self, i: usize) -> bool {
            self >> i & 1 == 1
        }
        #[inline]
        fn first(&self) -> Option<usize> {
            (*self != 0).then(|| self.trailing_zeros() as usize)
        }
        #[inline]
        fn count(&self) -> usize {
            self.count_ones() as usize
        }
        #[inline]
        fn or(self, other: &Self) -> Self {
            self | other
        }
        #[inline]
        fn and(self, other: &Self) -> Self {
            self & other
        }
        #[inline]
        fn minus(self, other: &Self) -> Self {
            self & !other
        }
    })*};
}
numbers!(u64 u128);

impl Set for Bits {
    fn add(&mut self, i: usize) {
        self.add(i);
    }
    fn has(&self, i: usize) -> bool {
        self.has(i)
    }
    fn first(&self) -> Option<usize> {
        self.first()
    }
    fn count(&self) -> usize {
        self.count()
    }
    fn or(self, other: &Self) -> Self {
        self.or(other)
    }
    fn and(self, other: &Self) -> Self {
        self.and(other)
    }
    fn minus(self, other: &Self) -> Self {
        self.minus(other)
    }
}

/// The blocks that a test is true for.
fn which<T: Set>(glue: &[At], test: impl Fn(At) -> bool) -> T {
    let mut out = T::default();
    glue.iter().enumerate().filter(|g| test(*g.1)).for_each(|(i, _)| out.add(i));
    out
}

/// For every block: which blocks are next to it.
fn neighbours<T: Set>(glue: &[At]) -> Vec<T> {
    let mut out = vec![T::default(); glue.len()];
    for i in 0..glue.len() {
        for j in 0..i {
            let (lanes, x) = (glue[i].0.abs_diff(glue[j].0), glue[i].1.abs_diff(glue[j].1));
            if (lanes == 0 && x == 1) || (x == 0 && (lanes == 1 || lanes == ROW)) {
                out[i].add(j);
                out[j].add(i);
            }
        }
    }
    out
}

/// The piece that the first of these blocks is in.
fn piece<T: Set>(next_to: &[T], blocks: &T) -> T {
    blocks.first().map_or_else(T::default, |i| piece_of(next_to, blocks, i))
}

fn piece_of<T: Set>(next_to: &[T], blocks: &T, first: usize) -> T {
    let (mut piece, mut todo) = (T::default(), T::default());
    todo.add(first);
    while let Some(i) = todo.first() {
        piece.add(i);
        todo = todo.or(&next_to[i]).and(blocks).minus(&piece);
    }
    piece
}

/// For every block the number of the piece that it is in, the one of the first block is 0.
pub(super) fn pieces(glue: &[At]) -> Vec<usize> {
    fn all<T: Set>(glue: &[At]) -> Vec<usize> {
        let (next_to, mut left, mut out) = (neighbours::<T>(glue), which::<T>(glue, |_| true), vec![0; glue.len()]);
        for k in 0.. {
            let one = piece(&next_to, &left);
            if one == T::default() {
                break;
            }
            (0..glue.len()).filter(|&i| one.has(i)).for_each(|i| out[i] = k);
            left = left.minus(&one);
        }
        out
    }
    match glue.len() {
        0..=64 => all::<u64>(glue),
        65..=128 => all::<u128>(glue),
        _ => all::<Bits>(glue),
    }
}

/// How the glue of a segment moves as one without being in one piece: its other blocks push the glue in front of them, if glue takes them along. That does not work the other way around, so
/// whatever is pushed like that must not be hit by a piston itself.
#[derive(Default)]
pub(super) struct Bridges {
    /// Where pistons hit it.
    struck: Vec<At>,
    /// Glue with such a block behind it, and the places of glue that can take that block along.
    fronts: Vec<(At, Vec<At>)>,
}

/// Does a stroke that hits the first struck block move all of these?
fn moves_all<T: Set>(next_to: &[T], blocks: &T, struck: &T, fronts: &[(usize, T)]) -> bool {
    let Some(first) = struck.clone().and(blocks).first() else { return false };
    let mut there = piece_of(next_to, blocks, first);
    while let Some(next) = fronts.iter().find(|(front, by)| blocks.has(*front) && !there.has(*front) && by.clone().and(&there) != T::default()) {
        let more = piece_of(next_to, blocks, next.0);
        if more.clone().and(struck) != T::default() {
            return false;
        }
        there = there.or(&more);
    }
    there == *blocks
}

/// Which of these blocks of segment s stay, if as many as possible go and all that stay hang together. `keep`: those that have to stay. `hung`:
/// what hangs on the glue.
fn thin<T: Set>(state: &State, s: usize, glue: &[At], keep: &[At], hung: &[(Kind, At)], bridges: &Bridges) -> Vec<bool> {
    let next_to = neighbours::<T>(glue);
    let fixed: T = which(glue, |at| keep.contains(&at));
    let holds: Vec<T> = hung.iter().map(|&(kind, o)| holders(kind, o).collect::<Vec<_>>()).map(|near| which(glue, |at| near.contains(&at))).collect();
    let struck: T = which(glue, |at| bridges.struck.contains(&at));
    let fronts: Vec<(usize, T)> = bridges.fronts.iter().filter_map(|(front, by)| Some((glue.iter().position(|at| at == front)?, which(glue, |at| by.contains(&at))))).collect();
    // Blocks that are images of each other go together.
    let together: Vec<T> = glue.iter().enumerate().map(|(i, &at)| {
        let mut all = T::default();
        all.add(i);
        for image in state.blocks(s, at).skip(1).filter(|image| image.0 == s) {
            glue.iter().position(|&at| at == image.1).into_iter().for_each(|i| all.add(i));
        }
        all
    }).collect();
    let none = T::default();
    let mut there: T = which(glue, |_| true);
    loop {
        let before = there.clone();
        for i in (0..glue.len()).filter(|&i| together[i].clone().and(&fixed) == none) {
            let rest = there.clone().minus(&together[i]);
            if rest != there && holds.iter().all(|h| h.clone().and(&there) == none || h.clone().and(&rest) != none)
                && if fronts.is_empty() { (next_to[i].clone().and(&rest).count() < 2 && together[i].count() == 1) || piece(&next_to, &rest) == rest } else { moves_all(&next_to, &rest, &struck, &fronts) } {
                there = rest;
            }
        }
        if there == before {
            return (0..glue.len()).map(|i| there.has(i)).collect();
        }
    }
}

impl Builder<'_> {
    /// See `Bridges`. None where other segments shove this one along or it shoves them: those have to touch it in the right place.
    fn bridges(&self, state: &State, s: usize) -> Bridges {
        if !state.joined.is_empty() {
            return Bridges::default();
        }
        let fronts: Vec<_> = Self::hung(state, s).into_iter().filter(|(_, at)| state.glue[s].contains(&(at.0, at.1 + 1))).map(|(kind, at)| ((at.0, at.1 + 1), holders(kind, at).collect())).collect();
        if fronts.is_empty() {
            return Bridges::default();
        }
        let hits = state.pistons.iter().map(|p| { let want = &self.plan.spots[p.spot]; (self.plan.world.pistons[p.spot].victim, (p.at.0, p.at.1 + want.contact + want.plate)) });
        let struck: Vec<At> = state.seen(s, hits).collect();
        if struck.is_empty() { Bridges::default() } else { Bridges { struck, fronts } }
    }

    /// For every block of glue of segment s the number of the part that it is in, where the parts do not move along with each other. That of the first one is 0.
    fn apart(&self, state: &State, s: usize) -> Vec<usize> {
        let glue = &state.glue[s];
        let mut out = pieces(glue);
        if out.iter().all(|&piece| piece == 0) {
            return out;
        }
        let Bridges { struck, fronts } = self.bridges(state, s);
        let of = |at: &At| glue.iter().position(|one| one == at);
        let hit: Vec<usize> = struck.iter().filter_map(of).map(|i| out[i]).collect();
        let Some(&first) = hit.first() else { return out };
        let mut there = vec![first];
        while let Some(next) = fronts.iter().find_map(|(front, by)| {
            let piece = out[of(front)?];
            (!there.contains(&piece) && !hit.contains(&piece) && by.iter().filter_map(of).any(|i| there.contains(&out[i]))).then_some(piece)
        }) {
            there.push(next);
        }
        for piece in &mut out {
            *piece = if there.contains(piece) { 0 } else { *piece + 1 };
        }
        out
    }

    /// Does all glue of segment s move along with each other?
    pub(super) fn whole(&self, state: &State, s: usize) -> bool {
        self.apart(state, s).iter().all(|&part| part == 0)
    }

    /// Joins all pieces of segment s, its power blocks included, each time by the shortest path.
    pub(super) fn connect(&mut self, state: &mut State, s: usize) -> bool {
        if state.glue[s].is_empty() {
            // So far it is only a power block: start with glue beside that.
            let Some((kind, source)) = Self::hung(state, s).first().copied() else { return true };
            let (atoms, mut beside) = (self.atoms(state), holders(kind, source).collect::<Vec<_>>());
            self.mixer.shuffle(&mut beside);
            if !beside.iter().any(|&at| self.put(state, &atoms, s, at)) {
                return false;
            }
        }
        let mut again = 0;
        'next: loop {
            let glue = &state.glue[s];
            let pieces = self.apart(state, s);
            let mut goals: Vec<At> = glue.iter().zip(&pieces).filter(|p| *p.1 > 0).map(|p| *p.0).collect();
            for (kind, source) in Self::hung(state, s) {
                if !holders(kind, source).any(|at| glue.contains(&at)) {
                    goals.extend(holders(kind, source));
                }
            }
            if goals.is_empty() {
                return true;
            }
            let atoms = self.atoms(state);
            let first: Vec<At> = glue.iter().zip(&pieces).filter(|p| *p.1 == 0).map(|p| *p.0).collect();
            // Nearly all paths are short, and a short one is in a small box, however large the flyer is.
            let (all, mut deep) = (Area::new(&atoms), PATH);
            let (w, layers, end) = loop {
                let mut area = all.clone();
                area.close(&first, deep, Some(deep));
                let w = Window::new(&area, 1);
                let (layers, end) = self.path(state, s, &atoms, (&area, &w), (&first, &goals), if area == all { usize::MAX } else { deep as usize });
                if end.is_some() || area == all {
                    break (w, layers, end);
                }
                deep *= 4;
            };
            let Some(end) = end else { return false };
            // Walk back; any of the shortest paths will do.
            let (mut at, before) = (end, state.glue[s].len());
            for layer in layers.iter().rev() {
                if !state.glue[s].contains(&at) && !self.put(state, &atoms, s, at) {
                    // Every block could go there, but not all of them together. With what is known now another path may do.
                    state.glue.truncate(s, before);
                    again += 1;
                    if again > AGAIN {
                        return false;
                    }
                    continue 'next;
                }
                let back: Vec<At> = around(at).into_iter().filter(|&at| w.has(layer, at)).collect();
                at = back[self.mixer.below(back.len())];
            }
        }
    }

    /// The shortest way for new glue of segment s from `first` to any of `goals` through this area, if one of at most `most` steps is there: where it
    /// ends, and which places can be reached after every step.
    fn path(&mut self, state: &State, s: usize, atoms: &[(Atom, At)], (area, w): (&Area, &Window), (first, goals): (&[At], &[At]), most: usize) -> (Vec<Vec<u64>>, Option<At>) {
        let mut goal = w.board();
        for &at in goals { w.set(&mut goal, at); }
        let mut free = std::mem::take(&mut self.free);
        self.free(state, atoms, &[Atom::Glue(s)], area, w, &mut free);
        for &at in &state.glue[s] { w.set(&mut free, at); }
        let mut front = w.board();
        for &at in first { w.set(&mut front, at); }
        let mut seen = front.clone();
        let mut layers = vec![front];
        let mut end = None;
        while layers.len() <= most {
            let mut next = w.board();
            let (mut any, mut hits) = (false, vec![]);
            // After so many steps it can only be in these lanes.
            let mut near = area.clone();
            near.close(first, layers.len() as i32, None);
            spread(w, layers.last().unwrap(), &near, |i, cells| {
                next[i] = cells & free[i] & !seen[i];
                any |= next[i] != 0;
                let mut hit = next[i] & goal[i];
                while hit != 0 {
                    hits.push((i, hit.trailing_zeros()));
                    hit &= hit - 1;
                }
            });
            if !hits.is_empty() {
                let (i, bit) = hits[self.mixer.below(hits.len())];
                end = Some(w.at(i, bit));
                break;
            }
            if !any {
                break;
            }
            near.each(w, |i| seen[i] |= next[i]);
            layers.push(next);
        }
        self.free = free;
        (layers, end)
    }

    /// Joins the pieces of these segments, and adds the images of everything that is new compared with `before`.
    pub(super) fn join(&mut self, before: &State, next: &mut State, touched: &[usize]) -> Option<()> {
        if self.loose {
            return self.repeat(before, next);
        }
        touched.iter().all(|&s| self.connect(next, s)).then_some(())?;
        self.repeat(before, next)?;
        // The first glue of a segment that is its own image may lie apart from its image.
        if next.symmetry.is_some() && !touched.iter().all(|&s| self.whole(next, s)) {
            let half = next.clone();
            touched.iter().all(|&s| self.connect(next, s)).then_some(())?;
            self.repeat(&half, next)?;
        }
        self.stands_still(next).then_some(())
    }

    /// The glue of segment s that pistons need, or that power goes through, also where only its images have those.
    pub(super) fn needed(&self, state: &State, s: usize) -> Vec<At> {
        let pistons = state.pistons.iter().flat_map(|p| p.needs.iter().copied());
        let held = state.sources.iter().flatten().filter_map(|o| self.held(state, o)).flatten();
        state.seen(s, pistons.chain(state.sources.iter().flatten().filter_map(|o| Some((self.passer(o), o.through?)))).chain(held)).collect()
    }

    /// Where the blocks are that hang on the glue of segment s, also those that only its images have.
    fn hung(state: &State, s: usize) -> Vec<(Kind, At)> {
        state.own().flat_map(|o| state.seen(s, std::iter::once((o.segment, o.at))).map(|at| (o.kind, at))).collect()
    }

    /// Leaves only the glue of segment s that is needed.
    pub(super) fn bare(&self, state: &mut State, s: usize) {
        if self.plan.fixed[s] {
            return;
        }
        let keep = self.needed(state, s);
        let glue: Vec<At> = state.glue[s].iter().copied().filter(|at| keep.contains(at)).collect();
        state.glue.set(s, &glue);
    }

    /// Takes away the glue of segment s and its images that nothing needs.
    pub(super) fn prune(&mut self, state: &mut State, s: usize) {
        if self.plan.fixed[s] {
            return;
        }
        if self.loose {
            for s in state.segments(s).collect::<Vec<_>>() {
                self.bare(state, s);
            }
            return;
        }
        let keep = self.needed(state, s);
        let (hung, bridges) = (Self::hung(state, s), self.bridges(state, s));
        let mut glue = state.glue[s].to_vec();
        self.mixer.shuffle(&mut glue);
        let mut stays = match glue.len() {
            0..=64 => thin::<u64>(state, s, &glue, &keep, &hung, &bridges),
            65..=128 => thin::<u128>(state, s, &glue, &keep, &hung, &bridges),
            _ => thin::<Bits>(state, s, &glue, &keep, &hung, &bridges),
        }.into_iter();
        glue.retain(|_| stays.next() == Some(true));
        for other in state.segments(s).skip(1).collect::<Vec<_>>() {
            state.glue.set(other, &[]);
        }
        for (to, at) in glue.iter().flat_map(|&at| state.blocks(s, at)).filter(|b| b.0 != s).collect::<Vec<_>>() {
            if !state.glue[to].contains(&at) {
                state.glue.push(to, at);
            }
        }
        state.glue.set(s, &glue);
    }
}
