//! Where things are. A lane is one number, and everything is somewhere near `MIDDLE`, with room on all sides for a flyer of any size. A search for
//! places only looks at a box around the flyer (`Window`): its boards have 64 bits per number along x, and as many numbers per lane as the flyer is long.
use super::{beyond, loads, Atom};
use crate::construct::layout::{Kind, Lane};
use crate::construct::plan::Near;

/// Lane number and x.
pub(super) type At = (usize, i32);

/// The lane next to one in y has a number so much higher, in z one higher.
pub(super) const ROW: usize = 1 << 16;
pub(super) const SIDE: [usize; 4] = [ROW, ROW.wrapping_neg(), 1, 1usize.wrapping_neg()];
/// Where a flyer starts, in y, z and x.
pub(super) const MIDDLE: i32 = 1 << 15;

/// Free room around the flyer where new blocks may go.
const ROOM: i32 = 2;
/// Nothing can be there.
pub(super) const FAR: u16 = u16::MAX;

pub(super) fn lane(i: usize) -> Lane {
    ((i / ROW) as i32, (i % ROW) as i32)
}
pub(super) fn number(lane: Lane) -> usize {
    (lane.0 as usize).wrapping_mul(ROW).wrapping_add(lane.1 as usize)
}

/// The box in which blocks are placed, its ends included.
#[derive(Clone, Debug, PartialEq)]
pub(super) struct Area {
    y: (i32, i32),
    z: (i32, i32),
    x: (i32, i32),
}

impl Area {
    /// Around all of these, with some room. Without any: the middle.
    pub fn new(atoms: &[(Atom, At)]) -> Self {
        let first = atoms.first().map_or(((MIDDLE, MIDDLE), MIDDLE), |a| (lane(a.1.0), a.1.1));
        let mut area = Area { y: (first.0.0, first.0.0), z: (first.0.1, first.0.1), x: (first.1, first.1) };
        let more = |r: &mut (i32, i32), v: i32| *r = (r.0.min(v), r.1.max(v));
        for &(_, (i, x)) in atoms {
            let (y, z) = lane(i);
            more(&mut area.y, y);
            more(&mut area.z, z);
            more(&mut area.x, x);
        }
        for r in [&mut area.y, &mut area.z, &mut area.x] {
            *r = (r.0 - ROOM, r.1 + ROOM);
        }
        area
    }

    /// The box around this glue, if there is any, and so much further.
    pub fn around(glue: &[At], more: i32) -> Option<Self> {
        let ends = |of: &dyn Fn(At) -> i32| Some((glue.iter().map(|&at| of(at)).min()? - more, glue.iter().map(|&at| of(at)).max()? + more));
        Some(Area { y: ends(&|a| lane(a.0).0)?, z: ends(&|a| lane(a.0).1)?, x: ends(&|a| a.1)? })
    }

    pub fn has(&self, at: At) -> bool {
        let (y, z) = lane(at.0);
        [(self.y, y), (self.z, z), (self.x, at.1)].iter().all(|&((low, high), v)| (low..=high).contains(&v))
    }

    /// Leaves out what is more than so many lanes, or (if that counts) this far along x, from all of this glue, if there is any. Is anything left?
    pub fn close(&mut self, glue: &[At], lanes: i32, along: Option<i32>) -> bool {
        if glue.is_empty() {
            return true;
        }
        let side = |by: i32, of: &dyn Fn(At) -> i32| {
            let (low, high) = glue.iter().fold((i32::MAX, i32::MIN), |r, &at| (r.0.min(of(at)), r.1.max(of(at))));
            (low - by, high + by)
        };
        let less = |r: &mut (i32, i32), by: (i32, i32)| *r = (r.0.max(by.0), r.1.min(by.1));
        less(&mut self.y, side(lanes, &|a| lane(a.0).0));
        less(&mut self.z, side(lanes, &|a| lane(a.0).1));
        if let Some(along) = along {
            less(&mut self.x, side(along, &|a| a.1));
        }
        self.y.0 <= self.y.1 && self.z.0 <= self.z.1 && self.x.0 <= self.x.1
    }

    /// How many lanes it is high and wide.
    pub fn size(&self) -> (usize, usize) {
        ((self.y.1 - self.y.0 + 1) as usize, (self.z.1 - self.z.0 + 1) as usize)
    }

    /// Row and column of a lane, counted from one lane before the area. None if it is further away than that.
    pub fn spot(&self, i: usize) -> Option<(usize, usize)> {
        let ((y, z), (high, wide)) = (lane(i), self.size());
        let (a, b) = ((y + 1 - self.y.0) as usize, (z + 1 - self.z.0) as usize);
        (a < high + 2 && b < wide + 2).then_some((a, b))
    }

