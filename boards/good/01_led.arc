# A power light on a connector.
board 20x15mm layers=2
supply VCC 3.3V 100mA
ground GND
part J1 header VCC GND
part R1 resistor 1k 0603
part D1 led red 0603
net VCC J1.VCC R1.1
net LED_A R1.2 D1.A
net GND J1.GND D1.K
