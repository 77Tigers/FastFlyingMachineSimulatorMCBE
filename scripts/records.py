"""The table of records in README.md: the fastest flyer of the bank per push limit, where that is faster than with any lower one. Run it after a change of the bank (bank_add.py and update_bank.py do that)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer  # noqa: E402

SITE = "https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/"
BEGIN, END = "<!-- records: written by scripts/records.py -->", "<!-- end of records -->"
SHOWN = 8  # rows before the ones that fold out
ALIKE = 0.005  # speeds that are closer than this count as the same


def records(entries: dict, root: Path = ROOT) -> list[tuple[int, float, int, str]]:
    """Push limit, speed, blocks and path in the bank, the lowest limit first. Of equally fast ones the smallest counts."""
    by_limit: dict[int, list[tuple[int, str, float]]] = {}
    for path, measured in entries.items():
        flyer = Flyer.load(root / path)
        by_limit.setdefault(flyer.push_limit, []).append((flyer.occupied_count(), path.removeprefix("flyers/bank/"), measured["speed_bps"]))
    out, best = [], 0.0
    for limit, flyers in sorted(by_limit.items()):
        fastest = max(speed for _, _, speed in flyers)
        if fastest > best + ALIKE:
            blocks, path, speed = min(flyer for flyer in flyers if flyer[2] > fastest - ALIKE)
            out.append((limit, speed, blocks, path))
            best = fastest
    return out


def table(rows: list[tuple[int, float, int, str]]) -> str:
    head = "| push limit | speed | blocks | |\n| ---: | ---: | ---: | --- |\n"
    lines = [f"| **{limit}** | {speed:.2f} blocks/s | {blocks} | [open it]({SITE}?flyer={path}) |\n" for limit, speed, blocks, path in rows]
    more = f"\n<details><summary>{len(rows) - SHOWN} more, up to {rows[-1][1]:.2f} blocks/s</summary>\n\n{head}{''.join(lines[SHOWN:])}\n</details>\n" if len(rows) > SHOWN else ""
    return head + "".join(lines[:SHOWN]) + more


def written(text: str, entries: dict) -> str:
    """README.md with the table as it should be."""
    before, rest = text.split(BEGIN)
    return f"{before}{BEGIN}\n{table(records(entries))}{END}{rest.split(END)[1]}"


def main() -> None:
    readme, catalogue = ROOT / "README.md", ROOT / "flyers/bank/catalogue.json"
    entries = json.loads(catalogue.read_text(encoding="utf-8"))["entries"]
    readme.write_text(written(readme.read_text(encoding="utf-8"), entries), encoding="utf-8")


if __name__ == "__main__":
    main()
