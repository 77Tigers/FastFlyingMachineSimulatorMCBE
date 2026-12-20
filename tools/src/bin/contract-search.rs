// Local search that minimises load for an extension contract in prescribed mode.
// usage: contract-search CONTRACT.json SECONDS THREADS OUT_DIR
//          [--seed N] [--margin M] [--order before|after|both|interleaved] [--recurrence exact|bounded]
//          [--move-pistons] [--dump-fails] [--neighborhood] [--eval-only] [--samples] [--rng N --phase-x N --phase-z N]
//
// In-process evaluator that mirrors tools/extension_contract.py (prescribed mode): it drives a
// PrescribedSession with the contract's script, follows permanent identities through every
// successful move, checks port words, input load budgets and recurrence, and scores a candidate
// lexicographically by (max single-action load, #actions at that max, blocks, sum of loads).
// Research tool only: uses the public simulator API; does not change the simulator.
use fastflyer::{
    debug::TickTrace, Block, Coord, Flyer, Kind, PrescribedMove, PrescribedOrder,
    PrescribedOutcome, PrescribedSession,
};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

// ---------------------------------------------------------------- minimal JSON
#[derive(Clone, Debug)]
enum J {
    Null,
    Bool(bool),
    Num(i64),
    Str(String),
    Arr(Vec<J>),
    Obj(Vec<(String, J)>),
}
impl J {
    fn get(&self, key: &str) -> Option<&J> {
        match self {
            J::Obj(v) => v.iter().find(|(k, _)| k == key).map(|(_, v)| v),
            _ => None,
        }
    }
    fn str(&self) -> Option<&str> {
        if let J::Str(s) = self { Some(s) } else { None }
    }
    fn int(&self) -> Option<i64> {
        if let J::Num(n) = self { Some(*n) } else { None }
    }
    fn arr(&self) -> Option<&Vec<J>> {
        if let J::Arr(a) = self { Some(a) } else { None }
    }
}
struct Parser<'a> {
    s: &'a [u8],
    i: usize,
}
impl Parser<'_> {
    fn ws(&mut self) {
        while self.i < self.s.len() && (self.s[self.i] as char).is_whitespace() {
            self.i += 1;
        }
    }
    fn expect(&mut self, c: u8) -> Result<(), String> {
        self.ws();
        if self.s.get(self.i) == Some(&c) {
            self.i += 1;
            Ok(())
        } else {
            Err(format!("json: expected '{}' at byte {}", c as char, self.i))
        }
    }
    fn value(&mut self) -> Result<J, String> {
        self.ws();
        match self.s.get(self.i).copied() {
            None => Err("json: unexpected end".into()),
            Some(b'{') => {
                self.i += 1;
                let mut out = vec![];
                self.ws();
                if self.s.get(self.i) == Some(&b'}') {
                    self.i += 1;
                    return Ok(J::Obj(out));
                }
                loop {
                    self.ws();
                    let J::Str(k) = self.value()? else { return Err("json: object key must be string".into()) };
                    self.expect(b':')?;
                    let v = self.value()?;
                    out.push((k, v));
                    self.ws();
                    match self.s.get(self.i) {
                        Some(b',') => self.i += 1,
                        Some(b'}') => {
                            self.i += 1;
                            return Ok(J::Obj(out));
                        }
                        _ => return Err(format!("json: bad object at byte {}", self.i)),
                    }
                }
            }
            Some(b'[') => {
                self.i += 1;
                let mut out = vec![];
                self.ws();
                if self.s.get(self.i) == Some(&b']') {
                    self.i += 1;
                    return Ok(J::Arr(out));
                }
                loop {
                    out.push(self.value()?);
                    self.ws();
                    match self.s.get(self.i) {
                        Some(b',') => self.i += 1,
                        Some(b']') => {
                            self.i += 1;
                            return Ok(J::Arr(out));
                        }
                        _ => return Err(format!("json: bad array at byte {}", self.i)),
                    }
                }
            }
            Some(b'"') => {
                self.i += 1;
                let mut out = String::new();
                loop {
                    let c = *self.s.get(self.i).ok_or("json: unterminated string")?;
                    self.i += 1;
                    match c {
                        b'"' => return Ok(J::Str(out)),
                        b'\\' => {
                            let e = *self.s.get(self.i).ok_or("json: bad escape")?;
                            self.i += 1;
                            match e {
                                b'n' => out.push('\n'),
                                b't' => out.push('\t'),
                                b'r' => out.push('\r'),
                                b'u' => {
                                    let h = std::str::from_utf8(&self.s[self.i..self.i + 4])
                                        .map_err(|e| e.to_string())?;
                                    let cp = u32::from_str_radix(h, 16).map_err(|e| e.to_string())?;
                                    out.push(char::from_u32(cp).unwrap_or('?'));
                                    self.i += 4;
                                }
                                other => out.push(other as char),
                            }
                        }
                        _ => {
                            // collect a full utf-8 sequence
                            let start = self.i - 1;
                            let mut end = self.i;
                            while end < self.s.len() && (self.s[end] & 0xC0) == 0x80 {
                                end += 1;
                            }
                            out.push_str(std::str::from_utf8(&self.s[start..end]).map_err(|e| e.to_string())?);
                            self.i = end;
                        }
                    }
                }
            }
            Some(b't') if self.s[self.i..].starts_with(b"true") => {
                self.i += 4;
                Ok(J::Bool(true))
            }
            Some(b'f') if self.s[self.i..].starts_with(b"false") => {
                self.i += 5;
                Ok(J::Bool(false))
            }
            Some(b'n') if self.s[self.i..].starts_with(b"null") => {
                self.i += 4;
                Ok(J::Null)
            }
            Some(c) if c == b'-' || c.is_ascii_digit() => {
                let st = self.i;
                self.i += 1;
                while self.i < self.s.len() && self.s[self.i].is_ascii_digit() {
                    self.i += 1;
                }
                if matches!(self.s.get(self.i), Some(b'.' | b'e' | b'E')) {
                    return Err("json: non-integer numbers are not supported".into());
                }
                std::str::from_utf8(&self.s[st..self.i])
                    .unwrap()
                    .parse::<i64>()
                    .map(J::Num)
                    .map_err(|e| e.to_string())
            }
            Some(c) => Err(format!("json: unexpected '{}' at byte {}", c as char, self.i)),
        }
    }
}
fn parse_json(text: &str) -> Result<J, String> {
    let mut p = Parser { s: text.as_bytes(), i: 0 };
    let v = p.value()?;
    p.ws();
    if p.i != p.s.len() {
        return Err("json: trailing characters".into());
    }
    Ok(v)
}
fn jstr(s: &str) -> String {
    let mut o = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

// ---------------------------------------------------------------- RNG
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn range(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
    fn chance(&mut self, p: f64) -> bool {
        (self.next() >> 11) as f64 / (1u64 << 53) as f64 <= p
    }
}

// ---------------------------------------------------------------- contract
type Cells = BTreeMap<Coord, u16>;
const DIRS: [(i64, i64, i64); 6] = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)];
const ARM: u16 = 10;

struct Port {
    name: String,
    input: bool,
    at: Coord,
    word: Vec<bool>,
    provenance: Option<Vec<Option<Provenance>>>,
    baseline: Option<Vec<Option<u64>>>,
    spare: Option<Vec<Option<u64>>>,
    prefix: Vec<usize>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Provenance { Internal, Supplied }

#[derive(Clone, Debug)]
struct Contact {
    name: String,
    a: usize,
    b: usize,
    relation: ContactRelation,
    offset: Option<Coord>,
    slots: BTreeSet<usize>,
    required: bool,
}

#[derive(Clone, Copy, Debug)]
enum ContactRelation { Same, Adjacent, Offset }

struct Ctx {
    name: String,
    period: usize,
    advance: i64,
    cycles: usize,
    ports: Vec<Port>,
    contacts: Vec<Contact>,
    required_cells: Vec<(Coord, u16)>,
    bounded: bool,
    advance_mode: bool,
    target: u64,
    rank_end: bool,
    file_limit: u64,
    envelope: Option<(Coord, Coord)>,
    schedule: BTreeMap<usize, Vec<PrescribedMove>>,
    events: Vec<(usize, Coord, u64)>,
    orders: Vec<PrescribedOrder>,
    px: u8,
    pz: u8,
    rng: u64,
    push_limit: u64,
    owners: BTreeMap<Coord, Vec<Coord>>,
    base_cells: Cells,
}

fn order_name(o: PrescribedOrder) -> &'static str {
    match o {
        PrescribedOrder::BeforeNatural => "before_natural",
        PrescribedOrder::AfterNatural => "after_natural",
        PrescribedOrder::Interleaved => "interleaved",
    }
}
fn coord_arr(j: &J, what: &str) -> Result<Coord, String> {
    let a = j.arr().ok_or(format!("{what}: expected [x,y,z]"))?;
    if a.len() != 3 {
        return Err(format!("{what}: expected [x,y,z]"));
    }
    let g = |i: usize| a[i].int().ok_or(format!("{what}: expected integers"));
    Ok(Coord::new(g(0)?, g(1)?, g(2)?))
}
fn provenance(j: Option<&J>, slots: usize, word: &[bool], what: &str) -> Result<Option<Vec<Option<Provenance>>>, String> {
    let Some(j) = j else { return Ok(None) };
    let a = j.arr().filter(|a| a.len() == slots).ok_or(format!("{what}: expected {slots} entries"))?;
    let mut out = Vec::with_capacity(slots);
    for (i, item) in a.iter().enumerate() {
        let value = match item {
            J::Null if !word[i] => None,
            J::Str(s) if word[i] && s == "internal" => Some(Provenance::Internal),
            J::Str(s) if word[i] && s == "supplied" => Some(Provenance::Supplied),
            J::Null => return Err(format!("{what}[{i}]: moving slots need internal or supplied provenance")),
            _ if !word[i] => return Err(format!("{what}[{i}]: waits must be null")),
            _ => return Err(format!("{what}[{i}]: expected internal, supplied or null")),
        };
        out.push(value);
    }
    Ok(Some(out))
}