    /// For every row of its lanes: the numbers on a board.
    pub fn rows<'a>(&self, w: &'a Window) -> impl Iterator<Item = std::ops::Range<usize>> + 'a {
        // An area that close() left empty has no rows (and its size would be below 0).
        let (z, wide) = (self.z.0, (self.z.1 - self.z.0 + 1).max(0) as usize * w.words);
        (self.y.0..=self.y.1).map(move |y| w.lane(number((y, z)))).map(move |from| from..from + wide)
    }

    /// Every lane: where it begins on a board, and its number.
    pub fn lanes(&self, w: &Window, mut each: impl FnMut(usize, usize)) {
        for (row, y) in self.rows(w).zip(self.y.0..) {
            row.step_by(w.words).zip(number((y, self.z.0))..).for_each(|(lane, i)| each(lane, i));
        }
    }

    /// Every number of its lanes on a board.
    #[inline(always)]
    pub fn each(&self, w: &Window, mut each: impl FnMut(usize)) {
        self.rows(w).for_each(|row| row.for_each(&mut each));
    }

    /// The places of a lane that are in it: number `k` of them.
    pub fn bits(&self, w: &Window, k: usize) -> u64 {
        let from = w.x + 64 * k as i32;
        let below = |x: i32| if x <= from { 0 } else if x >= from + 64 { u64::MAX } else { (1 << (x - from)) - 1 };
        below(self.x.1 + 1) & !below(self.x.0)
    }
}

/// What the boards of a search have: all lanes of an area and two more on every side, and for each lane some numbers with a bit per place along x.
/// It only has to be around what the search looks at, however large the flyer is: what is further away is on no board.
#[derive(Clone, Copy, PartialEq)]
pub(super) struct Window {
    y: i32,
    z: i32,
    high: usize,
    wide: usize,
    x: i32,
    /// Numbers per lane.
    pub words: usize,
}

impl Window {
    /// `more`: so far beyond the ends of the area it goes on along x at least.
    pub fn new(area: &Area, more: i32) -> Self {
        let ((high, wide), long) = (area.size(), area.x.1 - area.x.0 + 1);
        let words = ((long + 2 * more) as usize).div_ceil(64);
        // The area is in the middle.
        Window { y: area.y.0 - 2, z: area.z.0 - 2, high: high + 4, wide: wide + 4, x: area.x.0 - (64 * words as i32 - long) / 2, words }
    }
    /// How many numbers a board has.
    pub fn size(&self) -> usize {
        self.high * self.wide * self.words
    }
    pub fn board(&self) -> Vec<u64> {
        vec![0; self.size()]
    }
    /// Where a lane begins on a board.
    pub fn lane(&self, i: usize) -> usize {
        let (y, z) = lane(i);
        ((y - self.y) as usize * self.wide + (z - self.z) as usize) * self.words
    }
    /// From a lane to the four beside it.
    pub fn sides(&self) -> [usize; 4] {
        let (row, one) = (self.wide * self.words, self.words);
        [row, row.wrapping_neg(), one, one.wrapping_neg()]
    }
    /// The number and the bit of a place, if it is in there.
    #[inline(always)]
    pub fn find(&self, at: At) -> Option<(usize, u32)> {
        let (y, z) = lane(at.0);
        let (y, z, x) = ((y - self.y) as usize, (z - self.z) as usize, (at.1 - self.x) as usize);
        (y < self.high && z < self.wide && x < 64 * self.words).then(|| ((y * self.wide + z) * self.words + x / 64, x as u32 % 64))
    }
    pub fn set(&self, board: &mut [u64], at: At) {
        if let Some((i, bit)) = self.find(at) {
            board[i] |= 1 << bit;
        }
    }
    pub fn has(&self, board: &[u64], at: At) -> bool {
        self.find(at).is_some_and(|(i, bit)| board[i] >> bit & 1 == 1)
    }
    /// The place of a bit of number i.
    pub fn at(&self, i: usize, bit: u32) -> At {
        let (lane, k) = (i / self.words, i % self.words);
        (number((self.y + (lane / self.wide) as i32, self.z + (lane % self.wide) as i32)), self.x + (64 * k) as i32 + bit as i32)
    }
    /// How far x is from the start of a lane, and back.
    pub fn along(&self, x: i32) -> i32 {
        x - self.x
    }
    pub fn x(&self, along: i32) -> i32 {
        self.x + along
    }
}

