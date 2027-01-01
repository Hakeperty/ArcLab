"""Tests parts/aliases.txt: every alias leads to a chip in parts.txt, none stands for two, and names of other parts are not in it.

    python3 tests/check_aliases.py
"""
import sys
from pathlib import Path

PARTS = Path(__file__).resolve().parent.parent / "parts"
# Real parts with other pins or another behaviour, and names that a model made up.
OTHERS = ["2n7002dw", "2n7002dk-7", "ds3231mz", "ds3231mz+", "w25q32jvssim", "ina219aid", "pcf8574ts", "irlml2202trpbf", "usb16-c", "ne555"]


def faults(aliases, chips):
    """What is wrong with these lines."""
    said, seen = [], set()
    for at, line in enumerate(aliases.splitlines(), 1):
        words = line.split()
        if not words or line.startswith("#"):
            continue
        if len(words) != 2:
            said.append(f"line {at}: needs two names")
            continue
        name = words[0].lower()
        if words[1] not in chips:
            said.append(f"line {at}: no chip is called {words[1]}")
        if name in chips:
            said.append(f"line {at}: {name} is a chip of its own")
        if name in seen:
            said.append(f"line {at}: {name} is there twice")
        if name in OTHERS:
            said.append(f"line {at}: {name} is another part")
        seen.add(name)
    return said


chips = {line.split()[1] for line in (PARTS / "parts.txt").read_text().splitlines() if line.startswith("chip ")}
wrong = faults((PARTS / "aliases.txt").read_text(), chips)
# Lines with a mistake have to be noticed.
for bad in ("NE555P", "NE555P ne556", "SS14 ss34", "NE555P ne555d\nne555p ne555d", "2N7002DW 2n7002"):
    if not faults(bad, chips):
        wrong.append(f"not noticed: {bad!r}")
print("\n".join(wrong) or "all right")
sys.exit(1 if wrong else 0)
