//! PL1 move game (exact): the push limit 1 move law with power, timing and arms relaxed.
//!
//! Rust port of `flyers/WIP/experiments/pl1_constructor_20261202/movegame/movegame.py`
//! (+ `mindrops.py`), with 3D boxes.
//!
//! A move is instantaneous:
//!   push: a piston at p facing f, a block at p+f, p+2f empty   -> the block goes to p+2f
//!   pull: a sticky piston at p facing f, p+f empty, a block at p+2f -> the block goes to p+f
//! `--strict`: a sticky piston only pulls (no drops); a plain piston only pushes anyway.
//!
//! Usage: pl1-movegame KINDS W H [D] [--strict] [--mindrops] [--starts N]
//! Kinds: P (+X plain), q (-X plain), Q (-X sticky), U/D (sticky +Y/-Y), u/d (plain +Y/-Y),
//! N/S (sticky +Z/-Z), n/s (plain +Z/-Z), O (any other block; repeats allowed).
//! States: every placement inside X span W (min x = 0), Y in [0,H), Z in [0,D). The program
//! decides whether some cycle of moves returns to the same shape shifted by +k (k > 0) in X
//! (SCCs + potential check, then a witness by BFS over (state, shift)), and with `--mindrops`
//! the +1 cycle with the fewest sticky pushes (drops), ties broken by moves.

use std::collections::{BinaryHeap, HashMap};
use std::cmp::Reverse;

#[derive(Clone, Copy)]
struct Kind {
    ch: u8,
    f: (i32, i32, i32),
    sticky: bool,
    piston: bool,
}

fn kind_of(c: u8) -> Kind {
    let (f, sticky, piston) = match c {
        b'P' => ((1, 0, 0), false, true),
        b'q' => ((-1, 0, 0), false, true),
        b'Q' => ((-1, 0, 0), true, true),
        b'U' => ((0, 1, 0), true, true),
        b'D' => ((0, -1, 0), true, true),
        b'u' => ((0, 1, 0), false, true),
        b'd' => ((0, -1, 0), false, true),
        b'N' => ((0, 0, 1), true, true),
        b'S' => ((0, 0, -1), true, true),
        b'n' => ((0, 0, 1), false, true),
        b's' => ((0, 0, -1), false, true),
        b'O' => ((0, 0, 0), false, false),
        _ => panic!("unknown kind {}", c as char),
    };
    Kind { ch: c, f, sticky, piston }
}

struct Game {
    kinds: Vec<Kind>,     // one per block, grouped (identical kinds adjacent)
    groups: Vec<(usize, usize)>, // [start, end) of identical kinds
    w: i32,
    h: i32,
    d: i32,
    strict: bool,
}

