//! How many new blocks it takes to get a block of a segment to each place.
use super::{Builder, State, Area, Window, KINDS, Costs, GLUE, ANY, PULSE, ROD, spread, OBSERVER, BLOCK, Kind};

impl Builder<'_> {
    /// Fills `out` for segment s, for the kinds that it wants. `free`: where its glue, any block, still and pulsing power may be.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn costs(&self, state: &State, s: usize, area: &Area, w: &Window, free: [&[u64]; 4], want: [bool; KINDS], deep: u16, out: &mut Costs) {
        out.want = want;
        out.want[GLUE] = true;
        // With so many new blocks it can only be in these lanes.
        let ghosts = self.ghosts(state, s);
        let there = [&state.glue[s][..], &ghosts].concat();
        let within = |blocks: u16| {
            let mut near = area.clone();
            near.close(&there, i32::from(blocks), None);
            near
        };
        let mut near = within(0);
        within(deep + 1).each(w, |i| out.used.push(i));
        let [free, solid, still, pulse] = free;
        let mut front = w.board();
        state.glue[s].iter().for_each(|&at| w.set(&mut front, at));
        let mut cost = 0;
        if state.glue[s].is_empty() {
            area.each(w, |i| front[i] = free[i]);
            cost = 1;
        }
        for &at in &state.glue[s] {
            out.put(GLUE, at, 0);
            w.set(&mut out.glue, at);
        }
        let any_block = want[ANY];
        for &at in &ghosts {
            w.set(&mut front, at);
            if let Some((i, bit)) = w.find(at) {
                out.glue[i] |= 1 << bit & free[i];
                out.any[i] |= 1 << bit & free[i];
                out.used.push(i);
            }
        }
        let mut seen = front.clone();
        let mut hung = w.board();
        let mut next = w.board();
        let mut any = true;
        while cost <= deep && any {
            near.each(w, |i| {
                out.set(GLUE, i, front[i], cost);
                let placed = if ghosts.is_empty() || cost > 0 { front[i] } else { 0 };
                out.glue[i] |= placed;
                if any_block {
                    out.set(ANY, i, front[i], cost);
                    out.any[i] |= placed;
                }
            });
            if cost == deep {
                break;
            }
            near.each(w, |i| {
                if want[PULSE] {
                    out.set(PULSE, i, front[i] & pulse[i], cost + 1);
                }
                if want[ROD] {
                    out.set(ROD, i, front[i] & still[i], cost + 1);
                }
            });
            near = within(cost + 1);
            any = false;
            spread(w, &front, &near, |i, cells| {
                next[i] = cells & free[i] & !seen[i];
                any |= next[i] != 0;
                let solid = cells & solid[i] & !hung[i];
                if want[OBSERVER] {
                    out.set(OBSERVER, i, solid, cost + 1);
                }
                if want[BLOCK] {
                    out.set(BLOCK, i, solid & still[i], cost + 1);
                    if any_block {
                        out.set(ANY, i, solid & still[i] & !seen[i], cost + 1);
                        out.any[i] |= solid & still[i];
                    }
                }
                hung[i] |= solid;
            });
            near.each(w, |i| seen[i] |= next[i]);
            std::mem::swap(&mut front, &mut next);
            cost += 1;
        }
        for o in state.sources.iter().flatten().filter(|o| want[BLOCK] && o.segment == s && o.kind == Kind::Redstone) {
            out.put(BLOCK, o.at, 0);
        }
        for o in state.sources.iter().flatten().filter(|o| any_block && o.segment == s) {
            out.put(ANY, o.at, 0);
            w.set(&mut out.any, o.at);
        }
    }
}