fn parse_contacts(j: Option<&J>, ports: &[Port], slots: usize) -> Result<Vec<Contact>, String> {
    let Some(j) = j else { return Ok(vec![]) };
    let a = j.arr().ok_or("contacts: expected array")?;
    let mut by_name = HashMap::new();
    for (i, p) in ports.iter().enumerate() {
        if p.name == "?" || by_name.insert(p.name.as_str(), i).is_some() {
            return Err("contacts require unique, named ports".into());
        }
    }
    let mut names = HashSet::new();
    let mut out = vec![];
    for (i, c) in a.iter().enumerate() {
        let where_ = format!("contacts[{i}]");
        let J::Obj(obj) = c else { return Err(format!("{where_}: expected object")) };
        for (key, _) in obj {
            if !["name", "a", "b", "relation", "offset", "slots", "required"].contains(&key.as_str()) {
                return Err(format!("{where_}: unknown field {key}"));
            }
        }
        let get_str = |key: &str| c.get(key).and_then(J::str).ok_or(format!("{where_}.{key}: expected string"));
        let name = get_str("name")?.to_string();
        if name.is_empty() || !names.insert(name.clone()) { return Err(format!("{where_}.name must be unique and nonempty")); }
        let port_index = |key: &str| -> Result<usize, String> {
            let n = get_str(key)?;
            by_name.get(n).copied().ok_or(format!("{where_}.{key}: unknown port {n}"))
        };
        let (a, b) = (port_index("a")?, port_index("b")?);
        let relation = match get_str("relation")? {
            "same" => ContactRelation::Same,
            "adjacent" => ContactRelation::Adjacent,
            "offset" => ContactRelation::Offset,
            _ => return Err(format!("{where_}.relation unsupported")),
        };
        let offset = match (relation, c.get("offset")) {
            (ContactRelation::Offset, Some(v)) => Some(coord_arr(v, &format!("{where_}.offset"))?),
            (ContactRelation::Offset, None) => return Err(format!("{where_}.offset required for offset relation")),
            (_, Some(_)) => return Err(format!("{where_}.offset only valid for offset relation")),
            (_, None) => None,
        };
        let slot_values = c.get("slots").and_then(J::arr).filter(|v| !v.is_empty()).ok_or(format!("{where_}.slots: expected nonempty array"))?;
        let mut contact_slots = BTreeSet::new();
        for value in slot_values {
            let slot = value.int().filter(|n| *n >= 0 && (*n as usize) < slots).ok_or(format!("{where_}.slots: slot out of range"))? as usize;
            if !contact_slots.insert(slot) { return Err(format!("{where_}.slots: duplicate slot {slot}")); }
        }
        let required = match c.get("required") {
            None => true,
            Some(J::Bool(v)) => *v,
            _ => return Err(format!("{where_}.required: expected boolean")),
        };
        out.push(Contact { name, a, b, relation, offset, slots: contact_slots, required });
    }
    Ok(out)
}

fn parse_required_cells(j: Option<&J>) -> Result<Vec<(Coord, u16)>, String> {
    let Some(j) = j else { return Ok(vec![]) };
    let a = j.arr().ok_or("required_cells: expected array")?;
    let mut seen = BTreeSet::new();
    let mut out = vec![];
    for (i, item) in a.iter().enumerate() {
        let where_ = format!("required_cells[{i}]");
        let J::Obj(obj) = item else { return Err(format!("{where_}: expected object")) };
        if obj.iter().any(|(k, _)| k != "at" && k != "cell") || item.get("at").is_none() || item.get("cell").is_none() {
            return Err(format!("{where_}: expected only at and cell"));
        }
        let at = coord_arr(item.get("at").unwrap(), &format!("{where_}.at"))?;
        let cell = item.get("cell").and_then(J::int).filter(|n| *n > 0 && *n <= i64::from(u16::MAX)).ok_or(format!("{where_}.cell: expected positive encoded integer"))? as u16;
        if !seen.insert(at) { return Err(format!("{where_}: duplicate coordinate")); }
        out.push((at, cell));
    }
    Ok(out)
}
fn loads(j: Option<&J>, slots: usize, what: &str) -> Result<Option<Vec<Option<u64>>>, String> {
    let Some(j) = j else { return Ok(None) };
    let a = j.arr().filter(|a| a.len() == slots).ok_or(format!("{what}: expected {slots} entries"))?;
    a.iter()
        .map(|x| match x {
            J::Null => Ok(None),
            J::Num(n) if *n >= 0 => Ok(Some(*n as u64)),
            _ => Err(format!("{what}: expected nonnegative integer or null")),
        })
        .collect::<Result<Vec<_>, _>>()
        .map(Some)
}

fn port_position_at(p: &Port, tick: usize, period: usize) -> Coord {
    let prefix = p.word[..(tick % period) / 2].iter().filter(|&&m| m).count() as i64;
    let total = p.word.iter().filter(|&&m| m).count() as i64;
    Coord::new(p.at.x + (tick / period) as i64 * total + prefix, p.at.y, p.at.z)
}

fn load_ctx(path: &Path, recurrence_override: Option<&str>) -> Result<Ctx, String> {
    let text = fs::read_to_string(path).map_err(|e| format!("cannot read contract {}: {e}", path.display()))?;
    let raw = parse_json(&text)?;
    if raw.get("version").and_then(J::int) != Some(1) {
        return Err("contract.version: expected 1".into());
    }
    let name = raw.get("name").and_then(J::str).unwrap_or("contract").to_string();
    let dir = path.parent().unwrap_or(Path::new("."));
    let flyer_path = dir.join(raw.get("flyer").and_then(J::str).ok_or("contract.flyer missing")?);
    let period = raw.get("period_ticks").and_then(J::int).ok_or("period_ticks missing")? as usize;
    if period < 2 || !period.is_multiple_of(2) {
        return Err("period_ticks must be even".into());
    }
    let advance = raw.get("advance").and_then(J::int).ok_or("advance missing")?;
    let cycles = raw.get("cycles").and_then(J::int).unwrap_or(3) as usize;
    let script_name = raw.get("prescribed_script").and_then(J::str).ok_or("contract has no prescribed_script (this tool is prescribed-mode only)")?;
    let script_path = dir.join(script_name);
    let mut recurrence = raw.get("recurrence").and_then(J::str).unwrap_or("exact").to_string();
    if let Some(r) = recurrence_override {
        recurrence = r.to_string();
    }
    if recurrence != "exact" && recurrence != "bounded" && recurrence != "advance" {
        return Err("recurrence must be exact, bounded or advance".into());
    }
    let envelope = match raw.get("boundary_envelope") {
        Some(e) => Some((
            coord_arr(e.get("min").ok_or("envelope.min")?, "boundary_envelope.min")?,
            coord_arr(e.get("max").ok_or("envelope.max")?, "boundary_envelope.max")?,
        )),
        None => None,
    };
    let slots = period / 2;
    let mut ports = vec![];
    for (i, p) in raw.get("ports").and_then(J::arr).ok_or("ports missing")?.iter().enumerate() {
        let where_ = format!("ports[{i}]");
        let word_s = p.get("word").and_then(J::str).ok_or(format!("{where_}.word"))?;
        if word_s.len() != slots || word_s.chars().any(|c| c != 'm' && c != 'w') {
            return Err(format!("{where_}.word: expected {slots} characters from m/w"));
        }
        let word: Vec<bool> = word_s.chars().map(|c| c == 'm').collect();
        if word.iter().filter(|&&m| m).count() as i64 != advance {
            return Err(format!("{where_}: word move count != advance"));
        }
        let mut prefix = vec![0usize];
        for &m in &word {
            prefix.push(prefix.last().unwrap() + usize::from(m));
        }
        let input = match p.get("role").and_then(J::str) {
            Some("input") => true,
            Some("output") => false,
            _ => return Err(format!("{where_}.role: expected input/output")),
        };
        let baseline = loads(p.get("baseline_load"), slots, &format!("{where_}.baseline_load"))?;
        let spare = loads(p.get("spare_load"), slots, &format!("{where_}.spare_load"))?;
        let provenance = provenance(p.get("provenance"), slots, &word, &format!("{where_}.provenance"))?;
        if baseline.is_some() || spare.is_some() {
            for s in 0..slots {
                if word[s] && baseline.as_ref().is_none_or(|b| b[s].is_none()) {
                    return Err(format!("{where_}: baseline_load must be nonnull for moving slot {s}"));
                }
                if word[s] && spare.as_ref().is_some_and(|b| b[s].is_none()) {
                    return Err(format!("{where_}: spare_load must be nonnull for moving slot {s}"));
                }
            }
        }
        ports.push(Port {
            name: p.get("name").and_then(J::str).unwrap_or("?").to_string(),
            input,
            at: coord_arr(p.get("at").ok_or(format!("{where_}.at"))?, &format!("{where_}.at"))?,
            word,
            provenance,
            baseline,
            spare,
            prefix,
        });
    }
    let contacts = parse_contacts(raw.get("contacts"), &ports, slots)?;
    let required_cells = parse_required_cells(raw.get("required_cells"))?;
    // script
    let script = fs::read_to_string(&script_path).map_err(|e| format!("cannot read script {}: {e}", script_path.display()))?;
    let mut schedule: BTreeMap<usize, Vec<PrescribedMove>> = BTreeMap::new();
    let mut events = vec![];
    let mut event_keys = BTreeSet::new();
    for (ln, line) in script.lines().enumerate() {
        let line = line.split('#').next().unwrap_or("").trim();
        if line.is_empty() {
            continue;
        }
        let f: Vec<&str> = line.split_whitespace().collect();
        if f.len() != 5 {
            return Err(format!("script line {}: expected tick x y z limit", ln + 1));
        }
        let n = |i: usize| f[i].parse::<i64>().map_err(|_| format!("script line {}: bad integer", ln + 1));
        let tick = n(0)? as usize;
        let c = Coord::new(n(1)?, n(2)?, n(3)?);
        let limit = n(4)? as u64;
        if !tick.is_multiple_of(2) || tick + 1 >= period * cycles || tick % period + 2 > period {
            return Err(format!("script line {}: bad tick {tick}", ln + 1));
        }
        if !event_keys.insert((tick, c.x, c.y, c.z)) {
            return Err(format!("script line {}: duplicate prescribed input {:?} at tick {tick}", ln + 1, c));
        }
        schedule.entry(tick).or_default().push(PrescribedMove { input: c, max_load: limit });
        events.push((tick, c, limit));
    }
    if events.is_empty() {
        return Err("empty prescribed script".into());
    }
    for &(tick, c, _) in &events {
        let slot = (tick % period) / 2;
        let m = ports.iter().filter(|p| p.input && p.word[slot] && port_position_at(p, tick, period) == c).count();
        if m != 1 {
            return Err(format!("script tick {tick}: target {c:?} does not identify exactly one declared moving input"));
        }
    }
    let flyer = Flyer::load(&flyer_path).map_err(|e| format!("failed to load {}: {e}", flyer_path.display()))?;
    let base_cells: Cells = flyer.blocks().into_iter().map(|(p, b)| (p, b.cell())).collect();
    let mut owners = BTreeMap::new();
    for (&p, &c) in &base_cells {
        if c & 15 == Kind::Piston as u16 {
            let m = flyer.piston_blocks(p);
            if !m.is_empty() {
                owners.insert(p, m.to_vec());
            }
        }
    }
    Ok(Ctx {
        name,
        period,
        advance,
        cycles,
        ports,
        contacts,
        required_cells,
        bounded: recurrence == "bounded",
        advance_mode: recurrence == "advance",
        target: u64::MAX,
        rank_end: true,
        file_limit: flyer.push_limit,
        envelope,
        schedule,
        events,
        orders: vec![],
        px: flyer.phase_x,
        pz: flyer.phase_z,
        rng: flyer.rng_state,
        push_limit: flyer.push_limit,
        owners,
        base_cells,
    })
}

