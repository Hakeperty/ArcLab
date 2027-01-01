# Humidity sensor and memory on one I2C bus.
board 25x20mm layers=2
supply V33 3.3V 50mA
ground GND
part J1 header V33 GND SCL SDA ALERT
part U1 sht31-dis
part U2 24lc256
part R1 resistor 4.7k 0603
part R2 resistor 4.7k 0603
part C1 capacitor 100nF 16V 0603
part C2 capacitor 100nF 16V 0603
net V33 J1.V33 U1.VDD U1.RESET U2.VCC R1.1 R2.1 C1.1 C2.1
net SCL J1.SCL U1.SCL U2.SCL R1.2
net SDA J1.SDA U1.SDA U2.SDA R2.2
net ALERT J1.ALERT U1.ALERT
net GND J1.GND U1.ADDR U1.R U1.VSS U2.A0 U2.A1 U2.A2 U2.WP U2.GND C1.2 C2.2
