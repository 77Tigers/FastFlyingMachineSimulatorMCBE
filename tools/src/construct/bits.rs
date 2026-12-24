//! A set of numbers, as bits: of ticks, segments or blocks. As long as all of them are below 64 it needs no memory of its own.
use std::cmp::Ordering;
use std::collections::HashSet;

#[derive(Clone, Default, PartialEq, Eq, Hash)]
pub struct Bits {
    first: u64,
    /// The ones from 64 on. The last of these is never 0, so equal sets look the same.
    more: Vec<u64>,
}

impl Bits {
    /// 0, 1 and so on, so many of them.
    pub fn all(count: usize) -> Self {
        let part = |k: usize| u64::MAX.unbounded_shr(64usize.saturating_sub(count.saturating_sub(64 * k)) as u32);
        Bits { first: part(0), more: (1..count.div_ceil(64)).map(part).collect() }
    }
    pub fn one(i: usize) -> Self {
        [i].into_iter().collect()
    }
    /// The bits of 64 numbers, from 64 k on.
    pub fn word(&self, k: usize) -> u64 {
        if k == 0 { self.first } else { self.more.get(k - 1).copied().unwrap_or(0) }
    }
    fn words(&self) -> usize {
        1 + self.more.len()
    }
    /// Does this with every part of it and the same part of another one.
    fn with(mut self, other: &Bits, each: impl Fn(u64, u64) -> u64) -> Self {
        self.first = each(self.first, other.first);
        if !self.more.is_empty() || !other.more.is_empty() {
            self.more = (1..self.words().max(other.words())).map(|k| each(self.word(k), other.word(k))).collect();
            self.trim();
        }
        self
    }
    fn trim(&mut self) {
        while self.more.last() == Some(&0) {
            self.more.pop();
        }
    }
    #[inline]
    pub fn has(&self, i: usize) -> bool {
        (if i < 64 { self.first } else { self.word(i / 64) }) >> (i % 64) & 1 == 1
    }
    pub fn add(&mut self, i: usize) {
        if i < 64 {
            self.first |= 1 << i;
        } else {
            let k = i / 64 - 1;
            if k >= self.more.len() {
                self.more.resize(k + 1, 0);
            }
            self.more[k] |= 1 << (i % 64);
        }
    }
    pub fn remove(&mut self, i: usize) {
        if i < 64 {
            self.first &= !(1 << i);
        } else if let Some(part) = self.more.get_mut(i / 64 - 1) {
            *part &= !(1 << (i % 64));
            self.trim();
        }
    }
    pub fn count(&self) -> usize {
        (self.first.count_ones() + self.more.iter().map(|part| part.count_ones()).sum::<u32>()) as usize
    }
    pub fn is_empty(&self) -> bool {
        self.first == 0 && self.more.is_empty()
    }
    /// The lowest one.
    pub fn first(&self) -> Option<usize> {
        self.iter().next()
    }
    /// All of them, the lowest first.
    pub fn iter(&self) -> impl Iterator<Item = usize> + '_ {
        std::iter::once(self.first).chain(self.more.iter().copied()).enumerate().flat_map(|(k, mut part)| std::iter::from_fn(move || (part != 0).then(|| {
            let i = part.trailing_zeros() as usize;
            part &= part - 1;
            64 * k + i
        })))
    }
    /// Those in one of both.
    #[must_use]
    pub fn or(self, other: &Bits) -> Self {
        self.with(other, |a, b| a | b)
    }
    /// Those in both.
    #[must_use]
    pub fn and(self, other: &Bits) -> Self {
        self.with(other, |a, b| a & b)
    }
    /// Those that are not in the other one.
    #[must_use]
    pub fn minus(self, other: &Bits) -> Self {
        self.with(other, |a, b| a & !b)
    }
    /// Is there one in both?
    pub fn meets(&self, other: &Bits) -> bool {
        self.first & other.first != 0 || self.more.iter().zip(&other.more).any(|(a, b)| a & b != 0)
    }
    /// Is there one in both that is not in the third?
    pub fn meets_without(&self, other: &Bits, not: &Bits) -> bool {
        (0..self.words().min(other.words())).any(|k| self.word(k) & other.word(k) & !not.word(k) != 0)
    }
    /// Are all of these in the other one?
    pub fn within(&self, other: &Bits) -> bool {
        self.first & !other.first == 0 && (1..self.words()).all(|k| self.word(k) & !other.word(k) == 0)
    }
}

