# Charges one lithium cell from USB-C at 100 mA, with a charging light.
board 30x20mm layers=2
ground GND
part J1 usb-c-16p
part J2 header BAT GND
part U1 mcp73831-2-ot
part R1 resistor 5.1k 0603
part R2 resistor 5.1k 0603
part R3 resistor 10k 0603
part R4 resistor 1k 0603
part C1 capacitor 4.7uF 16V 0805
part C2 capacitor 4.7uF 10V 0805
part D1 led red 0603
net VBUS J1.VBUS U1.VDD C1.1 R4.1
net CC1 J1.CC1 R1.1
net CC2 J1.CC2 R2.1
net PROG U1.PROG R3.1
net LIGHT_A R4.2 D1.A
net STAT D1.K U1.STAT
net BAT U1.VBAT C2.1 J2.BAT
net GND J1.GND J1.SHIELD J2.GND U1.VSS R1.2 R2.2 R3.2 C1.2 C2.2
