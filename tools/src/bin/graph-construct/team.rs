//! `graph-construct team`: what pistons can do together, whatever the order of updates.
use crate::options::Options;
use fastflyer_tools::{default_jobs, par_map_ordered};
use fastflyer_tools::construct::bits::Bits;
use fastflyer_tools::construct::borders::Heading;
use fastflyer_tools::construct::physics::{Shot, Track};
use fastflyer_tools::construct::schedule::words;
use fastflyer_tools::construct::side_by_side;
use fastflyer_tools::construct::team::{traits, Answers, weight, Found, Key, Member, Piston, Racers, Stage, Team, NO};
use fastflyer_tools::construct::timing;
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;

fn member(text: &str) -> Member {
    let parts: Vec<&str> = text.split(':').collect();
    let [half, kind, class, names] = parts[..] else { panic!("a member is HALF:pull|push:CLASS:VICTIM+SEGMENT.., not {text}") };
    let names = names.split('+').map(|s| s.parse().expect("segments are numbers")).collect();
    Member { half: half == "R", sticky: kind == "pull", class: class.parse().expect("a class is a number"), names }
}

/// Where the members may be when the first one fires: all at rest, the others as far as it is or behind it. `any`: also in the middle of something.
fn starts(team: &Team, any: bool) -> Vec<(i32, Vec<Piston>)> {
    let first = &team.members[0];
    let track = &team.words[first.names[0]];
    let (c, all) = (track.c, track.made(track.c));
    let mut out = vec![];
    for t in (0..c).filter(|&t| track.goes(t)) {
        for hold in 0..if first.sticky { c - 4 } else { 1 } {
            let fire = if first.sticky { t - 2 - hold } else { t };
            let at = track.made(t) + if first.sticky { 2 } else { -1 } - fire.div_euclid(c) * all;
            let rest = |at| Piston { at, stage: Stage::Rest, by: None, moves: false, angry: false };
            let mut ways = vec![vec![rest(at)]];
            for m in &team.members[1..] {
                let v = &team.words[m.names[0]];
                let base = at + if m.sticky == first.sticky { 0 } else if m.sticky { 3 } else { -3 } + v.made(fire.rem_euclid(c)) - track.made(fire.rem_euclid(c));
                let more: Vec<Piston> = (-all..=if m.sticky == first.sticky { 0 } else { all }).flat_map(|d| {
                    let stages: &[Stage] = if any { &[Stage::Rest, Stage::Fired, Stage::Out, Stage::Back] } else { &[Stage::Rest] };
                    stages.iter().map(move |&stage| Piston { stage, ..rest(base + d) })
                }).collect();
                ways = ways.iter().flat_map(|w| more.iter().map(move |&q| [&w[..], &[q]].concat())).collect();
            }
            out.extend(ways.into_iter().map(|w| (fire.rem_euclid(c), w)));
        }
    }
    out
}

