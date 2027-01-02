//! The graph constructor on the command line. `graph-construct` alone lists what it can do.
mod fuzz;
mod make;
mod options;
mod race;
mod show;
mod squeeze;
mod team;
mod tile;

use fastflyer::Flyer;
use fastflyer_tools::construct::{import, layout::Layout, plan::Plan, timing::Timing};
use options::Options;

#[global_allocator]
static MEMORY: mimalloc::MiMalloc = mimalloc::MiMalloc;

struct Command {
    name: &'static str,
    /// What comes after the name, and what it is for.
    usage: &'static str,
    help: &'static str,
    /// Its options: those that stand alone, and those with a value.
    flags: &'static [&'static str],
    values: &'static [&'static str],
    run: fn(&Options),
}

const COMMANDS: &[Command] = &[
    Command {
        name: "build", usage: "[--from FLYER] [--timing TIMING] [--steps N [--builders 1|2|4|8] | --patience N] [--seed N] [--seeds N] [-o OUT] [--why] | --many N",
        help: "makes a flyer for a timing (from standard input if there is no --timing, or that of the flyer). With --seeds it compares so many builds. --why: what came to nothing, and why. --many: stays open and makes N flyers at a time, which saves most of the planning if their graphs have much in common. Each is a line STEPS SEED TIMING OUT FLYER with tabs between (FLYER: to go on from, or nothing); when it is done it writes OUT and its loads, none if it came to nothing",
        flags: &["--why"], values: &["--from", "--timing", "--steps", "--builders", "--patience", "--seed", "--seeds", "-o", "--many"], run: make::build,
    },
    Command {
        name: "explore", usage: "FLYER SECONDS [SEED] [OUT] [--without BLOCK,BLOCK] [--same | --keep] [--lock SEGMENT,SEGMENT] [--why]",
        help: "looks for a lighter flyer of the same speed, whose graph changes a little at a time: not at all with --same, no segment goes with --keep, and the segments that --lock names (as `timing` numbers them) stay as they are. The blocks to leave out: slime honey piston sticky redstone observer rod (a timing has a line \"without rod sticky\" for that)",
        flags: &["--same", "--keep", "--why"], values: &["--without", "--lock"], run: make::explore,
    },
    Command { name: "free", usage: "WORD...", help: "the timing in which any segment may make the moves of any other", flags: &[], values: &[], run: show::free },
    Command { name: "behaviours", usage: "WORD... [--one]", help: "what pistons can do between segments with these words, and how many places of glue each way needs at least. --one: only those that move the first one", flags: &["--one"], values: &[], run: show::behave },
    Command { name: "known", usage: "FLYER...", help: "does `behaviours` have what the pistons of these flyers do?", flags: &[], values: &[], run: show::known },
    Command {
        name: "estimate", usage: "[--why | --many]", help: "the push limit that a graph should need and a timing for it, as JSON (the graph on standard input: see construct/estimate.rs). --why: its pistons. --many: stays open, for graphs that each end with a line \"end\"; one line per answer, null for what is no graph",
        flags: &["--why", "--many"], values: &[], run: show::estimate,
    },
    Command {
        name: "options", usage: "MOVES CYCLE RESTS [even] [--up] [--rhythms WORD,WORD]", help: "all words, and the pushes and pulls that are possible between any two of them, as JSON. --rhythms: only the words that move like these, at any time of the cycle. --up: for a flyer that goes up, with the pairs",
        flags: &["--up"], values: &["--rhythms"], run: show::options,
    },
    Command { name: "timing", usage: "FLYER", help: "the timing of a flyer, as `build` reads it", flags: &[], values: &[], run: show::timing },
    Command {
        name: "close", usage: "FLYER...", help: "the PL of each flyer, and how many blocks are too many for the next two push limits, the lowest first",
        flags: &[], values: &[], run: show::ranking,
    },
    Command { name: "check", usage: "FLYER...", help: "does the constructor's physics accept these flyers?", flags: &[], values: &[], run: show::check },
    Command {
        name: "read", usage: "FLYER...", help: "can the builder go on from these flyers? If not, what it would have to build anew, and why",
        flags: &[], values: &[], run: show::read,
    },
    Command {
        name: "parts", usage: "TIMING FLYER...", help: "per segment: glue that a piston or power block needs, other glue, power, pistons",
        flags: &[], values: &[], run: show::parts,
    },
    Command { name: "pistons", usage: "FLYER", help: "what every piston of a flyer does, and the blocks around it", flags: &[], values: &[], run: show::pistons },
    Command { name: "world", usage: "FLYER|TIMING", help: "a flyer (or just a timing, then without blocks) and all pistons that its timing allows, with what each does, as JSON (for tools/exact_layout.py)", flags: &[], values: &[], run: show::world },
    Command { name: "arrange", usage: "FLYER|- TEXT OUT [LIMIT]", help: "writes a flyer with the segments of FLYER (or -: those of TEXT) and the blocks and pistons of TEXT (of tools/exact_layout.py), with this push limit if not the one it needs", flags: &[], values: &[], run: show::arrange },
    Command { name: "spots", usage: "TIMING", help: "all pistons that a timing allows, with the glue and the power that they need", flags: &[], values: &[], run: show::spots },
    Command {
        name: "squeeze", usage: "DIR [--full] [--seeds N] [--ms N] [--only TEXT] [--mix NAME=N,NAME=N]...",
        help: "compares squeezers: the usual mix and each other one (how many turns each squeezer gets) do a small build of every timing DIR/*.txt and go on from saved flyers (target/squeeze, built when missing) for a short time, or with --full do the usual builds; then a mix that is clearly worse is dropped early",
        flags: &["--full"], values: &["--seeds", "--ms", "--only", "--mix"], run: squeeze::squeeze,
    },
    Command {
        name: "race", usage: "TARGETS FILE... [--seeds N] [--cap SECONDS] [--only TEXT] [--hard] [--patience N] | --targets FILE...",
        help: "how long it takes until a flyer for a timing FILE has a known PL. TARGETS has lines \"name PL PL\": what a usual build gets, and a long one (--hard). With --patience it stops by itself instead, after N times the work that the lowest PL took, and shows the PLs. --targets measures those two PLs (5 usual builds, the middle one; the best of 2 with 14 times the steps)",
        flags: &["--hard", "--targets"], values: &["--seeds", "--cap", "--only", "--patience"], run: race::race,
    },
    Command {
        name: "tile", usage: "WORD --blocks N --pl N [--pulls N] [--turns] [--wall | --tube | --ring | --alone] [--pusher X] [--more] [--all | --best] [-o OUT [--steps N]]",
        help: "endless flyers of which every segment is a copy of one and the same, that has N blocks of its own and moves like WORD (as in `free`): per number of pulls one that needs at most this push limit, or --all, as JSON lines. --best: the lowest push limit, whatever the pulls (each one that it shows is lighter than the one before). It tries everything: what it does not find does not exist. --turns: copies may also be turned and mirrored. --wall: it goes on to the sides but not along x. --tube: along one line only, so a chain, or with --turns up to eight of them side by side. --ring: nowhere, so at most eight copies around one axis (with --turns), a flyer that can be built. --alone: only what one segment weighs that is moved like that and moves nothing itself. --pusher: only with the copy that pushes so much further ahead (natural is -1, in a loop it is about MOVES * 4 / CYCLE). --more: observers and lightning rods too. -o: also writes a piece of it as OUT_N_pulls.flyer, all copies within --steps steps (2) of one, to look at (tools/picture.py): it does not fly by itself",
        flags: &["--turns", "--wall", "--tube", "--ring", "--alone", "--more", "--all", "--best"], values: &["--blocks", "--pl", "--pulls", "--pusher", "--jobs", "--steps", "-o"], run: tile::tile,
    },
    Command {
        name: "team", usage: "WORD.. --member HALF:pull|push:CLASS:VICTIM+SEGMENT..  [--member ..]... [--twins 1,0,2] [--most N] [--any] [--lives] [--first TICK] [--up]",
        help: "what pistons can do together between segments with these words (m......), whatever the order of updates, as JSON lines: what has to touch them (the first is the least), the moves that they always make, the ticks at which the order decides. HALF: L or R of a chunk border along z. Members of one CLASS have the same around them, and SEGMENTs say which is which. --twins: segments that a half turn maps onto each other. --most: glue (1) and power (2) per class (4). --any: they may start in the middle of something. --lives: with all states, and for all surroundings. --up: for a flyer that goes up, which no border ever comes by. --first: in this tick the L half goes first (for a flyer that does the mirror image otherwise)",
        flags: &["--any", "--lives", "--up"], values: &["--member", "--first", "--twins", "--most", "--jobs"], run: team::team,
    },
    Command {
        name: "pairs", usage: "MOVES CYCLE [even]",
        help: "all pairs of pistons that a flyer that goes up can have, over a chunk border, as JSON lines: two carriers that move alike, and when they go one of the two fires and the other one goes along. Each victim once, not for every time in the cycle",
        flags: &[], values: &[], run: team::pairs,
    },
    Command { name: "fuzz", usage: "N FLYER... [--why]", help: "changes each flyer N times at random: does the physics agree with the simulator?", flags: &["--why"], values: &[], run: fuzz::fuzz },
];

