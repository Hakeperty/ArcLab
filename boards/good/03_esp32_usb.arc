# ESP32 module fed by USB-C, with a status light, a boot button and a serial connector.
board 40x55mm layers=2
ground GND
part J1 usb-c-16p
part J2 header TX RX GND
part U1 ams1117-3.3
part U2 esp32-wroom-32e
part R1 resistor 5.1k 0603
part R2 resistor 5.1k 0603
part R3 resistor 10k 0603
part R4 resistor 1k 0603
part R5 resistor 10k 0603
part C1 capacitor 10uF 16V 0805
part C2 capacitor 22uF 10V 0805
part C3 capacitor 10uF 10V 0805
part C4 capacitor 100nF 16V 0603
part C5 capacitor 1uF 10V 0603
part D1 led green 0603
part SW1 button
net VBUS J1.VBUS U1.VI C1.1
net V33 U1.VO C2.1 C3.1 C4.1 U2.VDD R3.1 R5.1
net CC1 J1.CC1 R1.1
net CC2 J1.CC2 R2.1
net EN U2.EN R3.2 C5.1
net BOOT U2.IO0 R5.2 SW1.1
net LIGHT U2.IO2 R4.1
net LIGHT_A R4.2 D1.A
net TX U2.IO1 J2.TX
net RX U2.IO3 J2.RX
net GND J1.GND J1.SHIELD J2.GND U1.GND U2.GND R1.2 R2.2 C1.2 C2.2 C3.2 C4.2 C5.2 D1.K SW1.2
nc U2.IO32 U2.IO33 U2.IO25 U2.IO26 U2.IO27 U2.IO14 U2.IO12 U2.IO13 U2.IO15 U2.IO4 U2.IO16 U2.IO17 U2.IO5 U2.IO18 U2.IO19 U2.IO21 U2.IO22 U2.IO23