// ---------------------------------------------------------------- evaluation
#[derive(Clone, Copy)]
struct Sample {
    rng: u64,
    px: u8,
    pz: u8,
}

fn build(ctx: &Ctx, cells: &Cells, s: Sample) -> Option<Flyer> {
    build_with(ctx, cells, s, ctx.push_limit)
}
fn build_with(ctx: &Ctx, cells: &Cells, s: Sample, limit: u64) -> Option<Flyer> {
    let mut f = Flyer::new(s.px, s.pz, s.rng, limit).ok()?;
    for (&p, &c) in cells {
        f.set(p, Block::from_cell(c).ok()?);
    }
    for (o, m) in &ctx.owners {
        if cells.contains_key(o) {
            f.set_piston_blocks(*o, m.clone()).ok()?;
        }
    }
    Some(f)
}

#[derive(Clone, Default)]
struct RunStats {
    max_load: u64,
    count_max: u64,
    presc_max: u64,
    sum: u64,
    excess: u64,
    input_loads: Vec<Vec<Option<u64>>>, // per port index (empty for outputs)
    hot: Vec<Coord>,                    // initial positions of identities in max-load actions
    // endogenous = natural piston actions only (not prescribed injections)
    end_max: u64,
    end_count: u64,
    end_sum: u64,
    end_excess: u64,
    end_hot: Vec<Coord>,
}

#[derive(Default, Clone)]
struct Progress {
    ticks_ok: usize,
    checks_ok: usize,
    last_replay: Option<String>,
}

fn shift(c: Coord, dx: i64) -> Coord {
    Coord::new(c.x + dx, c.y, c.z)
}

fn run_order(ctx: &Ctx, cells: &Cells, order: PrescribedOrder, sample: Sample, want_hot: bool, prog: &mut Progress) -> Result<RunStats, String> {
    for (at, encoded) in &ctx.required_cells {
        if cells.get(at) != Some(encoded) {
            return Err(format!("required cell at ({},{},{}) expected encoded {}, actual {:?}", at.x, at.y, at.z, encoded, cells.get(at)));
        }
    }
    let flyer = build(ctx, cells, sample).ok_or("cannot build flyer")?;
    let origins: Vec<Coord> = cells.iter().filter(|(_, &c)| c & 15 != ARM).map(|(&p, _)| p).collect();
    let kinds: Vec<u16> = origins.iter().map(|p| cells[p] & 15).collect();
    let mut id_pos = origins.clone();
    let mut at: HashMap<Coord, usize> = origins.iter().enumerate().map(|(i, &p)| (p, i)).collect();
    let mut port_ids = vec![];
    for p in &ctx.ports {
        port_ids.push(*at.get(&p.at).ok_or(format!("port {}: no permanent block at {:?}", p.name, p.at))?);
    }
    // several ports may name the same permanent identity (e.g. a target that is both output and input)
    let mut port_of_id: HashMap<usize, Vec<usize>> = HashMap::new();
    for (pi, &id) in port_ids.iter().enumerate() {
        port_of_id.entry(id).or_default().push(pi);
    }
    if ctx.bounded {
        if let Some((lo, hi)) = ctx.envelope {
            if origins.iter().any(|p| p.x < lo.x || p.y < lo.y || p.z < lo.z || p.x > hi.x || p.y > hi.y || p.z > hi.z) {
                return Err("initial permanent identity outside boundary_envelope".into());
            }
        }
    }
    let mut init_owners: Vec<(Coord, Coord)> = vec![];
    for (o, ms) in &ctx.owners {
        if cells.contains_key(o) {
            for &m in ms {
                init_owners.push((*o, m));
            }
        }
    }
    init_owners.sort();
    let mut cur: HashMap<Coord, u16> = cells.iter().map(|(&p, &c)| (p, c)).collect();
    let mut owners_now = init_owners.clone();
    let mut session = PrescribedSession::new(flyer);
    let slots = ctx.period / 2;
    let mut st = RunStats::default();
    st.input_loads = ctx.ports.iter().map(|p| if p.input { vec![None; slots] } else { vec![] }).collect();
    let total = ctx.period * ctx.cycles;
    for tick in 0..total {
        let slot = (tick % ctx.period) / 2;
        if tick % 2 == 0 {
            for contact in &ctx.contacts {
                if !contact.slots.contains(&slot) { continue; }
                let a = id_pos[port_ids[contact.a]];
                let b = id_pos[port_ids[contact.b]];
                let d = Coord::new(b.x - a.x, b.y - a.y, b.z - a.z);
                let holds = match contact.relation {
                    ContactRelation::Same => d == Coord::new(0, 0, 0),
                    ContactRelation::Adjacent => d.x.abs() + d.y.abs() + d.z.abs() == 1,
                    ContactRelation::Offset => d == contact.offset.unwrap(),
                };
                if holds != contact.required {
                    return Err(format!("tick {tick}: contact {} expected {}, actual offset ({},{},{})", contact.name,
                        if contact.required { "required relation" } else { "forbidden relation" }, d.x, d.y, d.z));
                }
            }
        }
        let moves: &[PrescribedMove] = ctx.schedule.get(&tick).map_or(&[], std::vec::Vec::as_slice);
        let mut trace: TickTrace = session.new_trace();
        let report = session.tick_traced(moves, order, &mut trace, tick).map_err(|e| format!("tick {tick}: simulation error: {e}"))?;
        if order == PrescribedOrder::Interleaved {
            let realized_order = trace.steps.iter().map(|step| {
                format!("{}:{}:chunk={:?}:piston={:?}:input={:?}", step.info.stage,
                    step.info.action.unwrap_or(""), step.info.active_chunk,
                    step.info.active_piston, step.info.active_input)
            }).collect::<Vec<_>>().join(",");
            prog.last_replay = Some(format!("tick={tick}, schedule_seed={:?}, action_order=[{}]",
                report.schedule_seed, realized_order));
        }
        for a in &report.actions {
            if let PrescribedOutcome::Failed(r) = &a.outcome {
                return Err(format!("tick {tick}: prescribed move at ({},{},{}) failed: {:?}", a.input.x, a.input.y, a.input.z, r));
            }
        }
        if report.natural.extension_failures > 0 {
            return Err(format!("tick {tick}: extension failure"));
        }
        if trace.steps.is_empty() {
            return Err(format!("tick {tick}: no steps"));
        }
        let mut moved = vec![false; ctx.ports.len()];
        let mut observed_provenance: Vec<Option<Provenance>> = vec![None; ctx.ports.len()];
        let mut moving_dest: HashSet<Coord> = HashSet::new();
        for step in &trace.steps {
            let action = step.info.action;
            if let Some(mv) = &step.info.movement {
                if action != Some("settle prescribed move") {
                    if let Some((pos, reason)) = mv.failure {
                        return Err(format!("tick {tick}: movement failed ({}) at ({},{},{}) action {:?}", reason, pos.x, pos.y, pos.z, action));
                    }
                    if mv.sources.len() != mv.destinations.len() {
                        return Err(format!("tick {tick}: unequal source/destination counts"));
                    }
                    let mapping: HashMap<Coord, Coord> = mv.sources.iter().copied().zip(mv.destinations.iter().copied()).collect();
                    if mapping.len() != mv.sources.len() {
                        return Err(format!("tick {tick}: repeated movement source"));
                    }
                    if matches!(action, Some("extend" | "retract" | "prescribed move")) {
                        let load = mv.sources.len() as u64;
                        if load > st.max_load {
                            st.max_load = load;
                            st.count_max = 0;
                            st.hot.clear();
                        }
                        if load == st.max_load {
                            st.count_max += 1;
                            if want_hot {
                                for s in &mv.sources {
                                    if let Some(&id) = at.get(s) {
                                        st.hot.push(origins[id]);
                                    }
                                }
                            }
                        }
                        st.sum += load;
                        st.excess += load.saturating_sub(ctx.target);
                        if action != Some("prescribed move") {
                            if load > st.end_max {
                                st.end_max = load;
                                st.end_count = 0;
                                st.end_hot.clear();
                            }
                            if load == st.end_max {
                                st.end_count += 1;
                                if want_hot {
                                    for s in &mv.sources {
                                        if let Some(&id) = at.get(s) {
                                            st.end_hot.push(origins[id]);
                                        }
                                    }
                                }
                            }
                            st.end_sum += load;
                            st.end_excess += load.saturating_sub(ctx.target);
                        }
                        let mut this: Vec<(usize, Coord, Coord)> = vec![];
                        for s in &mv.sources {
                            if let Some(&id) = at.get(s) {
                                this.push((id, *s, mapping[s]));
                            }
                        }
                        for &(id, _, _) in &this {
                            if let Some(pis) = port_of_id.get(&id) {
                                if moved[pis[0]] {
                                    return Err(format!("tick {tick}: tagged identity of port {} moved more than once", ctx.ports[pis[0]].name));
                                }
                            }
                        }
                        for &(_, old, _) in &this {
                            at.remove(&old);
                        }
                        for &(id, _, new) in &this {
                            if at.insert(new, id).is_some() {
                                return Err(format!("tick {tick}: two permanent identities occupy ({},{},{})", new.x, new.y, new.z));
                            }
                            id_pos[id] = new;
                        }
                        for &(id, _, _) in &this {
                            let Some(pis) = port_of_id.get(&id) else { continue };
                            for &pi in pis {
                            moved[pi] = true;
                            observed_provenance[pi] = Some(if action == Some("prescribed move") { Provenance::Supplied } else { Provenance::Internal });
                            let port = &ctx.ports[pi];
                            if port.input {
                                let o = &mut st.input_loads[pi][slot];
                                *o = Some(o.map_or(load, |x| x.max(load)));
                                if let Some(b) = port.baseline.as_ref().and_then(|b| b[slot]) {
                                    let allowed = b + port.spare.as_ref().and_then(|s| s[slot]).unwrap_or(0);
                                    if load > allowed {
                                        return Err(format!("tick {tick}: input {} load budget exceeded; moved {load}, baseline {b} + spare {} = {allowed}", port.name, allowed - b));
                                    }
                                }
                            }
                            }
                        }
                        if action == Some("prescribed move") {
                            let inp = step.info.active_input;
                            let Some(&(_, _, limit)) = ctx.events.iter().find(|e| e.0 == tick && Some(e.1) == inp) else {
                                return Err(format!("tick {tick}: undeclared prescribed move"));
                            };
                            let inp = inp.unwrap();
                            if !mapping.contains_key(&inp) || load > limit {
                                return Err(format!("tick {tick}: prescribed movement omitted input or exceeded max_load {limit}"));
                            }
                            if mapping.iter().any(|(s, d)| *d != shift(*s, 1)) {
                                return Err(format!("tick {tick}: prescribed movement is not a +X translation"));
                            }
                            let closure: Vec<Coord> = mv.sources.iter().chain(mv.destinations.iter()).copied().collect();
                            if closure.iter().any(|c| moving_dest.contains(c)) {
                                return Err(format!("tick {tick}: prescribed closures overlap prior moving destinations"));
                            }
                            moving_dest.extend(mv.destinations.iter().copied());
                            st.presc_max = st.presc_max.max(load);
                        }
                    }
                }
            }
            for ch in &step.changes {
                match ch.cell {
                    Some(c) => {
                        cur.insert(ch.pos, c);
                    }
                    None => {
                        cur.remove(&ch.pos);
                    }
                }
            }
            owners_now.clear();
            owners_now.extend(step.owners.iter().copied());
            for (id, pos) in id_pos.iter().enumerate() {
                match cur.get(pos) {
                    None => return Err(format!("tick {tick}: permanent identity {id} deleted at ({},{},{})", pos.x, pos.y, pos.z)),
                    Some(c) if c & 15 != kinds[id] => return Err(format!("tick {tick}: permanent identity {id} replaced at ({},{},{})", pos.x, pos.y, pos.z)),
                    _ => {}
                }
            }
            for ch in &step.changes {
                if let Some(c) = ch.cell {
                    if c & 15 != ARM && !at.contains_key(&ch.pos) {
                        return Err(format!("tick {tick}: new or replacement permanent block at ({},{},{})", ch.pos.x, ch.pos.y, ch.pos.z));
                    }
                }
            }
        }
        // port words (graded: count satisfied ports before reporting the first mismatch)
        let mut port_err: Option<String> = None;
        for (pi, port) in ctx.ports.iter().enumerate() {
            let should = tick % 2 == 0 && port.word[slot];
            let mut ok = true;
            if moved[pi] != should {
                ok = false;
                port_err.get_or_insert_with(|| format!("tick {tick}: port {} expected {}, actual {}", port.name, if should { "move +X" } else { "wait" }, if moved[pi] { "moved" } else { "did not move" }));
            }
            if tick % 2 == 0 {
                if let Some(expected) = port.provenance.as_ref().and_then(|p| p[slot]) {
                    if observed_provenance[pi] != Some(expected) {
                        ok = false;
                        let label = |v| match v { Provenance::Internal => "internal", Provenance::Supplied => "supplied" };
                        port_err.get_or_insert_with(|| format!("tick {tick}: port {} expected provenance {}, observed {}", port.name, label(expected), observed_provenance[pi].map_or("none", label)));
                    }
                }
            }
            let id = port_ids[pi];
            let o = origins[id];
            let (cyc, rem) = (tick / ctx.period, tick % ctx.period);
            let n = cyc * port.prefix[slots] + port.prefix[rem / 2 + 1];
            let expect = Coord::new(o.x + n as i64, o.y, o.z);
            if id_pos[id] != expect {
                ok = false;
                port_err.get_or_insert_with(|| format!("tick {tick}: port {} expected position ({},{},{}), actual ({},{},{})", port.name, expect.x, expect.y, expect.z, id_pos[id].x, id_pos[id].y, id_pos[id].z));
            }
            let moving = cur.get(&id_pos[id]).is_some_and(|c| c & 16 != 0);
            if moving != should {
                ok = false;
                port_err.get_or_insert_with(|| format!("tick {tick}: port {} expected moving={should}, actual moving={moving}", port.name));
            }
            prog.checks_ok += usize::from(ok);
        }
        if let Some(e) = port_err {
            return Err(e);
        }
        // boundary
        if (tick + 1) % ctx.period == 0 {
            if session.has_pending_moves() {
                return Err(format!("tick {tick}: prescribed move remains pending at period boundary"));
            }
            let k = ((tick + 1) / ctx.period) as i64;
            let dx = ctx.advance * k;
            if ctx.advance_mode {
                for (id, p) in id_pos.iter().enumerate() {
                    if *p != shift(origins[id], dx) {
                        return Err(format!("tick {tick}: permanent identity {id} at ({},{},{}) is not its origin advanced by {dx} at cycle {k} boundary", p.x, p.y, p.z));
                    }
                }
            } else if !ctx.bounded {
                if cur.len() != cells.len() || !cells.iter().all(|(p, c)| cur.get(&shift(*p, dx)) == Some(c)) {
                    return Err(format!("tick {tick}: recurrence mismatch at cycle {k} boundary"));
                }
                let exp: Vec<(Coord, Coord)> = init_owners.iter().map(|&(o, m)| (shift(o, dx), shift(m, dx))).collect();
                if owners_now != exp {
                    return Err(format!("tick {tick}: piston owner recurrence mismatch at cycle {k} boundary"));
                }
            } else if let Some((lo, hi)) = ctx.envelope {
                let (lo, hi) = (shift(lo, dx), shift(hi, dx));
                for (id, p) in id_pos.iter().enumerate() {
                    if p.x < lo.x || p.y < lo.y || p.z < lo.z || p.x > hi.x || p.y > hi.y || p.z > hi.z {
                        return Err(format!("tick {tick}: permanent identity {id} at ({},{},{}) outside translated envelope", p.x, p.y, p.z));
                    }
                }
            }
        }
        prog.ticks_ok = tick + 1;
    }
    Ok(st)
}

