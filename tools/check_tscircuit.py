#!/usr/bin/env python3
"""Checks the circuit of a tscircuit design with ArcLab's checker.

    python3 tools/check_tscircuit.py design.tsx [--arc FILE] [--say "supply VCC 3.3V 100mA"]...

tscircuit runs the design. Its parts and connections are then written in the ArcLab format and go through build/arclab-check. docs/tscircuit.md
says what to write into a design, so that the checker knows its supplies, and what is taken for granted.

Ends with 0 when there is no error, with 1 when there are errors, and with 2 when the design cannot be checked. Lines that begin with "warning:" or
"note:" are no errors. Needs build/arclab-check, and tscircuit: `npm ci` in pilot/."""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pilot"))
from tools import render  # noqa: E402

PLAIN = {"simple_resistor": "resistor", "simple_capacitor": "capacitor", "simple_led": "led", "simple_push_button": "button", "simple_pin_header": "header"}
BESIDE = {"simple_test_point", "simple_fiducial"}  # Nothing on them can be wrong for the circuit.
BESIDE_US = re.compile(r"has no pin with requires_|prefix is being used")  # ArcLab knows the pins of its chips, and names of parts are free.
SIZES = ("0201", "0402", "0603", "0805", "1206", "1210", "2512")
SIZE = re.compile(r"(?<!\d)(01005|0201|0402|0603|0805|1206|1210|2512)(?!\d|_?metric)", re.I)  # 0603metric is another size than 0603.
SIGNALS = ("SDA", "SCL", "MOSI", "MISO", "SCK", "TX", "RX")
# The checker speaks of its own format. This is what the same thing is called in a tscircuit design.
WORDS = [("mark it with nc", "mark it with noConnect"), ("also marked with nc", "also marked with noConnect"), ("is marked nc", "is marked with noConnect"),
         ("end its line with exact", "write // arclab: exact and its name"), ("such as: time ", "such as: // arclab: time "), ("write a supply line for it", "write // arclab: supply, its name, voltage and current"),
         ("Add a part line for it, or fix the name", "Fix the name")]


P_CHANNEL = set()


class Cannot(Exception):
    """The design cannot be checked."""


def library():
    """For each chip of the parts library: {pin number: (name, role)}. The set P_CHANNEL gets the MOSFETs that switch the plus side."""
    chips, chip, name = {}, None, ""
    for line in (ROOT / "parts/parts.txt").read_text().splitlines():
        w = line.split("#")[0].split()
        if w[:1] == ["chip"]:
            name = w[1]
            chip = chips.setdefault(name, {})
        elif w[:1] == ["pin"]:
            chip[w[1]] = (w[2], w[3])
        elif w[:2] == ["need", "gate"]:
            P_CHANNEL.add(name)
    return {n: p for n, p in chips.items() if n not in PLAIN.values()}


def aliases():
    """Other names of chips in the library, as {small letters: name}: order codes such as NE555P, which a person compared with the datasheet."""
    file = ROOT / "parts/aliases.txt"
    rows = [x.split("#")[0].split() for x in file.read_text().splitlines()] if file.exists() else []
    return {w[0].lower(): w[1] for w in rows if len(w) == 2}


def said(text, more):
    """The lines `// arclab: ...` in a design, as {word: [rest, ...]}."""
    lines = [m.strip() for m in re.findall(r"//\s*arclab:(.*)", text)] + [m.strip() for m in re.findall(r"/\*\s*arclab:(.*?)\*/", text)] + list(more)
    out = {"supply": [], "ground": [], "time": [], "exact": [], "nc": [], "chip": []}
    for line in lines:
        word, _, rest = line.partition(" ")
        if word not in out or not rest.strip():
            raise Cannot(f"`arclab: {line}` is not understood. Use supply, ground, time, exact, nc or chip")
        out[word].append(rest.strip())
    return out


def clean(name):
    return re.sub(r"\W", "_", name) or "_"


