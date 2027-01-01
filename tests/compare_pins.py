"""Compares the pins in parts/parts.txt with KiCad's symbols: every pin number has to be there, with the same name.

    python3 tests/compare_pins.py [folder of the symbols]
"""
import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/kicad/symbols"

# Names that ArcLab writes in another way than KiCad.
OTHER = {("ne555d", "4"): "R", ("74hc595", "9"): "QH'", ("esp32-wroom-32e", "34"): "RXD0/IO3", ("esp32-wroom-32e", "35"): "TXD0/IO1"}


def symbol(name):
    for file in sorted(glob.glob(FOLDER + "/*.kicad_sym")):
        text = Path(file).read_text()
        at = text.find(f'(symbol "{name}"')
        if at < 0:
            continue
        end = re.compile(r'\n(  |\t)\(symbol "').search(text, at + 5)
        block = text[at:end.start() if end else None]
        base = re.search(r'\(extends "([^"]+)"\)', block)
        if base:
            return symbol(base.group(1))
        return {n: m for m, n in re.findall(r'\(pin \w+ \w+.*?\(name "([^"]*)".*?\(number "([^"]*)"', block, re.S)}
    return None


def plain(name):
    return re.sub(r"[~{}_]", "", name).upper()


bad = chips = pins = 0
want = chip = None
seen = {}


def finish():
    global bad
    if want:
        for number in sorted(set(want) - set(seen)):
            print(f"{chip}: pin {number} ({want[number]}) is missing")
            bad += 1


for line in (ROOT / "parts/parts.txt").read_text().splitlines():
    w = line.split()
    if w[:2] == ["#", "kicad"]:
        finish()
        want, seen, chips = symbol(w[2]), {}, chips + 1
        if want is None:
            print(f"{w[2]}: KiCad has no such symbol")
            bad += 1
    elif w[:1] == ["chip"]:
        chip = w[1]
    elif w[:1] == ["pin"] and want:
        number, name = w[1], w[2]
        seen[number] = name
        pins += 1
        theirs = want.get(number, "")
        if OTHER.get((chip, number)) != theirs and plain(name) not in [plain(x) for x in [theirs] + theirs.split("/")]:
            print(f"{chip}: pin {number} is {name} here and {theirs or 'nothing'} in KiCad")
            bad += 1
finish()
print(f"{chips} chips, {pins} pins, {bad} differences")
sys.exit(bad > 0)