/// The set of offsets `set` as places of a lane: what its first bit stands for is `by` after the start of the lane.
#[inline(always)]
pub(super) fn stamp(lane: &mut [u64], set: &[u64], by: i32) {
    if let ([lane], [set]) = (&mut *lane, set) {
        *lane |= if by >= 0 { set.unbounded_shl(by as u32) } else { set.unbounded_shr(-by as u32) };
        return;
    }
    for (k, &set) in set.iter().enumerate() {
        let by = by + 64 * k as i32;
        let (i, bit) = (by.div_euclid(64), by.rem_euclid(64) as u32);
        for (i, part) in [(i, set << bit), (i + 1, set.unbounded_shr(64 - bit))] {
            if let Some(number) = usize::try_from(i).ok().and_then(|i| lane.get_mut(i)) {
                *number |= part;
            }
        }
    }
}

/// Number `k` of the `words` of a lane, after all of it moved by `by` along x. `of`: the numbers before that.
#[inline(always)]
pub(super) fn moved(of: impl Fn(usize) -> u64, k: usize, words: usize, by: i32) -> u64 {
    if words == 1 {
        return if by >= 0 { of(0).unbounded_shl(by as u32) } else { of(0).unbounded_shr(-by as u32) };
    }
    let from = 64 * k as i32 - by;
    let (i, bit) = (from.div_euclid(64), from.rem_euclid(64) as u32);
    let get = |i: i32| if (0..words as i32).contains(&i) { of(i as usize) } else { 0 };
    get(i) >> bit | get(i + 1).unbounded_shl(64 - bit)
}

/// All places next to `from`, for every number of the area.
#[inline(always)]
pub(super) fn spread(w: &Window, from: &[u64], area: &Area, mut each: impl FnMut(usize, u64)) {
    let (row, one) = (w.wide * w.words, w.words);
    area.each(w, |i| {
        let f = from[i];
        let mut cells = f << 1 | f >> 1 | from[i + row] | from[i - row] | from[i + one] | from[i - one];
        if one > 1 {
            cells |= if i % one > 0 { from[i - 1] >> 63 } else { 0 } | if i % one + 1 < one { from[i + 1] << 63 } else { 0 };
        }
        each(i, cells);
    });
}

/// What a segment can have at a place.
pub(super) const GLUE: usize = 0;
/// A redstone block that hangs on it.
pub(super) const BLOCK: usize = 1;
/// An observer or another block without power that hangs on it.
pub(super) const OBSERVER: usize = 2;
/// Glue that an observer may power.
pub(super) const PULSE: usize = 3;
/// Glue that a lightning rod may power.
pub(super) const ROD: usize = 4;
/// Any block at all.
pub(super) const ANY: usize = 5;
/// Terracotta that something behind it pushes along.
pub(super) const SLICK: usize = 6;
/// Something without glue that passes on the push of a piston.
pub(super) const PLATE: usize = 7;
/// How many there are of these.
pub(super) const KINDS: usize = 8;

/// For one segment and each of these: how many new blocks it takes to have one at every place.
pub(super) struct Costs {
    window: Window,
    reach: [Vec<u16>; KINDS],
    /// Where its glue can be.
    pub glue: Vec<u64>,
    /// Where any block can be, if that matters.
    pub any: Vec<u64>,
    /// The numbers (of a board) that are not all FAR, and per number for which kinds, a bit each.
    used: Vec<usize>,
    kinds: Vec<u8>,
}

impl Costs {
    pub fn new() -> Self {
        Costs { window: Window { y: 0, z: 0, high: 0, wide: 0, x: 0, words: 1 }, reach: Default::default(), glue: vec![], any: vec![], used: vec![], kinds: vec![] }
    }
    /// Can nothing of it be anywhere here?
    pub fn is_empty(&self) -> bool {
        self.used.is_empty()
    }
    pub fn at(&self, what: usize, at: At) -> u16 {
        self.window.find(at).map_or(FAR, |(i, bit)| self.reach[what][64 * i + bit as usize])
    }
    /// The least in a place or beside it, so far along the lane that begins there.
    #[inline(always)]
    pub fn least(&self, what: usize, lane: usize, along: i32, side: bool) -> u16 {
        let x = along as usize;
        if x >= 64 * self.window.words {
            return FAR;
        }
        let get = |lane: usize| self.reach[what][64 * lane + x];
        if side { self.window.sides().iter().map(|&d| get(lane.wrapping_add(d))).min().unwrap() } else { get(lane) }
    }
    #[inline(always)]
    pub fn set(&mut self, what: usize, i: usize, mut cells: u64, value: u16) {
        if cells == 0 {
            return;
        }
        self.note(i, 1 << what);
        let to = &mut self.reach[what][64 * i..64 * i + 64];
        while cells != 0 {
            to[cells.trailing_zeros() as usize] = value;
            cells &= cells - 1;
        }
    }
    /// The same for one place.
    pub fn put(&mut self, what: usize, at: At, value: u16) {
        if let Some((i, bit)) = self.window.find(at) {
            self.set(what, i, 1 << bit, value);
        }
    }
    /// From now on number `i` has something of these kinds, or at least a place for glue or any block (then `kinds` may be 0).
    #[inline(always)]
    fn note(&mut self, i: usize, kinds: u8) {
        if self.kinds[i] == 0 { self.used.push(i); }
        self.kinds[i] |= kinds;
    }
    /// Glue may be in these places, for some price that is not known yet.
    pub fn maybe(&mut self, i: usize, cells: u64) {
        self.note(i, 0);
        self.glue[i] |= cells;
        self.any[i] |= cells;
    }
    /// Makes all of it FAR again, for another window.
    pub fn clear(&mut self, w: &Window) {
        for i in self.used.drain(..) {
            loads::each(self.kinds[i].into(), |what| self.reach[what][64 * i..64 * i + 64].fill(FAR));
            (self.glue[i], self.any[i], self.kinds[i]) = (0, 0, 0);
        }
        self.window = *w;
        if self.glue.len() < w.size() {
            self.glue.resize(w.size(), 0);
            self.any.resize(w.size(), 0);
            self.kinds.resize(w.size(), 0);
            self.reach.iter_mut().for_each(|r| r.resize(64 * w.size(), FAR));
        }
    }
}

