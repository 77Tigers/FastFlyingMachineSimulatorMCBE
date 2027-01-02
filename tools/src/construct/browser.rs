//! The constructor for the graph editor: a timing in (see `Timing::read`) and maybe a flyer to go on from, a flyer or an error out. The page
//! runs several of these, one per builder, that work together as in `build/crew.rs`: what one tells another goes through the page.
//! Memory for the text comes from `ff_alloc` and goes back with `ff_free`, see `src/wasm.rs` of the engine.
use super::{bits::Bits, build::{self, crew::{Crew, Line}, explore::{Explorer, Rules}}, estimate::{estimate, Graph}, import, layout::Layout, plan::Plan, rows::Rows, schedule::words, timing::{Timing, Without}};
use fastflyer::Flyer;
use std::{cell::RefCell, future::Future, pin::Pin, rc::Rc, task::{Context, Poll, Waker}};

/// A flyer or a text, a number that is lower for lighter flyers, where the segments are (see `Layout::marks`) and how heavy each is, and
/// the timing as text if the graph may be another one now.
#[derive(Default)]
struct Output {
    bytes: Vec<u8>,
    weight: f64,
    marks: Vec<[i32; 4]>,
    graph: Vec<u8>,
}

thread_local! {
    static OUTPUT: RefCell<Output> = const { RefCell::new(Output { bytes: vec![], weight: 0.0, marks: vec![], graph: vec![] }) };
    /// The last timing and its plan: the next build is mostly for the same one.
    static PLAN: RefCell<Option<(Vec<u8>, Rc<Plan>)>> = const { RefCell::new(None) };
    /// What this builder knows, from one `gc_explore` to the next.
    static EXPLORER: RefCell<Option<Explorer>> = const { RefCell::new(None) };
    /// The build that goes on when `gc_go` is called.
    static WORK: RefCell<Option<Work>> = const { RefCell::new(None) };
}

type Work = Pin<Box<dyn Future<Output = Result<Output, String>>>>;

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
    /// Sends this to another builder.
    fn tell(to: usize, what: *const u8, length: usize);
    /// How long the next thing is that this builder sent, or -1 if there is none yet.
    fn next(from: usize) -> i32;
    /// Puts it here.
    fn take(from: usize, to: *mut u8);
}

struct Page;
impl Line for Page {
    fn tell(&self, to: usize, what: &[u8]) {
        unsafe { tell(to, what.as_ptr(), what.len()) }
    }
    fn hear(&self, from: usize) -> Option<Vec<u8>> {
        let mut out = vec![0; usize::try_from(unsafe { next(from) }).ok()?];
        unsafe { take(from, out.as_mut_ptr()) }
        Some(out)
    }
}

fn marks(layout: &Layout) -> Vec<[i32; 4]> {
    layout.marks().into_iter().zip(layout.loads()).map(|([x, y, z], load)| [x, y, z, load as i32]).collect()
}

/// A layout as the output, if its flyer flies.
fn output(layout: &Layout) -> Result<Output, String> {
    let loads = layout.loads();
    if let Some(problem) = layout.broken() {
        return Err(format!("the flyer does not fly, please report this graph ({problem})"));
    }
    Ok(Output { bytes: layout.flyer(layout.limit()).to_bytes().map_err(|e| e.to_string())?, weight: build::score(&loads), marks: marks(layout), graph: vec![] })
}

/// Lets the page see a flyer on the way, if it wants to.
fn offer(loads: &[usize], layout: &dyn Fn() -> Layout, output: fn(&Layout) -> Result<Output, String>) {
    if unsafe { wants(build::score(loads)) } == 1 {
        if let Ok(flyer) = output(&layout()) {
            put(Ok(flyer));
            unsafe { show() }
        }
    }
}

