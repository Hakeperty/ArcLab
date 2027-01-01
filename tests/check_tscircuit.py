#!/usr/bin/env python3
"""Tests tools/check_tscircuit.py: the way from a tscircuit design to ArcLab's checker, not the checker itself.

    python3 tests/check_tscircuit.py [small] [boards] [--save FOLDER]

1. Every board in boards/ is written as a tscircuit design, goes through tscircuit and back, and has to get the same answer as the board itself.
2. Small designs for the rules that are only in the tool: names, labels, joined nets, open pins, parts that are not known.

Needs build/arclab-check, and tscircuit: `npm ci` in pilot/. Without a word it does both."""
import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_tscircuit as tool  # noqa: E402

LIB = tool.library()


def tsx(text):
    """An ArcLab board as a tscircuit design, as a person would write it."""
    rows = [x.split("#")[0].split() for x in text.splitlines()]
    kind = {w[1]: w[2] for w in rows if w[:1] == ["part"]}
    at, skip = {}, set()
    for w in rows:
        if w[:1] in (["net"], ["nc"]):
            for one in w[2:] if w[0] == "net" else w[1:]:
                part, pin = one.split(".", 1)
                chip = LIB.get(kind.get(part))
                numbers = [n for n, (name, _) in chip.items() if name == pin] or [pin] if chip else [pin]
                for n in numbers:
                    if w[0] == "net":
                        at[part, n] = w[1]
                    else:
                        skip.add((part, n))
    pad = lambda p: f"pin{p}" if p.isdigit() else p  # noqa: E731
    plain = lambda p: p.replace("+", "_P").replace("-", "_N")  # noqa: E731. tscircuit allows no + and - in names.
    at = {k: plain(v) for k, v in at.items()}
    say, out, size = [], [], ("50", "50")
    for w in rows:
        if w[:1] == ["board"]:
            size = re.match(r"([\d.]+)x([\d.]+)mm", w[1]).groups()
        if w[:1] in (["supply"], ["ground"], ["time"]):
            say.append(" ".join(w))
        if w[:1] != ["part"]:
            continue
        n, k = w[1], w[2]
        mine = {p: net for (part, p), net in at.items() if part == n}
        if "exact" in w:
            say.append(f"exact {n}")
        joins = lambda names: "connections={{ " + ", ".join(f'{names.get(p, pad(p))}: "net.{net}"' for p, net in mine.items()) + " }}"  # noqa: E731
        if k == "resistor":
            out.append(f'<resistor name="{n}" resistance="{w[3].replace("R", "ohm")}" footprint="{w[4]}" {joins({})} />')
        elif k == "capacitor":
            out.append(f'<capacitor name="{n}" capacitance="{w[3]}" maxVoltageRating="{w[4]}" footprint="{w[5]}" {joins({})} />')
        elif k == "led":
            out.append(f'<led name="{n}" color="{w[3]}" footprint="{w[4]}" {joins({"A": "anode", "K": "cathode", "2": "anode", "1": "cathode"})} />')
        elif k == "button":
            out.append(f'<pushbutton name="{n}" {joins({})} />')
        elif k == "header":
            pins = w[3:]
            no = [f"pin{i + 1}" for i, p in enumerate(pins) if p == "NC" or (n, p) in skip]
            nets = ", ".join(f'pin{i + 1}: "net.{mine[p]}"' for i, p in enumerate(pins) if p in mine)
            labels = json.dumps([plain(p) if p != "NC" else f"NC{i}" for i, p in enumerate(pins)])
            for p in no:
                say.append(f"nc {n}.{p}")
            out.append(f'<pinheader name="{n}" pinCount={{{len(pins)}}} pinLabels={{{labels}}} connections={{{{ {nets} }}}} />')
        else:
            count = max(int(p) if p.isdigit() else 0 for p in LIB[k])
            no = [pad(p) for p in LIB[k] if (n, p) in skip]
            labels = json.dumps({pad(p): plain(f"{v[0]}_{p}") for p, v in LIB[k].items()})
            out.append(f'<chip name="{n}" manufacturerPartNumber="{k.upper()}" footprint="dip{count + count % 2}" pinLabels={{{labels}}} noConnect={{{json.dumps(no)}}} {joins({})} />')
    head = "".join(f"// arclab: {s}\n" for s in say)
    return head + f'export default () => (\n  <board width="{size[0]}mm" height="{size[1]}mm">\n    ' + "\n    ".join(out) + "\n  </board>\n)\n"


def same(path):
    text = path.read_text()
    r = subprocess.run([ROOT / "build/arclab-check", ROOT / "parts/parts.txt", path], capture_output=True, text=True)
    design = tsx(text)
    code, lines, arc = tool.check(design)
    return path, r.returncode, r.stdout.strip(), code, "\n".join(lines), design, arc