/// A flyer, or a part of one as the text that `arrange` reads.
fn open(file: &str) -> Result<Layout, String> {
    if file.ends_with(".txt") {
        let (mut layout, text) = (show::empty(), std::fs::read_to_string(file).map_err(|e| format!("{file}: {e}"))?);
        show::place(&mut layout, &text);
        return Ok(layout);
    }
    Flyer::load(file).map_err(|e| e.to_string()).and_then(|flyer| import::layout(&flyer)).map_err(|e| format!("{file}: {e}"))
}

fn timing(file: &str) -> Result<Timing, String> {
    Timing::read(&std::fs::read_to_string(file).map_err(|e| format!("{file}: {e}"))?)
}

fn plan(file: &str) -> Plan {
    timing(file).and_then(|t| Plan::new(&t)).unwrap_or_else(|e| panic!("{file}: {e}"))
}

fn main() {
    let mut args = std::env::args().skip(1);
    let name = args.next().unwrap_or_default();
    let Some(command) = COMMANDS.iter().find(|c| c.name == name) else {
        for c in COMMANDS { eprintln!("graph-construct {} {}\n    {}", c.name, c.usage, c.help); }
        std::process::exit(2)
    };
    match Options::read(args, command.flags, command.values) {
        Ok(options) => (command.run)(&options),
        Err(mistake) => {
            eprintln!("{mistake}\ngraph-construct {} {}", command.name, command.usage);
            std::process::exit(2)
        }
    }
}