#[derive(Clone)]
struct Eval {
    excess: u64,
    max_load: u64,
    all_max: u64,
    count_max: u64,
    presc_max: u64,
    sum: u64,
    blocks: usize,
    input_loads: Vec<Vec<Option<u64>>>,
    hot: Vec<Coord>,
}
impl Eval {
    fn score(&self) -> (u64, u64, u64, usize, u64) {
        (self.excess, self.max_load, self.count_max, self.blocks, self.sum)
    }
}

fn permanent_blocks(cells: &Cells) -> usize {
    cells.values().filter(|&&c| c & 15 != ARM).count()
}

struct EvalFail {
    msg: String,
    ticks: usize,
    checks: usize,
}
impl std::fmt::Display for EvalFail {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}", self.msg)
    }
}
fn totals(ctx: &Ctx) -> (usize, usize) {
    let t = ctx.orders.len() * ctx.period * ctx.cycles;
    (t, t * ctx.ports.len())
}

fn evaluate(ctx: &Ctx, cells: &Cells, sample: Sample, want_hot: bool) -> Result<Eval, EvalFail> {
    let mut runs = vec![];
    let (mut ticks, mut checks) = (0usize, 0usize);
    for &o in &ctx.orders {
        let mut prog = Progress::default();
        match run_order(ctx, cells, o, sample, want_hot, &mut prog) {
            Ok(r) => {
                ticks += prog.ticks_ok;
                checks += prog.checks_ok;
                runs.push(r);
            }
            Err(e) => {
                let replay = if o == PrescribedOrder::Interleaved {
                    prog.last_replay.as_ref().map(|value| format!(" replay({value})")).unwrap_or_default()
                } else { String::new() };
                return Err(EvalFail { msg: format!("sample(rng={}, phase_x={}, phase_z={}) [{}] {e}{replay}",
                    sample.rng, sample.px, sample.pz, order_name(o)),
                    ticks: ticks + prog.ticks_ok, checks: checks + prog.checks_ok });
            }
        }
    }
    let all_max = runs.iter().map(|r| r.max_load).max().unwrap_or(0);
    if ctx.rank_end {
        for r in &mut runs {
            r.max_load = r.end_max;
            r.count_max = r.end_count;
            r.sum = r.end_sum;
            r.excess = r.end_excess;
            r.hot = std::mem::take(&mut r.end_hot);
        }
    }
    let max_load = runs.iter().map(|r| r.max_load).max().unwrap_or(0);
    let mut ev = Eval {
        all_max,
        excess: runs.iter().map(|r| r.excess).sum(),
        max_load,
        count_max: 0,
        presc_max: 0,
        sum: 0,
        blocks: permanent_blocks(cells),
        input_loads: ctx.ports.iter().map(|p| if p.input { vec![None; ctx.period / 2] } else { vec![] }).collect(),
        hot: vec![],
    };
    for r in &runs {
        if r.max_load == max_load {
            ev.count_max += r.count_max;
            ev.hot.extend(r.hot.iter().copied());
        }
        ev.presc_max = ev.presc_max.max(r.presc_max);
        ev.sum += r.sum;
        for (pi, v) in r.input_loads.iter().enumerate() {
            for (s, x) in v.iter().enumerate() {
                if let Some(x) = x {
                    let o = &mut ev.input_loads[pi][s];
                    *o = Some(o.map_or(*x, |y| y.max(*x)));
                }
            }
        }
    }
    ev.hot.sort();
    ev.hot.dedup();
    Ok(ev)
}