LIGHT = """// arclab: supply VCC 3.3V 100mA
export default () => (
  <board width="20mm" height="15mm">
    <pinheader name="J1" pinCount={2} pinLabels={["VCC","GND"]} connections={{ pin1: "net.VCC", pin2: "net.GND" }} />
    <resistor name="R1" resistance="470" footprint="0603" connections={{ pin1: "net.VCC", pin2: "net.LIGHT" }} />
    <led name="D1" color="red" footprint="0603" connections={{ anode: "net.LIGHT", cathode: "net.GND" }} />
  </board>
)
"""
# (what, old, new, exit code, a text that has to be in the answer)
SMALL = [
    ("the light itself", "", "", 0, "ok"),
    ("a label that names no net", '"VCC","GND"', '"VIN","GND"', 0, "ok"),
    ("no labels", ' pinLabels={["VCC","GND"]}', "", 0, "ok"),
    ("labels swapped", '"VCC","GND"', '"GND","VCC"', 1, "J1.GND is in net VCC"),
    ("supply and ground joined", "  </board>", '    <trace from="net.VCC" to="net.GND" />\n  </board>', 1, "VCC and GND are joined"),
    ("a ground that is split", 'cathode: "net.GND"', 'cathode: "net.GND2"', 1, "D1"),
    ("no supply line", "// arclab: supply VCC 3.3V 100mA\n", "", 1, "write: // arclab: supply"),
    ("a supply that is no net", "supply VCC", "supply V33", 2, "no net is called V33"),
    ("a line that is not understood", "supply VCC", "suply VCC", 2, "is not understood"),
    ("a crash", "</board>", "", 2, "cannot build the design"),
    ("no size", 'resistance="470" footprint="0603"', 'resistance="470"', 0, "note: R1 has no size"),
    ("too little resistance", 'resistance="470"', 'resistance="4.7"', 1, "D1"),
    ("a connection to a pin that is not there", '  </board>', '    <trace from=".R1 > .pin3" to="net.GND" />\n  </board>', 1, "Could not find port"),
    ("a part that is not known", "  </board>", '    <chip name="U1" manufacturerPartNumber="XYZ1" footprint="soic8" />\n  </board>', 2, "U1 (XYZ1)"),
    ("a chip by another name", "  </board>", '    <chip name="U1" manufacturerPartNumber="XYZ1" footprint="soic8" connections={{ pin8: "net.VCC", pin4: "net.VCC", pin1: "net.GND" }} />\n'
     "    {/* arclab: chip U1 ne555d */}\n  </board>", 1, "U1.TR"),
    ("a pin that the chip does not have", "  </board>", '    <chip name="U1" manufacturerPartNumber="AP2112K-3.3" footprint="soic8" connections={{ pin8: "net.VCC" }} />\n  </board>', 1, "U1 has no pin 8"),
    ("a part that tscircuit cannot build", "  </board>", '    <chip name="U1" pinLabels={{ pinA4: "X" }} footprint="soic8" />\n  </board>', 2, "cannot build the design"),
    ("an open pin of a connector", 'pinCount={2} pinLabels={["VCC","GND"]}', 'pinCount={3} pinLabels={["VCC","GND","SIG"]}', 1, "SIG"),
    ("the same, on purpose", 'pinCount={2} pinLabels={["VCC","GND"]}', 'pinCount={3} pinLabels={["VCC","GND","SIG"]} /* arclab: nc J1.SIG */', 0, "ok"),
    ("two parts with one name", "  </board>", '    <resistor name="R1" resistance="1" footprint="0603" connections={{ pin1: "net.VCC", pin2: "net.GND" }} />\n  </board>', 2, "same name"),
    ("a P-channel MOSFET with the name of another", "  </board>", '    <mosfet name="Q1" channelType="p" mosfetMode="enhancement" manufacturerPartNumber="2N7002" footprint="sot23" '
     'connections={{ gate: "net.VCC", source: "net.GND", drain: "net.LIGHT" }} />\n  </board>', 1, "Q1 is drawn as a p-channel"),
    ("a P-channel MOSFET as it is", "  </board>", '    <mosfet name="Q1" channelType="n" mosfetMode="enhancement" manufacturerPartNumber="AO3401A" footprint="sot23" '
     'connections={{ gate: "net.GND", source: "net.VCC", drain: "net.LIGHT" }} />\n  </board>', 1, "Q1 is drawn as a n-channel"),
    ("a size below the smallest", 'footprint="0603" connections={{ pin1: "net.VCC"', 'footprint="01005" connections={{ pin1: "net.VCC"', 2, "R1 has the size 01005"),
    ("a small size", 'footprint="0603" connections={{ pin1: "net.VCC"', 'footprint="0201" connections={{ pin1: "net.VCC"', 0, "ok"),
    ("a size in metric", 'resistance="470" footprint="0603"', 'resistance="100" footprint="res0603metric"', 1, "so 0402 was taken"),
    ("a size in the way of KiCad", 'footprint="0603" connections={{ pin1: "net.VCC"', 'footprint="kicad:Resistor_SMD/R_0603_1608Metric" connections={{ pin1: "net.VCC"', 0, "ok"),
    ("a size that says nothing", 'resistance="470" footprint="0603"', 'resistance="470" footprint="axial_p5"', 0, "so 0402 was taken"),
    ("too much heat for the smallest size", 'pin1: "net.VCC", pin2: "net.LIGHT" }} />', 'pin1: "net.VCC", pin2: "net.LIGHT" }} />\n'
     '    <resistor name="R2" resistance="110" footprint="axial_p5" connections={{ pin1: "net.VCC", pin2: "net.GND" }} />', 1, "R2 gets hot"),
    ("labels swapped, in small letters", '"VCC","GND"', '"gnd","vcc"', 1, "J1.GND is in net VCC"),
    ("labels in small letters", '"VCC","GND"', '"vcc","gnd"', 0, "ok"),
    ("a polarized capacitor the wrong way round", "  </board>", '    <capacitor name="C1" polarized capacitance="1uF" footprint="0805" connections={{ pin1: "net.GND", pin2: "net.VCC" }} />\n  </board>', 1, "C1 is polarized and the wrong way round"),
    ("the right way round", "  </board>", '    <capacitor name="C1" polarized capacitance="1uF" footprint="0805" connections={{ pin1: "net.VCC", pin2: "net.GND" }} />\n  </board>', 0, "ok"),
    ("nc for a pin that is connected", "// arclab: supply", "// arclab: nc R1.pin1\n// arclab: supply", 1, "R1.1 is in a net and also marked with noConnect"),
    ("a diode the wrong way round", 'pin1: "net.VCC", pin2: "net.LIGHT" }} />', 'pin1: "net.V2", pin2: "net.LIGHT" }} />\n    <diode name="D2" manufacturerPartNumber="1N4148W" '
     'footprint="sod123" connections={{ cathode: "net.VCC", anode: "net.V2" }} />', 1, "D"),
    ("a chip with its pins mixed up", "  </board>", '    <chip name="U1" manufacturerPartNumber="AP2112K-3.3" footprint="sot23-5" connections={{ pin1: "net.GND", pin2: "net.VCC", pin3: "net.VCC" }} />\n  </board>', 1,
     "note: U1 is ap2112k-3.3. Its pins: 1 VIN, 2 GND"),
    ("a diode the right way round", 'pin1: "net.VCC", pin2: "net.LIGHT" }} />', 'pin1: "net.V2", pin2: "net.LIGHT" }} />\n    <diode name="D2" manufacturerPartNumber="1N4148W" '
     'footprint="sod123" connections={{ anode: "net.VCC", cathode: "net.V2" }} />', 0, "ok"),
]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("parts", nargs="*", metavar="small | boards")
    p.add_argument("--only", default="", help="only the boards with this text in their path")
    p.add_argument("--save", type=Path, help="write every board as a tscircuit design, its ArcLab text and the answer into this folder")
    a = p.parse_args()
    parts, save = a.parts or ["small", "boards"], a.save
    bad = differ = 0
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        small = SMALL if "small" in parts else []
        for (what, old, new, want, part), (code, lines, _) in zip(small, pool.map(lambda s: tool.check(LIGHT.replace(s[1], s[2], 1)), small)):
            if code != want or part not in "\n".join(lines):
                bad += 1
                print(f"NOT AS IT SHOULD BE: {what}: {code} in place of {want}\n    " + "\n    ".join(lines))
        if small:
            print(f"small designs: {len(small) - bad} of {len(small)} as expected")

        alike = words = 0
        for path, code, text, got, answer, design, arc in pool.map(same, sorted(x for x in (ROOT / "boards").glob("*/*.arc") if a.only in str(x)) if "boards" in parts else []):
            if save:
                name = f"{path.parent.name}_{path.stem}"
                for end, content in ((".tsx", design), (".arc", arc or ""), (".txt", f"{got}\n{answer}\n")):
                    (save / (name + end)).write_text(content)
            if code == got:
                alike += 1
                words += set(text.splitlines()) <= {x for x in answer.splitlines()}
            else:
                differ += 1
                print(f"NOT THE SAME: {path.relative_to(ROOT)}: the board {code}, the design {got}\n    board: {text[:300]}\n    design: {answer[:500]}")
        if "boards" in parts:
            print(f"boards: {alike} of {alike + differ} get the same exit code, {words} of them the same text")
    bad += differ
    print("all right" if not bad else f"{bad} wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
