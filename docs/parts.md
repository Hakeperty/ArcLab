# The parts library

`parts/parts.txt` describes every part that a design may use. A part is a `chip` line followed by its `pin`, `signal` and `need` lines.

`pin <number> <name> <role> ...`:

| Role | Meaning |
| --- | --- |
| `ground` | Has to be in the ground net |
| `power 3V 3.6V 60mA` | Needs a supply between these voltages and draws at most this current |
| `source 3.3V 600mA` | Gives this voltage and at most this current |
| `source 4.2V 500mA charger` | The same, and a battery from 3.6 V to this voltage may be in the same net. Less is no lithium-ion cell: a LiFePO4 cell of 3.2 V must not be charged to 4.2 V |
| `out VCC` | Drives its net, at the voltage of the pin VCC |
| `io VCC` | Can do both, at the voltage of the pin VCC |
| `in VCC` | Has to be driven. It stands the voltage of VCC plus 0.3 V and needs 70% of it for a 1 |
| `in VCC 6V 1.5V`, `in any 20V 2.5V` | The same, with the highest voltage it stands and the lowest that counts as a 1 written down |
| `in VCC auto 2V`, `io VCC auto 60%` | The same, with VCC plus 0.3 V as the highest voltage, and a 1 from 2 V or 60% of VCC on |
| `out VCC always` | An output that drives its net whenever the chip has power, so that a MOSFET gate there needs no resistor to ground |
| `open VCC always` | The same, but it may stay unconnected without an `nc` |
| `drain 30V` | Only pulls down, and stands this voltage |
| `passive` | Has to be connected. Nothing else is checked |
| `open` | May stay unconnected without an `nc` |
| `leave` | Reserved by the maker of the chip. Has to stay unconnected |

`signal sda SDI` says that the pin SDI is made for a signal: sda, scl, mosi, miso, sck, tx or rx. A net called CLK is right for sck too, and a net may also bear the name of the pin itself,
such as DI. Neither name asks anything of a controller, so its pins in such nets are not checked: a swap there goes unnoticed.
`signal any ADDR` is for an address pin that may also be joined to SDA or SCL.

`need ...`, or `prefer ...` when no datasheet asks for it. What misses a `need` rejects the board, and what misses a `prefer` gives a warning. A `prefer pull_up` at
an input that nothing else can bring up rejects the board too:

| Need | Meaning |
| --- | --- |
| `capacitor VCC 100nF 1uF` | A capacitor in this range from the pin to ground |
| `capacitor VCP 10nF 10nF VM` | The same, but from the pin to the pin VM |
| `pull_up EN 5k 20k` | A resistor in this range from the pin to a supply |
| `pull_down CC1 5k 5.2k` | A resistor in this range from the pin to ground |
| `partner SDA` | The pin has to reach another chip, a connector or a button, directly or through one resistor |
| `alone CC1`, `alone AREF supply` | Nothing but resistors, capacitors and a connector shares the net. With `supply` it may also be a supply |
| `block K A` | A diode: a supply at A must not reach something lower at K |
| `feed K A 0.4V 1A` | A diode or a switch: a supply at A also feeds K, with 0.4 V less and at most 1 A. With 0 V it is a switch, and a pull-up must not go to what it feeds |
| `joined V3 VCC 3.1V 3.6V` | V3 may be joined to VCC when that is from 3.1 to 3.6 V, and then needs nothing else |
| `apart V3 VCC 4V 5.3V` | V3 may be apart from VCC only when that is 4 V or more |
| `time DIS THR` | The board needs a `time` line, and the resistors and capacitor at these pins have to give that time within 30% |
| `regulator VI VO 1.3V 1200mW` | VI is at least 1.3 V above VO, and the heat stays below 1200 mW |
| `regulator VIN VOUT 0.4V 400mW 600mA` | The same, but it needs the 0.4 V only at 600 mA, and at a smaller current less in proportion, down to a quarter |
| `gate G S 2.5V 12V` | A P-channel MOSFET: when it is on, G is from 2.5 V to 12 V below S. A gate that nothing switches, as in a protection against a wrong supply, needs no pull-up |
| `switch D S` | A transistor with one input, its gate. D is in use and not at ground, and something can change the gate. A gate that a supply holds up is right when S carries a signal, as in a level shifter |
| `move TR` | Something can change this input: another chip, a connector, a button or a capacitor |
| `rest RXD`, `rest I1 O1` | This input may stay open, because the chip holds it still by itself. With a second pin, only while that one is not used |
| `about THR DIS` | The `time` line is checked only roughly: all resistors at these two pins, also behind a diode at the first, times its capacitors has to be from a quarter of it to four times it. With a connector there it is not checked |
| `average VDD 180mA` | The pin takes the current of its `power` line only in bursts, and this much on average. A regulator that is too hot with the average is an error, and one that is too hot only with the full current is a warning |
| `weak P0 310uA` | When this output is high it gives at most this much, so a light from it to ground stays dark. It is right when a pull-up there gives the light at least 0.1 mA |
| `low STAT` | This output is low while the chip works. A light from it to ground gets a warning, unless a second one from the supply shows the other state |
| `end A B 50R 200R` | A resistor straight between these pins ends a bus and has to be in this range |
| `shunt IN+ IN-` | A resistor lies between these pins, or both go to one connector. It has at most 10 ohm, unless its line ends with `exact`. The current of a load behind a connector is not known, so 10 ohm in a line for 2 A passes |
| `read AIN0 VDD` | The pin measures a voltage. It gets at most that of VDD plus 0.3 V, and no other `read` pin of the chip is in its net |
| `same BIN1 AIN1` | Both pins are in one net |
| `current PROG VDD 1000V` | VDD also draws 1000 V divided by the resistor at PROG |

## A chip that can be used in more ways

After its normal lines, a chip can have one or more other ways. Each starts with a `when` line, and the `be`, `signal` and `need` lines after it
count in place of the normal signals and needs. The pins stay as they are, apart from those with a `be` line.

| Line | Meaning |
| --- | --- |
| `when VDD grounded` | This way counts when VDD is in the ground net |
| `when CSB moves` | It counts when something can change CSB: a pin of another chip, a connector or a button, also behind a resistor. A pull-up alone does not |
| `when BOUT1 joined AOUT1` | It counts when both pins are in one net |
| `be 5 SDO io VDDIO auto 80%` | In this way the pin has another role. The rest of the line is written as in a `pin` line |

The BME280 (I2C, or SPI when CSB moves), the DS18B20 (powered through DQ), the DRV8833 (both bridges in parallel) and the NE555 (timer, latch, or timer with other parts at its
capacitor) have such lines. With other parts at the capacitor, or as a latch, the time of the NE555 is checked only roughly or not at all.

## Other names

People and models write order numbers, such as `ADS1115IDGSR`. [parts/aliases.txt](../parts/aliases.txt) says which of them are a chip of the library: one line with the other name and the name
here. Upper and lower case do not matter, and the whole name has to match, because `2N7002DW` has other pins than `2N7002`. The checker itself reads only the names in `parts.txt`, so a
tool that writes boards has to translate. `tests/check_aliases.py` tests the file.

## What has been checked

`tests/compare_pins.py` compares all pin numbers and names with KiCad's symbols. On December 31, 2026 it compared 35 chips with 389 pins and found 0 differences.

The voltages, currents and needs were compared with datasheets on December 31, 2026. The file names the datasheet at each chip. Gaps that are
left: the current and input levels of the ATtiny85 and ATmega328P, because that part of their datasheets could not be read here, and the
current of the WS2812B and most limits of the W25Q32JV. The PC817 was left out, because its pins could not be confirmed.
