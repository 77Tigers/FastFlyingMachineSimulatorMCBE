"""Summarise every u-game run in this folder into SUMMARY.md (run from anywhere)."""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = []
for log in sorted(HERE.glob("**/log.txt")):
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        continue
    head = lines[0]
    done = [l for l in lines if l.startswith("DONE")]
    last = done[-1] if done else next((l for l in reversed(lines) if l.startswith("nodes")), "")
    m = re.search(r"nodes (\d+) finished (\d+)", last)
    nodes, fin = (m.group(1), m.group(2)) if m else ("?", "?")
    ok = re.search(r"abstract_ok (\d+)", last)
    real = re.search(r"real_ok (\d+)", last)
    rows.append((str(log.parent.relative_to(HERE)).replace("\\", "/"), "complete" if done else "partial",
                 nodes, fin, ok.group(1) if ok else "?", real.group(1) if real else "-", head))
out = ["# u-game runs (tools/pl2_ugame.py)", "",
       "complete = the search space of that run was exhausted; partial = stopped by timeout/kill.", "",
       "| run | status | nodes | closed designs | abstract ok | real-sim ok |", "|---|---|---|---|---|---|"]
for r in rows:
    out.append("| %s | %s | %s | %s | %s | %s |" % r[:6])
tot = sum(1 for r in rows if r[1] == "complete")
plain = [r for r in rows if not any(t in r[0] for t in ("free", "1p", "1move"))]
out += ["", f"{len(rows)} runs, {tot} complete; closed designs in runs without injections: "
        f"{sum(int(r[3]) for r in plain if r[3].isdigit())} (runs with injected pulses/moves: "
        f"{sum(int(r[3]) for r in rows if r not in plain and r[3].isdigit())} closed, "
        f"{sum(int(r[4]) for r in rows if r not in plain and r[4].isdigit())} abstract ok)"]
(HERE / "SUMMARY.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out[-1:]))