// ---------------------------------------------------------------- mutation
struct MutCtx {
    immutable: BTreeSet<Coord>,
    lo: Coord,
    hi: Coord,
    pistons: bool,
    owner_members: BTreeSet<Coord>,
}
fn glue_kind(cell: u16) -> Option<Kind> {
    Block::from_cell(cell).ok().map(fastflyer::Block::kind).filter(|k| matches!(k, Kind::Slime | Kind::Honey))
}
fn kind_of(cell: u16) -> Option<Kind> {
    Block::from_cell(cell).ok().map(fastflyer::Block::kind)
}
fn in_box(m: &MutCtx, q: Coord) -> bool {
    q.x >= m.lo.x && q.y >= m.lo.y && q.z >= m.lo.z && q.x <= m.hi.x && q.y <= m.hi.y && q.z <= m.hi.z
}
fn nbr(p: Coord, d: (i64, i64, i64)) -> Coord {
    Coord::new(p.x + d.0, p.y + d.1, p.z + d.2)
}
fn piston_dir(cell: u16) -> usize {
    ((cell >> 5) & 7) as usize
}
fn piston_state(cell: u16) -> u16 {
    (cell >> 10) & 3
}
// The arm cell of an extended piston (state 2), if consistent.
fn arm_of(c: &Cells, p: Coord, cell: u16) -> Option<Coord> {
    if piston_state(cell) != 2 || piston_dir(cell) > 5 {
        return None;
    }
    let a = nbr(p, DIRS[piston_dir(cell)]);
    c.get(&a).filter(|&&x| x & 15 == ARM).map(|_| a)
}
fn free(m: &MutCtx, c: &Cells, q: Coord) -> bool {
    !c.contains_key(&q) && in_box(m, q)
}
fn untouchable(m: &MutCtx, p: Coord) -> bool {
    m.immutable.contains(&p) || m.owner_members.contains(&p)
}
fn mutable(m: &MutCtx, c: &Cells, p: Coord, cell: u16) -> bool {
    if untouchable(m, p) {
        return false;
    }
    match kind_of(cell) {
        Some(Kind::Slime | Kind::Honey | Kind::RedstoneBlock | Kind::Rod | Kind::Observer) => true,
        Some(Kind::Piston) => {
            if !m.pistons || cell & 16 != 0 {
                return false;
            }
            match piston_state(cell) {
                0 => true,
                2 => arm_of(c, p, cell).is_some_and(|a| !untouchable(m, a)),
                _ => false,
            }
        }
        _ => false,
    }
}
// Flyer::save translates the machine so its minimum Y is 0 and its minimum X/Z chunk is 0, which would
// invalidate the absolute coordinates of the contract. Reject candidates whose canonical shift differs from the seed.
fn canon_key(c: &Cells) -> (i64, i64, i64) {
    let (mut x, mut y, mut z) = (i64::MAX, i64::MAX, i64::MAX);
    for k in c.keys() {
        x = x.min(k.x);
        y = y.min(k.y);
        z = z.min(k.z);
    }
    (x.div_euclid(16), y, z.div_euclid(16))
}
fn rand_in_box(m: &MutCtx, r: &mut Rng) -> Coord {
    Coord::new(
        m.lo.x + r.range((m.hi.x - m.lo.x + 1) as usize) as i64,
        m.lo.y + r.range((m.hi.y - m.lo.y + 1) as usize) as i64,
        m.lo.z + r.range((m.hi.z - m.lo.z + 1) as usize) as i64,
    )
}
// One structural edit. Piston edits keep the arm of an extended piston consistent; new pistons are retracted and unpowered.
fn mutate_once(c: &mut Cells, r: &mut Rng, hot: &[Coord], m: &MutCtx) {
    let keys: Vec<Coord> = c.keys().copied().collect();
    if keys.is_empty() {
        return;
    }
    let op = r.range(100);
    let p = if !hot.is_empty() && r.chance(0.7) { hot[r.range(hot.len())] } else { keys[r.range(keys.len())] };
    let Some(&cell) = c.get(&p) else { return };
    let d = DIRS[r.range(6)];
    let q = nbr(p, d);
    let free_q = free(m, c, q);
    let mut_p = mutable(m, c, p, cell);
    let kind = kind_of(cell);
    let is_glue = glue_kind(cell).is_some();
    let is_piston = kind == Some(Kind::Piston);
    match op {
        0..=13 => {
            if mut_p && is_glue {
                c.remove(&p);
            }
        }
        14..=29 => {
            if mut_p && is_glue && free_q {
                c.remove(&p);
                c.insert(q, cell);
            }
        }
        30..=41 => {
            if free_q {
                let k = glue_kind(cell).unwrap_or(if r.range(2) == 0 { Kind::Slime } else { Kind::Honey });
                c.insert(q, Block::plain(k, false).unwrap().cell());
            }
        }
        42..=47 => {
            if mut_p {
                if let Some(k) = glue_kind(cell) {
                    let nk = if k == Kind::Slime { Kind::Honey } else { Kind::Slime };
                    c.insert(p, Block::plain(nk, false).unwrap().cell());
                }
            }
        }
        48..=54 => {
            if mut_p && matches!(kind, Some(Kind::RedstoneBlock | Kind::Rod | Kind::Observer)) && free_q {
                c.remove(&p);
                c.insert(q, cell);
            }
        }
        55..=58 => {
            if mut_p {
                if let Ok(b) = Block::from_cell(cell) {
                    let nd = r.range(6) as u8;
                    let nb = match b.kind() {
                        Kind::Rod => Block::rod(nd, false).ok(),
                        Kind::Observer => Block::observer(nd, b.powered(), false).ok(),
                        _ => None,
                    };
                    if let Some(nb) = nb {
                        c.insert(p, nb.cell());
                    }
                }
            }
        }
        59..=65 => {
            if mut_p && is_glue {
                let q2 = nbr(q, DIRS[r.range(6)]);
                if free(m, c, q2) && q2 != p {
                    c.remove(&p);
                    c.insert(q2, cell);
                }
            }
        }
        66..=69 => {
            if mut_p && is_glue {
                let t = rand_in_box(m, r);
                if !c.contains_key(&t) {
                    c.remove(&p);
                    c.insert(t, cell);
                }
            }
        }
        70..=77 => {
            // move a piston (with its arm when extended)
            if mut_p && is_piston {
                let arm = arm_of(c, p, cell);
                c.remove(&p);
                if let Some(a) = arm {
                    c.remove(&a);
                }
                let qa = arm.map(|a| nbr(a, d));
                let ok = free(m, c, q) && qa.is_none_or(|qa| free(m, c, qa) && qa != q);
                if ok {
                    c.insert(q, cell);
                    if let Some(qa) = qa {
                        c.insert(qa, ARM);
                    }
                } else {
                    c.insert(p, cell);
                    if let Some(a) = arm {
                        c.insert(a, ARM);
                    }
                }
            }
        }
        78..=81 => {
            // change piston facing
            if mut_p && is_piston {
                let nd = r.range(6);
                if nd != piston_dir(cell) {
                    let new_cell = (cell & !(7 << 5)) | ((nd as u16) << 5);
                    match arm_of(c, p, cell) {
                        None if piston_state(cell) == 0 => {
                            c.insert(p, new_cell);
                        }
                        Some(a) => {
                            let na = nbr(p, DIRS[nd]);
                            c.remove(&a);
                            if free(m, c, na) {
                                c.insert(na, ARM);
                                c.insert(p, new_cell);
                            } else {
                                c.insert(a, ARM);
                            }
                        }
                        _ => {}
                    }
                }
            }
        }
        82..=85 => {
            if mut_p && is_piston {
                c.insert(p, cell ^ 0x100);
            }
        }
        86..=90 => {
            // add a retracted, unpowered piston next to p
            if m.pistons && free_q {
                let b = Block::piston(r.range(6) as u8, r.range(2) == 0, false, 0, false).unwrap();
                c.insert(q, b.cell());
            }
        }
        91..=94 => {
            if mut_p && is_piston {
                if let Some(a) = arm_of(c, p, cell) {
                    c.remove(&a);
                }
                c.remove(&p);
            }
        }
        95..=97 => {
            if free_q {
                c.insert(q, Block::plain(Kind::RedstoneBlock, false).unwrap().cell());
            }
        }
        _ => {
            if mut_p && matches!(kind, Some(Kind::RedstoneBlock | Kind::Rod | Kind::Observer)) {
                c.remove(&p);
            }
        }
    }
}
fn mutate(c: &mut Cells, r: &mut Rng, hot: &[Coord], m: &MutCtx) {
    let n = match r.range(10) {
        0..=3 => 1,
        4..=6 => 2,
        7..=8 => 3,
        _ => 4,
    };
    for _ in 0..n {
        mutate_once(c, r, hot, m);
    }
}

// ---------------------------------------------------------------- pareto
struct Member {
    key: (u64, u64, usize), // (max load, max prescribed-input load, blocks)
    cells: Cells,
    ev: Eval,
}
#[derive(Default)]
struct Pareto {
    members: Vec<Member>,
    best: Option<((u64, u64, u64, usize, u64), Cells, Eval)>,
}
impl Pareto {
    // returns true if inserted
    fn offer(&mut self, cells: &Cells, ev: &Eval) -> bool {
        if self.best.as_ref().is_none_or(|b| ev.score() < b.0) {
            self.best = Some((ev.score(), cells.clone(), ev.clone()));
        }
        let key = (ev.max_load, ev.presc_max, ev.blocks);
        let le = |a: &(u64, u64, usize), b: &(u64, u64, usize)| a.0 <= b.0 && a.1 <= b.1 && a.2 <= b.2;
        for m in &self.members {
            if le(&m.key, &key) {
                // existing dominates or equals; keep the one with better tie-break score
                if m.key == key && (ev.count_max, ev.sum) < (m.ev.count_max, m.ev.sum) {
                    break;
                }
                return false;
            }
        }
        self.members.retain(|m| !le(&key, &m.key));
        self.members.push(Member { key, cells: cells.clone(), ev: ev.clone() });
        self.members.sort_by_key(|m| m.key);
        true
    }
}

// Encoded limit of saved flyers: the file's original limit, raised only if the measured max load needs it.
fn save_limit(ctx: &Ctx, max_load: u64) -> u64 {
    ctx.file_limit.max(max_load)
}
fn save_flyer(ctx: &Ctx, cells: &Cells, path: &Path, limit: u64) -> Result<(), String> {
    let f = build_with(ctx, cells, Sample { rng: ctx.rng, px: ctx.px, pz: ctx.pz }, limit).ok_or("cannot build flyer for save")?;
    f.save(path).map_err(|e| format!("save {}: {e}", path.display()))
}

fn input_loads_json(ctx: &Ctx, il: &[Vec<Option<u64>>]) -> String {
    let parts: Vec<String> = ctx
        .ports
        .iter()
        .enumerate()
        .filter(|(_, p)| p.input)
        .map(|(i, p)| {
            let v: Vec<String> = il[i].iter().map(|x| x.map_or("null".to_string(), |x| x.to_string())).collect();
            format!("{}:[{}]", jstr(&p.name), v.join(","))
        })
        .collect();
    format!("{{{}}}", parts.join(","))
}

fn samples_list() -> Vec<Sample> {
    let mut v = vec![];
    for rng in [0u64, 1, 2, 5, 42] {
        for px in [0u8, 7, 8, 15] {
            for pz in [0u8, 7, 8, 15] {
                v.push(Sample { rng, px, pz });
            }
        }
    }
    v
}

