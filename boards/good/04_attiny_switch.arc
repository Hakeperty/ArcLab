# ATtiny85 that switches a 12 V load to ground, with a button.
board 35x25mm layers=2
supply V5 5V 100mA
supply V12 12V 1A
ground GND
part J1 header V5 V12 GND
part J2 header V12 LOAD
part U1 attiny85-20s
part Q1 ao3400a
part SW1 button
part C1 capacitor 100nF 16V 0603
part R1 resistor 100R 0603
part R2 resistor 100k 0603
part R3 resistor 10k 0603
net V5 J1.V5 U1.VCC C1.1 R3.1
net V12 J1.V12 J2.V12
net LOAD J2.LOAD Q1.D
net PWM U1.PB0 R1.1
net GATE R1.2 Q1.G R2.1
net KEY U1.PB1 SW1.1 R3.2
net GND J1.GND U1.GND C1.2 Q1.S R2.2 SW1.2
nc U1.PB2 U1.PB3 U1.PB4 U1.PB5