/// The flyer. `known`: one to go on from, if there is any and it can be read. `effort`: 1 for the usual steps, by all builders together. On the
/// way the page gets to see lighter and lighter ones.
async fn construct(text: Vec<u8>, known: Vec<u8>, seed: u32, effort: f64, (me, count): (usize, usize)) -> Result<Output, String> {
    let plan = plan(&text)?;
    let known = if known.is_empty() { None } else { read(&known).ok() };
    let steps = (build::usual_steps(&plan) as f64 * effort) as usize;
    let crew = Crew { line: &Page, me, count };
    output(&build::build_in(&crew, &plan, steps.max(1), seed as u64, known.as_ref(), &|loads, layout| offer(loads, layout, output)).await.ok_or("nothing found")?)
}

/// A flyer with its graph.
fn explored(layout: &Layout) -> Result<Output, String> {
    Ok(Output { graph: Timing::of(layout)?.write().into_bytes(), ..output(layout)? })
}

/// Small changes to a flyer and its graph, until the builders have met so many times. `may`: 0 if the graph stays,
/// 1 if no segment may go, 2 for anything; `locked`: of every segment that stays, where one block of its glue is (see `segment_at`). Without a flyer they go on from where they were.
async fn explore(known: Vec<u8>, without: Without, (may, locked): (u32, Vec<[i32; 3]>), seed: u32, meetings: usize, (me, count): (usize, usize)) -> Result<Output, String> {
    let last = EXPLORER.with(|e| e.borrow_mut().take());
    let mut explorer = if known.is_empty() { last.ok_or("nothing to go on from")? } else {
        let start = read(&known)?;
        let flyer = Flyer::from_bytes(&known).map_err(|e| e.to_string())?;
        let locked = locked.iter().map(|&place| start.segment_at(&flyer, place).ok_or("a locked segment is not there")).collect::<Result<_, _>>()?;
        Explorer::new(&start, without, &Rules { keep: may == 1, same: may == 0, locked }, seed as u64, me)
    };
    let crew = Crew { line: &Page, me, count };
    explorer.go(&crew, meetings, &|loads, layout| offer(loads, layout, explored)).await;
    let best = explored(explorer.best()).map(|best| Output { weight: explorer.weight(), ..best });
    EXPLORER.with(|e| *e.borrow_mut() = Some(explorer));
    best
}

/// The timing of a flyer as text.
fn timing(flyer: &[u8]) -> Result<Output, String> {
    let layout = read(flyer)?;
    Ok(Output { bytes: Timing::of(&layout)?.write().into_bytes(), marks: marks(&layout), ..Output::default() })
}

fn put(result: Result<Output, String>) -> u32 {
    let good = result.is_ok();
    OUTPUT.with(|o| *o.borrow_mut() = result.unwrap_or_else(|error| Output { bytes: error.into_bytes(), ..Output::default() }));
    good as u32
}
unsafe fn bytes<'a>(from: *const u8, count: usize) -> &'a [u8] {
    if count == 0 { &[] } else { std::slice::from_raw_parts(from, count) }
}