fn cell_desc(c: u16) -> String {
    match Block::from_cell(c) {
        Ok(b) => match b.kind() {
            Kind::Piston => format!("Piston(dir{}{} state{})", b.direction(), if b.sticky() { " sticky" } else { "" }, b.state()),
            Kind::Rod | Kind::Observer => format!("{:?}(dir{})", b.kind(), b.direction()),
            k => format!("{k:?}"),
        },
        Err(_) => format!("cell{c}"),
    }
}
fn diff_cells(seed: &Cells, cand: &Cells) -> Vec<String> {
    let mut keys: BTreeSet<Coord> = seed.keys().copied().collect();
    keys.extend(cand.keys().copied());
    let mut out = vec![];
    for k in keys {
        match (seed.get(&k), cand.get(&k)) {
            (Some(a), Some(b)) if a == b => {}
            (Some(a), Some(b)) => out.push(format!("~ ({},{},{}) {} -> {}", k.x, k.y, k.z, cell_desc(*a), cell_desc(*b))),
            (Some(a), None) => out.push(format!("- ({},{},{}) {}", k.x, k.y, k.z, cell_desc(*a))),
            (None, Some(b)) => out.push(format!("+ ({},{},{}) {}", k.x, k.y, k.z, cell_desc(*b))),
            _ => {}
        }
    }
    out
}

fn write_outputs(ctx: &Ctx, out_dir: &Path, par: &Pareto, extra: &str) -> Result<(), String> {
    if let Ok(rd) = fs::read_dir(out_dir) {
        for e in rd.flatten() {
            let n = e.file_name().to_string_lossy().to_string();
            if n.starts_with("pareto_") && std::path::Path::new(&n)
                .extension()
                .is_some_and(|ext| ext.eq_ignore_ascii_case("flyer")) {
                let _ = fs::remove_file(e.path());
            }
        }
    }
    let mut entries = vec![];
    for m in &par.members {
        let name = format!("pareto_{}_{}_{}.flyer", m.key.0, m.key.1, m.key.2);
        save_flyer(ctx, &m.cells, &out_dir.join(&name), save_limit(ctx, m.ev.all_max))?;
        entries.push(format!(
            "{{\"file\":{},\"max_load\":{},\"all_max_load\":{},\"count_at_max\":{},\"max_prescribed_input_load\":{},\"blocks\":{},\"sum_load\":{},\"input_loads\":{}}}",
            jstr(&name), m.ev.max_load, m.ev.all_max, m.ev.count_max, m.ev.presc_max, m.ev.blocks, m.ev.sum, input_loads_json(ctx, &m.ev.input_loads)
        ));
    }
    let mut best_json = String::from("null");
    if let Some((sc, cells, ev)) = &par.best {
        save_flyer(ctx, cells, &out_dir.join("best.flyer"), save_limit(ctx, ev.all_max))?;
        best_json = format!(
            "{{\"file\":\"best.flyer\",\"score\":[{},{},{},{},{}],\"excess\":{},\"max_load\":{},\"all_max_load\":{},\"count_at_max\":{},\"max_prescribed_input_load\":{},\"blocks\":{},\"input_loads\":{},\"diff_vs_seed\":[{}]}}",
            sc.0, sc.1, sc.2, sc.3, sc.4, ev.excess, ev.max_load, ev.all_max, ev.count_max, ev.presc_max, ev.blocks, input_loads_json(ctx, &ev.input_loads),
            diff_cells(&ctx.base_cells, cells).iter().map(|d| jstr(d)).collect::<Vec<_>>().join(",")
        );
    }
    let text = format!("{{{},\"best\":{},\"pareto\":[{}]}}\n", extra, best_json, entries.join(",\n"));
    fs::write(out_dir.join("summary.json"), text).map_err(|e| e.to_string())
}

// ---------------------------------------------------------------- main
fn rec_name(ctx: &Ctx) -> &'static str {
    if ctx.advance_mode {
        "advance"
    } else if ctx.bounded {
        "bounded"
    } else {
        "exact"
    }
}

// Re-derive the prescribed schedule for N periods by replicating the first period, shifted by the advance per cycle.
fn set_cycles(ctx: &mut Ctx, n: usize) -> Result<(), String> {
    let first: Vec<(usize, Coord, u64)> = ctx.events.iter().copied().filter(|e| e.0 < ctx.period).collect();
    if first.is_empty() {
        return Err("no prescribed events in the first period".into());
    }
    ctx.cycles = n;
    ctx.events.clear();
    ctx.schedule.clear();
    for j in 0..n {
        for &(t, c, l) in &first {
            let tick = t + j * ctx.period;
            let c = shift(c, ctx.advance * j as i64);
            if tick + 1 >= ctx.period * n {
                return Err("prescribed event cannot settle within the cycles".into());
            }
            ctx.events.push((tick, c, l));
            ctx.schedule.entry(tick).or_default().push(PrescribedMove { input: c, max_load: l });
        }
    }
    Ok(())
}

fn main() {
    if let Err(e) = run() {
        eprintln!("error: {e}");
        std::process::exit(2);
    }
}

