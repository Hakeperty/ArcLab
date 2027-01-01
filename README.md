# ArcLab checker

A command line checker for circuit boards that AI models design in [tscircuit](https://tscircuit.com). tscircuit does the pins, placement and wiring. ArcLab says what is
wrong with the circuit.

**Unfinished.** No board that it accepted has been built, and it misses mistakes. Do not order a board on the strength of an `ok` alone.

## Try it

You need Linux on x86-64 with Git, Python 3 and `unshare`, and Node.js 22 or newer.

```console
$ git clone https://github.com/Hakeperty/ArcProof arcproof
$ git clone https://github.com/Hakeperty/ArcLab-checker
$ cd ArcLab-checker
$ sh build.sh
proven and built: build/arclab-check
$ (cd pilot && npm ci)
$ python3 tools/check_tscircuit.py examples/light.tsx
ok
```

The build takes about half a minute. It uses the ArcProof compiler in `../arcproof`, or the one that `ARCPROOF` names. "Proven" means that the code keeps the contracts
written in it. It does not mean that a board works.

[docs/tscircuit.md](docs/tscircuit.md) says what a design has to tell the checker.

## In ArcFlare Desktop

[ArcFlare Desktop](https://arcflare.net/desktop) can let a local model design a board from your idea, check it with ArcLab and have the model fix what was found. Do the
steps above, then choose this folder in Settings, under studio. The flow "Text → circuit board" then appears in Studio, Flow. It comes with the first version after 0.11.0.

## How good it is

Measured on December 31, 2026, on 40 boards that a model wrote and that the checker had not seen:

- It wrongly rejected 5 of the 40 right boards, and 5 more rejections are arguable.
- It found 90.4% of 8,033 faults planted in the boards that it accepted. Simple ones, such as a pin that does not exist, are many of these and nearly always found.

On designs by a small model it was weaker: 14 of 24 wrong ones passed. The rules were improved after both tests, and that has not been measured on new boards yet.
It knows 39 chips, looks at the circuit and not at the layout, and does not know what you asked for.

## What is here

| Folder | What it is |
| --- | --- |
| `tools/check_tscircuit.py`, `pilot/` | Runs a tscircuit design and gives its circuit to the checker |
| `src/` | The checker, in [ArcProof](https://github.com/Hakeperty/ArcProof). `src/library/` is copied unchanged from ArcProof |
| `parts/` | The parts that it knows. [docs/parts.md](docs/parts.md) says how to add one |
| `boards/good/` | Ten boards in the checker's own format, which [docs/format.md](docs/format.md) explains |

## Tests

```console
$ python3 tests/planted.py            # one fault each
$ python3 tests/faults.py boards/good # every fault that a script can plant
$ python3 tests/check_tscircuit.py    # the way from tscircuit to the checker
$ python3 tests/check_aliases.py      # other names of parts
```

## Licence

[MIT](LICENSE), except `src/library/`, which is part of ArcProof and under [its licence](https://github.com/Hakeperty/ArcProof/blob/main/LICENSE). `npm ci` downloads tscircuit
and the packages that it needs from npm, each under its own licence. Most are MIT, and two are LGPL: occt-import-js and rollup-plugin-dts.
