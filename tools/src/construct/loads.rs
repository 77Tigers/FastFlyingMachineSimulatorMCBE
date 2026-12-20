//! How many pistons every segment carries at every tick: the one place that knows how they count.

/// The pistons of a flyer, one column after the other.
pub struct Riders {
    segments: usize,
    c: usize,
    /// Numbers per set of ticks.
    words: usize,
    /// Per segment and tick: the most pistons of the columns so far.
    most: Vec<u16>,
    /// Of this column, per role, segment and number: the ticks at which the segment carries a piston that has this role.
    roles: Vec<u64>,
    /// The same per piston, whatever its role is. Empty if that says nothing new.
    pistons: Vec<u64>,
    /// So many more pistons it will have: they count as if every segment that carries one of it carries them too.
    missing: usize,
}

impl Riders {
    pub fn new(segments: usize, c: usize) -> Self {
        Riders { segments, c, words: c.div_ceil(64), most: vec![0; segments * c], roles: vec![], pistons: vec![], missing: 0 }
    }

    /// Begins a column.
    pub fn column(&mut self, roles: usize, pistons: usize, missing: usize) {
        self.missing = missing;
        let alone = pistons == 1 && roles <= 1 + missing;
        for (list, count) in [(&mut self.roles, roles), (&mut self.pistons, if alone { 0 } else { pistons })] {
            list.clear();
            list.resize(count * self.segments * self.words, 0);
        }
    }

    /// A segment carries this piston of the column at these ticks, when it has this role. `word`: which 64 ticks.
    #[inline(always)]
    pub fn add(&mut self, piston: usize, role: usize, segment: usize, word: usize, ticks: u64) {
        self.roles[(role * self.segments + segment) * self.words + word] |= ticks;
        if !self.pistons.is_empty() {
            self.pistons[(piston * self.segments + segment) * self.words + word] |= ticks;
        }
    }

    /// Ends the column. Every role of it is taken once, so a segment carries at most as many of its pistons as it carries roles, and as it touches
    /// pistons.
    pub fn done(&mut self) {
        let size = self.segments * self.words;
        let place = |k: usize| k / self.words * self.c + 64 * (k % self.words);
        for (i, &ticks) in self.roles.iter().enumerate() {
            each(ticks, |t| self.most[place(i % size) + t] += 1);
        }
        for k in 0..if self.pistons.is_empty() { 0 } else { size } {
            let of = |list: &[u64], t: usize| list[k..].iter().step_by(size).filter(|ticks| *ticks >> t & 1 == 1).count();
            let any = self.roles[k..].iter().step_by(size).fold(0, |any, ticks| any | ticks);
            let all = self.pistons[k..].iter().step_by(size).fold(any, |all, ticks| all & ticks);
            let some = if self.roles.len() > self.pistons.len() + self.missing * size { any } else { any & !all };
            each(some, |t| self.most[place(k) + t] -= of(&self.roles, t).saturating_sub(of(&self.pistons, t) + self.missing) as u16);
        }
    }

    /// Per segment and tick: the most pistons that it carries then.
    pub fn most(self) -> Vec<u16> {
        self.most
    }
}

/// Does this for every bit of a number.
#[inline(always)]
pub fn each(mut bits: u64, mut what: impl FnMut(usize)) {
    while bits != 0 {
        what(bits.trailing_zeros() as usize);
        bits &= bits - 1;
    }
}
