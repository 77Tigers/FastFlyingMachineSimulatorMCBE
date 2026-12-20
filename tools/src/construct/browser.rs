//! The constructor for the graph editor: a timing in (see `Timing::read`) and maybe a flyer to go on from, a flyer or an error out. The page
//! runs `SEEDS` of these side by side, each with its own seed and an equal part of the steps, and takes the lightest flyer.
//! Memory for the text comes from `ff_alloc` and goes back with `ff_free`, see `src/wasm.rs` of the engine.
use super::{build, export::flies, import, layout::Layout, timing::{Plan, Timing}};
use fastflyer::Flyer;
use std::{cell::RefCell, rc::Rc};

const SEEDS: usize = 8;

/// A flyer or a text, a number that is lower for lighter flyers, and where the segments are: see `Layout::marks`.
#[derive(Default)]
struct Output(Vec<u8>, f64, Vec<[i32; 3]>);

thread_local! {
    static OUTPUT: RefCell<Output> = const { RefCell::new(Output(vec![], 0.0, vec![])) };
    /// The last timing and its plan: the next build is mostly for the same one.
    static PLAN: RefCell<Option<(Vec<u8>, Rc<Plan>)>> = const { RefCell::new(None) };
}

fn plan(text: &[u8]) -> Result<Rc<Plan>, String> {
    if let Some(plan) = PLAN.with(|last| last.borrow().as_ref().filter(|last| last.0 == text).map(|last| last.1.clone())) {
        return Ok(plan);
    }
    let plan = Rc::new(Plan::new(&Timing::read(std::str::from_utf8(text).map_err(|e| e.to_string())?)?)?);
    PLAN.with(|last| *last.borrow_mut() = Some((text.to_vec(), plan.clone())));
    Ok(plan)
}

fn read(flyer: &[u8]) -> Result<Layout, String> {
    import::layout(&Flyer::from_bytes(flyer).map_err(|e| e.to_string())?)
}

#[link(wasm_import_module = "page")]
extern "C" {
    /// Does the page want to see a flyer of this weight already, though the build goes on?
    fn wants(weight: f64) -> u32;
    /// There is one in the output.
    fn show();
}

/// A layout as the output, if its flyer flies.
fn output(layout: &Layout) -> Result<Output, String> {
    let loads = layout.loads();
    let flyer = layout.flyer(loads.iter().copied().max().unwrap_or(0));
    let (c, per) = (layout.world.c, layout.world.segments[0].made(layout.world.c));
    let problem = layout.problems().into_iter().next();
    if problem.is_some() || !(0..4).all(|s| flies(&flyer, c, per, 20, (s, (s * 5 % 16) as u8, (s * 3 % 16) as u8))) {
        return Err(format!("the flyer does not fly, please report this graph ({})", problem.unwrap_or("no reason found".into())));
    }
    Ok(Output(flyer.to_bytes().map_err(|e| e.to_string())?, build::score(&loads), layout.marks()))
}

/// The flyer. `known`: one to go on from, if there is any and it can be read. `effort`: 1 for the usual steps. On the way the page gets to
/// see lighter and lighter ones.
fn construct(text: &[u8], known: &[u8], seed: u32, effort: f64) -> Result<Output, String> {
    let plan = plan(text)?;
    let known = if known.is_empty() { None } else { read(known).ok() };
    let steps = (build::usual_steps(&plan) as f64 * effort) as usize / SEEDS;
    let watch = |loads: &[usize], layout: &dyn Fn() -> Layout| {
        if unsafe { wants(build::score(loads)) } == 1 {
            if let Ok(flyer) = output(&layout()) {
                put(Ok(flyer));
                unsafe { show() }
            }
        }
    };
    output(&build::build_alone(&plan, steps.max(1), seed as u64, known.as_ref(), &watch).ok_or("nothing found")?)
}

/// The timing of a flyer as text.
fn timing(flyer: &[u8]) -> Result<Output, String> {
    let layout = read(flyer)?;
    Ok(Output(Timing::of(&layout)?.write().into_bytes(), 0.0, layout.marks()))
}

fn put(result: Result<Output, String>) -> u32 {
    let good = result.is_ok();
    OUTPUT.with(|o| *o.borrow_mut() = result.unwrap_or_else(|error| Output(error.into_bytes(), 0.0, vec![])));
    good as u32
}
unsafe fn bytes<'a>(from: *const u8, count: usize) -> &'a [u8] {
    if count == 0 { &[] } else { std::slice::from_raw_parts(from, count) }
}

/// Returns 1 if the output is a flyer and 0 if it is an error.
///
/// # Safety
/// `text` must point to `length` bytes, and `known` to `size` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_build(text: *const u8, length: usize, known: *const u8, size: usize, seed: u32, effort: f64) -> u32 {
    put(construct(bytes(text, length), bytes(known, size), seed, effort))
}
/// The same for the timing of a flyer.
///
/// # Safety
/// `flyer` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_timing(flyer: *const u8, length: usize) -> u32 {
    put(timing(bytes(flyer, length)))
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
/// Three numbers for every segment, and how many segments.
#[no_mangle]
pub extern "C" fn gc_marks() -> *const [i32; 3] {
    OUTPUT.with(|o| o.borrow().2.as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_count() -> usize {
    OUTPUT.with(|o| o.borrow().2.len())
}