/// Starts a build as builder `me` of `count`, a power of two. Returns what `gc_go` does.
///
/// # Safety
/// `text` must point to `length` bytes, and `known` to `size` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_build(text: *const u8, length: usize, known: *const u8, size: usize, seed: u32, effort: f64, me: usize, count: usize) -> u32 {
    let work = construct(bytes(text, length).to_vec(), bytes(known, size).to_vec(), seed, effort, (me, count));
    WORK.with(|w| *w.borrow_mut() = Some(Box::pin(work)));
    gc_go()
}
/// The same for a flyer whose graph may change too, see `explore`. `without`: bits, see `BLOCKS` in timing.rs. `may` and `locked`
/// (three numbers for each place): see there.
///
/// # Safety
/// `known` must point to `size` bytes, and `locked` to `most` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_explore(known: *const u8, size: usize, locked: *const u8, most: usize, without: u16, may: u32, seed: u32, meetings: usize, me: usize, count: usize) -> u32 {
    let numbers: Vec<i32> = bytes(locked, most).chunks_exact(4).map(|n| i32::from_le_bytes([n[0], n[1], n[2], n[3]])).collect();
    let locked = numbers.chunks_exact(3).map(|p| [p[0], p[1], p[2]]).collect();
    let work = explore(bytes(known, size).to_vec(), Without(without), (may, locked), seed, meetings, (me, count));
    WORK.with(|w| *w.borrow_mut() = Some(Box::pin(work)));
    gc_go()
}
/// Returns 1 if the output is a flyer, 0 if it is an error, and 2 if the build waits for another builder: to be called again when something came.
#[no_mangle]
pub extern "C" fn gc_go() -> u32 {
    let Some(mut work) = WORK.with(|w| w.borrow_mut().take()) else { return put(Err("nothing to do".into())) };
    match work.as_mut().poll(&mut Context::from_waker(Waker::noop())) {
        Poll::Ready(result) => put(result),
        Poll::Pending => {
            WORK.with(|w| *w.borrow_mut() = Some(work));
            2
        }
    }
}
/// The timing of a flyer: 1, or 0 if it is an error.
///
/// # Safety
/// `flyer` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_timing(flyer: *const u8, length: usize) -> u32 {
    put(timing(bytes(flyer, length)))
}
/// The estimate of a graph that is given as text (see `Graph::read`), as JSON: 1, or 0 if it is an error.
///
/// # Safety
/// `text` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_estimate(text: *const u8, length: usize) -> u32 {
    let read = std::str::from_utf8(bytes(text, length)).map_err(|e| e.to_string()).and_then(Graph::read);
    put(read.map(|(graph, wish)| Output { bytes: estimate(&graph, &wish).json(&graph).into_bytes(), ..Output::default() }))
}
/// Which arrows fit a graph whose segments make all their moves in a row, see `Rows::json`; `null` if there is no
/// such timing for any graph. The graph is the one of `gc_estimate`.
///
/// # Safety
/// `text` must point to `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn gc_rows(text: *const u8, length: usize) -> u32 {
    let read = std::str::from_utf8(bytes(text, length)).map_err(|e| e.to_string()).and_then(Graph::read);
    put(read.map(|(graph, _)| Output { bytes: Rows::new(&graph).map_or("null".into(), |rows| rows.json()).into_bytes(), ..Output::default() }))
}
/// The words with so many moves in a cycle, see `schedule::words`, with spaces between them.
#[no_mangle]
pub extern "C" fn gc_words(cycle: usize, moves: usize, limit: usize) -> u32 {
    let text = |word: &Bits| (0..cycle).map(|t| if word.has(t) { '1' } else { '0' }).collect::<String>();
    put(Ok(Output { bytes: words(cycle, moves, limit).iter().map(text).collect::<Vec<_>>().join(" ").into_bytes(), ..Output::default() }))
}
#[no_mangle]
pub extern "C" fn gc_ptr() -> *const u8 {
    OUTPUT.with(|o| o.borrow().bytes.as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_len() -> usize {
    OUTPUT.with(|o| o.borrow().bytes.len())
}
#[no_mangle]
pub extern "C" fn gc_weight() -> f64 {
    OUTPUT.with(|o| o.borrow().weight)
}
#[no_mangle]
pub extern "C" fn gc_graph_ptr() -> *const u8 {
    OUTPUT.with(|o| o.borrow().graph.as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_graph_len() -> usize {
    OUTPUT.with(|o| o.borrow().graph.len())
}
/// How large a new build for the last timing is at least, see `build::smallest`.
#[no_mangle]
pub extern "C" fn gc_smallest() -> f64 {
    PLAN.with(|last| last.borrow().as_ref().map_or(0.0, |(_, plan)| build::smallest(plan)))
}
/// Four numbers for every segment, and how many segments.
#[no_mangle]
pub extern "C" fn gc_marks() -> *const [i32; 4] {
    OUTPUT.with(|o| o.borrow().marks.as_ptr())
}
#[no_mangle]
pub extern "C" fn gc_count() -> usize {
    OUTPUT.with(|o| o.borrow().marks.len())
}
