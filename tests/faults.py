"""Plants one fault at a time in every good board and counts how many the checker finds.

    python3 tests/faults.py boards/good [--misses]

A fault counts as found only when the board is rejected. When the checker lets the board pass but gives a warning that the right board does not
have, that is counted apart.

Every place where a kind of fault can be planted is used, except for swaps and shorts: of those there are too many, and a fixed random
choice of 40 per board is taken. Nothing is left out because the checker misses it. Swapping the two ends of one resistor, capacitor or
button changes nothing and is not planted.
"""
import collections
import itertools
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "build/arclab-check"
PARTS = ROOT / "parts/parts.txt"
SAMPLE = 40


def check(lines):
    with tempfile.NamedTemporaryFile("w", suffix=".arc") as f:
        f.write("\n".join(lines) + "\n")
        f.flush()
        r = subprocess.run([CHECK, PARTS, f.name], capture_output=True, text=True, timeout=20)
    if r.returncode not in (0, 1):
        raise SystemExit(f"the checker ended with {r.returncode}: {r.stderr}")
    return r.returncode, r.stdout.strip()


def without(lines, part):
    """The board without this part and without its pins."""
    out = []
    for line in lines:
        w = line.split()
        if w[:2] == ["part", part]:
            continue
        if w and w[0] in ("net", "nc"):
            w = [x for x in w if not x.startswith(part + ".")]
            line = " ".join(w)
        out.append(line)
    return out


def change(lines, i, new):
    return lines[:i] + [new] + lines[i + 1:]


def faults(lines, rng):
    kinds = {}
    nets = []
    for i, line in enumerate(lines):
        w = line.split()
        if w[:1] == ["part"]:
            kinds[w[1]] = w[2]
        if w[:1] == ["net"]:
            nets.append(i)

    for i, line in enumerate(lines):
        w = line.split()
        if not w or w[0] == "#":
            continue
        if w[0] == "part":
            name, kind = w[1], w[2]
            if kind in ("capacitor", "resistor"):
                yield f"{kind} left out", name, without(lines, name)
            yield "part line left out", name, change(lines, i, "")
            if kind == "resistor":
                value = re.match(r"([\d.]+)([kMR]?)", w[3])
                ohm = float(value[1]) * {"k": 1e3, "M": 1e6}.get(value[2], 1)
                yield "resistor 100 times too small", name, change(lines, i, line.replace(w[3], f"{ohm / 100:g}R"))
                yield "resistor 100 times too large", name, change(lines, i, line.replace(w[3], f"{ohm * 100 / 1000:g}k"))
            if kind == "capacitor":
                yield "capacitor rated 2V", name, change(lines, i, line.replace(w[4], "2V"))
                value = re.match(r"([\d.]+)([unp])F", w[3])
                smaller = {"u": value[1] + "nF", "n": value[1] + "pF", "p": f"{float(value[1]) / 1000:g}pF"}[value[2]]
                yield "capacitor 1000 times too small", name, change(lines, i, line.replace(w[3], smaller))
            if kind == "led":
                turn = {name + ".A": name + ".K", name + ".K": name + ".A"}
                yield "LED reversed", name, [" ".join(turn.get(x, x) for x in l.split()) for l in lines]
            if kind not in ("resistor", "capacitor", "led", "header", "button"):
                yield "part that does not exist", name, change(lines, i, f"part {name} {kind}x")
        if w[0] == "supply":
            volt = float(w[2][:-1])
            yield "supply too high", w[1], change(lines, i, f"supply {w[1]} {volt * 2 + 8:g}V {w[3]}")
            yield "supply too low", w[1], change(lines, i, f"supply {w[1]} {volt / 3:.1f}V {w[3]}")
            yield "supply too weak", w[1], change(lines, i, f"supply {w[1]} {w[2]} 100uA")
        if w[0] == "net":
            for x in w[2:]:
                rest = " ".join(y for y in w if y != x)
                yield "pin left out", x, change(lines, i, rest)
                yield "pin marked nc instead", x, change(lines, i, rest) + ["nc " + x]
                yield "pin that does not exist", x, change(lines, i, line.replace(x, x.split(".")[0] + ".QQ"))
            yield "net line left out", w[1], change(lines, i, "")

    pairs = []
    for a, b in itertools.combinations(nets, 2):
        for x in lines[a].split()[2:]:
            for y in lines[b].split()[2:]:
                px, py = x.split(".")[0], y.split(".")[0]
                if px == py and kinds[px] in ("resistor", "capacitor", "button"):
                    continue
                pairs.append((a, x, b, y))
    for a, x, b, y in rng.sample(pairs, min(SAMPLE, len(pairs))):
        turn = {x: y, y: x}
        new = list(lines)
        for i in (a, b):
            w = new[i].split()
            new[i] = " ".join(w[:2] + [turn.get(z, z) for z in w[2:]])
        yield "two pins swapped", f"{x} {y}", new
    both = list(itertools.combinations(nets, 2))
    for a, b in rng.sample(both, min(SAMPLE, len(both))):
        wa, wb = lines[a].split(), lines[b].split()
        yield "two nets shorted", f"{wa[1]} {wb[1]}", change(change(lines, a, " ".join(wa + wb[2:])), b, "")


def main():
    folder = Path(sys.argv[1])
    found, warned, planted, missed = collections.Counter(), collections.Counter(), collections.Counter(), []
    boards = sorted(folder.glob("*.arc"))
    wrong = 0
    for board in boards:
        lines = board.read_text().splitlines()
        code, text = check(lines)
        if code:
            wrong += 1
            print(f"{board.name} is good but was rejected:\n{text}")
            continue  # every fault in it would count as found
        usual = set(text.splitlines())
        for kind, place, new in faults(lines, random.Random(board.name)):
            planted[kind] += 1
            code, says = check(new)
            if code:
                found[kind] += 1
            elif set(says.splitlines()) - usual:
                warned[kind] += 1
                missed.append(("only a warning,", kind, board.stem, place))
            else:
                missed.append((kind, board.stem, place))
    for kind in planted:
        print(f"{found[kind]:5} of {planted[kind]:5}  {kind}" + (f", and {warned[kind]} only with a warning" if warned[kind] else ""))
    total, all_found = sum(planted.values()), sum(found.values())
    print(f"{all_found:5} of {total:5}  all faults: {100 * all_found / total:.1f}%")
    if warned:
        print(f"{sum(warned.values()):5} more only with a warning")
    print(f"{wrong} of {len(boards)} good boards rejected")
    if "--misses" in sys.argv:
        for m in missed:
            print("missed:", *m)


main()