impl FromIterator<usize> for Bits {
    fn from_iter<T: IntoIterator<Item = usize>>(all: T) -> Self {
        let mut out = Bits::default();
        all.into_iter().for_each(|i| out.add(i));
        out
    }
}

/// As numbers.
impl Ord for Bits {
    fn cmp(&self, other: &Self) -> Ordering {
        let (a, b) = (self.more.iter().rev(), other.more.iter().rev());
        self.more.len().cmp(&other.more.len()).then_with(|| a.cmp(b)).then(self.first.cmp(&other.first))
    }
}
impl PartialOrd for Bits {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl std::fmt::Debug for Bits {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.debug_set().entries(self.iter()).finish()
    }
}

/// Sets of cells, the smallest first, each once.
pub fn sorted(mut sets: Vec<Bits>) -> Vec<Bits> {
    sets.sort_by(|a, b| (a.count(), a).cmp(&(b.count(), b)));
    sets.dedup();
    sets
}

/// All sets with one of each of `needs` and none too many, with at most `most` in them, the smallest first.
pub fn covers(needs: Vec<Bits>, most: usize) -> Vec<Vec<usize>> {
    let mut found = HashSet::new();
    cover(&sorted(needs), most, &mut vec![], &mut found);
    let mut found: Vec<Vec<usize>> = found.into_iter().collect();
    found.sort_by(|a, b| (a.len(), a).cmp(&(b.len(), b)));
    found
}

/// The search for that. `set`: those chosen so far.
fn cover(needs: &[Bits], most: usize, set: &mut Vec<usize>, out: &mut HashSet<Vec<usize>>) {
    // Every cell must do something that no other one does.
    let alone = |cell: usize| needs.iter().any(|cells| cells.has(cell) && set.iter().filter(|&&other| cells.has(other)).count() == 1);
    if !set.iter().all(|&cell| alone(cell)) {
        return;
    }
    let Some(first) = needs.iter().find(|cells| !set.iter().any(|&cell| cells.has(cell))) else {
        let mut set = set.clone();
        set.sort_unstable();
        out.insert(set);
        return;
    };
    if set.len() == most {
        return;
    }
    for cell in first.iter() {
        set.push(cell);
        cover(needs, most, set, out);
        set.pop();
    }
}

#[cfg(test)]
mod tests {
    use super::Bits;
    use std::collections::BTreeSet;

    #[test]
    fn it_is_a_set_of_numbers() {
        let sets: Vec<BTreeSet<usize>> = [&[][..], &[0, 3, 63], &[63, 64], &[3, 64, 200], &[200]].iter().map(|s| s.iter().copied().collect()).collect();
        let bits = |set: &BTreeSet<usize>| set.iter().copied().collect::<Bits>();
        let same = |a: Bits, b: BTreeSet<usize>| assert!(a == bits(&b) && a.iter().eq(b.iter().copied()) && a.count() == b.len() && a.is_empty() == b.is_empty());
        for a in &sets {
            for b in &sets {
                let (x, y) = (bits(a), bits(b));
                same(x.clone().or(&y), a | b);
                same(x.clone().and(&y), a & b);
                same(x.clone().minus(&y), a - b);
                assert_eq!((x.meets(&y), x.within(&y)), (!a.is_disjoint(b), a.is_subset(b)));
                assert_eq!(x.cmp(&y), a.iter().rev().cmp(b.iter().rev()));
            }
            let mut one = bits(a);
            one.add(130);
            one.remove(130);
            same(one, a.clone());
        }
        for count in [0, 1, 64, 65, 128, 200] {
            same(Bits::all(count), (0..count).collect());
        }
    }
}