def convert(out, words):
    """The ArcLab text, the notes on what was taken for granted, and the problems that the ArcLab text could not show."""
    chips, other_names, notes, problems, unknown = library(), aliases(), [], [], []
    ground = words["ground"][0] if words["ground"] else "GND"
    supplies = [s.split()[0] for s in words["supply"]]
    fixed = [clean(n) for n in supplies + [ground]]
    override = dict(x.split(None, 1) for x in words["chip"] if len(x.split()) == 2)
    exact = {n for x in words["exact"] for n in x.replace(",", " ").split()}

    parts, ports = {}, {}
    for e in out["json"]:
        if e["type"] == "source_component" and e.get("ftype") not in BESIDE:
            if e["name"] in [p["name"] for p in parts.values()]:
                raise Cannot(f"two parts are called {e['name']}")
            parts[e["source_component_id"]] = e
    for e in out["json"]:
        if e["type"] == "source_port" and e.get("source_component_id") in parts:
            ports.setdefault(e["source_component_id"], []).append(e)
    for one in " ".join(words["nc"]).replace(",", " ").split():
        part, _, pin = one.partition(".")
        found = [p for i in parts if parts[i]["name"] == part for p in ports.get(i, []) if pin == p["name"] or pin in p["port_hints"]]
        if not found:
            raise Cannot(f"`arclab: nc {one}`: there is no such pin")
        for p in found:
            p["do_not_connect"] = True
    called = {}
    for n in out["more"]["nets"]:
        called.setdefault(n.get("subcircuit_connectivity_map_key"), []).append(clean(n["name"]))
    every = {n for names in called.values() for n in names}
    real = {n.lower(): n for n in every}  # A label gnd means the net GND.
    for n in fixed:
        if n not in every:
            raise Cannot(f"no net is called {n}. " + ("Name the net that is ground: // arclab: ground NAME" if n == clean(ground) else "Fix its supply line"))

    # A name for each net: that of a supply or ground, else of a known signal, else its first one.
    nets, name, taken = {}, {}, set()
    for i, e in parts.items():
        for p in ports.get(i, []):
            key = p.get("subcircuit_connectivity_map_key")
            if key:
                nets.setdefault(key, []).append((i, p))
    for k, (key, members) in enumerate(nets.items()):
        own = called.get(key, [])
        labels = [clean(p["name"]) for i, p in members if parts[i].get("ftype") == "simple_pin_header" and not re.fullmatch(r"pin\d+", p["name"])]
        short = [n for n in dict.fromkeys(own) if n in fixed]
        if len(short) > 1:
            problems.append(f"{' and '.join(short)} are joined. Some part or trace connects them")
        some = own or labels
        best = ([n for n in some if n in fixed] or [n for n in own + labels if n.startswith(SIGNALS)] or some or [f"N{k}"])[0]
        if best.upper().startswith(SIGNALS) and best not in fixed:
            best = best.upper()  # The checker knows signals by capital letters.
        while best in taken:
            best += "_"
        taken.add(best)
        name[key] = best

    lines, pins, open_pins = [], {}, []
    for i, e in parts.items():
        n, kind, mine = e["name"], PLAIN.get(e.get("ftype")), ports.get(i, [])
        if not re.fullmatch(r"\w+", n):
            raise Cannot(f"the part name {n} has other signs than letters, digits and _")
        of = {}
        if n in override or not kind:
            mpn = override.get(n) or e.get("manufacturer_part_number") or ""
            chip = other_names.get(mpn.lower(), mpn.lower())
            if chip not in chips:
                unknown.append(f"{n} ({mpn or e.get('ftype', '').replace('simple_', '')})")
                continue
            letters = {"anode": "A", "cathode": "K", "gate": "G", "drain": "D", "source": "S"}
            by_name = {v[0]: k for k, v in chips[chip].items()}
            for p in mine:
                # A diode and a MOSFET have named ends in tscircuit, whose numbers are not those of the package.
                hint = [letters[h] for h in p["port_hints"] if h in letters] if e.get("ftype") in ("simple_diode", "simple_mosfet") else []
                of[p["source_port_id"]] = by_name.get(hint[0]) if hint else next(
                    (h for h in [str(p.get("pin_number"))] + p["port_hints"] if h in chips[chip]), None)  # Pads of a USB-C socket are called A4 and not by a number.
            lines.append(f"part {n} {chip}")
            if e.get("ftype") == "simple_mosfet" and e.get("channel_type") in ("n", "p") and (e["channel_type"] == "p") != (chip in P_CHANNEL):
                problems.append(f"{n} is drawn as a {e['channel_type']}-channel MOSFET, but {chip} is the other kind")
            for p in mine:
                at = of[p["source_port_id"]]
                if not at:
                    if p.get("subcircuit_connectivity_map_key"):
                        problems.append(f"{n} has no pin {p.get('pin_number') or p['name']}. {chip} has the pins " + ", ".join(f"{a} {b[0]}" for a, b in chips[chip].items()))
                elif not p.get("subcircuit_connectivity_map_key") and not p.get("do_not_connect") and chips[chip][at][1] in ("io", "out", "drain"):
                    open_pins.append(f"{n}.{chips[chip][at][0]}")
                    p["do_not_connect"] = True
        elif kind == "header":
            names = []
            for p in mine:
                key = p.get("subcircuit_connectivity_map_key")
                label = clean(p["name"])
                if key:
                    # The label counts only when it names another net. A pin VIN in the net V5 is no mistake, a pin GND in the net V5 is one.
                    other = real.get(label.lower())
                    label = name[key] if re.fullmatch(r"pin\d+", label) or not other or other.upper() == name[key].upper() else other
                elif p.get("do_not_connect") or label == "NC":
                    label = "NC"
                others = [(q, k) for q, k in names if q == label]
                if label != "NC" and others and others[0][1] != key:
                    label = f"{label}_{p.get('pin_number')}"
                names.append((label, key))
                of[p["source_port_id"]] = None if label == "NC" else label
            lines.append(f"part {n} header " + " ".join(q for q, _ in names))
        else:
            given = out["more"]["size"].get(n, "")
            size = SIZE.search(given)
            size = size[1] if size else None
            if kind == "resistor" and size and size not in SIZES:
                raise Cannot(f"{n} has the size {size}, and ArcLab does not know how much heat that stands")
            tail = " exact" if n in exact else ""
            if not size and kind == "resistor":
                size = "0402" if given else "0603"  # What is given and not understood counts as a small one.
                notes.append(f"{n} has {'a size that ArcLab does not know' if given else 'no size'}, so {size} was taken for its heat")
            size = size if size in SIZES else "0603"
            if kind == "resistor":
                v = e["resistance"]
                lines.append(f"part {n} resistor " + (f"{v / 1e6:.6g}M" if v >= 1e6 else f"{v:.6g}") + f" {size}{tail}")
            if kind == "capacitor":
                volt = e.get("max_voltage_rating")
                if not volt:
                    notes.append(f"{n} has no maxVoltageRating, so its voltage was not checked")
                if e.get("are_pins_interchangeable") is False:
                    end = {p.get("pin_number"): name.get(p.get("subcircuit_connectivity_map_key")) for p in mine}
                    if end.get(1) == clean(ground) != end.get(2) or end.get(2) in fixed and end.get(2) != clean(ground) and end.get(1) != end.get(2):
                        problems.append(f"{n} is polarized and the wrong way round. pin1 is its plus side")
                    elif end.get(2) != clean(ground):
                        notes.append(f"{n} is polarized, and its direction was not checked")
                lines.append(f"part {n} capacitor {e['capacitance'] * 1e12:.0f}pF {volt or 50:g}V {size}{tail}")
            if kind == "led":
                color = str(e.get("color", "")).lower()
                if color not in ("red", "yellow", "green", "blue", "white"):
                    notes.append(f"{n} has no color that ArcLab knows, so red was taken for its voltage")
                    color = "red"
                lines.append(f"part {n} led {color} {size}")
            if kind == "button":
                lines.append(f"part {n} button")
            for p in mine:
                hints = p["port_hints"]
                of[p["source_port_id"]] = ("A" if "anode" in hints else "K") if kind == "led" else str(p.get("pin_number"))
            if kind == "button" and len(mine) > 2:
                used = [p for p in mine if p.get("subcircuit_connectivity_map_key")]
                sides = list(dict.fromkeys(p["subcircuit_connectivity_map_key"] for p in used))
                for p in mine:
                    key = p.get("subcircuit_connectivity_map_key")
                    of[p["source_port_id"]] = str(sides.index(key) + 1) if key in sides[:2] else None
                notes.append(f"{n} has {len(mine)} pins. Check in its datasheet that the two nets are on the two sides of the switch")
        pins[i] = of
    if unknown:
        raise Cannot("the parts library does not know " + ", ".join(unknown) + ". Take a part from parts/parts.txt. If it is there by another name, write // arclab: chip U1 NAME")

    for key, members in nets.items():
        inside = list(dict.fromkeys(f"{parts[i]['name']}.{pins[i][p['source_port_id']]}" for i, p in members if pins[i].get(p["source_port_id"])))
        if inside:
            lines.append(f"net {name[key]} " + " ".join(inside))
    apart = [f"{parts[i]['name']}.{pins[i][p['source_port_id']]}" for i in parts for p in ports.get(i, [])
             if p.get("do_not_connect") and pins[i].get(p["source_port_id"])]
    if apart:
        lines.append("nc " + " ".join(dict.fromkeys(apart)))
    if open_pins:
        notes.append(f"nothing is connected to {', '.join(open_pins)}. That was taken as meant")
    if not supplies:
        notes.append("the design names no supply. If a net is fed from outside, write: // arclab: supply VCC 3.3V 100mA")
    size = [re.fullmatch(r"(\d+(?:\.\d+)?)(?:mm)?", out["more"]["board"].get(k, "")) for k in ("width", "height")]
    board = f"{size[0][1]}x{size[1][1]}mm" if all(size) else "50x50mm"  # No rule on the circuit looks at it.
    top = [f"board {board} layers=2"] + [f"supply {clean(s.split()[0])} {' '.join(s.split()[1:])}" for s in words["supply"]] + [f"ground {clean(ground)}"]
    return "\n".join(top + lines + [f"time {t}" for t in words["time"]]) + "\n", notes, problems


