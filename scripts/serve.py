"""The page on this computer, http://127.0.0.1:8765/: serve.py [--as-it-is]
Starts the server if it is not running (it goes on after this script ends), then builds what changed. The server only hands out files, so it never needs a restart: reload the page.
--as-it-is: without building."""
import socket, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PORT = 8765
WASM = ["--release", "--target", "wasm32-unknown-unknown", "--lib"]
BUILD = [
    ["cargo", "build", *WASM],
    ["cargo", "rustc", *WASM, "--manifest-path", "tools/Cargo.toml", "--target-dir", "target", "--crate-type", "cdylib"],
    [sys.executable, "scripts/build_site.py"],
]


def running() -> bool:
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def main() -> None:
    if running():
        print("The server was running already.")
    else:
        (ROOT / "dist").mkdir(exist_ok=True)
        apart = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {"start_new_session": True}
        quiet = subprocess.DEVNULL
        subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", "dist"], cwd=ROOT, stdin=quiet, stdout=quiet, stderr=quiet, **apart)
    print(f"http://127.0.0.1:{PORT}/", flush=True)
    if "--as-it-is" not in sys.argv:
        for command in BUILD:
            subprocess.run(command, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
