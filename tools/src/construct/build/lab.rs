//! LAB ONLY, never merged: switches (`LAB=name=value,..`) and single builders that go on from a flyer for a fixed CPU time.
use super::{Builder, Plan, Layout, Tables, Price, State, Found, SQUEEZERS, GROWTH, ranked};
use std::collections::HashMap;
use std::sync::LazyLock;

static KNOBS: LazyLock<HashMap<String, f64>> = LazyLock::new(|| {
    std::env::var("LAB").unwrap_or_default().split(',').filter_map(|p| p.split_once('=')).map(|(k, v)| (k.to_string(), v.parse().unwrap())).collect()
});
pub static COUNT: [std::sync::atomic::AtomicUsize; 4] = [const { std::sync::atomic::AtomicUsize::new(0) }; 4];
pub fn knob(name: &str, usual: f64) -> f64 {
    KNOBS.get(name).copied().unwrap_or(usual)
}
#[link(name = "kernel32")]
extern "system" {
    fn GetCurrentThread() -> isize;
    fn GetThreadTimes(t: isize, a: *mut u64, b: *mut u64, k: *mut u64, u: *mut u64) -> i32;
}
fn cpu() -> f64 {
    let (mut a, mut b, mut k, mut u) = (0, 0, 0, 0);
    unsafe { GetThreadTimes(GetCurrentThread(), &mut a, &mut b, &mut k, &mut u); }
    (k + u) as f64 / 1e7
}
pub fn one(plan: &Plan, seed: u64, known: Option<&Layout>) {
    let tables = Tables::new(plan);
    let (runs, seconds) = (knob("one", 0.0) as u64, knob("sec", 2.0));
    for run in 0..runs {
        let mut b = Builder::new(plan, &tables, &SQUEEZERS.map(|s| s.1), seed * 1000 + run);
        b.symmetric = false;
        let began = cpu();
        let mut found: Found = b.first(0, known).unwrap();
        let start = ranked(&b.sums(&b.weights(&found.state)));
        if knob("probe", 0.0) > 0.0 {
            b.price = Price::new(GROWTH.1);
            found.energy = b.energy(&found.weights);
            for (i, q) in SQUEEZERS.iter().enumerate().filter(|(i, _)| b.mix[*i] > 0).collect::<Vec<_>>() {
                let (t, mut n, mut came, mut same, mut less, mut least) = (cpu(), 0, 0, 0, 0, found.energy);
                while cpu() - t < seconds {
                    b.rich = b.mixer.below(super::SELDOM) == 0;
                    let at = b.somewhere(&found.state, &found.weights);
                    let most = found.energy * (1.0 + knob("up", 0.0));
                    n += 1;
                    if let Some(next) = q.2(&mut b, &found.state, at, most) {
                        let e = b.energy(&next.1);
                        came += 1;
                        same += usize::from((e - found.energy).abs() < 1e-6 && (next.0.glue != found.state.glue || next.0.pistons.iter().zip(&found.state.pistons).any(|(a, b)| a.at != b.at)));
                        less += usize::from(e < found.energy - 1e-6);
                        least = least.min(e);
                    }
                }
                println!("PROBE {i} {} turns {n} came {came} sideways {same} lighter {less} least {:.3}", q.0, (least / found.energy).ln() / 1.6f64.ln());
            }
            println!("COUNT {COUNT:?} {:?} {:?}", super::MISSES, b.misses);
            continue;
        }
        let mut stats = vec![(0usize, 0usize, 0usize, 0.0); SQUEEZERS.len()];
        let (mut turns, mut half) = (0, false);
        loop {
            let done = (cpu() - began) / seconds;
            if done >= 1.0 { break }
            if done >= 0.5 && !half {
                half = true;
                (found.best, found.rank) = (found.state.clone(), ranked(&b.sums(&found.weights)));
            }
            let round = (done * 8.0).floor();
            b.price = Price::new(GROWTH.0 + (GROWTH.1 - GROWTH.0) * round / 7.0);
            found.energy = b.energy(&found.weights);
            let heat = b.heat(known.is_some()) * knob("heat", 1.0) * (1.0 - done);
            if knob("stats", 0.0) > 0.0 {
                b.rich = b.mixer.below(super::SELDOM) == 0;
                let at = b.somewhere(&found.state, &found.weights);
                let most = b.most(found.energy, heat);
                let t = cpu_cycles();
                let next = b.change(&found.state, at, most);
                let s = &mut stats[b.used];
                s.3 += (cpu_cycles() - t) as f64;
                s.0 += 1;
                s.1 += usize::from(next.is_some());
                let before = found.energy;
                if let Some(next) = next { b.accept(&mut found, next, most); }
                stats[b.used].2 += usize::from(found.energy < before - 1e-9);
            } else if let Some(next) = b.turn(&found, heat) {
                b.accept(&mut found, next, f64::INFINITY);
            }
            turns += 1;
            b.notice(&found.weights);
        }
        let best: &State = &found.best;
        let loads = b.loads(best);
        println!("ONE {run} {} {:.4} {} | {:?} from {:?} turns {turns}", loads.iter().max().unwrap(), loads.iter().sum::<usize>() as f64 / loads.len() as f64, loads.iter().map(|&l| l.saturating_sub(14)).sum::<usize>(), ranked(&loads), start);
        if knob("stats", 0.0) > 0.0 {
            for (s, q) in stats.iter().zip(SQUEEZERS) { println!("STAT {} turns {} came {} lighter {} Mcycles {:.0} per {:.3}", q.0, s.0, s.1, s.2, s.3 / 1e6, s.3 / 1e6 / s.0.max(1) as f64); }
        }
    }
}
fn cpu_cycles() -> u64 {
    unsafe { core::arch::x86_64::_rdtsc() }
}