pub fn team(options: &Options) {
    let words: Vec<Track> = options.from(0).iter().map(|w| Track::new(w.len() as i32, timing::word(&w.replace('m', "1")))).collect();
    let twins: Vec<usize> = options.get("--twins").map_or((0..words.len()).collect(), |t| t.split(',').map(|s| s.parse().expect("twins are numbers")).collect());
    let team = Team { words: &words, twins: &twins, members: options.all("--member").map(member).collect(), first: options.number("--first"), up: options.has("--up") };
    let most = options.number("--most").unwrap_or(4);
    let all = starts(&team, options.has("--any"));
    // Everything around the classes, each with each.
    let classes: std::collections::BTreeSet<usize> = team.members.iter().map(|m| m.class).collect();
    let mut homes = vec![Answers::new()];
    for of in side_by_side(classes.iter().map(|&class| { let team = &team; move || team.homes(class, most) }).collect()) {
        homes = homes.iter().flat_map(|one: &Answers| of.iter().map(move |more| one.iter().chain(more).map(|(&key, &yes)| (key, yes)).collect())).collect();
    }
    let all: Vec<_> = homes.iter().flat_map(|home| all.iter().map(move |start| (home, start))).collect();
    let (next, found) = (AtomicUsize::new(0), Mutex::new(vec![]));
    side_by_side((0..options.number("--jobs").unwrap_or(6)).map(|_| || {
        while let Some((home, (t, start))) = all.get(next.fetch_add(1, Ordering::Relaxed)) {
            let new = team.search(home, *t, start);
            found.lock().unwrap().extend(new);
        }
    }).collect());
    // The same surroundings can have lives that never meet, for other places to start from. Of the same life only the one with the least around it, unless all are asked for.
    let every = options.has("--lives");
    let mut found: Vec<Found> = found.into_inner().unwrap();
    found.sort_by_key(|one| (weight(&one.answers), one.answers.values().filter(|&&yes| yes != NO).count()));
    let mut kept: BTreeMap<(Vec<(i32, Vec<Piston>)>, Option<Answers>), Found> = BTreeMap::new();
    for one in found {
        let mut states: Vec<_> = one.lives.keys().cloned().collect();
        states.sort();
        kept.entry((states, every.then(|| one.answers.clone()))).or_insert(one);
    }
    let mut kept: Vec<Found> = kept.into_values().collect();
    kept.sort_by_key(|one| (weight(&one.answers), one.lives.len()));
    for one in &kept {
        let c = words[0].c;
        let seen = traits(c, &one.lives);
        let answers = list(one.answers.iter().map(|(key, &answer)| {
            let (what, places) = match *key {
                Key::Carry(class, n, x) => ("carry", format!("{class},{n},{x}")),
                Key::Pulse(class, n, x) => ("pulse", format!("{class},{n},{x}")),
                Key::Still(class, n, x) => ("still", format!("{class},{n},{x}")),
                Key::Others(s, t) => ("others", format!("{s},{t}")),
                Key::Border => ("border", "0".into()),
                Key::Over(s, t) => ("over", format!("{s},{t}")),
            };
            format!("[\"{what}\",{places},{}]", if answer == NO { "null".into() } else { answer.to_string() })
        }));
        let victims: std::collections::BTreeSet<usize> = team.members.iter().map(|m| m.names[0]).collect();
        let made: Vec<(usize, usize)> = victims.iter().flat_map(|&s| words[s].moves.iter().map(move |t| (s, t))).filter(|&(s, t)| !one.answers.contains_key(&Key::Others(s, t as i32))).collect();
        let made = list(made.iter().map(|(s, t)| format!("[{s},{t}]")));
        let mut line = format!("{{\"weight\":{},\"answers\":{answers},\"made\":{made},\"races\":{:?},\"spare\":{},\"states\":{},\"all\":{}", weight(&one.answers), seen.races, seen.spare, seen.states, one.lives.len());
        if every {
            let states: Vec<_> = one.lives.keys().collect();
            let number: BTreeMap<_, _> = states.iter().enumerate().map(|(i, state)| (*state, i)).collect();
            let lives = list(states.iter().map(|state| {
                let now = list(state.1.iter().enumerate().map(|(i, q)| format!("[{},{},{},{},{},{}]", q.at, q.stage as u8, q.by.map_or("null".into(), |s| s.to_string()), q.moves, q.angry, team.powered(&one.answers, state.0, i, q))));
                let next: Vec<_> = one.lives[*state].iter().map(|team| number[&((state.0 + 1) % c, team.clone())]).collect();
                format!("[{},{now},{next:?}]", state.0)
            }));
            line += &format!(",\"lives\":{lives}");
        }
        println!("{line}}}");
    }
    eprintln!("{} ways, from {} surroundings", kept.len(), homes.len());
}

fn list(all: impl Iterator<Item = String>) -> String {
    format!("[{}]", all.collect::<Vec<_>>().join(","))
}

pub fn pairs(options: &Options) {
    let (moves, c) = (options.count(0, "MOVES"), options.count(1, "CYCLE"));
    let text = |word: &Track| -> String { (0..c).map(|t| if word.goes(t) { '1' } else { '0' }).collect() };
    let words: Vec<Track> = words(c as usize, moves, usize::MAX / 4).into_iter().filter(|word| options.maybe(2) != Some("even") || word.iter().all(|t| t % 2 == 0)).map(|word| Track::new(c, word)).collect();
    let (racers, ticks) = (Racers::default(), |ticks: &Bits| ticks.iter().collect::<Vec<_>>());
    let victims = words.iter().filter(|word| (0..c).all(|t| Track::later(c, &word.moves, t) >= word.moves));
    let all: Vec<_> = victims.flat_map(|victim| words.iter().flat_map(move |carrier| [(victim, carrier, true), (victim, carrier, false)])).collect();
    let work = |&(victim, carrier, pull): &(&Track, &Track, bool)| Ok(racers.get(Heading::Up, victim, carrier, pull).iter().map(|one| {
        let way = |(moves, shot): &(Bits, Shot)| format!(r#"{{"fire":{},"hit":{},"rides":{:?}}}"#, shot.fire, shot.hits(pull).rem_euclid(c), ticks(moves));
        format!(r#"{{"victim":"{}","carrier":"{}","kind":"{}","tick":{},"first":{},"second":{}}}"#, text(victim), text(carrier), if pull { "pull" } else { "push" }, one.tick, way(&one.first), way(&one.second))
    }).collect::<Vec<_>>());
    par_map_ordered(&all, default_jobs(), work, |_, lines| { lines.iter().for_each(|line| println!("{line}")); Ok(()) }).unwrap();
}
