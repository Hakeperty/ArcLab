# Checking a tscircuit design

`tools/check_tscircuit.py` lets [tscircuit](https://tscircuit.com) run a design and gives its circuit to ArcLab's checker. tscircuit does the pins, the placement, the
wiring and the factory files. ArcLab says whether the circuit can work.

```console
$ sh build.sh                       # build/arclab-check
$ cd pilot && npm ci && cd ..       # tscircuit, at a fixed version
$ python3 tools/check_tscircuit.py design.tsx
U1.SDO is an input that nothing drives. Connect it to an output, a supply, ground or a pull-up resistor
net SDO has fewer than two pins. Connect it to something, or remove it when its pin is not used
note: C1 has no maxVoltageRating, so its voltage was not checked
note: C2 has no maxVoltageRating, so its voltage was not checked
```

It ends with 0 when there is no error, with 1 when there are errors, and with 2 when the design cannot be checked. Lines that begin with `warning:`, `note:` or
`tscircuit:` do not change that. `--arc FILE` also writes the circuit in the [ArcLab format](format.md). A design is a program: it runs without network and cannot write
files. That needs Linux with `unshare`.

## What a design has to say

tscircuit has no word for some things that the checker needs. They are comments in the design, or `--say "supply VCC 3.3V 100mA"` on the command line:

| Comment | Meaning |
| --- | --- |
| `// arclab: supply VCC 3.3V 100mA` | The net VCC is fed from outside, with 3.3 V and at most 100 mA. A connector pin has to be in it |
| `// arclab: ground VSS` | The ground net, when it is not called GND |
| `// arclab: time U1 1s` | How long a timer chip has to take |
| `// arclab: exact R1` | The unusual value of R1 is meant |
| `// arclab: nc J1.SIG` | This pin stays open on purpose. For a chip, tscircuit's own `noConnect={["pin4"]}` does the same |
| `// arclab: chip U1 ne555d` | U1 is this part of the library. Without it `manufacturerPartNumber` has to be a name in `parts/parts.txt` or `parts/aliases.txt`, in small or capital letters |

Inside the board write `{/* arclab: ... */}`.

## How it is read

- Chip pins count by their number, so a wrong `pinLabels` is found. Diodes and MOSFETs count by the names of their ends.
- The label of a connector pin counts only when another net has that name: a pin GND in the net VCC is a mistake, a pin VIN in the net V5 is not. Small and capital
  letters are the same.
- An error that tscircuit itself reports about the circuit counts too. When it could not make a part, the design cannot be checked.
- `channelType` of a MOSFET has to fit the part, and the plus side of a polarized capacitor must not be at ground.
- Data and clock lines need nets that begin with SDA, SCL, MOSI, MISO, SCK, TX or RX, as in the ArcLab format.
- The supply and ground joined with each other are an error. tscircuit joins nets that share a pin without a word.

Taken for granted, and said in a `note:` line: 0603 for a resistor without a size, 0402 for one whose size is not understood, red for an LED without a known colour, no limit for a capacitor without
`maxVoltageRating`, and that an output or a pin that can be both is open on purpose when nothing is connected. An open input is an error.

## What was tested

`python3 tests/check_tscircuit.py` tests the way to the checker with 35 small designs for the rules above, and with the boards in `boards/good`, written as tscircuit
designs by a script. They have to get the same answer as the boards themselves. How good the checker is stands in the [README](../README.md#how-good-it-is).

## Limits

- Only the 39 chips of `parts/parts.txt` are known. A design with any other chip, or with a coil, crystal, fuse or ready-made connector, ends with 2 and names the part.
- **A design by a model that was told nothing about ArcLab can often not be checked as written**, because it uses parts that the library does not know by that name.
- It looks at the circuit only, not at the layout, and it does not know what you asked for.
