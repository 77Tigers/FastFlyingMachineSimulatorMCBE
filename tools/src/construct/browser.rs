//! The constructor for the graph editor: a timing in (see `Timing::read`), a flyer or an error out.
//! Memory for the text comes from `ff_alloc` and goes back with `ff_free`, see `src/wasm.rs` of the engine.
use super::{build, export::flies, timing::{Plan, Timing}};
use std::cell::RefCell;

thread_local! { static OUTPUT: RefCell<Vec<u8>> = const { RefCell::new(vec![]) }; }

fn construct(text: &[u8]) -> Result<Vec<u8>, String> {
    let plan = Plan::new(&Timing::read(std::str::from_utf8(text).map_err(|e| e.to_string())?)?)?;
    let layout = build::build(&plan, build::usual_steps(&plan), 1, None).ok_or("nothing found")?;
    let flyer = layout.flyer(layout.loads().into_iter().max().unwrap_or(0));
    let (c, per) = (layout.world.c, layout.world.segments[0].made(layout.world.c));
    if !layout.problems().is_empty() || !(0..4).all(|s| flies(&flyer, c, per, 20, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8))) {
        return Err("the flyer does not fly: please report this graph".into());
    }
    flyer.to_bytes().map_err(|e| e.to_string())
}

/// Returns 1 if the output is a flyer and 0 if it is an error.
///
/// # Safety
/// `pointer` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_build(pointer: *const u8, length: usize) -> u32 {
    let result = construct(std::slice::from_raw_parts(pointer, length));
    let good = result.is_ok();
    OUTPUT.with(|o| *o.borrow_mut() = result.unwrap_or_else(String::into_bytes));
    good as u32
}
#[no_mangle]
pub extern "C" fn gc_ptr() -> *const u8 {
    OUTPUT.with(|o| o.borrow().as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_len() -> usize {
    OUTPUT.with(|o| o.borrow().len())
}