def check(text, more=()):
    """(exit code, lines to print, ArcLab text or None)."""
    try:
        words = said(text, more)
        out = render(text)
        errors = out.get("more", {}).get("errors", [])
        broken = [e["message"] for e in errors if re.search("failed_to_create|runtime", e["type"])] + ([out["crash"].strip()] if "crash" in out else [])
        if broken:  # A part is missing from the circuit then.
            raise Cannot("tscircuit cannot build the design: " + broken[0].split(" Details: ")[0][:600])
        arc, notes, problems = convert(out, words)
    except subprocess.TimeoutExpired:
        return 2, ["cannot check: the design did not finish within 60 s"], None
    except Cannot as e:
        return 2, [f"cannot check: {e}"], None
    with tempfile.NamedTemporaryFile("w", suffix=".arc") as f:
        f.write(arc)
        f.flush()
        r = subprocess.run([ROOT / "build/arclab-check", ROOT / "parts/parts.txt", f.name], capture_output=True, text=True, timeout=60)
    found = r.stdout.strip().splitlines()
    problems += [e["message"] for e in errors if e["message"] not in problems]  # Such as a connection that tscircuit left out.
    if r.returncode not in (0, 1):
        return 2, ["cannot check: " + " ".join(found + r.stderr.split("\n"))], arc
    for i, line in enumerate(found):
        for a, b in WORDS:
            line = line.replace(a, b)
        at = re.match(r"line (\d+): ", line)
        found[i] = line + (f" [{arc.splitlines()[int(at[1]) - 1]}]" if at else "")
    if problems and found[:1] == ["ok"]:
        found = found[1:]
    # Who got a chip wrong often does not know its pins.
    chips = library()
    notes += [f"{n} is {chip}. Its pins: " + ", ".join(f"{a} {b[0]}" for a, b in sorted(chips[chip].items(), key=lambda x: (len(x[0]), x[0])))
              for n, chip in re.findall(r"^part (\w+) (\S+)$", arc, re.M) if chip in chips and any(re.search(rf"\b{n}\b", x) for x in problems + found)]
    return (1 if problems else r.returncode), problems + found + [f"tscircuit: {p}" for p in out["problems"] if p not in problems and not BESIDE_US.search(p)] + [f"note: {n}" for n in notes], arc


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("design")
    p.add_argument("--arc", help="also write the circuit in the ArcLab format to this file")
    p.add_argument("--say", action="append", default=[], help="the same as a line `// arclab: ...` in the design")
    a = p.parse_args()
    code, lines, arc = check(Path(a.design).read_text(), a.say)
    if a.arc and arc:
        Path(a.arc).write_text(arc)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
