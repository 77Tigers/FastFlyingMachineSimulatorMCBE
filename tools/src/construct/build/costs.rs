//! How many new blocks it takes to get a block of a segment to each place.
use super::{Builder, State, At, Area, Window, KINDS, Costs, GLUE, ANY, PULSE, ROD, spread, OBSERVER, BLOCK, SLICK, Kind};

impl Builder<'_> {
    /// Fills `out` for segment s, for the kinds that it wants. `there`: its glue, and after that its ghosts. `free`: where its glue, any block, still
    /// and pulsing power, and terracotta may be. `boards`: room to work in, all 0 before and after.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn costs(&self, state: &State, s: usize, there: &[At], area: &Area, w: &Window, boards: &mut [Vec<u64>; 4], free: [&[u64]; 5], want: [bool; KINDS], deep: u16, out: &mut Costs) {
        // With so many new blocks it can only be in these lanes.
        let ghosts = &there[state.glue[s].len()..];
        let within = |blocks: u16| {
            let mut near = area.clone();
            near.close(there, i32::from(blocks), None);
            near
        };
        let mut near = within(0);
        let [free, solid, still, pulse, slick] = free;
        let [front, next, seen, hung] = boards;
        state.glue[s].iter().for_each(|&at| w.set(front, at));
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
        for &at in ghosts {
            w.set(front, at);
            if let Some((i, bit)) = w.find(at) {
                out.maybe(i, 1 << bit & free[i]);
            }
        }
        // Without glue the first one may go anywhere, also where there are no ghosts.
        let anywhere = state.glue[s].is_empty();
        (if anywhere { area } else { &near }).each(w, |i| seen[i] = front[i]);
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
                if want[SLICK] {
                    let cells = front[i] << 1 | if i % w.words > 0 { front[i - 1] >> 63 } else { 0 };
                    out.set(SLICK, i, cells & slick[i], cost + 1);
                }
                if want[ROD] {
                    out.set(ROD, i, front[i] & still[i], cost + 1);
                }
            });
            near = within(cost + 1);
            any = false;
            spread(w, front, &near, |i, cells| {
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
            std::mem::swap(front, next);
            cost += 1;
        }
        for board in [front, next, seen, hung] {
            (if anywhere { area } else { &near }).each(w, |i| board[i] = 0);
            // Not all of this has to be near the area.
            there.iter().filter_map(|&at| w.find(at)).for_each(|(i, _)| board[i] = 0);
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
