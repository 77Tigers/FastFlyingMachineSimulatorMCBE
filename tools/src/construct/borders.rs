//! Which way a flyer goes, and where chunk borders may be between its pistons. Chunks have their turns one after the other in any order, so of pistons on both sides of a border all that
//! one side does in a tick comes before all that the other side does. Chunks are columns of 16 by 16 blocks that go up and down for ever: for a flyer that goes up the borders stay where
//! they are, so it can be built with them in the right places.
//!
//! A flyer that goes sideways has one border that stays, and others that come by. What has to be known for that besides the lanes is where things are along x at the tick that matters:
//! whoever adds it asks `Borders::keep` with that too.
use super::layout::Lane;
use fastflyer::Coord;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Heading {
    #[default]
    Sideways,
    Up,
}

/// So many blocks a chunk is long and wide.
const CHUNK: i32 = 16;

impl Heading {
    /// From the world of a flyer that goes this way to one in which it goes along x, or back. Nothing but the chunks knows the difference.
    pub fn turn(self, p: Coord) -> Coord {
        match self {
            Heading::Sideways => p,
            Heading::Up => Coord::new(p.y, p.x, p.z),
        }
    }
    /// The same for a direction, as the simulator numbers them.
    pub fn face(self, direction: u8) -> u8 {
        match self {
            Heading::Up if direction < 4 => direction ^ 2,
            _ => direction,
        }
    }
    /// Can two pistons that stay in these lanes count on a border between them?
    pub fn has_borders(self) -> bool {
        self == Heading::Up
    }
}

/// The places that the borders can still have: per place along the first number of a lane a bit for every place along the second one.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Borders([u16; CHUNK as usize]);

impl Default for Borders {
    fn default() -> Self {
        Borders([u16::MAX; CHUNK as usize])
    }
}

impl Borders {
    /// Only those that have these two lanes in the same chunk, or in two different ones.
    pub fn keep(&mut self, a: Lane, b: Lane, same: bool) {
        let whole = |a: i32, b: i32| (0..CHUNK).filter(|k| (a - k).div_euclid(CHUNK) == (b - k).div_euclid(CHUNK)).fold(0u16, |set, k| set | 1 << k);
        let (one, two) = (whole(a.0, b.0), whole(a.1, b.1));
        for (k, set) in self.0.iter_mut().enumerate() {
            let together = if one >> k & 1 == 1 { two } else { 0 };
            *set &= if same { together } else { !together };
        }
    }
    pub fn is_empty(&self) -> bool {
        self.0.iter().all(|&set| set == 0)
    }
    /// One of them, as the lane of the first block of a chunk.
    pub fn first(&self) -> Option<Lane> {
        self.0.iter().enumerate().find(|one| *one.1 != 0).map(|(k, set)| (k as i32, set.trailing_zeros() as i32))
    }
}

/// How far the world has to be moved for a flyer that goes up so that a chunk begins at this lane, as `Flyer::phase_x` and `phase_z`.
pub fn phases(border: Lane) -> (u8, u8) {
    let phase = |k: i32| (-k).rem_euclid(CHUNK) as u8;
    (phase(border.0), phase(border.1))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_border_parts_some_lanes_and_leaves_others_together() {
        let mut borders = Borders::default();
        borders.keep((0, 0), (0, 1), false);
        borders.keep((0, 1), (3, 2), true);
        // It is between the first two along the second number, and not within the chunk of the others along the first.
        let (y, z) = borders.first().unwrap();
        assert!(z == 1 && !(1..=3).contains(&y));
        let chunk = |lane: Lane| ((lane.0 - y).div_euclid(16), (lane.1 - z).div_euclid(16));
        assert!(chunk((0, 0)) != chunk((0, 1)) && chunk((0, 1)) == chunk((3, 2)));
        borders.keep((0, 0), (3, 2), true);
        assert!(borders.is_empty());
    }

    #[test]
    fn turning_twice_changes_nothing() {
        let p = Coord::new(1, 2, 3);
        assert_eq!(Heading::Up.turn(Heading::Up.turn(p)), p);
        assert!((0..6).all(|d| Heading::Up.face(Heading::Up.face(d)) == d));
    }
}
