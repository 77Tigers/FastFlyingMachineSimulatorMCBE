"""Builds target/release/graph-construct so that it is about 15% faster and makes the same flyers: fast_builder.py
The compiler first makes one that counts what it does, that one builds a few flyers, and with those counts it is compiled again (profile-guided optimisation). It takes about 2 minutes, so it is for long searches; an ordinary `cargo build` puts the usual one back.
Needs `rustup component add llvm-tools`. Tried too: `target-cpu=native` 1%, `lto=fat` or one codegen unit on top of this makes it slower again."""
import glob, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'target', 'fast_builder')
EXE = '.exe' if os.name == 'nt' else ''
TIMINGS = os.path.join(ROOT, 'flyers', 'WIP', 'experiments', 'why_not_enough_20261229', 'graphs')
LESSONS = ['tune_250_18_1', 'tune_300_21_0', 'tune_357_28_0', 'tune_333_15_0', 'held_250_10_3']


def compile_with(flag, name):
    target = os.path.join(WORK, name)
    subprocess.run(['cargo', 'build', '--release', '--manifest-path', os.path.join(ROOT, 'tools', 'Cargo.toml'), '--target-dir', target, '--bin', 'graph-construct'], check=True, env=dict(os.environ, RUSTFLAGS=flag))
    return os.path.join(target, 'release', 'graph-construct' + EXE)


def main():
    system = subprocess.run(['rustc', '--print', 'sysroot'], capture_output=True, text=True, check=True).stdout.strip()
    merge = glob.glob(os.path.join(system, 'lib', 'rustlib', '*', 'bin', 'llvm-profdata' + EXE))
    if not merge:
        sys.exit('needs: rustup component add llvm-tools')
    counts = os.path.join(WORK, 'counts')
    shutil.rmtree(counts, ignore_errors=True)
    os.makedirs(counts)
    counting = compile_with('-C profile-generate=' + counts, 'counting')
    for name in LESSONS:
        subprocess.run([counting, 'build', '--timing', os.path.join(TIMINGS, name + '.t'), '--steps', '15000', '--seed', '77'], check=True, stdout=subprocess.DEVNULL)
    together = os.path.join(WORK, 'all.profdata')
    subprocess.run([merge[0], 'merge', '-o', together, *glob.glob(os.path.join(counts, '*.profraw'))], check=True)
    out = os.path.join(ROOT, 'target', 'release', 'graph-construct' + EXE)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copy(compile_with('-C profile-use=' + together, 'fast'), out)
    print('made', out)


if __name__ == '__main__':
    main()