fn run() -> Result<(), String> {
    let a: Vec<String> = env::args().skip(1).collect();
    let usage = "usage: contract-search CONTRACT.json SECONDS THREADS OUT_DIR [--seed N] [--margin M] [--order before|after|both|interleaved] [--recurrence exact|bounded|advance] [--target T] [--rank endogenous|all] [--freeze-bodies] [--high H] [--cycles N] [--strict] [--no-pistons] [--temp X] [--fail-pen X] [--restart N] [--eval-only] [--samples] [--rng N --phase-x N --phase-z N] [--dump-fails] [--neighborhood]";
    if a.is_empty() {
        return Err(usage.into());
    }
    let mut pos: Vec<&String> = vec![];
    let (mut seed, mut margin) = (1u64, 2i64);
    let mut order = "both".to_string();
    let mut rec: Option<String> = None;
    let (mut eval_only, mut samples, mut dump_fails) = (false, false, false);
    let mut neighborhood = false;
    let (mut target, mut high, mut cycles_o): (Option<u64>, Option<u64>, Option<usize>) = (None, None, None);
    let (mut strict, mut no_pistons) = (false, false);
    let mut rank = "endogenous".to_string();
    let mut freeze_bodies = false;
    let (mut temp0, mut fail_pen, mut restart_n) = (1.0f64, 3.0f64, 3000u64);
    let (mut o_rng, mut o_px, mut o_pz): (Option<u64>, Option<u8>, Option<u8>) = (None, None, None);
    let mut i = 0;
    while i < a.len() {
        let val = |i: usize| a.get(i + 1).cloned().ok_or(format!("missing value for {}", a[i]));
        match a[i].as_str() {
            "--seed" => { seed = val(i)?.parse().map_err(|_| "bad --seed")?; i += 1; }
            "--margin" => { margin = val(i)?.parse().map_err(|_| "bad --margin")?; i += 1; }
            "--order" => { order = val(i)?; i += 1; }
            "--recurrence" => { rec = Some(val(i)?); i += 1; }
            "--rng" => { o_rng = Some(val(i)?.parse().map_err(|_| "bad --rng")?); i += 1; }
            "--phase-x" => { o_px = Some(val(i)?.parse().map_err(|_| "bad --phase-x")?); i += 1; }
            "--phase-z" => { o_pz = Some(val(i)?.parse().map_err(|_| "bad --phase-z")?); i += 1; }
            "--eval-only" => eval_only = true,
            "--samples" => samples = true,
            "--move-pistons" => {}
            "--target" => { target = Some(val(i)?.parse().map_err(|_| "bad --target")?); i += 1; }
            "--high" => { high = Some(val(i)?.parse().map_err(|_| "bad --high")?); i += 1; }
            "--cycles" => { cycles_o = Some(val(i)?.parse().map_err(|_| "bad --cycles")?); i += 1; }
            "--temp" => { temp0 = val(i)?.parse().map_err(|_| "bad --temp")?; i += 1; }
            "--fail-pen" => { fail_pen = val(i)?.parse().map_err(|_| "bad --fail-pen")?; i += 1; }
            "--restart" => { restart_n = val(i)?.parse().map_err(|_| "bad --restart")?; i += 1; }
            "--strict" => strict = true,
            "--rank" => { rank = val(i)?; i += 1; }
            "--no-pistons" => no_pistons = true,
            "--freeze-bodies" => freeze_bodies = true,
            "--dump-fails" => dump_fails = true,
            "--neighborhood" => neighborhood = true,
            s if s.starts_with("--") => return Err(format!("unknown option {s}\n{usage}")),
            _ => pos.push(&a[i]),
        }
        i += 1;
    }
    let contract_path = PathBuf::from(pos.first().ok_or(usage)?.as_str());
    // search defaults to the `advance` recurrence (displacement of every permanent block); eval-only follows the contract
    let rec_eff: Option<String> = rec.clone().or_else(|| if eval_only { None } else { Some("advance".to_string()) });
    let mut ctx = load_ctx(&contract_path, rec_eff.as_deref())?;
    if let Some(t) = target {
        ctx.target = t;
    }
    ctx.rank_end = match rank.as_str() {
        "endogenous" => true,
        "all" => false,
        _ => return Err("--rank must be endogenous or all".into()),
    };
    if let Some(h) = high.or(if eval_only { None } else { Some(24) }) {
        if h > 0 {
            ctx.push_limit = h;
        }
    }
    if let Some(n) = cycles_o {
        set_cycles(&mut ctx, n)?;
    }
    ctx.orders = match order.as_str() {
        "before" => vec![PrescribedOrder::BeforeNatural],
        "after" => vec![PrescribedOrder::AfterNatural],
        "both" => vec![PrescribedOrder::BeforeNatural, PrescribedOrder::AfterNatural],
        "interleaved" => vec![PrescribedOrder::Interleaved],
        _ => return Err("--order must be before, after, both or interleaved".into()),
    };
    if ctx.bounded && ctx.envelope.is_none() {
        // initial bbox of all cells expanded by margin
        let (mut lo, mut hi) = (Coord::new(i64::MAX, i64::MAX, i64::MAX), Coord::new(i64::MIN, i64::MIN, i64::MIN));
        for k in ctx.base_cells.keys() {
            lo = Coord::new(lo.x.min(k.x), lo.y.min(k.y), lo.z.min(k.z));
            hi = Coord::new(hi.x.max(k.x), hi.y.max(k.y), hi.z.max(k.z));
        }
        ctx.envelope = Some((Coord::new(lo.x - margin, lo.y - margin, lo.z - margin), Coord::new(hi.x + margin, hi.y + margin, hi.z + margin)));
    }
    let base = Sample { rng: o_rng.unwrap_or(ctx.rng), px: o_px.unwrap_or(ctx.px), pz: o_pz.unwrap_or(ctx.pz) };
    let ctx = Arc::new(ctx);

    if eval_only {
        let one = |s: Sample| evaluate(&ctx, &ctx.base_cells, s, false);
        if samples {
            let list = samples_list();
            let mut passed = 0;
            let mut first: Option<String> = None;
            let mut worst = 0;
            for s in &list {
                match one(*s) {
                    Ok(e) => { passed += 1; worst = worst.max(e.max_load); }
                    Err(r) => { if first.is_none() { first = Some(format!("rng={} phases=({},{}): {r}", s.rng, s.px, s.pz)); } }
                }
            }
            println!("{{\"name\":{},\"pass\":{},\"samples_passed\":{},\"samples_total\":{},\"max_load\":{},\"first_failure\":{}}}",
                jstr(&ctx.name), passed == list.len(), passed, list.len(), worst, first.map_or("null".to_string(), |s| jstr(&s)));
            return Ok(());
        }
        match one(base) {
            Ok(e) => println!(
                "{{\"name\":{},\"pass\":true,\"recurrence\":{},\"orders\":[{}],\"rank\":{},\"excess\":{},\"max_load\":{},\"all_max_load\":{},\"count_at_max\":{},\"max_prescribed_input_load\":{},\"blocks\":{},\"sum_load\":{},\"input_loads\":{}}}",
                jstr(&ctx.name),
                jstr(rec_name(&ctx)),
                ctx.orders.iter().map(|o| jstr(order_name(*o))).collect::<Vec<_>>().join(","),
                jstr(if ctx.rank_end { "endogenous" } else { "all" }), e.excess, e.max_load, e.all_max, e.count_max, e.presc_max, e.blocks, e.sum, input_loads_json(&ctx, &e.input_loads)
            ),
            Err(r) => {
                println!("{{\"name\":{},\"pass\":false,\"first_failure\":{}}}", jstr(&ctx.name), jstr(&r.msg));
                std::process::exit(1);
            }
        }
        return Ok(());
    }

    let secs: f64 = pos.get(1).ok_or(usage)?.parse().map_err(|_| "bad SECONDS")?;
    let threads: usize = pos.get(2).ok_or(usage)?.parse().map_err(|_| "bad THREADS")?;
    let threads = threads.clamp(1, 6);
    let out_dir = PathBuf::from(pos.get(3).ok_or(usage)?.as_str());
    fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;

    let seed_eval = evaluate(&ctx, &ctx.base_cells, base, true).map_err(|r| format!("seed candidate fails: {r}"))?;
    println!("seed (target {}, limit {}, recurrence {}) score {:?} presc_max {} input_loads {}", ctx.target, ctx.push_limit, rec_name(&ctx), seed_eval.score(), seed_eval.presc_max, input_loads_json(&ctx, &seed_eval.input_loads));

    // mutation context
    let mut immutable: BTreeSet<Coord> = ctx.ports.iter().map(|p| p.at).collect();
    immutable.extend(ctx.required_cells.iter().map(|(at, _)| *at));
    for &(_, c, _) in &ctx.events {
        if ctx.base_cells.contains_key(&c) {
            immutable.insert(c);
        }
    }
    if freeze_bodies {
        // Freeze the adhesion closure (glue-connected move body) of every port identity, so that load cannot be
        // "improved" by shrinking the bodies the contract is about.
        let mut stack: Vec<Coord> = ctx.ports.iter().map(|p| p.at).collect();
        let mut seen: BTreeSet<Coord> = stack.iter().copied().collect();
        while let Some(c) = stack.pop() {
            let cell = ctx.base_cells[&c];
            let g = glue_kind(cell);
            for d in DIRS {
                let n = nbr(c, d);
                let Some(&nc) = ctx.base_cells.get(&n) else { continue };
                let nk = kind_of(nc);
                if matches!(nk, Some(Kind::PistonArm | Kind::GlazedTerracotta)) || seen.contains(&n) {
                    continue;
                }
                let ng = glue_kind(nc);
                let joins = match (g, ng) {
                    (Some(a), Some(b)) => a == b,
                    (Some(_), None) => true,
                    (None, Some(_)) => true,
                    (None, None) => false,
                };
                if joins {
                    seen.insert(n);
                    stack.push(n);
                }
            }
        }
        immutable.extend(seen);
    }
    let (mut lo, mut hi) = (Coord::new(i64::MAX, i64::MAX, i64::MAX), Coord::new(i64::MIN, i64::MIN, i64::MIN));
    for k in ctx.base_cells.keys() {
        lo = Coord::new(lo.x.min(k.x), lo.y.min(k.y), lo.z.min(k.z));
        hi = Coord::new(hi.x.max(k.x), hi.y.max(k.y), hi.z.max(k.z));
    }
    let mctx = Arc::new(MutCtx {
        immutable,
        lo: Coord::new(lo.x - margin, lo.y - margin, lo.z - margin),
        hi: Coord::new(hi.x + margin, hi.y + margin, hi.z + margin),
        pistons: !no_pistons,
        owner_members: ctx.owners.iter().flat_map(|(o, m)| std::iter::once(*o).chain(m.iter().copied())).collect(),
    });

    if neighborhood {
        // exhaustive single-edit neighbourhood of the seed: add glue anywhere, remove/swap/shift each mutable block
        let base_canon = canon_key(&ctx.base_cells);
        let mut cands: Vec<(String, Cells)> = vec![];
        let c0 = &ctx.base_cells;
        for x in mctx.lo.x..=mctx.hi.x {
            for y in mctx.lo.y..=mctx.hi.y {
                for z in mctx.lo.z..=mctx.hi.z {
                    let q = Coord::new(x, y, z);
                    if c0.contains_key(&q) {
                        continue;
                    }
                    for k in [Kind::Slime, Kind::Honey] {
                        let mut c = c0.clone();
                        c.insert(q, Block::plain(k, false).unwrap().cell());
                        cands.push((format!("add {k:?} at ({x},{y},{z})"), c));
                    }
                }
            }
        }
        for (&p, &cell) in c0 {
            if !mutable(&mctx, c0, p, cell) {
                continue;
            }
            let mut c = c0.clone();
            c.remove(&p);
            cands.push((format!("remove ({},{},{})", p.x, p.y, p.z), c.clone()));
            if let Some(k) = glue_kind(cell) {
                let mut c = c0.clone();
                let nk = if k == Kind::Slime { Kind::Honey } else { Kind::Slime };
                c.insert(p, Block::plain(nk, false).unwrap().cell());
                cands.push((format!("swap ({},{},{})", p.x, p.y, p.z), c));
            }
            for d in DIRS {
                let q = nbr(p, d);
                if !c0.contains_key(&q) && in_box(&mctx, q) {
                    let mut c = c.clone();
                    c.insert(q, cell);
                    cands.push((format!("move ({},{},{}) -> ({},{},{})", p.x, p.y, p.z, q.x, q.y, q.z), c));
                }
            }
        }
        let (mut tried, mut passed) = (0, 0);
        let mut par = Pareto::default();
        par.offer(&ctx.base_cells, &seed_eval);
        let mut rhist: BTreeMap<String, u64> = BTreeMap::new();
        for (desc, c) in &cands {
            if canon_key(c) != base_canon {
                continue;
            }
            tried += 1;
            match evaluate(&ctx, c, base, false) {
                Ok(ev) => {
                    passed += 1;
                    println!("  PASS {desc}: score {:?} presc_max {}", ev.score(), ev.presc_max);
                    par.offer(c, &ev);
                    if passed <= 5 {
                        let pd = out_dir.join("passes");
                        fs::create_dir_all(&pd).map_err(|e| e.to_string())?;
                        save_flyer(&ctx, c, &pd.join(format!("pass_{passed}.flyer")), save_limit(&ctx, ev.all_max))?;
                    }
                }
                Err(e) => {
                    let key: String = e.msg.chars().filter(|c| !c.is_ascii_digit() && *c != '-' && *c != '(' && *c != ')' && *c != ',').take(60).collect();
                    *rhist.entry(key).or_default() += 1;
                }
            }
        }
        println!("neighbourhood: {tried} single edits tried, {passed} pass");
        for (k, v) in &rhist {
            println!("  fail {v:>6}  {k}");
        }
        write_outputs(&ctx, &out_dir, &par, &format!("\"neighbourhood_tried\":{tried},\"neighbourhood_passed\":{passed}"))?;
        return Ok(());
    }

    let pareto = Arc::new(Mutex::new(Pareto::default()));
    pareto.lock().unwrap().offer(&ctx.base_cells, &seed_eval);
    let evals = Arc::new(AtomicU64::new(0));
    let passes = Arc::new(AtomicU64::new(0));
    let hist: Arc<Mutex<BTreeMap<String, u64>>> = Arc::new(Mutex::new(BTreeMap::new()));
    let examples: Arc<Mutex<BTreeMap<String, Cells>>> = Arc::new(Mutex::new(BTreeMap::new()));
    let start = Instant::now();
    let deadline = start + Duration::from_secs_f64(secs);
    let (tot_ticks, tot_checks) = totals(&ctx);
    let pass_cost = |ev: &Eval| -> f64 {
        ev.excess as f64 * 2.0 + ev.max_load as f64 * 0.5 + ev.count_max.min(60) as f64 * 0.05 + ev.blocks as f64 * 0.05 + ev.sum as f64 * 0.0005
    };
    let mut hs = vec![];
    for th in 0..threads {
        let (ctx, mctx, pareto, evals, passes, hist, examples) = (ctx.clone(), mctx.clone(), pareto.clone(), evals.clone(), passes.clone(), hist.clone(), examples.clone());
        let mut local_hist: BTreeMap<String, u64> = BTreeMap::new();
        let seed_eval = seed_eval.clone();
        let base_canon = canon_key(&ctx.base_cells);
        let out_dir_t = out_dir.clone();
        hs.push(std::thread::spawn(move || {
            let mut r = Rng(0x9E37_79B9_7F4A_7C15_u64 ^ ((seed.wrapping_mul(0x2545_F491_4F6C_DD1D)) ^ (th as u64 + 1).wrapping_mul(0xD1B5_4A32_D192_ED03)));
            for _ in 0..10 {
                r.next();
            }
            let tmp = temp0 * (1.0 + 0.5 * th as f64);
            let mut cur = ctx.base_cells.clone();
            let mut cur_cost = pass_cost(&seed_eval);
            let mut cur_hot = seed_eval.hot.clone();
            let mut best = (seed_eval.score(), cur.clone(), seed_eval.clone());
            let mut best_cost = cur_cost;
            let mut since = 0u64;
            let mut last_write = Instant::now();
            while Instant::now() < deadline {
                let mut cand = cur.clone();
                mutate(&mut cand, &mut r, &cur_hot, &mctx);
                if cand == cur || canon_key(&cand) != base_canon {
                    continue;
                }
                evals.fetch_add(1, Ordering::Relaxed);
                since += 1;
                let (cost, ev_opt) = match evaluate(&ctx, &cand, base, true) {
                    Ok(ev) => {
                        passes.fetch_add(1, Ordering::Relaxed);
                        pareto.lock().unwrap().offer(&cand, &ev);
                        (pass_cost(&ev), Some(ev))
                    }
                    Err(e) => {
                        let key: String = e.msg.chars().filter(|c| !c.is_ascii_digit() && *c != '-' && *c != '(' && *c != ')' && *c != ',').take(60).collect();
                        if dump_fails && !local_hist.contains_key(&key) {
                            examples.lock().unwrap().entry(key.clone()).or_insert_with(|| cand.clone());
                        }
                        *local_hist.entry(key).or_default() += 1;
                        let miss_t = tot_ticks.saturating_sub(e.ticks) as f64;
                        let miss_c = tot_checks.saturating_sub(e.checks) as f64;
                        (best_cost + fail_pen + 0.12 * miss_t + 0.03 * miss_c, None)
                    }
                };
                if strict && ev_opt.is_none() {
                    continue;
                }
                let accept = cost <= cur_cost || (!strict && r.chance(((cur_cost - cost) / tmp).exp()));
                if accept {
                    cur = cand;
                    cur_cost = cost;
                    if let Some(ev) = ev_opt {
                        cur_hot.clone_from(&ev.hot);
                        if ev.score() < best.0 {
                            println!("thread {th} new best score {:?} presc_max {} after {} evals", ev.score(), ev.presc_max, evals.load(Ordering::Relaxed));
                            best_cost = pass_cost(&ev);
                            best = (ev.score(), cur.clone(), ev);
                            since = 0;
                        }
                    }
                }
                if since >= restart_n {
                    cur = best.1.clone();
                    cur_cost = best_cost;
                    cur_hot.clone_from(&best.2.hot);
                    since = 0;
                }
                if th == 0 && last_write.elapsed() > Duration::from_secs(30) {
                    last_write = Instant::now();
                    let par = pareto.lock().unwrap();
                    let _ = write_outputs(&ctx, &out_dir_t, &par, "\"interim\":true");
                }
            }
            let mut h = hist.lock().unwrap();
            for (k, v) in local_hist {
                *h.entry(k).or_default() += v;
            }
        }));
    }
    for h in hs {
        h.join().map_err(|_| "worker panicked")?;
    }
    let elapsed = start.elapsed().as_secs_f64();
    let n_eval = evals.load(Ordering::Relaxed);
    let par = pareto.lock().unwrap();
    // verify Pareto members and the best on the 80-sample sweep (in-process, same recurrence mode)
    let list = samples_list();
    let mut ver = vec![];
    for m in &par.members {
        ver.push(list.iter().filter(|s| evaluate(&ctx, &m.cells, **s, false).is_ok()).count());
    }
    let best_ver = par.best.as_ref().map_or(0, |b| list.iter().filter(|s| evaluate(&ctx, &b.1, **s, false).is_ok()).count());
    let extra = format!(
        "\"contract\":{},\"seconds\":{:.2},\"threads\":{},\"seed\":{},\"orders\":[{}],\"recurrence\":{},\"target\":{},\"search_limit\":{},\"file_limit\":{},\"margin\":{},\"evaluations\":{},\"passing_evaluations\":{},\"evals_per_sec\":{:.1},\"seed_score\":{{\"excess\":{},\"max_load\":{},\"count_at_max\":{},\"blocks\":{},\"sum_load\":{},\"max_prescribed_input_load\":{}}},\"inprocess_80_sample_pass\":[{}],\"best_inprocess_80_sample_pass\":{}",
        jstr(&ctx.name), elapsed, threads, seed,
        ctx.orders.iter().map(|o| jstr(order_name(*o))).collect::<Vec<_>>().join(","),
        jstr(rec_name(&ctx)), if ctx.target == u64::MAX { -1 } else { ctx.target as i64 }, ctx.push_limit, ctx.file_limit, margin,
        n_eval, passes.load(Ordering::Relaxed), n_eval as f64 / elapsed,
        seed_eval.excess, seed_eval.max_load, seed_eval.count_max, seed_eval.blocks, seed_eval.sum, seed_eval.presc_max,
        ver.iter().map(std::string::ToString::to_string).collect::<Vec<_>>().join(","), best_ver
    );
    let mut hv: Vec<(String, u64)> = hist.lock().unwrap().iter().map(|(k, v)| (k.clone(), *v)).collect();
    hv.sort_by_key(|a| std::cmp::Reverse(a.1));
    hv.truncate(12);
    let extra = format!("{extra},\"failure_histogram\":[{}]", hv.iter().map(|(k, v)| format!("[{},{}]", jstr(k), v)).collect::<Vec<_>>().join(","));
    write_outputs(&ctx, &out_dir, &par, &extra)?;
    if dump_fails {
        let fd = out_dir.join("fails");
        fs::create_dir_all(&fd).map_err(|e| e.to_string())?;
        for (i, (k, c)) in examples.lock().unwrap().iter().enumerate() {
            save_flyer(&ctx, c, &fd.join(format!("fail_{i}.flyer")), ctx.push_limit)?;
            println!("  example fail_{i}.flyer: {k}");
        }
    }
    for (k, v) in &hv {
        println!("  fail {v:>8}  {k}");
    }
    println!("done: {} evals ({} passing) in {:.1}s = {:.1} evals/s; pareto size {}", n_eval, passes.load(Ordering::Relaxed), elapsed, n_eval as f64 / elapsed, par.members.len());
    for (m, v) in par.members.iter().zip(&ver) {
        println!("  pareto excess={} max_load={} count={} presc_max={} blocks={} sum={} samples80={}/{}", m.ev.excess, m.key.0, m.ev.count_max, m.key.1, m.key.2, m.ev.sum, v, list.len());
    }
    if let Some((sc, cells, ev)) = &par.best {
        println!("best score {:?} (excess {}, max {}, count {}, blocks {}) samples80={}/{}", sc, ev.excess, ev.max_load, ev.count_max, ev.blocks, best_ver, list.len());
        for d in diff_cells(&ctx.base_cells, cells) {
            println!("    {d}");
        }
    }
    Ok(())
}

