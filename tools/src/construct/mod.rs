//! Builds a flyer from a carry graph and its timing. Plan: `docs/GRAPH_CONSTRUCTOR_PLAN.md`.
#[cfg(target_arch = "wasm32")]
mod browser;
pub mod behaviours;
pub mod bits;
pub mod borders;
pub mod build;
mod column;
pub mod estimate;
pub mod export;
pub mod import;
pub mod layout;
mod loads;
pub mod physics;
pub mod plan;
pub mod rows;
pub mod schedule;
pub mod team;
pub mod tiles;
pub mod timing;
pub mod ways;

/// Does each piece of work on a thread of its own. A browser has no threads: there one after the other.
pub fn side_by_side<T: Send>(work: Vec<impl FnOnce() -> T + Send>) -> Vec<T> {
    if cfg!(target_family = "wasm") {
        return work.into_iter().map(|one| one()).collect();
    }
    std::thread::scope(|scope| {
        let threads: Vec<_> = work.into_iter().map(|one| scope.spawn(one)).collect();
        threads.into_iter().map(|thread| thread.join().unwrap()).collect()
    })
}