impl Game {
    fn cell(&self, x: i32, y: i32, z: i32) -> u64 {
        (x + self.w * (y + self.h * z)) as u64
    }
    fn xyz(&self, c: u64) -> (i32, i32, i32) {
        let c = c as i32;
        (c % self.w, (c / self.w) % self.h, c / (self.w * self.h))
    }
    /// Canonical code from positions (min x must already be 0 and span < W).
    fn encode(&self, pos: &[(i32, i32, i32)]) -> u64 {
        let mut cells: Vec<u64> = pos.iter().map(|&(x, y, z)| self.cell(x, y, z)).collect();
        for &(a, b) in &self.groups {
            cells[a..b].sort_unstable();
        }
        let mut code = 0u64;
        for (i, c) in cells.iter().enumerate() {
            code |= c << (8 * i);
        }
        code
    }
    fn decode(&self, code: u64) -> Vec<(i32, i32, i32)> {
        (0..self.kinds.len()).map(|i| self.xyz((code >> (8 * i)) & 0xff)).collect()
    }
    /// Moves: (new code, shift, drop, piston index, moved index, is_push)
    fn moves(&self, code: u64, out: &mut Vec<(u64, i8, bool, usize, usize, bool)>) {
        out.clear();
        let pos = self.decode(code);
        let n = pos.len();
        let find = |p: (i32, i32, i32)| pos.iter().position(|&q| q == p);
        let iny = |p: (i32, i32, i32)| p.1 >= 0 && p.1 < self.h && p.2 >= 0 && p.2 < self.d;
        for i in 0..n {
            let k = self.kinds[i];
            if !k.piston {
                continue;
            }
            let (x, y, z) = pos[i];
            let a = (x + k.f.0, y + k.f.1, z + k.f.2);
            let b = (x + 2 * k.f.0, y + 2 * k.f.1, z + 2 * k.f.2);
            let ia = find(a);
            let ib = find(b);
            // push
            if let (Some(j), None) = (ia, ib) {
                if iny(b) && !(self.strict && k.sticky) {
                    self.emit(&pos, j, b, i, true, k.sticky, out);
                }
            }
            // pull
            if k.sticky {
                if let (None, Some(j)) = (ia, ib) {
                    if iny(a) {
                        self.emit(&pos, j, a, i, false, false, out);
                    }
                }
            }
        }
        let _ = n;
    }
    #[allow(clippy::too_many_arguments)]
    fn emit(&self, pos: &[(i32, i32, i32)], j: usize, dest: (i32, i32, i32), i: usize, push: bool,
            drop: bool, out: &mut Vec<(u64, i8, bool, usize, usize, bool)>) {
        let mut np = pos.to_vec();
        np[j] = dest;
        let mx = np.iter().map(|p| p.0).min().unwrap();
        let mxx = np.iter().map(|p| p.0).max().unwrap();
        if mxx - mx >= self.w {
            return;
        }
        for p in np.iter_mut() {
            p.0 -= mx;
        }
        out.push((self.encode(&np), mx as i8, drop, i, j, push));
    }
    fn show(&self, code: u64) -> String {
        let pos = self.decode(code);
        let mut v: Vec<String> = pos
            .iter()
            .enumerate()
            .map(|(i, p)| {
                if self.d > 1 {
                    format!("{}({},{},{})", self.kinds[i].ch as char, p.0, p.1, p.2)
                } else {
                    format!("{}({},{})", self.kinds[i].ch as char, p.0, p.1)
                }
            })
            .collect();
        v.sort();
        v.join(" ")
    }
}

