//! A list per segment or per group. All of them lie in one piece of memory, so that a state is quick to copy and to walk through.
use super::crew::{parts, Pack};
use std::ops::{Index, Range};

#[derive(Clone, PartialEq)]
pub(super) struct Lists<T> {
    all: Vec<T>,
    /// Where each list ends.
    ends: Vec<usize>,
}

parts! { Lists<T> { all ends } }

impl<T: Copy> Lists<T> {
    /// So many empty ones.
    pub fn new(count: usize) -> Self {
        Lists { all: vec![], ends: vec![0; count] }
    }
    fn range(&self, i: usize) -> Range<usize> {
        i.checked_sub(1).map_or(0, |before| self.ends[before])..self.ends[i]
    }
    /// How many things are in all of them together.
    pub fn count(&self) -> usize {
        self.all.len()
    }
    pub fn iter(&self) -> impl Iterator<Item = &[T]> + Clone {
        (0..self.ends.len()).map(|i| &self[i])
    }
    /// Everything, with the number of its list.
    pub fn every(&self) -> impl Iterator<Item = (usize, T)> + Clone + '_ {
        self.iter().enumerate().flat_map(|(i, list)| list.iter().map(move |&one| (i, one)))
    }
    /// Gives list i another content.
    pub fn set(&mut self, i: usize, new: &[T]) {
        let old = self.range(i);
        self.ends[i..].iter_mut().for_each(|end| *end = *end + new.len() - old.len());
        self.all.splice(old, new.iter().copied());
    }
    pub fn push(&mut self, i: usize, new: T) {
        self.all.insert(self.ends[i], new);
        self.ends[i..].iter_mut().for_each(|end| *end += 1);
    }
    /// Only the first `count` of list i stay.
    pub fn truncate(&mut self, i: usize, count: usize) {
        let gone = self.range(i).start + count..self.ends[i];
        self.ends[i..].iter_mut().for_each(|end| *end -= gone.len());
        self.all.drain(gone);
    }
    /// Only those stay for which this is true.
    pub fn retain(&mut self, mut stays: impl FnMut(usize, T) -> bool) {
        let (mut from, mut to) = (0, 0);
        for i in 0..self.ends.len() {
            for k in from..self.ends[i] {
                if stays(i, self.all[k]) {
                    self.all[to] = self.all[k];
                    to += 1;
                }
            }
            from = std::mem::replace(&mut self.ends[i], to);
        }
        self.all.truncate(to);
    }
}

impl<T: Copy> Index<usize> for Lists<T> {
    type Output = [T];
    fn index(&self, i: usize) -> &[T] {
        &self.all[self.range(i)]
    }
}

#[cfg(test)]
mod tests {
    use super::Lists;

    #[test]
    fn it_does_the_same_as_a_vector_of_vectors() {
        let (mut lists, mut real) = (Lists::new(4), vec![vec![]; 4]);
        for k in 0..40 {
            lists.push(k * 7 % 4, k);
            real[k * 7 % 4].push(k);
        }
        let same = |lists: &Lists<usize>, real: &[Vec<usize>]| {
            assert!(lists.iter().eq(real.iter()) && lists.count() == real.iter().map(Vec::len).sum::<usize>());
            assert!(lists.every().eq(real.iter().enumerate().flat_map(|(i, list)| list.iter().map(move |&one| (i, one)))));
        };
        same(&lists, &real);
        lists.truncate(2, 3);
        real[2].truncate(3);
        same(&lists, &real);
        lists.set(1, &[]);
        real[1].clear();
        same(&lists, &real);
        lists.set(0, &[5, 6, 7]);
        real[0] = vec![5, 6, 7];
        same(&lists, &real);
        lists.retain(|i, one| i != 0 && one % 3 != 0);
        real[0].clear();
        real.iter_mut().for_each(|list| list.retain(|one| one % 3 != 0));
        same(&lists, &real);
    }
}
