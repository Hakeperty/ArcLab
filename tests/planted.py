"""Small boards for rules that tests/faults.py does not reach by itself: each one is right, or has one fault that has to be found.

    python3 tests/planted.py

A case that expects `warning: ...` must also pass: the first line then is `ok`.

Ends with 1 when the checker says something else than expected.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEAD = "board 40x30mm layers=2\nground GND\n"

# A USB port or header, a diode, a regulator and a sensor.
DIODE = HEAD + """supply V5 5V 1A
part J1 header V5 GND SDA SCL
part D1 ss14
part U1 ap2112k-3.3
part U2 sht31-dis
part C1 capacitor 1uF 25V 0603
part C2 capacitor 1uF 10V 0603
part C3 capacitor 100nF 10V 0603
part R1 resistor 4.7k 0603
part R2 resistor 4.7k 0603
net V5 J1.V5 D1.A
net VIN D1.K U1.VIN U1.EN C1.1
net V33 U1.VOUT C2.1 C3.1 U2.VDD R1.1 R2.1
net SDA J1.SDA U2.SDA R1.2
net SCL J1.SCL U2.SCL R2.2
net GND J1.GND U1.GND U2.VSS U2.R U2.ADDR C1.2 C2.2 C3.2
nc U2.ALERT
"""
SECOND = [("supply V5 5V 1A", "supply V5 5V 1A\nsupply VB 5V 1A"), ("header V5 GND", "header V5 VB GND"), ("part D1 ss14", "part D1 ss14\npart D2 ss14"),
          ("net VIN D1.K", "net VB J1.VB D2.A\nnet VIN D2.K D1.K")]

# Four pixels behind the diode.
PIXELS = [("part C1", "".join(f"part P{i} ws2812b\npart CP{i} capacitor 100nF 10V 0603\n" for i in range(1, 5)) + "part C1"), ("SDA SCL\n", "SDA SCL PIX\n"),
          ("U1.EN C1.1", "U1.EN C1.1 " + " ".join(f"P{i}.VDD CP{i}.1" for i in range(1, 5))),
          ("net GND", "net PIX J1.PIX P1.DIN\n" + "".join(f"net P{i}{i + 1} P{i}.DOUT P{i + 1}.DIN\n" for i in range(1, 4)) + "nc P4.DOUT\nnet GND"),
          ("J1.GND U1.GND", "J1.GND " + " ".join(f"P{i}.VSS CP{i}.2" for i in range(1, 5)) + " U1.GND")]

# A P-channel MOSFET that switches the supply of a sensor.
SWITCH = HEAD + """supply V33 3.3V 1A
part J1 header V33 GND SDA SCL OFF
part Q1 ao3401a
part U2 sht31-dis
part C3 capacitor 100nF 10V 0603
part R1 resistor 4.7k 0603
part R2 resistor 4.7k 0603
part R3 resistor 100k 0603
net V33 J1.V33 Q1.S R3.1 R1.1 R2.1
net OFF J1.OFF Q1.G R3.2
net VS Q1.D U2.VDD C3.1
net SDA J1.SDA U2.SDA R1.2
net SCL J1.SCL U2.SCL R2.2
net GND J1.GND U2.VSS U2.R U2.ADDR C3.2
nc U2.ALERT
"""

SERIAL = HEAD + """supply V33 3.3V 1A
part J1 header V33 GND TXD RXD DP DM
part U1 ch340c
part C1 capacitor 100nF 10V 0603
net V33 J1.V33 U1.VCC U1.V3 C1.1
net TXD J1.TXD U1.TXD
net RXD J1.RXD U1.RXD
net DP J1.DP U1.UD+
net DM J1.DM U1.UD-
net GND J1.GND U1.GND C1.2
"""
APART = [("U1.VCC U1.V3 C1.1", "U1.VCC C1.1\nnet V3 U1.V3 C2.1"), ("C1.2", "C1.2 C2.2"), ("part C1", "part C2 capacitor 100nF 10V 0603\npart C1")]

GATE = HEAD + """supply V5 5V 1A
part J1 header V5 GND IN LOAD
part Q1 ao3400a
part R1 resistor 100R 0603
part R2 resistor 100k 0603
net V5 J1.V5
net IN J1.IN R1.1 R2.1
net G R1.2 Q1.G
net LOAD J1.LOAD Q1.D
net GND J1.GND Q1.S R2.2
""".replace("net V5 J1.V5\n", "net V5 J1.V5 C1.1\n").replace("part R1", "part C1 capacitor 1uF 10V 0603\npart R1").replace("Q1.S R2.2", "Q1.S R2.2 C1.2")

TIMER = HEAD + """supply V5 5V 1A
part J1 header V5 GND LOAD
part U1 ne555d
part Q1 ao3400a
part C1 capacitor 100nF 10V 0603
part C2 capacitor 10nF 10V 0603
part C3 capacitor 10uF 10V 0805
part R1 resistor 10k 0603
part R2 resistor 68k 0603
time U1 1s
net V5 J1.V5 U1.VCC U1.RESET C1.1 R1.1
net DIS U1.DIS R1.2 R2.1
net THR U1.THR U1.TR R2.2 C3.1
net CV U1.CV C2.1
net OUT U1.Q Q1.G
net LOAD J1.LOAD Q1.D
net GND J1.GND U1.GND Q1.S C1.2 C2.2 C3.2
"""
# The same timer as a latch: set by one button and cleared by another.
LATCH = HEAD + """supply V5 5V 1A
part J1 header V5 GND OUT
part U1 ne555d
part C1 capacitor 100nF 10V 0603
part C2 capacitor 10nF 10V 0603
part R1 resistor 10k 0603
part R2 resistor 10k 0603
part SW1 button
part SW2 button
net V5 J1.V5 U1.VCC C1.1 R1.1 R2.1
net SET U1.TR R1.2 SW1.1
net CLR U1.RESET R2.2 SW2.1
net CV U1.CV C2.1
net OUT U1.Q J1.OUT
net GND J1.GND U1.GND U1.THR SW1.2 SW2.2 C1.2 C2.2
nc U1.DIS
"""

# A BME280 over SPI, with a filter resistor in front of its supply.
SPI = HEAD + """supply V33 3.3V 1A
part J1 header V33 GND CS MOSI MISO SCK
part U1 bme280
part C1 capacitor 100nF 10V 0603
part C2 capacitor 100nF 10V 0603
part R1 resistor 10k 0603
part R2 resistor 10R 0603
net V33 J1.V33 R1.1 R2.1
net VS R2.2 U1.VDD U1.VDDIO C1.1 C2.1
net CS J1.CS U1.CSB R1.2
net MOSI J1.MOSI U1.SDI
net MISO J1.MISO U1.SDO
net SCK J1.SCK U1.SCK
net GND J1.GND U1.GND C1.2 C2.2
"""

# A thermometer that takes its address from SDA.
ADDRESS = HEAD + """supply V33 3.3V 1A
part J1 header V33 GND SDA SCL
part U1 tmp102
part C1 capacitor 100nF 10V 0603
part R1 resistor 4.7k 0603
part R2 resistor 4.7k 0603
net V33 J1.V33 U1.V+ C1.1 R1.1 R2.1
net SDA J1.SDA U1.SDA U1.ADD0 R1.2
net SCL J1.SCL U1.SCL R2.2
net GND J1.GND U1.GND C1.2
nc U1.ALERT
"""

ONE_WIRE = HEAD + """supply V33 3.3V 1A
part J1 header V33 GND DQ
part U1 ds18b20
part C1 capacitor 100nF 10V 0603
part R1 resistor 4.7k 0603
net V33 J1.V33 C1.1 R1.1
net DQ J1.DQ U1.DQ R1.2
net GND J1.GND U1.GND U1.VDD C1.2
"""

# A charger with its battery, a measuring resistor and a MOSFET that takes the battery when USB is gone.
CHARGE = HEAD + """supply VBAT 4.2V 1A
part J1 usb-c-16p
part J2 header VBAT GND
part J3 header SYS GND
part U1 mcp73831-2-ot
part Q1 ao3401a
part D1 ss14
part C1 capacitor 4.7uF 10V 0805
part C2 capacitor 4.7uF 10V 0805
part R1 resistor 5.1k 0603
part R2 resistor 5.1k 0603
part R3 resistor 10k 0603
part R4 resistor 100k 0603
net VBUS J1.VBUS U1.VDD C1.1 Q1.G R4.1 D1.A
net CC1 J1.CC1 R1.1
net CC2 J1.CC2 R2.1
net VBAT J2.VBAT U1.VBAT C2.1 Q1.D
net SYS Q1.S D1.K J3.SYS
net PROG U1.PROG R3.1
net GND J1.GND J1.SHIELD J2.GND J3.GND U1.VSS C1.2 C2.2 R1.2 R2.2 R3.2 R4.2
nc J1.D+ J1.D- J1.SBU1 J1.SBU2 U1.STAT
"""

# A MOSFET against a supply that is the wrong way round.
GUARD = HEAD + """supply V5 5V 1A
part J1 header V5 GND
part Q1 ao3401a
part U1 ap2112k-3.3
part D1 led red 0603
part C1 capacitor 1uF 25V 0603
part C2 capacitor 1uF 10V 0603
part R1 resistor 100k 0603
part R2 resistor 1k 0603
net V5 J1.V5 Q1.D
net VIN Q1.S U1.VIN U1.EN C1.1
net G Q1.G R1.1
net V33 U1.VOUT C2.1 R2.1
net LIT R2.2 D1.A
net GND J1.GND U1.GND R1.2 C1.2 C2.2 D1.K
"""
# A button at a controller.
KEY = HEAD + """supply V5 5V 1A
part J1 header V5 GND
part U1 attiny85-20s
part SW1 button
part C1 capacitor 100nF 10V 0603
part R1 resistor 10k 0603
net V5 J1.V5 U1.VCC C1.1 R1.1
net KEY U1.PB0 SW1.1 R1.2
net GND J1.GND U1.GND C1.2 SW1.2
nc U1.PB1 U1.PB2 U1.PB3 U1.PB4 U1.PB5
"""

MCU = HEAD + """supply V5 5V 1A
part J1 header V5 GND LOAD
part U1 attiny85-20s
part Q1 ao3400a
part C1 capacitor 100nF 10V 0603
net V5 J1.V5 U1.VCC C1.1
net OUT U1.PB0 Q1.G
net LOAD J1.LOAD Q1.D
net GND J1.GND U1.GND Q1.S C1.2
nc U1.PB1 U1.PB2 U1.PB3 U1.PB4 U1.PB5
"""

LAMP = HEAD + """supply V5 5V 1A
part J1 header V5 GND ON LOW
part C1 capacitor 1uF 10V 0603
part D1 led red 0603
part D2 led red 0603
part R1 resistor 1k 0603
part R2 resistor 1k 0603
net V5 J1.V5 C1.1 R2.1
net ON J1.ON R1.1
net ONE R1.2 D1.A
net TWO R2.2 D2.A
net LOW J1.LOW D2.K
net GND J1.GND D1.K C1.2
"""

CASES = [
    ("a regulator behind a diode", DIODE, [], "ok"),
    ("the diode the wrong way round", DIODE, [("J1.V5 D1.A", "J1.V5 D1.K"), ("VIN D1.K", "VIN D1.A")], "U1.VIN gets no power"),
    ("too little behind the diode", DIODE, [("V5 5V", "V5 3.7V")], "U1.VIN gets 3.3V"),
    ("more behind the diode than the chip stands", DIODE, [("V5 5V", "V5 6.3V")], "U1.VIN gets 6.3V but stands only 6V"),
    ("a diode for 3 A", DIODE, [("ss14", "ss34")] + PIXELS, "ok"),
    ("too much current for the small diode", DIODE, [("ss14", "1n4148ws")] + PIXELS, "net VIN has to give"),
    ("too much current for the diode", DIODE, [("ss14", "1n4148w")] + PIXELS, "net VIN has to give 241.58mA"),
    ("the same current through a stronger diode", DIODE, PIXELS, "ok"),
    ("the source has to give what the diode passes on", DIODE, [("5V 1A", "5V 1mA")], "net V5 has to give"),
    ("two supplies, each behind a diode", DIODE, SECOND, "ok"),
    ("one of the two supplies too low", DIODE, SECOND + [("VB 5V", "VB 3V")], "U1.VIN gets 2.6V"),
    ("one of the two supplies too high", DIODE, SECOND + [("VB 5V", "VB 12V")], "stands only 6V"),
    ("a diode into the output of a regulator", DIODE, [("part D1 ss14", "part D1 ss14\npart D2 ss14"), ("J1.V5 D1.A", "J1.V5 D1.A D2.A"), ("U1.VOUT", "U1.VOUT D2.K")], "the diode conducts"),
    ("a chip behind a switch", SWITCH, [], "ok"),
    ("a switch without a source", SWITCH, [("J1.V33 Q1.S", "J1.V33"), ("VS Q1.D", "VS Q1.D Q1.S")], "U2.VDD gets no power"),
    ("a switch that is joined to its own gate", SWITCH, [("OFF J1.OFF Q1.G", "OFF J1.OFF Q1.G Q1.D"), ("VS Q1.D", "VS")], "U2.VDD gets no power"),
    ("pull-ups to a supply that is switched", SWITCH, [("R3.1 R1.1 R2.1", "R3.1"), ("VS Q1.D", "VS Q1.D R1.1 R2.1")], "U2.SDA needs a resistor"),
    ("a switched supply that is too low", SWITCH, [("V33 3.3V", "V33 2V")], "U2.VDD gets 2V"),
    ("a switched supply with too much load", SWITCH, [("3.3V 1A", "3.3V 1mA")], "net V33 has to give"),
    ("CH340C at 3.3 V", SERIAL, [], "ok"),
    ("CH340C at 5 V", SERIAL, APART + [("V33 3.3V", "V33 5V")], "ok"),
    ("CH340C at 3.3 V with V3 apart", SERIAL, APART, "U1.V3 has to be joined to the supply"),
    ("CH340C at 5 V with V3 joined", SERIAL, [("V33 3.3V", "V33 5V")], "U1.V3 is joined to a supply of 5V"),
    ("CH340C at 3.8 V", SERIAL, APART + [("V33 3.3V", "V33 3.8V")], "U1.V3 has to be joined to the supply"),
    ("CH340C at 5 V without the capacitor at V3", SERIAL, APART[:1] + [("C1.2", "C1.2 C2.2"), ("part C1", "part C2 capacitor 1nF 10V 0603\npart C1"), ("V33 3.3V", "V33 5V")], "U1.V3 needs a capacitor"),
    ("CH340C without any capacitor", SERIAL, [("U1.V3 C1.1", "U1.V3"), ("RXD J1.RXD", "RXD J1.RXD C1.1")], "U1.VCC needs a capacitor"),
    ("a pull-down in front of the gate resistor", GATE, [], "ok"),
    ("a pull-down behind 10k", GATE, [("100R", "10k")], "warning: Q1.G needs a resistor"),
    ("no pull-down at the gate", GATE, [("IN J1.IN R1.1 R2.1", "IN J1.IN R1.1"), ("V5 J1.V5", "V5 J1.V5 R2.1")], "warning: Q1.G needs a resistor"),
    ("a gate at a timer, which always drives it", TIMER, [], "ok"),
    ("a gate at a controller, which starts as an input", MCU, [], "warning: Q1.G needs a resistor"),
    ("LEDs at signals from outside", LAMP, [], "ok"),
    ("such an LED reversed", LAMP, [("R1.2 D1.A", "R1.2 D1.K"), ("J1.GND D1.K", "J1.GND D1.A")], "D1 gets too little voltage"),
    ("the other LED reversed", LAMP, [("R2.2 D2.A", "R2.2 D2.K"), ("J1.LOW D2.K", "J1.LOW D2.A")], "D2 gets too little voltage"),
    ("such an LED without a resistor", LAMP, [("ON J1.ON R1.1", "ON J1.ON D1.A"), ("ONE R1.2 D1.A", "ONE R1.1 R1.2")], "D1 has no resistor"),
    ("a timer as a latch", LATCH, [], "ok"),
    ("a latch whose capacitor is missing", LATCH, [("U1.VCC C1.1", "U1.VCC"), ("C1.2 C2.2", "C2.2"), ("part C1 capacitor 100nF 10V 0603\n", "")], "U1.VCC needs a capacitor"),
    ("SPI and a filter in front of the supply", SPI, [], "ok"),
    ("SPI without MISO", SPI, [("net MISO J1.MISO U1.SDO", "nc U1.SDO"), ("CS MOSI MISO", "CS MOSI NC")], "U1.SDO"),
    ("SPI with MOSI and MISO swapped", SPI, [("J1.MOSI U1.SDI", "J1.MOSI U1.SDO"), ("J1.MISO U1.SDO", "J1.MISO U1.SDI")], "made for"),
    ("a filter of 1k in front of a supply", SPI, [("R2 resistor 10R", "R2 resistor 1k")], "gets no power"),
    ("the same chip over I2C without pull-ups", SPI, [("net CS J1.CS U1.CSB R1.2", "net CS J1.CS R1.2"), ("U1.VDD U1.VDDIO", "U1.VDD U1.VDDIO U1.CSB"), ("MOSI J1.MOSI U1.SDI", "SDA J1.SDA U1.SDI"), ("SCK J1.SCK U1.SCK", "SCL J1.SCL U1.SCK"), ("CS MOSI MISO SCK", "CS SDA MISO SCL")], "U1.SDI needs a resistor"),
    ("an address pin at SDA", ADDRESS, [], "ok"),
    ("SDA and SCL of a chip joined", ADDRESS, [("U1.SDA U1.ADD0", "U1.SDA U1.SCL U1.ADD0"), ("J1.SCL U1.SCL", "J1.SCL")], "U1.SCL"),
    ("a thermometer that lives from its data line", ONE_WIRE, [], "ok"),
    ("the same without its pull-up", ONE_WIRE, [("DQ R1.2", "DQ"), ("C1.1 R1.1", "C1.1"), ("part R1 resistor 4.7k 0603\n", "")], "U1.DQ needs a resistor"),
    ("a charger and its battery in one net", CHARGE, [], "ok"),
    ("the same with the 3.7 V that are printed on the cell", CHARGE, [("VBAT 4.2V", "VBAT 3.7V")], "ok"),
    ("a LiFePO4 cell at that charger", CHARGE, [("VBAT 4.2V", "VBAT 3.2V")], "both feed the same net"),
    ("a supply of 3.3 V at that charger", CHARGE, [("VBAT 4.2V", "VBAT 3.3V")], "both feed the same net"),
    ("a battery of more than its charger gives", CHARGE, [("VBAT 4.2V", "VBAT 4.35V")], "both feed the same net"),
    ("a MOSFET against a wrong supply", GUARD, [], "ok"),
    ("such a MOSFET with too little at its gate", GUARD, [("V5 5V", "V5 2.4V")], "Q1.G is 2.3V below its source"),
    ("such a MOSFET with too much at its gate", GUARD, [("V5 5V", "V5 14V"), ("C1 capacitor 1uF 25V", "C1 capacitor 1uF 50V")], "is the most that it stands"),
    ("such a MOSFET with its gate at its source", GUARD, [("net G Q1.G R1.1", "net G R1.1 J1.X"), ("Q1.S U1.VIN", "Q1.S Q1.G U1.VIN"), ("header V5 GND", "header V5 GND X")], "Q1"),
    ("a button with a pull-up", KEY, [], "ok"),
    ("a button to ground with a pull-down", KEY, [("C1.1 R1.1", "C1.1"), ("SW1.2", "SW1.2 R1.1")], "SW1 changes nothing"),
    ("a button at an output", TIMER, [("OUT U1.Q", "OUT U1.Q SW1.1"), ("part Q1", "part SW1 button\npart Q1"), ("J1.GND U1.GND", "J1.GND SW1.2 U1.GND")], "U1.Q is an output"),
    ("a capacitor too small for a supply", KEY, [("part C1", "part C2 capacitor 100pF 10V 0603\npart C1"), ("C1.1", "C1.1 C2.1"), ("C1.2", "C1.2 C2.2")], "warning: C2 is 0.1nF"),
    ("such a capacitor that is meant", KEY, [("part C1", "part C2 capacitor 100pF 10V 0603 exact\npart C1"), ("C1.1", "C1.1 C2.1"), ("C1.2", "C1.2 C2.2")], "ok"),
    ("a resistor between two supplies", GUARD, [("net V5 J1.V5", "net V5 J1.V5 R3.1"), ("U1.VOUT", "U1.VOUT R3.2"), ("part R1", "part R3 resistor 10k 0603\npart R1")], "warning: R3 lies between two supplies"),
    ("pull-ups and sensor on one switched supply", SWITCH, [("R3.1 R1.1 R2.1", "R3.1"), ("VS Q1.D", "VS Q1.D R1.1 R2.1 J1.VS"), ("SCL OFF", "SCL OFF VS")], "ok"),
    ("two LEDs behind one resistor", LAMP, [("ONE R1.2 D1.A", "ONE R1.2 D1.A D2.A"), ("R2.2 D2.A", "R2.2 J1.TWO"), ("ON LOW", "ON LOW TWO")], "warning: D1 shares its resistor"),
    ("a mistake and a warning at once", KEY, [("part C1", "part C2 capacitor 100pF 2V 0603\npart C1"), ("C1.1", "C1.1 C2.1"), ("C1.2", "C1.2 C2.2")], "C2 is rated 2V"),
]
# The same with a board from a file: its name, the changes, and what the checker has to say.
FILES = [
    ("a timer without its capacitor", "good/08_blinker", [(" C1.1", ""), (" C1.2", ""), ("part C1 capacitor 10uF 25V 0805\n", "")], "U1 cannot keep time. To blink"),
    ("a timer without the resistor to THR", "good/08_blinker", [("DIS R1.2 U1.DIS R2.1", "DIS R1.2 U1.DIS"), ("TIMING R2.2", "TIMING")], "U1 cannot keep time. To blink"),
    ("a light with far too little current", "good/08_blinker", [("resistor 1k", "resistor 1M")], "too little to see"),
    ("the same light a little brighter", "good/08_blinker", [("resistor 1k", "resistor 100k")], "warning: D1 gets"),
    ("a line through the board with a diode against pulses", "good/09_bus_node", [("part J2 header ", "part D9 1n4148w\npart J2 header EXT "), ("part J3 header ", "part J3 header EXT "), ("net GND ", "net EXT J2.EXT J3.EXT D9.K\nnet GND D9.A ")], "ok"),
    ("a supply through the board with a diode against the wrong way round", "good/09_bus_node", [("part J2 header ", "part D9 ss14\npart J4 header V12\npart J5 header V12\npart J2 header "), ("net GND ", "net V12 J4.V12 J5.V12 D9.K\nnet GND D9.A ")], "ok"),
    ("the same on one connector only", "good/09_bus_node", [("part J2 header ", "part D9 ss14\npart J4 header V12\npart J2 header "), ("net GND ", "net V12 J4.V12 D9.K\nnet GND D9.A ")], "net V12 has only a diode"),
    ("a charging light at the wrong side", "good/10_usb_charger", [("C1.1 R4.1", "C1.1"), ("net STAT D1.K U1.STAT", "net STAT R4.1 U1.STAT"), ("C2.2", "C2.2 D1.K")], "warning: D1 is dark while its chip works"),
    ("the same beside a second light from the supply", "good/10_usb_charger", [("part D1 led red 0603", "part D1 led red 0603\npart D2 led green 0603\npart R5 resistor 1k 0603"), ("net STAT D1.K U1.STAT", "net STAT D1.K U1.STAT R5.1\nnet LIGHT_B R5.2 D2.A"), ("C2.2", "C2.2 D2.K")], "ok"),
    ("the end of a bus with 120k", "good/09_bus_node", [("R3 resistor 120R", "R3 resistor 120k")], "R3 is 120k between the two lines"),
    ("the resistor that a dark light needs", "good/08_blinker", [("resistor 1k", "resistor 1M")], "Use a smaller resistor, about 3.5k"),
    ("a resistor of size 0201", "good/01_led", [("0603", "0201")], "ok"),
    ("too much heat for one of size 0201", "good/08_blinker", [("R3 resistor 1k 0603", "R3 resistor 600R 0201")], "R3 gets hot"),
]


def check(text):
    with tempfile.NamedTemporaryFile("w", suffix=".arc") as f:
        f.write(text)
        f.flush()
        r = subprocess.run([ROOT / "build/arclab-check", ROOT / "parts/parts.txt", f.name], capture_output=True, text=True, timeout=20)
    return r.stdout.strip() + r.stderr.strip()


def main():
    wrong = 0
    cases = [(name, board, edits, want) for name, board, edits, want in CASES]
    cases += [(name, (ROOT / "boards" / f"{path}.arc").read_text(), edits, want) for name, path, edits, want in FILES]
    for name, board, edits, want in cases:
        for old, new in edits:
            if old not in board:
                raise SystemExit(f"{name}: '{old}' is not in the board")
            board = board.replace(old, new, 1)
        said = check(board)
        soft = want.startswith("warning: ")
        if (said != "ok") if want == "ok" else (want not in said or soft != said.startswith("ok\n")):
            wrong += 1
            print(f"WRONG: {name}: expected '{want}', but the checker says:\n{said}")
    print(f"{len(cases) - wrong} of {len(cases)} as expected")
    sys.exit(1 if wrong else 0)


main()
