# ATtiny85 and three colour pixels in a row, all on 5 V.
board 45x15mm layers=2
supply V5 5V 500mA
ground GND
part J1 header V5 GND
part U1 attiny85-20s
part D1 ws2812b
part D2 ws2812b
part D3 ws2812b
part R1 resistor 330R 0603
part C1 capacitor 100nF 16V 0603
part C2 capacitor 100nF 16V 0603
part C3 capacitor 100nF 16V 0603
part C4 capacitor 100nF 16V 0603
part C5 capacitor 47uF 10V 1206
net V5 J1.V5 U1.VCC D1.VDD D2.VDD D3.VDD C1.1 C2.1 C3.1 C4.1 C5.1
net DATA U1.PB0 R1.1
net DATA1 R1.2 D1.DIN
net DATA2 D1.DOUT D2.DIN
net DATA3 D2.DOUT D3.DIN
net GND J1.GND U1.GND D1.VSS D2.VSS D3.VSS C1.2 C2.2 C3.2 C4.2 C5.2
nc D3.DOUT U1.PB1 U1.PB2 U1.PB3 U1.PB4 U1.PB5