fn enumerate(g: &Game) -> Vec<u64> {
    let ncell = (g.w * g.h * g.d) as u64;
    let n = g.kinds.len();
    let mut out = Vec::new();
    let mut cells = vec![0u64; n];
    fn rec(g: &Game, i: usize, ncell: u64, cells: &mut Vec<u64>, out: &mut Vec<u64>) {
        let n = g.kinds.len();
        if i == n {
            if cells.iter().any(|&c| (c as i32) % g.w == 0) {
                let mut code = 0u64;
                for (k, c) in cells.iter().enumerate() {
                    code |= c << (8 * k);
                }
                out.push(code);
            }
            return;
        }
        // identical to previous kind in same group -> strictly increasing
        let start = if i > 0 && g.kinds[i - 1].ch == g.kinds[i].ch { cells[i - 1] + 1 } else { 0 };
        for c in start..ncell {
            if cells[..i].contains(&c) {
                continue;
            }
            cells[i] = c;
            rec(g, i + 1, ncell, cells, out);
        }
    }
    rec(g, 0, ncell, &mut cells, &mut out);
    out.sort_unstable();
    out.dedup();
    out
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let strict = args.iter().any(|a| a == "--strict");
    let mindrops = args.iter().any(|a| a == "--mindrops");
    let mut max_starts = 5000usize;
    let mut pos_args = Vec::new();
    let mut it = args.iter();
    while let Some(a) = it.next() {
        if a == "--starts" {
            max_starts = it.next().unwrap().parse().unwrap();
        } else if !a.starts_with("--") {
            pos_args.push(a.clone());
        }
    }
    if pos_args.len() < 3 {
        eprintln!("usage: pl1-movegame KINDS W H [D] [--strict] [--mindrops] [--starts N]");
        std::process::exit(2);
    }
    let mut kch: Vec<u8> = pos_args[0].bytes().collect();
    kch.sort_unstable();
    let kinds: Vec<Kind> = kch.iter().map(|&c| kind_of(c)).collect();
    let mut groups = Vec::new();
    let mut s = 0;
    for i in 1..=kinds.len() {
        if i == kinds.len() || kinds[i].ch != kinds[s].ch {
            groups.push((s, i));
            s = i;
        }
    }
    let w: i32 = pos_args[1].parse().unwrap();
    let h: i32 = pos_args[2].parse().unwrap();
    let d: i32 = if pos_args.len() > 3 { pos_args[3].parse().unwrap() } else { 1 };
    assert!(w * h * d <= 256 && kinds.len() <= 8);
    let g = Game { kinds, groups, w, h, d, strict };
    let t0 = std::time::Instant::now();
    let states = enumerate(&g);
    let ns = states.len();
    let idx = |c: u64| states.binary_search(&c).ok().map(|i| i as u32);
    // CSR graph
    let mut off = vec![0u32; ns + 1];
    let mut tgt: Vec<u32> = Vec::new();
    let mut sh: Vec<i8> = Vec::new();
    let mut dr: Vec<bool> = Vec::new();
    let mut buf = Vec::new();
    for (i, &c) in states.iter().enumerate() {
        g.moves(c, &mut buf);
        for &(nc, s, dp, _, _, _) in &buf {
            let j = idx(nc).expect("normalized state not enumerated");
            tgt.push(j);
            sh.push(s);
            dr.push(dp);
        }
        off[i + 1] = tgt.len() as u32;
    }
    println!(
        "{} {}x{}x{}{}: {} states, {} edges ({:.1}s)",
        String::from_utf8_lossy(&kch), w, h, d, if strict { " strict" } else { " relaxed" },
        ns, tgt.len(), t0.elapsed().as_secs_f64()
    );
    // iterative Tarjan
    const UN: u32 = u32::MAX;
    let mut index = vec![UN; ns];
    let mut low = vec![0u32; ns];
    let mut comp = vec![UN; ns];
    let mut onst = vec![false; ns];
    let mut stack: Vec<u32> = Vec::new();
    let mut work: Vec<(u32, u32)> = Vec::new();
    let mut counter = 0u32;
    let mut nc = 0u32;
    for root in 0..ns as u32 {
        if index[root as usize] != UN {
            continue;
        }
        work.push((root, u32::MAX));
        while let Some(&mut (v, ref mut pi)) = work.last_mut() {
            let vu = v as usize;
            if *pi == u32::MAX {
                index[vu] = counter;
                low[vu] = counter;
                counter += 1;
                stack.push(v);
                onst[vu] = true;
                *pi = off[vu];
            }
            let mut pushed = None;
            while *pi < off[vu + 1] {
                let wv = tgt[*pi as usize];
                *pi += 1;
                let wu = wv as usize;
                if index[wu] == UN {
                    pushed = Some(wv);
                    break;
                } else if onst[wu] {
                    low[vu] = low[vu].min(index[wu]);
                }
            }
            if let Some(wv) = pushed {
                work.push((wv, u32::MAX));
                continue;
            }
            if low[vu] == index[vu] {
                loop {
                    let x = stack.pop().unwrap();
                    onst[x as usize] = false;
                    comp[x as usize] = nc;
                    if x == v {
                        break;
                    }
                }
                nc += 1;
            }
            work.pop();
            if let Some(&(u, _)) = work.last() {
                low[u as usize] = low[u as usize].min(low[vu]);
            }
        }
    }
    drop(low);
    drop(onst);
    // potential check per SCC; collect SCCs with an inconsistent cycle
    let mut pot = index; // reuse
    for p in pot.iter_mut() {
        *p = UN;
    }
    let mut bad_comps: Vec<(u32, u32)> = Vec::new(); // (comp, a state)
    let mut q = Vec::new();
    for v in 0..ns {
        if pot[v] != UN {
            continue;
        }
        pot[v] = 1 << 30;
        q.push(v as u32);
        let mut bad = false;
        while let Some(a) = q.pop() {
            let au = a as usize;
            for e in off[au]..off[au + 1] {
                let wv = tgt[e as usize] as usize;
                if comp[wv] != comp[au] {
                    continue;
                }
                let want = (pot[au] as i64 + sh[e as usize] as i64) as u32;
                if pot[wv] == UN {
                    pot[wv] = want;
                    q.push(wv as u32);
                } else if pot[wv] != want && !bad {
                    bad = true;
                    bad_comps.push((comp[au], a));
                }
            }
        }
    }
    println!("{} SCCs; {} with a nonzero-shift cycle", nc, bad_comps.len());
    // witness: BFS over (state, shift) inside the SCC, from states with a positive edge
    let mut found_any = false;
    for &(cid, _) in &bad_comps {
        let starts: Vec<u32> = (0..ns as u32)
            .filter(|&v| comp[v as usize] == cid
                && (off[v as usize]..off[v as usize + 1]).any(|e| sh[e as usize] > 0))
            .take(max_starts)
            .collect();
        let mut best: Option<((u32, u32), u32, Vec<u32>)> = None; // ((drops, moves), start, edge path)
        for &s0 in &starts {
            // Dijkstra on (drops, moves) if mindrops, else BFS (drops ignored)
            let mut dist: HashMap<(u32, i8), (u32, u32)> = HashMap::new();
            let mut prev: HashMap<(u32, i8), ((u32, i8), u32)> = HashMap::new();
            let mut pq = BinaryHeap::new();
            dist.insert((s0, 0), (0, 0));
            pq.push(Reverse((0u32, 0u32, s0, 0i8)));
            let mut hit = None;
            while let Some(Reverse((dd, mm, v, s))) = pq.pop() {
                if dist.get(&(v, s)) != Some(&(dd, mm)) {
                    continue;
                }
                if let Some((bk, _, _)) = &best {
                    if (dd, mm) >= *bk {
                        break;
                    }
                }
                if v == s0 && s > 0 {
                    hit = Some(((dd, mm), s));
                    break;
                }
                let vu = v as usize;
                for e in off[vu]..off[vu + 1] {
                    let wv = tgt[e as usize];
                    if comp[wv as usize] != cid {
                        continue;
                    }
                    let ns2 = s + sh[e as usize];
                    if !(-3..=3).contains(&ns2) {
                        continue;
                    }
                    let nd = (dd + if mindrops && dr[e as usize] { 1 } else { 0 }, mm + 1);
                    let key = (wv, ns2);
                    if dist.get(&key).map_or(true, |&o| nd < o) {
                        dist.insert(key, nd);
                        prev.insert(key, ((v, s), e as u32));
                        pq.push(Reverse((nd.0, nd.1, wv, ns2)));
                    }
                }
            }
            if let Some((cost, s)) = hit {
                let mut path = Vec::new();
                let mut k = (s0, s);
                while k != (s0, 0) {
                    let (pk, e) = prev[&k];
                    path.push(e);
                    k = pk;
                }
                path.reverse();
                best = Some((cost, s0, path));
                if !mindrops {
                    break;
                }
            }
        }
        if let Some(((_, mm), s0, path)) = best {
            found_any = true;
            let drops: u32 = path.iter().map(|&e| dr[e as usize] as u32).sum();
            let net: i32 = path.iter().map(|&e| sh[e as usize] as i32).sum();
            println!(
                "ADVANCING CYCLE (SCC {}): net +{} in {} moves, {} drops{}",
                cid, net, mm, drops,
                if mindrops { format!(" (fewest drops over {} starts)", starts.len()) } else { String::new() }
            );
            println!("start: {}", g.show(states[s0 as usize]));
            let mut v = s0;
            let mut tot = 0i32;
            for &e in &path {
                // find the label by recomputing moves of v
                g.moves(states[v as usize], &mut buf);
                let e0 = off[v as usize];
                let (_, s, dp, i, j, push) = buf[(e - e0) as usize];
                let pv = g.decode(states[v as usize]);
                tot += s as i32;
                println!(
                    "  {}{:?} {} {}{:?}{}  -> shift {}",
                    g.kinds[i].ch as char, pv[i], if push { "push" } else { "pull" },
                    g.kinds[j].ch as char, pv[j], if dp { " (drop)" } else { "" }, tot
                );
                v = tgt[e as usize];
            }
            if !mindrops { break; }
        }
    }
    if !found_any {
        println!("no advancing cycle");
    }
    println!("time {:.1}s", t0.elapsed().as_secs_f64());
}