/// Blocks of all segments, lane by lane.
pub(super) struct Lanes {
    y: i32,
    z: i32,
    wide: usize,
    /// Where in the list each lane begins.
    starts: Vec<u32>,
    list: Vec<(u32, i32)>,
}

impl Lanes {
    /// Of every block: its segment and where it is.
    pub fn new(blocks: impl Iterator<Item = (usize, At)> + Clone) -> Self {
        let all = || blocks.clone().map(|(_, at)| lane(at.0));
        let (low, high) = all().fold(((i32::MAX, i32::MAX), (i32::MIN, i32::MIN)), |(a, b), l| ((a.0.min(l.0), a.1.min(l.1)), (b.0.max(l.0), b.1.max(l.1))));
        if low.0 > high.0 {
            return Lanes { y: 0, z: 0, wide: 0, starts: vec![0], list: vec![] };
        }
        let wide = (high.1 - low.1 + 1) as usize;
        let spot = |(y, z): Lane| (y - low.0) as usize * wide + (z - low.1) as usize;
        let mut starts = vec![0u32; (high.0 - low.0 + 1) as usize * wide + 1];
        all().for_each(|l| starts[spot(l)] += 1);
        let mut sum = 0;
        for start in &mut starts {
            sum += *start;
            *start = sum;
        }
        let mut list = vec![(0, 0); sum as usize];
        for (s, (i, x)) in blocks {
            let start = &mut starts[spot(lane(i))];
            *start -= 1;
            list[*start as usize] = (s as u32, x);
        }
        Lanes { y: low.0, z: low.1, wide, starts, list }
    }
    /// The blocks in lane i: their segments and x.
    pub fn at(&self, i: usize) -> &[(u32, i32)] {
        let (y, z) = lane(i);
        let (y, z) = ((y - self.y) as usize, (z - self.z) as usize);
        match self.starts.get(y.wrapping_mul(self.wide).wrapping_add(z)..).filter(|s| z < self.wide && s.len() > 1) {
            Some(starts) => &self.list[starts[0] as usize..starts[1] as usize],
            None => &[],
        }
    }
}

pub(super) fn around(at: At) -> [At; 6] {
    let side = |d: usize| (at.0.wrapping_add(d), at.1);
    [(at.0, at.1 + 1), (at.0, at.1 - 1), side(SIDE[0]), side(SIDE[1]), side(SIDE[2]), side(SIDE[3])]
}

/// The cells of which one has to have glue to hold a block of this kind. Glue does not stick to terracotta: that can only be pushed.
pub(super) fn holders(kind: Kind, at: At) -> impl Iterator<Item = At> {
    around(at).into_iter().enumerate().filter(move |(i, _)| kind != Kind::Terracotta || *i == 1).map(|one| one.1)
}

/// The cells where a block would be `n` for a piston at `at`.
pub(super) fn places(at: At, n: &Near) -> impl Iterator<Item = At> + Clone {
    let (sides, x): (&[usize], i32) = (if n.side { &SIDE } else { &[0] }, at.1 + n.dx);
    sides.iter().map(move |&d| (at.0.wrapping_add(d), x))
}

/// Places for an observer that faces the cell `dx` before or behind a piston, with its direction. (In front of the piston it would not work.)
pub(super) fn behind(at: At, dx: i32, face: i32) -> impl Iterator<Item = (u8, At)> {
    (0..6u8).filter(move |&d| d != u8::from(face != 1)).map(move |d| (d ^ 1, beyond((at.0, at.1 + dx), d)))
}
