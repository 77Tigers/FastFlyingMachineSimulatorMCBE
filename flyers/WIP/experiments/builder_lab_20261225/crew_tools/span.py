p='tools/src/construct/build/crew.rs'; s=open(p,encoding='utf8').read()
def r(a,b):
    global s
    assert s.count(a)==1,a; s=s.replace(a,b)
r("/// Runs the program of every builder on a thread of its own.",'''mod span {
    use std::{cell::Cell, sync::atomic::{AtomicU64, Ordering::SeqCst}};
    extern "system" { fn QueryThreadCycleTime(h: isize, c: *mut u64) -> i32; }
    thread_local! { static MORE: Cell<u64> = const { Cell::new(0) }; }
    pub static MOST: AtomicU64 = AtomicU64::new(0);
    fn cycles() -> u64 { let mut c = 0; unsafe { QueryThreadCycleTime(-2, &mut c); } c }
    pub fn now() -> u64 { cycles() + MORE.get() }
    pub fn after(other: u64) { MORE.set(now().max(other) - cycles()); }
    pub fn done() { MOST.fetch_max(now(), SeqCst); }
}

/// Runs the program of every builder on a thread of its own.''')
r("self.0[to].send(what.to_vec()).unwrap();","let mut what = what.to_vec(); what.extend(span::now().to_le_bytes()); self.0[to].send(what).unwrap();")
r("Some(self.1[from].recv().unwrap())","let mut what = self.1[from].recv().unwrap(); let at = what.split_off(what.len() - 8); span::after(u64::from_le_bytes(at.try_into().unwrap())); Some(what)")
r("    side_by_side(wires","    let out = side_by_side(wires")
r("            Poll::Ready(out) => out,\n            Poll::Pending => unreachable!","            Poll::Ready(out) => { span::done(); out }\n            Poll::Pending => unreachable!")
r("    }).collect())\n}","    }).collect());\n    println!(\"SPAN {}\", span::MOST.load(std::sync::atomic::Ordering::SeqCst));\n    out\n}")
open(p,'w',encoding='utf8',newline='\n').write(s)
p='flyers/WIP/experiments/builder_lab_20261225/crew_tools/turns.py'; s=open(p,encoding='utf8').read()
if 'SPAN' not in s:
    r("    return cycles.value / 1e9, clock,","    span = [int(x) for x in re.findall(r'SPAN (\\d+)', said)]\n    return cycles.value / 1e9, span[-1] / 1e9 if span else clock,")
    r("clock time and weight per segment,","clock time and weight per segment (clock: with an exe made by span.py what it would be if nothing else ran: the cycles of the slowest chain of builders that wait for each other),")
    s=s.replace("{st.mean(flat(base, 1)):5.2f}s","{st.mean(flat(base, 1)):5.2f}").replace('os.path.basename(e) if len(a.exes) > 2 else "":12','e.replace("target/x/", "") if len(a.exes) > 2 else "":12')
    open(p,'w',encoding='utf8',newline='\n').write(s)
