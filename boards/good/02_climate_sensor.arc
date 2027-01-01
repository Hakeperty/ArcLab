# BME280 on 5 V with its own regulator, I2C on a connector at 3.3 V.
board 25x20mm layers=2
supply V5 5V 200mA
ground GND
part J1 header V5 GND SCL SDA
part U1 ap2112k-3.3
part U2 bme280
part C1 capacitor 1uF 10V 0603
part C2 capacitor 1uF 10V 0603
part C3 capacitor 100nF 16V 0603
part C4 capacitor 100nF 16V 0603
part R1 resistor 4.7k 0603
part R2 resistor 4.7k 0603
net V5 J1.V5 U1.VIN U1.EN C1.1
net V33 U1.VOUT C2.1 U2.VDD U2.VDDIO U2.CSB C3.1 C4.1 R1.1 R2.1
net SCL J1.SCL U2.SCK R1.2
net SDA J1.SDA U2.SDI R2.2
net GND J1.GND U1.GND C1.2 C2.2 C3.2 C4.2 U2.GND U2.SDO
