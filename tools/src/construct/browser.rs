//! The constructor for the graph editor: a timing in (see `Timing::read`), a flyer or an error out. The page runs `SEEDS` of these side by
//! side, each with its own seed and an equal part of the steps, and takes the lightest flyer.
//! Memory for the text comes from `ff_alloc` and goes back with `ff_free`, see `src/wasm.rs` of the engine.
use super::{build, export::flies, timing::{Plan, Timing}};
use std::cell::RefCell;

const SEEDS: usize = 8;

thread_local! { static OUTPUT: RefCell<(Vec<u8>, f64)> = const { RefCell::new((vec![], 0.0)) }; }

/// The flyer, and a number that is lower for lighter ones.
fn construct(text: &[u8], seed: u32) -> Result<(Vec<u8>, f64), String> {
    let plan = Plan::new(&Timing::read(std::str::from_utf8(text).map_err(|e| e.to_string())?)?)?;
    let layout = build::build(&plan, build::usual_steps(&plan) / SEEDS, seed as u64, None).ok_or("nothing found")?;
    let loads = layout.loads();
    let most = loads.iter().copied().max().unwrap_or(0);
    let flyer = layout.flyer(most);
    let (c, per) = (layout.world.c, layout.world.segments[0].made(layout.world.c));
    let problem = layout.problems().into_iter().next();
    if problem.is_some() || !(0..4).all(|s| flies(&flyer, c, per, 20, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8))) {
        return Err(format!("the flyer does not fly, please report this graph ({})", problem.unwrap_or("no reason found".into())));
    }
    let others = loads.iter().map(|&l| 1.6f64.powi(l as i32 - most as i32)).sum::<f64>() / 1e3;
    Ok((flyer.to_bytes().map_err(|e| e.to_string())?, most as f64 + others))
}

/// Returns 1 if the output is a flyer and 0 if it is an error.
///
/// # Safety
/// `pointer` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_build(pointer: *const u8, length: usize, seed: u32) -> u32 {
    let result = construct(std::slice::from_raw_parts(pointer, length), seed);
    let good = result.is_ok();
    OUTPUT.with(|o| *o.borrow_mut() = result.unwrap_or_else(|error| (error.into_bytes(), 0.0)));
    good as u32
}
#[no_mangle]
pub extern "C" fn gc_ptr() -> *const u8 {
    OUTPUT.with(|o| o.borrow().0.as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_len() -> usize {
    OUTPUT.with(|o| o.borrow().0.len())
}
#[no_mangle]
pub extern "C" fn gc_weight() -> f64 {
    OUTPUT.with(|o| o.borrow().1)
}
