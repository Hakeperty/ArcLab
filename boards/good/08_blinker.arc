# NE555 that blinks a light about once a second.
board 30x20mm layers=2
supply V9 9V 100mA
ground GND
part J1 header V9 GND
part U1 ne555d
part R1 resistor 10k 0603
part R2 resistor 68k 0603
part R3 resistor 1k 0603
part C1 capacitor 10uF 25V 0805
part C2 capacitor 10nF 25V 0603
part C3 capacitor 100nF 25V 0603
part D1 led red 0603
net V9 J1.V9 U1.VCC U1.RESET R1.1 C3.1
net DIS R1.2 U1.DIS R2.1
net TIMING R2.2 U1.THR U1.TR C1.1
net CV U1.CV C2.1
net OUT U1.Q R3.1
net OUT_A R3.2 D1.A
net GND J1.GND U1.GND C1.2 C2.2 C3.2 D1.K
time U1 1s
