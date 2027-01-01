# How a board is written

One statement per line. `#` starts a comment. Names are free, and a pin is written as part, dot, pin name.

| Line | Meaning |
| --- | --- |
| `board 30x20mm layers=2` | The size of the board |
| `supply V5 5V 300mA` | The net V5 is fed from outside with 5 V and at most 300 mA. The board needs a header pin in this net |
| `ground GND` | The name of the ground net |
| `part R1 resistor 1k 0603` | A resistor with its value and size |
| `part C1 capacitor 100nF 16V 0603` | A capacitor with its value, voltage rating and size |
| `part D1 led red 0603` | An LED: red, yellow, green, blue or white |
| `part J1 header V5 SDA GND` | A connector and the names of its pins |
| `part SW1 button` | A button |
| `part U1 ne555d` | A chip from `parts/parts.txt` |
| `net VCC J1.V5 U1.VCC C1.1` | These pins are connected. A name that several pins of a chip share, such as GND, connects all of them |
| `time U1 1s` | How long a timer chip has to take: one pulse, or one time on and off |
| `nc U1.QH J1.SPARE` | These pins stay unconnected on purpose |

Sizes are 0201, 0402, 0603, 0805, 1206, 1210 and 2512. Resistor values are written like 470R, 4.7k and 1M.
The pins of an LED are A and K. Those of a resistor, capacitor or button are 1 and 2. Power that comes from a chip, such as a regulator or a
USB connector, needs no `supply` line.

## Names say what a connection is for

- A connector pin and its net need the same name. `J1.SDA` fits in a net called SDA, SDA_LOW or BUS_SDA.
- A net whose name begins with SDA, SCL, MOSI, MISO, SCK, TX or RX takes the pin that the chip has for that signal. The data and clock pins of
  a sensor have to be in such a net.
- A connector pin that is not used is called NC in its header line.

## A board is complete by itself

- SDA and SCL have their pull-up resistors on the board, also when they only lead to a connector.
- Every supply pin that needs a small capacitor has one of its own, also when two chips stand side by side.
- Every timer chip has a `time` line.

A supply may reach a chip through a diode, a P-channel MOSFET, a measuring resistor of at most 1R whose line ends with `exact`, or a filter of
at most 100R in front of a capacitor and a supply pin. An LED may also be lit by a signal from a connector.

## Unusual resistors and capacitors

A resistor that pulls a signal to a supply or ground is from 470R to 470k, and one in series with a signal from 10R to 4.7k. End the line
with `exact` when another value is meant: `part R1 resistor 1M 0603 exact`. From 10R is also right between a supply and a net with only inputs and
a capacitor, or with only one connector pin, such as the light of a display.

A capacitor of less than 1 nF at a supply and a resistor between two supplies are unusual too. Without `exact` all of these give a warning.
A pull-up or pull-down so small that a pin gets more than 40 mA is an error, and so is an LED with more than 25 mA.

## Examples

`boards/good` holds examples.

## Running the checker

```console
$ build/arclab-check parts/parts.txt boards/good/01_led.arc
ok
```

It prints `ok` and ends with 0, or prints up to 10 problems with a fix for each and ends with 1. Up to 10 lines that begin with `warning:` can
follow. They name what is unusual but breaks no limit of a datasheet, and a board with only warnings passes. Read them: a warning can be a
real mistake. It ends with 2 when a file cannot be read or the parts library is wrong. Lines that cannot be read are reported first, and only when all can be read is the circuit checked.
