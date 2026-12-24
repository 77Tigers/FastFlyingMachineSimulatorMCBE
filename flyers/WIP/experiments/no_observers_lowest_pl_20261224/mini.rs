// A small, fast simulator without observers and rods (rules of src/sim.rs, one chunk), and two searches with it.
// mini all PL X Y Z N KINDS [REST]          every arrangement of N blocks in a box
// mini grow PL X Y Z SECONDS SEED KINDS [SYMMETRY]   changes random flyers a little at a time
// mini pack PL FEWEST MOST SECONDS SEED KINDS  several engines beside each other (see below)
// mini slim PL GOAL SECONDS SEED KINDS FILE [same]   from flyers for PL to one for GOAL; same: only those with a reliable speed
// mini test PL FILE                         flyers as text, one per line: how far in many orders
// Text of a flyer: "x,y,z,KIND ..". KIND: s slime, h honey, r redstone, t stone, g terracotta, pistons 0-5 plain, A-F sticky, facing +x -x +y -y +z -z
use std::{time::Instant, io::Write};
const D: [(i32, i32, i32); 6] = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)];
const ARM: u8 = 255;
#[derive(Clone, Copy, PartialEq)] enum K { S, H, R, T, G, P(u8, bool) }
fn kind(c: u8) -> K { match c { b's' => K::S, b'h' => K::H, b'r' => K::R, b't' => K::T, b'g' => K::G, b'0'..=b'5' => K::P(c - b'0', false), b'A'..=b'F' => K::P(c - b'A', true), _ => panic!("kind {}", c as char) } }
#[derive(Clone)] struct B { p: (i32, i32, i32), c: u8, k: K, state: u8, moving: bool, list: Vec<u8> }
struct Sim { g: Vec<u8>, b: Vec<B>, pl: usize, rng: u64, moves: u32, used: Vec<usize>, goal: usize, heavy: u32 }
fn ix(p: (i32, i32, i32)) -> usize { ((p.0 & 31) << 8 | (p.1 & 15) << 4 | (p.2 & 15)) as usize }
fn add(p: (i32, i32, i32), d: usize, n: i32) -> (i32, i32, i32) { (p.0 + D[d].0 * n, p.1 + D[d].1 * n, p.2 + D[d].2 * n) }
impl Sim {
    fn new(pl: usize) -> Self { Sim { g: vec![0; 8192], b: vec![], pl, rng: 1, moves: 0, used: vec![], goal: 99, heavy: 0 } }
    fn put(&mut self, p: (i32, i32, i32), v: u8) { let i = ix(p); self.g[i] = v; if v != 0 { self.used.push(i) } }
    fn load(&mut self, blocks: &[((i32, i32, i32), u8)], seed: u64) {
        for i in self.used.drain(..) { self.g[i] = 0 }
        self.b.clear(); self.moves = 0; self.rng = seed.wrapping_mul(0x9E3779B97F4A7C15) | 1;
        for (i, &(p, c)) in blocks.iter().enumerate() { self.b.push(B { p, c, k: kind(c), state: 0, moving: false, list: vec![] }); self.put(p, i as u8 + 1) }
    }
    fn rand(&mut self, n: usize) -> usize { self.rng ^= self.rng << 13; self.rng ^= self.rng >> 7; self.rng ^= self.rng << 17; ((self.rng >> 33) as usize) % n }
    fn fixed(&self, v: u8, owner: u8) -> bool { v == ARM || v == owner || { let b = &self.b[v as usize - 1]; b.moving || b.state != 0 } }
    fn discover(&self, first: (i32, i32, i32), d: usize, owner: u8, pull: bool) -> Option<Vec<u8>> {
        let v = self.g[ix(first)]; let mut out: Vec<u8> = vec![];
        if v == 0 { return Some(out) }
        if self.fixed(v, owner) || pull && v != ARM && self.b[v as usize - 1].k == K::G { return None }
        out.push(v); let mut i = 0;
        while i < out.len() {
            if out.len() > self.pl { return None }
            let b = &self.b[out[i] as usize - 1]; i += 1;
            let ahead = self.g[ix(add(b.p, d, 1))];
            if ahead != 0 { if self.fixed(ahead, owner) { return None } if !out.contains(&ahead) { out.push(ahead) } }
            if b.k == K::S || b.k == K::H { for e in 0..6 {
                let n = self.g[ix(add(b.p, e, 1))];
                if n == 0 || self.fixed(n, owner) || out.contains(&n) { continue }
                let o = self.b[n as usize - 1].k;
                if o == K::G || o != b.k && (o == K::S || o == K::H) { continue }
                out.push(n)
            } }
        }
        if out.len() > self.pl { None } else { Some(out) }
    }
    fn shift(&mut self, l: &[u8], d: usize) {
        for &v in l { let p = self.b[v as usize - 1].p; self.g[ix(p)] = 0 }
        for &v in l { let p = add(self.b[v as usize - 1].p, d, 1); self.b[v as usize - 1].p = p; self.b[v as usize - 1].moving = true; self.put(p, v) }
        self.moves += 1; self.heavy += l.len().saturating_sub(self.goal) as u32;
    }
    fn tick(&mut self) -> bool {
        let mut todo: [(u8, bool); 64] = [(0, false); 64]; let mut n = 0; let mut live = false;
        for i in 0..self.b.len() {
            let b = &self.b[i]; let K::P(f, _) = b.k else { continue }; if b.moving { continue }
            let on = (0..6).any(|e| e != f as usize && { let v = self.g[ix(add(b.p, e, 1))]; v != 0 && v != ARM && { let o = &self.b[v as usize - 1]; o.k == K::R && !o.moving } });
            if on != (b.state == 2) || b.state & 1 == 1 { if b.state != 0 || on { live = true; if n < 64 { todo[n] = (i as u8, on); n += 1 } } }
        }
        for i in (1..n).rev() { let j = self.rand(i + 1); todo.swap(i, j) }
        for &(i, on) in &todo[..n] {
            let (p, st, moving) = { let b = &self.b[i as usize]; (b.p, b.state, b.moving) }; let K::P(f, sticky) = self.b[i as usize].k else { continue }; let f = f as usize;
            if moving { continue }
            match st {
                0 if on => if let Some(l) = self.discover(add(p, f, 1), f, i + 1, false) { self.shift(&l, f); if l.is_empty() { self.moves -= 1 } self.put(add(p, f, 1), ARM); self.b[i as usize].state = 1; self.b[i as usize].list = l },
                2 if !on => { self.g[ix(add(p, f, 1))] = 0;
                    let l = if sticky { self.discover(add(p, f, 2), f ^ 1, i + 1, true).unwrap_or_default() } else { vec![] };
                    if !l.is_empty() { self.shift(&l, f ^ 1) } self.b[i as usize].state = 3; self.b[i as usize].list = l }
                1 | 3 => { for v in std::mem::take(&mut self.b[i as usize].list) { self.b[v as usize - 1].moving = false } self.b[i as usize].state = (st + 1) & 3 }
                _ => {}
            }
        }
        live
    }
    fn low(&self) -> i32 { self.b.iter().map(|b| b.p.0).min().unwrap() }
    fn wide(&self) -> bool { let f = |g: fn(&B) -> i32, m| self.b.iter().map(g).max().unwrap() - self.b.iter().map(g).min().unwrap() > m; f(|b| b.p.0, 24) || f(|b| b.p.1, 12) || f(|b| b.p.2, 12) }
    // how far the rear gets, and when the last move was
    fn run(&mut self, ticks: u32) -> (i32, u32) {
        let from = self.low(); let (mut last, mut m) = (0, 0);
        for t in 0..ticks { if !self.tick() { break } if self.moves != m { m = self.moves; last = t + 1 } else if t > last + 6 { break } if self.used.len() > 4000 { self.tidy() } if t & 7 == 7 && self.wide() { break } }
        (self.low() - from, last)
    }
    fn tidy(&mut self) { let g = &self.g; self.used.sort_unstable(); self.used.dedup(); self.used.retain(|&i| g[i] != 0) }
}
type F = Vec<((i32, i32, i32), u8)>;
fn text(f: &F) -> String { f.iter().map(|(p, c)| format!("{},{},{},{}", p.0, p.1, p.2, *c as char)).collect::<Vec<_>>().join(" ") }
fn read(s: &str) -> F { s.split_whitespace().filter(|w| w.contains(',')).map(|w| { let v: Vec<&str> = w.split(',').collect(); ((v[0].parse().unwrap(), v[1].parse().unwrap(), v[2].parse().unwrap()), v[3].as_bytes()[0]) }).collect() }
fn many(s: &mut Sim, f: &F, ticks: u32, n: u64) -> Vec<i32> { let mut o: Vec<i32> = (1..=n).map(|k| { s.load(f, k * 7919); s.run(ticks).0 }).collect(); o.sort_unstable(); o }
fn all(a: &[String]) {
    let v: Vec<usize> = a[..5].iter().map(|x| x.parse().unwrap()).collect(); let (pl, bx, by, bz, n) = (v[0], v[1], v[2], v[3], v[4]); let ks = a[5].as_bytes().to_vec(); let cells: Vec<(i32, i32, i32)> = (0..bx * by * bz).map(|i| ((i / by / bz) as i32, (i / bz % by) as i32, (i % bz) as i32)).collect();
    let m = cells.len(); let masks: Vec<u32> = (0u32..1 << m).filter(|k| k.count_ones() as usize == n && { // one piece, at the walls y = 0, z = 0 and x = 0
        let on: Vec<usize> = (0..m).filter(|i| k >> i & 1 == 1).collect(); let mut seen = 1u32 << on[0]; loop { let mut more = seen; for &i in &on { if seen >> i & 1 == 0 && on.iter().any(|&j| seen >> j & 1 == 1 && { let (p, q) = (cells[i], cells[j]); (p.0 - q.0).abs() + (p.1 - q.1).abs() + (p.2 - q.2).abs() == 1 }) { more |= 1 << i } } if more == seen { break } seen = more }
        seen == *k && on.iter().any(|&i| cells[i].0 == 0) && on.iter().any(|&i| cells[i].1 == 0) && on.iter().any(|&i| cells[i].2 == 0) }).collect();
    let next = std::sync::atomic::AtomicUsize::new(0); let began = Instant::now(); let tried = std::sync::atomic::AtomicU64::new(0);
    std::thread::scope(|sc| { for _ in 0..4 { sc.spawn(|| { let mut s = Sim::new(pl); let mut count = 0u64; loop {
        let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= masks.len() || began.elapsed().as_secs() > 110 { break }
        let at: Vec<_> = (0..m).filter(|j| masks[i] >> j & 1 == 1).map(|j| cells[j]).collect(); let mut d = vec![0usize; n]; let mut f: F = at.iter().map(|&p| (p, ks[0])).collect();
        'next: loop {
            let front = f.iter().any(|b| b.1 == b'0' || b.1 == b'A'); let red = f.iter().any(|b| b.1 == b'r'); let glue = f.iter().find(|b| b.1 == b's' || b.1 == b'h').map_or(true, |b| b.1 == b's');
            if front && red && glue { count += 1; s.load(&f, 5); if s.run(14).1 > 8 { s.load(&f, 5); if s.run(120).0 >= 2 { let far = many(&mut s, &f, 600, 12); if far[6] >= 6 { println!("{} {:?} {}", n, far, text(&f)); } } } }
            let mut j = 0; loop { if j == n { break 'next } d[j] += 1; if d[j] < ks.len() { f[j].1 = ks[d[j]]; break } d[j] = 0; f[j].1 = ks[0]; j += 1 }
        } } tried.fetch_add(count, std::sync::atomic::Ordering::Relaxed); }); } });
    eprintln!("PL{pl} box {bx}x{by}x{bz} blocks {n} kinds {}: {} shapes{}, {} tried, {:.0} s", a[5], masks.len(), if next.load(std::sync::atomic::Ordering::Relaxed) < masks.len() { format!(" (only {} done)", next.load(std::sync::atomic::Ordering::Relaxed)) } else { String::new() }, tried.load(std::sync::atomic::Ordering::Relaxed), began.elapsed().as_secs_f64());
}
// the whole flyer from a part of it. sym 0: just that, 1: half turn, 2: half turn that swaps slime and honey, 3: quarter turns, 4: mirror in y, 5: mirror that swaps
fn image(f: &F, sym: usize, by: i32, bz: i32) -> F {
    let mut out = f.clone(); if sym == 0 { return out }
    let swap = |c: u8| if sym == 2 || sym == 5 { match c { b's' => b'h', b'h' => b's', c => c } } else { c };
    let turn = |(x, y, z): (i32, i32, i32)| match sym { 3 => (x, z, by - 1 - y), 4 | 5 => (x, by - 1 - y, z), _ => (x, by - 1 - y, bz - 1 - z) };
    for &(p, c) in f { let (mut p, mut c) = (p, c); for _ in 0..if sym == 3 { 3 } else { 1 } { p = turn(p); c = swap(c); if out.iter().all(|b| b.0 != p) { out.push((p, c)) } } } out
}
fn grow(a: &[String]) {
    let v: Vec<usize> = a[..6].iter().map(|x| x.parse().unwrap()).collect(); let (pl, bx, by, bz, secs, seed) = (v[0], v[1] as i32, v[2] as i32, v[3] as i32, v[4], v[5]); let ks = a[6].as_bytes(); let sym: usize = a.get(7).map_or(0, |x| x.parse().unwrap()); let began = Instant::now(); let lock = std::sync::Mutex::new((std::collections::HashSet::<String>::new(), 0u64, 0i32));
    std::thread::scope(|sc| { for th in 0..4u64 { let lock = &lock; sc.spawn(move || { let mut s = Sim::new(pl); let mut r = Sim::new(1); r.rng = (seed as u64 * 1000 + th + 1).wrapping_mul(0x9E3779B97F4A7C15) | 1; let (mut tries, mut top) = (0u64, 0);
        while began.elapsed().as_secs() < secs as u64 {
            let mut f: F = vec![]; let mut best = -1; let mut stale = 0;
            while stale < 6000 && began.elapsed().as_secs() < secs as u64 {
                let old = f.clone();
                for _ in 0..1 + r.rand(3) { let p = (r.rand(bx as usize) as i32, r.rand(by as usize) as i32, r.rand(bz as usize) as i32); let i = f.iter().position(|b| b.0 == p);
                    match (i, r.rand(4)) { (Some(i), 0) => { f.swap_remove(i); } (Some(i), 1) => { let q = add(p, r.rand(6), 1); if q.0 >= 0 && q.1 >= 0 && q.2 >= 0 && q.0 < bx && q.1 < by && q.2 < bz { match f.iter().position(|b| b.0 == q) { Some(j) => { let c = f[i].1; f[i].1 = f[j].1; f[j].1 = c } None => f[i].0 = q } } } (Some(i), _) => f[i].1 = ks[r.rand(ks.len())], (None, _) => f.push((p, ks[r.rand(ks.len())])) } }
                if f.is_empty() || f.len() > 40 { f = old; continue }
                let w = image(&f, sym, by, bz); if w.len() > 60 { f = old; continue } let sum: i32 = w.iter().map(|b| b.0 .0).sum(); tries += 1; let mut score = 0; for k in 0..3 { s.load(&w, k + 1); let (far, last) = s.run(90); let on = s.b.iter().map(|b| b.p.0).sum::<i32>() - sum; score += last as i32 + 40 * far.max(0) + 20 * on.clamp(0, 400) / w.len() as i32 } score = score * 4 - w.len() as i32;
                if score >= best || r.rand(400) == 0 { if score > best { stale = 0 } best = score } else { f = old; stale += 1; continue }
                if score > 4 * 3 * (40 * 3) { let far = many(&mut s, &w, 600, 12); if far[6] >= 12 { // smaller, as long as it flies
                    let ok = far[0]; let mut i = 0; while i < f.len() { let mut g = f.clone(); g.remove(i); let w = many(&mut s, &image(&g, sym, by, bz), 600, 12); if w[6] >= 12 && w[0] >= ok.min(12) { f = g } else { i += 1 } }
                    let mut f = image(&f, sym, by, bz); let far = many(&mut s, &f, 600, 12); f.sort_unstable(); let t = text(&f); let mut l = lock.lock().unwrap(); if l.0.insert(t.clone()) { println!("{} {:?} {}", f.len(), far, t); std::io::stdout().flush().unwrap() } break } }
                top = top.max(best);
            } }
        let mut l = lock.lock().unwrap(); l.1 += tries; l.2 = l.2.max(top); }); } });
    let l = lock.lock().unwrap(); eprintln!("PL{pl} box {bx}x{by}x{bz} kinds {}: {} tries, {} flyers, best other score {}", a[6], l.1, l.0.len(), l.2);
}
// Engines: a rear part with a pusher (0) and a front part with a sticky puller (B) that push and pull each other, each part at most PL blocks.
// `engines` lists them all; `mini pack` places several beside each other, so that their redstone gives power to each other.
type C3 = (i32, i32, i32);
fn parts(piston: u8, most: usize) -> Vec<F> { // connected sets with one piston at 0,0,0, glue of one kind and redstone
    let mut out: Vec<F> = vec![vec![((0, 0, 0), piston)]]; let mut now = out.clone();
    for _ in 1..most { let mut next: Vec<F> = vec![]; for f in &now { for b in f { for d in 0..6 { let p = add(b.0, d, 1); if f.iter().any(|x| x.0 == p) { continue } for c in *b"shr" { if f.iter().any(|x| (x.1 == b's' || x.1 == b'h') && (c == b's' || c == b'h') && x.1 != c) { continue } let mut g = f.clone(); g.push((p, c)); g.sort_unstable(); if !next.contains(&g) { next.push(g) } } } } } out.extend(next.iter().cloned()); now = next }
    out
}
fn engines(pl: usize, kinds: &str) -> Vec<(F, F)> { // e: plain ones. s: a sticky pusher with redstone in front of it, that goes along with each push and comes back alone. l: loose parts
    let mut s = Sim::new(pl); let mut out = vec![]; let mut seen = 0u64; let sorted = |mut l: Vec<u8>| { l.sort_unstable(); l };
    for shuttle in [false, true] { if !kinds.contains(if shuttle { 's' } else { 'e' }) { continue } let k = shuttle as usize; let x0 = 1 + k as i32; let (a, b) = (parts(if shuttle { b'A' } else { b'0' }, pl - k), parts(b'B', pl - k));
    for x in &a { let mut x = x.clone(); if x.iter().any(|b| b.0 == (1, 0, 0)) { continue } if shuttle { x.push(((1, 0, 0), b'r')) } let n = x.len(); let ip = x.iter().position(|b| b.1 == b'0' || b.1 == b'A').unwrap() as u8 + 1;
        for y in &b { for at in y { // this block is what gets pushed
        let m = at.0; let y: F = y.iter().map(|&((a, b, c), k)| ((a - m.0 + x0, b - m.1, c - m.2), k)).collect(); if y.iter().any(|p| x.iter().any(|q| p.0 == q.0)) { continue }
        seen += 1; if pl > 3 && seen % 11 != 0 { continue }
        let all: F = x.iter().chain(&y).copied().collect(); s.load(&all, 1); let iq = (n + 1 + y.iter().position(|b| b.1 == b'B').unwrap()) as u8;
        let Some(l) = s.discover((1, 0, 0), 0, ip, false) else { continue }; let l = sorted(l); if l != ((n + 1 - k) as u8..=all.len() as u8).collect::<Vec<_>>() { continue }
        s.shift(&l, 0); for b in &mut s.b { b.moving = false }
        if shuttle { let Some(l) = s.discover((2, 0, 0), 1, ip, true) else { continue }; if l != [n as u8] { continue } s.shift(&l, 1); for b in &mut s.b { b.moving = false } }
        let q = s.b[iq as usize - 1].p; if s.g[ix(add(q, 1, 1))] != 0 { continue }
        let Some(l) = s.discover(add(q, 1, 2), 0, iq, true) else { continue }; if sorted(l) != (1..=n as u8).collect::<Vec<_>>() { continue }
        out.push((x.clone(), y)) } } } }
    if kinds.contains('l') { let n = out.len() / 60 + 1; let mut v = vec![]; for c in *b"r0B2C" { v.extend(parts(c, 2).into_iter().map(|f| (f, vec![]))) } for _ in 0..n { out.extend(v.iter().cloned()) } }
    out
}
fn turned(p: C3, o: usize) -> C3 { let (x, mut y, z) = p; if o & 4 != 0 { y = -y } match o & 3 { 0 => (x, y, z), 1 => (x, -z, y), 2 => (x, -y, -z), _ => (x, z, -y) } }
#[derive(Clone, Copy)] struct E { e: usize, o: usize, at: C3, gap: bool }
fn build(lib: &[(F, F)], es: &[E]) -> Option<F> {
    let mut f: F = vec![]; for e in es { let (a, b) = &lib[e.e]; for (part, dx) in [(a, 0), (b, e.gap as i32)] { for &(p, c) in part { let q = turned(p, e.o); let q = (q.0 + e.at.0 + dx, q.1 + e.at.1, q.2 + e.at.2); if f.iter().any(|b| b.0 == q) { return None } f.push((q, c)) } } } Some(f)
}
fn pack(a: &[String]) {
    let v: Vec<usize> = a[..5].iter().map(|x| x.parse().unwrap()).collect(); let (pl, lo, hi, secs, seed) = (v[0], v[1], v[2], v[3], v[4]); let lib = engines(pl, &a[5]); eprintln!("PL{pl}: {} engines", lib.len()); let began = Instant::now(); let lock = std::sync::Mutex::new((std::collections::HashSet::<String>::new(), 0u64, 0i64));
    std::thread::scope(|sc| { for th in 0..4u64 { let (lock, lib) = (&lock, &lib); sc.spawn(move || { let mut s = Sim::new(pl); let mut r = Sim::new(1); r.rng = (seed as u64 * 1000 + th + 1).wrapping_mul(0x9E3779B97F4A7C15) | 1; let (mut tries, mut top) = (0u64, 0);
        let fresh = |r: &mut Sim| E { e: r.rand(lib.len()), o: r.rand(8), at: (r.rand(5) as i32 - 2, r.rand(4) as i32 - 1, r.rand(4) as i32 - 1), gap: r.rand(2) == 1 };
        while began.elapsed().as_secs() < secs as u64 {
            let mut es: Vec<E> = vec![]; while es.len() < lo { es.push(fresh(&mut r)); if build(lib, &es).is_none() { es.pop(); } } let mut best = -1i64; let mut stale = 0;
            while stale < 4000 && began.elapsed().as_secs() < secs as u64 {
                let old = es.clone(); for _ in 0..1 + r.rand(2) { let i = r.rand(es.len()); match r.rand(9) { 0 | 1 => es[i] = fresh(&mut r), 2 => es[i].gap ^= true, 3 | 4 => es[i].at = add(es[i].at, r.rand(6), 1), 5 => es[i].o = r.rand(8), 6 => { es[i].e = r.rand(lib.len()) } 7 => if es.len() < hi { let e = fresh(&mut r); es.push(e) }, _ => if es.len() > lo { es.swap_remove(i); } } }
                let Some(f) = build(lib, &es) else { es = old; stale += 1; continue }; if f.len() > 60 { es = old; continue }
                tries += 1; let mut score = 0i64; let sum: i32 = f.iter().map(|b| b.0 .0).sum(); for k in 0..2 { s.load(&f, k + 1); let (far, last) = s.run(80); let on: i32 = s.b.iter().map(|b| b.p.0).sum::<i32>() - sum; score += last as i64 + 60 * far.max(0) as i64 + 40 * on.min(200) as i64 / f.len() as i64 } score = score * 4 - es.len() as i64 * 2;
                if score >= best || r.rand(500) == 0 { if score > best { stale = 0 } else { stale += 1 } best = score } else { es = old; stale += 1; continue }
                if s.low() >= f.iter().map(|b| b.0 .0).min().unwrap() + 2 { let far = many(&mut s, &f, 600, 12); if far[6] >= 12 { let mut f = f; f.sort_unstable(); let t = text(&f); let mut l = lock.lock().unwrap(); if l.0.insert(t.clone()) { println!("{} {:?} {}", f.len(), far, t); std::io::stdout().flush().unwrap() } break } }
                top = top.max(best);
            } }
        let mut l = lock.lock().unwrap(); l.1 += tries; l.2 = l.2.max(top); }); } });
    let l = lock.lock().unwrap(); eprintln!("PL{pl} {lo} to {hi} engines: {} tries, {} flyers, best other score {}", l.1, l.0.len(), l.2);
}
// From flyers that work at push limit PL to one for GOAL: they keep flying at PL while there are fewer and fewer moves of more than GOAL blocks
fn slim(a: &[String]) {
    let v: Vec<usize> = a[..4].iter().map(|x| x.parse().unwrap()).collect(); let (pl, goal, secs, seed) = (v[0], v[1], v[2], v[3]); let ks = a[4].as_bytes(); let starts: Vec<F> = std::fs::read_to_string(&a[5]).unwrap().lines().map(read).filter(|f| !f.is_empty()).map(|f| f.iter().map(|&(p, c)| ((p.0 + 2, p.1 + 1, p.2 + 1), c)).collect()).collect();
    let steady = a.get(6).map_or(false, |x| x == "same"); let began = Instant::now(); let lock = std::sync::Mutex::new((std::collections::HashSet::<String>::new(), 0u64, f64::MAX, String::new()));
    std::thread::scope(|sc| { for th in 0..4u64 { let (lock, starts) = (&lock, &starts); sc.spawn(move || { let mut s = Sim::new(pl); s.goal = goal; let mut r = Sim::new(1); r.rng = (seed as u64 * 1000 + th + 1).wrapping_mul(0x9E3779B97F4A7C15) | 1; let mut tries = 0u64;
        let mut cost = |f: &F, bar: f64| -> f64 { let (mut far, mut heavy) = (0i32, 0u32); let mut one = None; for k in 0..4 { s.load(f, k * 77 + 1); s.heavy = 0; s.run(if k == 0 { 60 } else { 400 }); let d = s.low() - f.iter().map(|b| b.0 .0).min().unwrap(); if d < if k == 0 { 2 } else { 10 } { return f64::MAX } if k > 0 { if steady && *one.get_or_insert(d) != d { return f64::MAX } far += d; heavy += s.heavy } if k == 1 && heavy as f64 / d as f64 * 100.0 > bar + 200.0 { return f64::MAX } } 100.0 * heavy as f64 / far as f64 + f.len() as f64 * 1.0 };
        while began.elapsed().as_secs() < secs as u64 { let mut f = starts[r.rand(starts.len())].clone(); let mut now = cost(&f, 1e9); if now == f64::MAX { continue } let mut heat = 60.0; let mut low = now;
            for _ in 0..60000 { if began.elapsed().as_secs() >= secs as u64 { break } heat *= 0.99994; let mut g = f.clone();
                for _ in 0..1 + r.rand(3) { let q = g[r.rand(g.len())].0; let p = if r.rand(2) == 0 { q } else { add(q, r.rand(6), 1) }; if p.0 < 0 || p.1 < 0 || p.2 < 0 || p.0 > 9 || p.1 > 5 || p.2 > 5 { continue } match (g.iter().position(|b| b.0 == p), r.rand(4)) { (Some(i), 0) => { if g.len() > 3 { g.swap_remove(i); } } (Some(i), 1) => { let q = add(p, r.rand(6), 1); match g.iter().position(|b| b.0 == q) { Some(j) => { let c = g[i].1; g[i].1 = g[j].1; g[j].1 = c } None => if q.0 >= 0 && q.1 >= 0 && q.2 >= 0 { g[i].0 = q } } } (Some(i), _) => g[i].1 = ks[r.rand(ks.len())], (None, _) => g.push((p, ks[r.rand(ks.len())])) } }
                if g.len() > 40 { continue } tries += 1; let c = cost(&g, now); if c < f64::MAX && (c <= now || (r.rand(1 << 20) as f64 / (1u32 << 20) as f64) < ((now - c) / heat).exp()) { f = g; now = c; low = low.min(now) }
                if now < f.len() as f64 + 0.5 || now < f.len() as f64 + 110.0 && c == now && r.rand(6) == 0 { let mut t = Sim::new(goal); let far = many(&mut t, &f, 600, 12); if far[3] >= 6 { let mut o = f.clone(); o.sort_unstable(); let w = text(&o); let mut l = lock.lock().unwrap(); if l.0.insert(w.clone()) && l.0.len() < 3000 { println!("{} {:?} {}", o.len(), far, w); std::io::stdout().flush().unwrap() } } }
            } let mut l = lock.lock().unwrap(); if low < l.2 { l.2 = low; l.3 = text(&f) } }
        lock.lock().unwrap().1 += tries; }); } });
    let l = lock.lock().unwrap(); eprintln!("PL{pl} to {goal}: {} tries, {} flyers, lowest cost {} near {}", l.1, l.0.len(), l.2, l.3);
}
fn main() { let a: Vec<String> = std::env::args().skip(1).collect(); match a[0].as_str() { "all" => all(&a[1..]), "grow" => grow(&a[1..]), "pack" => pack(&a[1..]), "slim" => slim(&a[1..]),
    _ => { let mut s = Sim::new(a[1].parse().unwrap()); for l in std::fs::read_to_string(&a[2]).unwrap().lines() { let f = read(l); if f.is_empty() { continue } println!("{} {:?} {}", f.len(), many(&mut s, &f, 2000, 16), text(&f)) } } } }