#[cfg(test)]
mod assertion_tests {
    use super::*;

    fn fixture() -> PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../flyers/WIP/experiments/shared_design_20261013/before/contract.json")
    }

    fn contact_json(offset: &str) -> J {
        parse_json(&format!(r#"{{"contacts":[{{"name":"c","a":"k0_output","b":"redstone_input","relation":"offset","offset":{offset},"slots":[0,1,2,3]}}]}}"#)).unwrap()
    }

    #[test]
    fn malformed_optional_assertions_are_rejected() {
        assert!(provenance(Some(&parse_json(r#"["internal"]"#).unwrap()), 2, &[true, false], "provenance").is_err());
        assert!(provenance(Some(&parse_json(r"[null,null]").unwrap()), 2, &[true, false], "provenance").is_err());
        assert!(provenance(Some(&parse_json(r#"["internal","internal"]"#).unwrap()), 2, &[true, false], "provenance").is_err());

        let mut ctx = load_ctx(&fixture(), None).unwrap();
        assert!(parse_contacts(Some(&parse_json("[]").unwrap()), &ctx.ports, 4).unwrap().is_empty());
        assert!(parse_contacts(Some(&parse_json(r#"[{"name":"c","a":"k0_output","b":"redstone_input","relation":"offset","offset":[1,0,0],"slots":[0,0]}]"#).unwrap()), &ctx.ports, 4).is_err());
        assert!(parse_contacts(Some(&parse_json(r#"[{"name":"c","a":"k0_output","b":"redstone_input","relation":"same","offset":[0,0,0],"slots":[0]}]"#).unwrap()), &ctx.ports, 4).is_err());
        assert!(parse_required_cells(Some(&parse_json(r#"[{"at":[0,0,0],"cell":1},{"at":[0,0,0],"cell":1}]"#).unwrap())).is_err());
        assert!(parse_required_cells(Some(&parse_json(r#"[{"at":[0,0,0],"cell":0}]"#).unwrap())).is_err());
        ctx.required_cells = parse_required_cells(Some(&parse_json(r#"[{"at":[0,0,15],"cell":9}]"#).unwrap())).unwrap();
    }

    #[test]
    fn legacy_and_asserted_rear_cap_contracts_evaluate() {
        let mut ctx = load_ctx(&fixture(), None).unwrap();
        ctx.orders = vec![PrescribedOrder::BeforeNatural];
        let sample = Sample { rng: ctx.rng, px: ctx.px, pz: ctx.pz };
        assert!(evaluate(&ctx, &ctx.base_cells, sample, false).is_ok(), "legacy contract must remain valid");

        let provenance_value = parse_json(r#"{
          "redstone_input":["supplied","supplied",null,null],
          "k1_input":[null,null,"internal","supplied"],
          "k0_output":["internal","internal",null,null],
          "n_output":[null,"internal","internal",null]
        }"#).unwrap();
        for p in &mut ctx.ports {
            p.provenance = Some(provenance(provenance_value.get(&p.name), 4, &p.word, &p.name).unwrap().unwrap());
        }
        ctx.contacts = parse_contacts(Some(contact_json("[3,1,1]").get("contacts").unwrap()), &ctx.ports, 4).unwrap();
        ctx.required_cells = vec![(Coord::new(0, 0, 15), 9)];
        assert!(evaluate(&ctx, &ctx.base_cells, sample, false).is_ok(), "valid provenance/contact/required cell assertions must pass");

        ctx.ports.iter_mut().find(|p| p.name == "k1_input").unwrap().provenance.as_mut().unwrap()[2] = Some(Provenance::Supplied);
        assert!(evaluate(&ctx, &ctx.base_cells, sample, false).err().unwrap().msg.contains("provenance"));
        ctx.ports.iter_mut().find(|p| p.name == "k1_input").unwrap().provenance.as_mut().unwrap()[2] = Some(Provenance::Internal);
        ctx.contacts[0].offset = Some(Coord::new(1, 1, 1));
        assert!(evaluate(&ctx, &ctx.base_cells, sample, false).err().unwrap().msg.contains("contact"));
        ctx.contacts[0].offset = Some(Coord::new(3, 1, 1));
        let mut altered = ctx.base_cells.clone();
        altered.insert(Coord::new(0, 0, 15), 1);
        assert!(run_order(&ctx, &altered, PrescribedOrder::BeforeNatural, sample, false, &mut Progress::default()).err().unwrap().contains("required cell"));
    }
}
