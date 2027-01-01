# ATmega328P with an RS-485 driver and a temperature sensor, on 3.3 V.
board 50x40mm layers=2
supply V5 5V 300mA
ground GND
part J1 header V5 GND
part J2 header A B GND
part J3 header MISO MOSI SCK RESET V33 GND
part U1 ap2112k-3.3
part U2 atmega328p-a
part U3 max3485
part U4 ds18b20
part C1 capacitor 1uF 10V 0603
part C2 capacitor 4.7uF 10V 0603
part C3 capacitor 100nF 16V 0603
part C4 capacitor 100nF 16V 0603
part C5 capacitor 100nF 16V 0603
part C6 capacitor 100nF 16V 0603
part R1 resistor 10k 0603
part R2 resistor 4.7k 0603
part R3 resistor 120R 0805
part R4 resistor 10k 0603
net V5 J1.V5 U1.VIN U1.EN C1.1
net V33 U1.VOUT C2.1 U2.VCC U2.AVCC U3.VCC U4.VDD C3.1 C4.1 C5.1 R1.1 R2.1 J3.V33
net AREF U2.AREF C6.1
net RESET U2.PC6 R1.2 J3.RESET
net MISO U2.PB4 J3.MISO
net MOSI U2.PB3 J3.MOSI
net SCK U2.PB5 J3.SCK
net TX U2.PD1 U3.DI
net RX U2.PD0 U3.RO
net SEND U2.PD2 U3.DE U3.RE R4.1
net TEMP U2.PD3 U4.DQ R2.2
net A U3.A R3.1 J2.A
net B U3.B R3.2 J2.B
net GND J1.GND J2.GND J3.GND U1.GND U2.GND U3.GND U4.GND C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 R4.2
nc U2.PD4 U2.PD5 U2.PD6 U2.PD7 U2.PB0 U2.PB1 U2.PB2 U2.PB6 U2.PB7 U2.PC0 U2.PC1 U2.PC2 U2.PC3 U2.PC4 U2.PC5
