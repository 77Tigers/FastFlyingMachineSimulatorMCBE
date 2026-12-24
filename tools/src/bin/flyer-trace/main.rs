//! What a flyer does, block by block. `flyer-trace` alone lists the views.
mod actions;
mod bodies;
mod hops;
mod loads;
mod moves;
mod rear;

use fastflyer::Flyer;
use fastflyer_tools::Result;
use std::str::FromStr;

const USAGE: &str = "usage: flyer-trace VIEW ..   (a cycle of N rt is N ticks; actions are at even ticks in most flyers)
  bodies  FILE TICKS FROM CYCLE [LIMIT] [--slot 2] [--cells]
          blocks that move together: material, when they move, whether they are only pushed or pulled; then the actions of one cycle:
          slot, piston(what carries it|what powers it), push or pull, load, what moves
  hops    FILE TICKS FROM CYCLE [LIMIT] [--slot 2] [--centres] [--places] [--relative BODY [--glue]]
          per block that is no glue, slot by slot: Fx = pushes body x, Rx = pulls it back, rx = moves together with it, .. = still;
          under a piston its power (P in the first tick of the slot, p later, B both). mv4 and odd cycles need --slot 1
  actions FILE START END [LIMIT]
          one line per action of a piston: place, load, materials, why it failed
  moves   FILE CYCLE [WARM=100] [CYCLES=1]
          one line per action that worked: the glue bodies that it moves and those that the piston is on
  loads   TICKS FROM LIMIT FILE..
          CSV with the distance and a histogram of the loads, a line per flyer; stops early when a flyer stands still
  rear    FILE TICKS FROM [LIMIT=7] [DISTANCE=6]
          the heaviest action of every piston and how near the rear it gets; pass = none of LIMIT or more within DISTANCE";

/// The words after the view: those without a name, and the options.
pub struct Input {
    words: Vec<String>,
    options: Vec<(String, String)>,
}

impl Input {
    fn read(args: &[String], flags: &[&str], values: &[&str]) -> Result<Self> {
        let mut input = Self { words: vec![], options: vec![] };
        let mut args = args.iter();
        while let Some(a) = args.next() {
            if flags.contains(&a.as_str()) {
                input.options.push((a.clone(), String::new()));
            } else if values.contains(&a.as_str()) {
                input.options.push((a.clone(), args.next().ok_or_else(|| format!("{a} needs a value"))?.clone()));
            } else if a.starts_with("--") {
                return Err(format!("unknown option {a}\n{USAGE}").into());
            } else {
                input.words.push(a.clone());
            }
        }
        Ok(input)
    }

    pub fn has(&self, name: &str) -> bool {
        self.option(name).is_some()
    }

    pub fn option(&self, name: &str) -> Option<&str> {
        self.options.iter().find(|(n, _)| n == name).map(|(_, v)| v.as_str())
    }

    pub fn text(&self, i: usize) -> Result<&str> {
        self.words.get(i).map(String::as_str).ok_or_else(|| USAGE.into())
    }

    pub fn number<T: FromStr>(&self, i: usize) -> Result<T> {
        let text = self.text(i)?;
        text.parse().map_err(|_| format!("not a number: {text}").into())
    }

    pub fn number_or<T: FromStr>(&self, i: usize, default: T) -> Result<T> {
        if i < self.words.len() { self.number(i) } else { Ok(default) }
    }

    /// Ticks per slot.
    pub fn slot(&self) -> Result<usize> {
        match self.option("--slot").map_or(Ok(2), str::parse) {
            Ok(n) if n > 0 => Ok(n),
            _ => Err("--slot needs a number of ticks".into()),
        }
    }

    /// The flyer, with the push limit of word `limit` if that is there.
    pub fn flyer(&self, limit: usize) -> Result<Flyer> {
        let mut flyer = Flyer::load(self.text(0)?)?;
        flyer.push_limit = self.number_or(limit, flyer.push_limit)?;
        Ok(flyer)
    }
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some((view, rest)) = args.split_first() else { return Err(USAGE.into()) };
    match view.as_str() {
        "bodies" => bodies::show(&Input::read(rest, &["--cells"], &["--slot"])?),
        "hops" => hops::show(&Input::read(rest, &["--centres", "--places", "--glue"], &["--slot", "--relative"])?),
        "actions" => actions::show(&Input::read(rest, &[], &[])?),
        "moves" => moves::show(&Input::read(rest, &[], &[])?),
        "loads" => loads::show(&Input::read(rest, &[], &[])?),
        "rear" => rear::show(&Input::read(rest, &[], &[])?),
        _ => Err(format!("unknown view {view}\n{USAGE}").into()),
    }
}
